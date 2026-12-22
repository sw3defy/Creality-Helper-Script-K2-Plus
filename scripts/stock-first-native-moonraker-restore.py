#!/usr/bin/env python3
"""Restore only verified native Moonraker Python files, with independent rollback.

The menu supplies a verified device reference and live build check. This file is
also retained with each private transaction for recovery without the menu.
"""
import base64
import contextlib
import ctypes
import fcntl
import hashlib
import json
import os
import platform
import re
import secrets
import stat
import subprocess
import sys
import time
import urllib.request

UDISK = "/mnt/UDISK"
LIVE = "/usr/share/moonraker"
ROM = "/rom/usr/share/moonraker"
SERVICE = "/etc/init.d/moonraker"
STATE = UDISK + "/.stock-first-moonraker-restore"
LIMIT = 8 * 1024 * 1024
MAX_FILES = 256
MAX_TOTAL = 32 * 1024 * 1024


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def relative(path):
    return (isinstance(path, str) and len(path) <= 240 and path.endswith(".py")
            and all(re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", p) and p not in (".", "..")
                    for p in path.split("/")) and "__pycache__" not in path.split("/"))


def parent_safe(path):
    if os.path.realpath(os.path.dirname(path)) != os.path.dirname(path):
        raise ValueError("A native path contains a symbolic link.")
    info = os.lstat(os.path.dirname(path))
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
        raise ValueError("A native directory has unsafe metadata.")


def read(path, private=False, limit=LIMIT):
    parent_safe(path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        before = os.fstat(fd)
        if (not stat.S_ISREG(before.st_mode) or before.st_uid != 0 or before.st_gid != 0 or
                before.st_nlink != 1 or before.st_mode & (0o077 if private else 0o022) or
                before.st_size > limit):
            raise ValueError("A native or recovery file has unsafe metadata.")
        data = bytearray()
        while len(data) <= limit:
            part = os.read(fd, 65536)
            if not part:
                break
            data.extend(part)
        stamp = lambda s: (s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid, s.st_nlink,
                           s.st_size, s.st_mtime_ns, s.st_ctime_ns)
        if len(data) > limit or stamp(before) != stamp(os.fstat(fd)) or stamp(before) != stamp(os.lstat(path)):
            raise ValueError("A file changed during verification.")
        if not hasattr(os, "listxattr") or os.listxattr(path, follow_symlinks=False):
            raise ValueError("Extended attributes require a separately reviewed restore.")
        return bytes(data), {"mode": stat.S_IMODE(before.st_mode), "uid": before.st_uid,
                             "gid": before.st_gid, "atime_ns": before.st_atime_ns,
                             "mtime_ns": before.st_mtime_ns}
    finally:
        os.close(fd)


def sync_dir(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def private_dir(path):
    parent_safe(path)
    try:
        os.mkdir(path, 0o700)
        sync_dir(os.path.dirname(path))
    except FileExistsError:
        pass
    info = os.lstat(path)
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_gid != 0 or
            stat.S_IMODE(info.st_mode) != 0o700):
        raise ValueError("The private restore directory is unsafe.")


def write_private(path, data, replace=False):
    if os.path.lexists(path):
        if not replace:
            raise ValueError("A restore record already exists.")
        read(path, private=True, limit=2*MAX_TOTAL)
    temporary = path + "." + secrets.token_hex(16) + ".tmp"
    fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(os.dup(fd), "wb") as stream:
            stream.write(data)
            stream.flush()
        os.fsync(fd)
        if replace:
            os.replace(temporary, path)
        else:
            os.link(temporary, path, follow_symlinks=False)
            os.unlink(temporary)
        sync_dir(os.path.dirname(path))
    finally:
        os.close(fd)


def rename_flag(a, b, flag):
    libc = ctypes.CDLL(None, use_errno=True)
    if hasattr(libc, "renameat2"):
        result = libc.renameat2(-100, os.fsencode(a), -100, os.fsencode(b), flag)
    else:
        number = {"armv7l": 382, "armv8l": 382, "aarch64": 276, "x86_64": 316,
                  "i686": 353}.get(platform.machine())
        if number is None:
            raise ValueError("Atomic exchange is unavailable.")
        result = libc.syscall(number, -100, os.fsencode(a), -100, os.fsencode(b), flag)
    if result:
        raise OSError(ctypes.get_errno(), "Atomic exchange failed")


def exchange(a, b):
    rename_flag(a, b, 2)


def current(path):
    try:
        return read(path)
    except FileNotFoundError:
        return None


def same(a, b):
    if a is None or b is None:
        return a is b
    # Reads may update atime. It is restored on publication but is not a guard.
    return a[0] == b[0] and all(a[1][k] == b[1][k] for k in ("mode", "uid", "gid", "mtime_ns"))


def publish(path, expected, desired, transaction, index):
    parent_safe(path)
    if not same(current(path), expected):
        raise ValueError("A native file has changed since review.")
    if same(expected, desired):
        return
    stage = os.path.join(os.path.dirname(path), ".stock-first-mr-{}-{}".format(transaction, index))
    if os.path.lexists(stage):
        raise ValueError("An interrupted native staging file needs independent review.")
    if desired is None:
        # Move the exact file aside first and verify it before removing it.
        os.rename(path, stage)
        sync_dir(os.path.dirname(path))
        if not same(current(stage), expected):
            raise ValueError("The displaced native file changed; preserve the staging file.")
        os.unlink(stage)
        sync_dir(os.path.dirname(path))
        return
    data, meta = desired
    fd = os.open(stage, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(os.dup(fd), "wb") as stream:
            stream.write(data)
            stream.flush()
        os.fchown(fd, meta["uid"], meta["gid"])
        os.fchmod(fd, meta["mode"])
        os.utime(fd, ns=(meta["atime_ns"], meta["mtime_ns"]))
        os.fsync(fd)
    finally:
        os.close(fd)
    if not same(current(path), expected):
        raise ValueError("Native file changed during staging; the staged file was retained.")
    if expected is None:
        rename_flag(stage, path, 1)
    else:
        exchange(path, stage)
        sync_dir(os.path.dirname(path))
        if not same(current(stage), expected):
            if same(current(path), desired):
                exchange(path, stage)
                sync_dir(os.path.dirname(path))
            raise ValueError("A concurrent native change was preserved for review.")
        os.unlink(stage)
    sync_dir(os.path.dirname(path))
    if not same(current(path), desired):
        raise ValueError("Native publication failed verification.")


def processes():
    found = []
    for name in os.listdir("/proc"):
        if not name.isdigit():
            continue
        try:
            with open("/proc/" + name + "/cmdline", "rb") as stream:
                args = stream.read(65536).split(b"\0")
        except OSError:
            continue
        if any(a.endswith(b"/moonraker.py") or a == b"moonraker" for a in args):
            found.append(args)
    return found


def service(action):
    if action not in ("stop", "start"):
        raise ValueError("Invalid native service action.")
    subprocess.run([SERVICE, action], check=True, timeout=25,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def ready():
    try:
        with urllib.request.urlopen("http://127.0.0.1:7125/server/info", timeout=2) as response:
            value = json.loads(response.read(65537).decode())["result"]
        components = value.get("components")
        required = {"application", "klippy_connection", "klippy_apis", "file_manager",
                    "authorization", "database", "history", "websockets"}
        return (value.get("klippy_connected") is True and value.get("klippy_state") == "ready"
                and value.get("failed_components") == [] and isinstance(components, list)
                and required.issubset(components))
    except (OSError, ValueError, KeyError, TypeError):
        return False


def wait_ready():
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        if ready() and native_process():
            return
        time.sleep(0.5)
    raise ValueError("Native Moonraker readiness was not verified.")


def native_process():
    running = processes()
    if not running:
        return False
    if len(running) != 1 or (LIVE + "/moonraker.py").encode() not in running[0]:
        raise ValueError("An unexpected Moonraker process is running.")
    return True


def idle():
    # The independent recovery entry point cannot rely on Moonraker.
    import socket
    request = {"id": 9461, "method": "objects/query", "params": {"objects": {
        "webhooks": ["state"], "print_stats": ["state"], "idle_timeout": ["state"],
        "pause_resume": ["is_paused"], "manual_probe": ["is_active"],
        "heaters": ["available_heaters"]}}}
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
        client.settimeout(3)
        client.connect("/tmp/klippy_uds")
        client.sendall(encoded(request) + b"\x03")
        buf = bytearray()
        while len(buf) < 65536:
            part = client.recv(4096)
            if not part:
                break
            buf.extend(part)
            while b"\x03" in buf:
                frame, _, rest = buf.partition(b"\x03")
                buf = bytearray(rest)
                reply = json.loads(frame)
                if reply.get("id") != request["id"]:
                    continue
                s = reply.get("result", {}).get("status", {})
                if (s.get("webhooks", {}).get("state") != "ready" or
                        s.get("print_stats", {}).get("state") not in ("standby", "complete", "cancelled") or
                        s.get("idle_timeout", {}).get("state") not in ("Ready", "Idle", "ready", "idle") or
                        s.get("pause_resume", {}).get("is_paused") is not False or
                        s.get("manual_probe", {}).get("is_active") is not False or
                        not isinstance(s.get("heaters", {}).get("available_heaters"), list)):
                    raise ValueError("Native printer activity is active or unknown.")
                # The menu also performs the existing native activity gate. The
                # independent path requires explicit zero targets for every heater.
                names = s["heaters"]["available_heaters"]
                if not names or any(not isinstance(n, str) or not re.fullmatch(r"[A-Za-z0-9_ ]+", n) for n in names):
                    raise ValueError("Native heater state is unavailable.")
                return _idle_heaters(client, names)
    raise ValueError("Native activity could not be verified.")


def _idle_heaters(client, names):
    import json
    request = {"id": 9462, "method": "objects/query",
               "params": {"objects": {name: ["target"] for name in names}}}
    client.sendall(encoded(request) + b"\x03")
    buf = bytearray()
    while len(buf) < 65536:
        part = client.recv(4096)
        if not part:
            break
        buf.extend(part)
        while b"\x03" in buf:
            frame, _, rest = buf.partition(b"\x03")
            buf = bytearray(rest)
            reply = json.loads(frame)
            if reply.get("id") == request["id"]:
                status = reply.get("result", {}).get("status", {})
                if any(status.get(n, {}).get("target") != 0 for n in names):
                    raise ValueError("A native heater is active or unknown.")
                return
    raise ValueError("Native heater state could not be verified.")


def plan(reference_root, manifest):
    """Use a validated device reference; never replace config, databases or services."""
    records = {r["path"]: r for r in manifest["rom_entries"]}
    service_record = records.get("etc/init.d/moonraker")
    if not service_record or service_record.get("kind") != "file":
        raise ValueError("The original native service definition is unavailable.")
    service_bytes, service_meta = read(SERVICE)
    if (sha(service_bytes) != service_record.get("sha256") or
            service_meta["mode"] != service_record.get("mode")):
        raise ValueError("The native service definition differs; it will not be modified.")
    if not os.path.isdir(LIVE) or os.path.islink(LIVE):
        raise ValueError("The native Moonraker directory requires separate recovery.")
    changes, total = [], 0
    prefix = "usr/share/moonraker/"
    for logical, record in sorted(records.items()):
        if not logical.startswith(prefix):
            continue
        rel = logical[len(prefix):]
        # Native/user configuration is never a restoration target.
        if rel == "moonraker.conf":
            continue
        if record.get("kind") == "directory":
            path = os.path.join(LIVE, rel)
            parent_safe(path)
            info = os.lstat(path)
            if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
                raise ValueError("A native directory needs separate recovery.")
            continue
        if record.get("kind") != "file":
            raise ValueError("Native links or special files require separate review.")
        if not rel or any(p in ("", ".", "..") for p in rel.split("/")):
            raise ValueError("Invalid native reference path.")
        reference, _ = read(os.path.join(reference_root, logical))
        rom, rom_meta = read(os.path.join(ROM, rel))
        if (sha(reference) != record.get("sha256") or rom != reference or
                record.get("uid") != 0 or record.get("gid") != 0 or
                type(record.get("mode")) is not int or record["mode"] & ~0o755 or
                rom_meta["mode"] != record["mode"]):
            raise ValueError("The approved native ROM source or metadata differs.")
        path = os.path.join(LIVE, rel)
        old = current(path)
        if old is not None and old[0] == reference and old[1]["mode"] == record["mode"]:
            continue
        # Configuration, data, non-Python resources and link changes are never restored here.
        if not relative(rel):
            raise ValueError("A non-source native resource differs: " + rel)
        compile(reference, path, "exec", dont_inherit=True)
        meta = dict(rom_meta, mode=record["mode"], uid=0, gid=0)
        changes.append((rel, old, (reference, meta)))
        total += len(reference) + (len(old[0]) if old else 0)
        if len(changes) > MAX_FILES or total > MAX_TOTAL:
            raise ValueError("The native restore exceeds the bounded repair scope.")
    if not records or not any(p == prefix + "moonraker.py" for p in records):
        raise ValueError("The approved native Moonraker entry point is missing.")
    native_process()
    return changes


def pack(item):
    if item is None:
        return None
    return {"data": base64.b64encode(item[0]).decode(), "meta": item[1]}


def unpack(item):
    if item is None:
        return None
    if not isinstance(item, dict) or set(item) != {"data", "meta"}:
        raise ValueError("Invalid native restore record.")
    data = base64.b64decode(item["data"], validate=True)
    meta = item["meta"]
    if (len(data) > LIMIT or set(meta) != {"mode", "uid", "gid", "atime_ns", "mtime_ns"}
            or any(type(v) is not int or v < 0 for v in meta.values())
            or meta["uid"] != 0 or meta["gid"] != 0 or meta["mode"] & ~0o755):
        raise ValueError("Invalid native restore metadata.")
    return data, meta


def load_journal(directory):
    raw, _ = read(os.path.join(directory, "journal.json"), private=True, limit=2*MAX_TOTAL)
    doc = json.loads(raw)
    if (not isinstance(doc, dict) or set(doc) != {"schema", "id", "state", "source_sha256",
            "build", "was_running", "files"} or doc["schema"] != 1 or
            doc["state"] not in ("prepared", "committed", "rolled-back") or
            not re.fullmatch(r"[0-9a-f]{32}", doc["id"]) or
            os.path.basename(directory) != doc["id"] or type(doc["was_running"]) is not bool or
            not re.fullmatch(r"[0-9a-f]{64}", doc["build"]) or
            not re.fullmatch(r"[0-9a-f]{64}", doc["source_sha256"]) or
            not isinstance(doc["files"], list) or not 1 <= len(doc["files"]) <= MAX_FILES):
        raise ValueError("Invalid native restore journal.")
    source, _ = read(os.path.join(directory, "recovery.py"), private=True)
    if sha(source) != doc["source_sha256"]:
        raise ValueError("Independent native restore recovery differs from its journal.")
    entries, seen, size = [], set(), 0
    for item in doc["files"]:
        if set(item) != {"path", "before", "after"} or not relative(item["path"]) or item["path"] in seen:
            raise ValueError("Invalid native restore target.")
        seen.add(item["path"])
        before, after = unpack(item["before"]), unpack(item["after"])
        if after is None:
            raise ValueError("Missing native restore source.")
        size += len(after[0]) + (len(before[0]) if before else 0)
        entries.append((item["path"], before, after))
    if size > MAX_TOTAL:
        raise ValueError("Native restore journal exceeds the size limit.")
    return doc, entries


@contextlib.contextmanager
def locked():
    fd = os.open(os.path.join(UDISK, ".stock-first-helper.lock"),
                 os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    try:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_gid != 0 or
                info.st_nlink != 1 or stat.S_IMODE(info.st_mode) != 0o600):
            raise ValueError("Unsafe Helper Script transaction lock.")
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for name in (".stock-first-config-restore-transaction.json",
                     ".stock-first-core-update-transaction.json",
                     ".stock-first-feature-transaction.json", ".stock-first-procd-transaction.json",
                     ".stock-first-feature-lifecycle.json", ".stock-first-camera-webcam-transaction.json",
                     ".stock-first-camera-nginx-transaction.json", ".stock-first-direct/transaction.json",
                     ".stock-first-direct/feature-refresh.json"):
            if os.path.lexists(os.path.join(UDISK, name)):
                raise ValueError("Another transaction requires recovery.")
        for kind in ("input-calibration", "resonance-graphs", "bed-mesh-comparison"):
            directory = os.path.join(UDISK, ".stock-first-" + kind)
            receipt = os.path.join(directory, "registration.json")
            if (os.path.lexists(os.path.join(directory, "save-transaction.json")) or
                    (os.path.lexists(receipt) and json.loads(read(receipt, private=True)[0]).get("state") != "installed") or
                    (not os.path.lexists(receipt) and os.path.lexists(os.path.join(directory, "package")))):
                raise ValueError("A native macro transaction requires recovery.")
        yield
    finally:
        os.close(fd)


def active():
    return os.path.join(STATE, "active.json")


def stage_cleanup(path, before, after, ident, index):
    stage = os.path.join(os.path.dirname(path), ".stock-first-mr-{}-{}".format(ident, index))
    if not os.path.lexists(stage):
        return
    data, meta = read(stage)
    possibilities = [v[0] for v in (before, after) if v is not None]
    if not (data in possibilities or (meta["mode"] == 0o600 and any(v.startswith(data) for v in possibilities))):
        raise ValueError("An unrecognized native staging file was preserved.")
    if not any(same(current(path), v) for v in (before, after)):
        raise ValueError("The native file and staging state require manual review.")
    os.unlink(stage)
    sync_dir(os.path.dirname(stage))


def rollback(directory):
    doc, entries = load_journal(directory)
    idle()
    if os.path.lexists(active()):
        pointer, _ = read(active(), private=True)
        if json.loads(pointer) != {"id": doc["id"]}:
            raise ValueError("A different native restore transaction is active.")
    for rel, before, after in entries:
        live = current(os.path.join(LIVE, rel))
        if not any(same(live, value) for value in (before, after)):
            raise ValueError("A native file has an unrelated change; retain recovery.")
    if doc["state"] == "rolled-back" and not os.path.lexists(active()):
        return
    if not os.path.lexists(active()):
        write_private(active(), encoded({"id": doc["id"]}))
    if native_process():
        service("stop")
    if native_process():
        raise ValueError("Native Moonraker did not stop.")
    for index, (rel, before, after) in reversed(list(enumerate(entries))):
        path = os.path.join(LIVE, rel)
        stage_cleanup(path, before, after, doc["id"], index)
        live = current(path)
        if not same(live, before):
            publish(path, after, before, doc["id"], index)
    if doc["was_running"]:
        service("start")
        # A previously damaged service may still be unhealthy. Do not claim readiness.
        if not native_process():
            raise ValueError("Previous native service did not restart; retain recovery.")
    doc["state"] = "rolled-back"
    write_private(os.path.join(directory, "journal.json"), encoded(doc), replace=True)
    if os.path.lexists(active()):
        pointer, _ = read(active(), private=True)
        if json.loads(pointer) != {"id": doc["id"]}:
            raise ValueError("A different native restore transaction is active.")
        os.unlink(active())
        sync_dir(STATE)


def apply(changes, build, confirm, verify_build):
    if not changes:
        return False
    if not re.fullmatch(r"[0-9a-f]{64}", build):
        raise ValueError("Invalid native build identity.")
    if not confirm("Restore the listed native Moonraker source files and stop/start only Moonraker? "
                   "Configuration, credentials, databases and cameras will remain untouched."):
        return False
    with locked():
        verify_build()
        idle()
        was_running = native_process()
        private_dir(STATE)
        if os.path.lexists(active()):
            raise ValueError("Recover the pending native Moonraker transaction first.")
        for rel, before, after in changes:
            if not relative(rel) or not same(current(os.path.join(LIVE, rel)), before):
                raise ValueError("Native source changed since review.")
        ident = secrets.token_hex(16)
        directory = os.path.join(STATE, ident)
        private_dir(directory)
        direct = sys.modules.get("stock_first_direct_loader")
        selected = direct.read_selected(__file__) if direct else None
        source = selected[1] if selected else read(os.path.abspath(__file__))[0]
        write_private(os.path.join(directory, "recovery.py"), source)
        doc = {"schema": 1, "id": ident, "state": "prepared", "build": build,
               "source_sha256": sha(source), "was_running": was_running,
               "files": [{"path": p, "before": pack(a), "after": pack(b)} for p, a, b in changes]}
        write_private(os.path.join(directory, "journal.json"), encoded(doc))
        write_private(active(), encoded({"id": ident}))
        try:
            if was_running:
                service("stop")
            if native_process():
                raise ValueError("Native Moonraker did not stop.")
            for index, (rel, before, after) in enumerate(changes):
                idle()
                publish(os.path.join(LIVE, rel), before, after, ident, index)
            service("start")
            wait_ready()
            doc["state"] = "committed"
            write_private(os.path.join(directory, "journal.json"), encoded(doc), replace=True)
            os.unlink(active())
            sync_dir(STATE)
            return True
        except BaseException:
            rollback(directory)
            raise


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] != "--rollback":
        raise SystemExit("Use the retained recovery.py --rollback entry point.")
    directory = os.path.dirname(os.path.abspath(__file__))
    if os.path.dirname(directory) != STATE or os.path.basename(__file__) != "recovery.py":
        raise SystemExit("Use the exact retained recovery entry point.")
    load_journal(directory)
    print("Roll back the recorded native Moonraker source transaction. This stops and starts Moonraker.")
    try:
        answer = input("yes (y) / no (n)? ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        answer = ""
    if answer not in ("y", "yes"):
        raise SystemExit("Cancelled.")
    with locked():
        rollback(directory)
    print("Recorded source state restored. Check native service readiness before use.")
