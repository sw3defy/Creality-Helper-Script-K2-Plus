#!/usr/bin/env python3
"""Independent, fail-closed recovery entry point for the Stock First core.

This program does not use Moonraker, Fluidd, Mainsail, or any optional feature
to decide whether the printer is idle. It queries Klipper's local read-only
Unix-socket API and refuses mutations when print, toolhead, or CFS activity
cannot be positively classified.
"""

import sys

sys.dont_write_bytecode = True
import argparse
import contextlib
import hashlib
import importlib.util
import json
import os
import re
import secrets
import shutil
import socket
import stat
import subprocess
import tempfile
import time

os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

APP_NAME = "stock-first-helper"
JOURNAL_NAME = ".stock-first-recovery.json"
KLIPPY_SOCKET = "/tmp/klippy_uds"
MAX_RESPONSE_BYTES = 512 * 1024
SAFE_PRINT_STATES = frozenset(("standby", "idle", "complete", "cancelled"))
SAFE_IDLE_TIMEOUT_STATES = frozenset(("ready", "idle"))
CORE_FEATURE = "stock-first-core"
LIFECYCLE_JOURNAL = ".stock-first-feature-lifecycle.json"
PROCD_JOURNAL = ".stock-first-procd-transaction.json"
CAMERA_WEBCAM_JOURNAL = ".stock-first-camera-webcam-transaction.json"
CAMERA_NGINX_JOURNAL = ".stock-first-camera-nginx-transaction.json"
CONFIG_RESTORE_JOURNAL = ".stock-first-config-restore-transaction.json"
FRONTEND_DEFAULT_PORTS = {"fluidd": 4408, "mainsail": 4409, "camera": 4410,
                          "timelapse-standalone": 4411}
COMPANION_IDS = frozenset(("octoeverywhere", "mobileraker"))
MANAGED_SERVICE_IDS = frozenset(FRONTEND_DEFAULT_PORTS) | {"github-backup"} | COMPANION_IDS


def _companion_payload_stat(path, root, udisk_root, feature_id):
    """Accept only regular files in this operation's private companion staging tree."""
    if feature_id not in COMPANION_IDS or root is None:
        raise RecoveryError("File-backed payloads require a private companion stage.")
    root = os.path.abspath(root)
    path = os.path.abspath(path)
    if (os.path.dirname(root) != os.path.abspath(udisk_root) or
            not os.path.basename(root).startswith(".stock-first-companion-") or
            os.path.commonpath((root, path)) != root or path == root or
            os.path.realpath(path) != path):
        raise RecoveryError("The companion staging path is unsafe.")
    root_info = os.lstat(root)
    info = os.lstat(path)
    if (not stat.S_ISDIR(root_info.st_mode) or root_info.st_uid != 0 or root_info.st_gid != 0 or
            stat.S_IMODE(root_info.st_mode) != 0o700 or not stat.S_ISREG(info.st_mode) or
            info.st_uid != 0 or info.st_gid != 0 or info.st_nlink != 1 or
            stat.S_IMODE(info.st_mode) not in (0o600, 0o700) or info.st_size > 64 * 1024 * 1024):
        raise RecoveryError("The companion staging file is unsafe.")
    return info


def _payload_stamp(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,
            info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _reject_nested_payload_mounts(path):
    """A bind mount can share st_dev; reject mountpoints inside the private tree."""
    if not sys.platform.startswith("linux"):
        raise RecoveryError("Private tree publication requires Linux mount information.")
    path = os.path.abspath(path)
    try:
        with open("/proc/self/mountinfo", encoding="utf-8", errors="surrogateescape") as stream:
            for line in stream:
                fields = line.split()
                if len(fields) < 6:
                    raise RecoveryError("The mount table is invalid.")
                mount = re.sub(r"\\([0-7]{3})", lambda m: chr(int(m.group(1), 8)), fields[4])
                if mount == path or mount.startswith(path + os.sep):
                    raise RecoveryError("A mount inside the private feature tree is unexpected.")
    except OSError as error:
        raise RecoveryError("The private feature mount cannot be verified.") from error


def _stage_companion_tree(files, root, udisk_root, feature_id, destination_parent, core):
    """Verify and durably stage a private tree for same-filesystem rename."""
    from concurrent.futures import ThreadPoolExecutor

    if feature_id not in COMPANION_IDS or root is None:
        raise RecoveryError("Only companion payloads may use private tree publication.")
    root = os.path.abspath(root)
    tree = os.path.join(root, "tree")
    if (os.path.dirname(root) != os.path.abspath(udisk_root) or
            not os.path.basename(root).startswith(".stock-first-companion-") or
            os.path.realpath(tree) != tree):
        raise RecoveryError("The companion tree is outside its private staging root.")
    core.secure_directory(root, exact_mode=0o700)
    core.secure_directory(tree, exact_mode=0o700)
    mount = core._update_mount_identity(tree)
    if mount != core._update_mount_identity(destination_parent):
        raise RecoveryError("The companion tree must be on the installation filesystem.")
    _reject_nested_payload_mounts(tree)
    prefix = "features/" + feature_id + "/"
    expected, expected_dirs = {}, {""}
    for relative, (source, digest, mode) in files.items():
        name = relative[len(prefix):]
        if (not name or isinstance(source, bytes) or
                os.path.abspath(source) != os.path.join(tree, *name.split("/"))):
            raise RecoveryError("The companion source does not match its owned path.")
        expected[name] = (relative, digest, mode)
        parent = os.path.dirname(name)
        while parent:
            expected_dirs.add(parent)
            parent = os.path.dirname(parent)
    found, directories = {}, []
    def walk_error(error):
        raise RecoveryError("The companion tree cannot be enumerated.") from error
    for current, dirs, names in os.walk(tree, followlinks=False, onerror=walk_error):
        rel = os.path.relpath(current, tree)
        rel = "" if rel == "." else rel.replace(os.sep, "/")
        if rel not in expected_dirs:
            raise RecoveryError("An unexpected companion directory was found.")
        info = os.lstat(current)
        if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_gid != 0 or
                info.st_mode & 0o022 or info.st_dev != mount["device"]):
            raise RecoveryError("A companion directory is unsafe.")
        directories.append(current)
        for name in dirs:
            child = os.path.join(current, name)
            if not stat.S_ISDIR(os.lstat(child).st_mode):
                raise RecoveryError("A companion directory link is unsafe.")
        for name in names:
            path = os.path.join(current, name)
            relative = os.path.relpath(path, tree).replace(os.sep, "/")
            if relative not in expected:
                raise RecoveryError("An unexpected companion file was found.")
            found[relative] = (path, _payload_stamp(os.lstat(path)))
    if set(found) != set(expected) or len(directories) != len(expected_dirs):
        raise RecoveryError("The companion tree is incomplete.")
    # Normalize only verified, private directories before making them durable.
    for directory in directories:
        os.chmod(directory, 0o700)

    def verify(name):
        path, before = found[name]
        relative, digest, mode = expected[name]
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
        try:
            info = os.fstat(fd)
            if (_payload_stamp(info) != before or not stat.S_ISREG(info.st_mode) or
                    info.st_uid != 0 or info.st_gid != 0 or info.st_nlink != 1 or
                    stat.S_IMODE(info.st_mode) != mode or info.st_size > 64 * 1024 * 1024):
                raise RecoveryError("A companion file is unsafe or changed.")
            h = hashlib.sha256()
            with os.fdopen(fd, "rb", closefd=False) as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    h.update(chunk)
            if h.hexdigest() != digest:
                raise RecoveryError("A companion file differs from its pinned digest.")
            # Every file is synchronized before publication. Parallel fsyncs can
            # share filesystem journal commits without weakening durability.
            os.fsync(fd)
            after = _payload_stamp(os.fstat(fd))
            if after != before or _payload_stamp(os.lstat(path)) != before:
                raise RecoveryError("A companion file changed while being verified.")
            return relative, {"path": relative, "sha256": digest, "mode": mode,
                              "uid": info.st_uid, "gid": info.st_gid}, after
        finally:
            os.close(fd)

    with ThreadPoolExecutor(max_workers=4) as workers:
        verified = list(workers.map(verify, sorted(found)))
    for directory in reversed(directories):
        core._sync_directory(directory)
    if core._update_mount_identity(tree) != mount:
        raise RecoveryError("The companion staging mount changed.")
    _reject_nested_payload_mounts(tree)
    return ({relative: entry for relative, entry, _stamp in verified},
            {relative: stamp for relative, _entry, stamp in verified}, mount)


def _copy_companion_payload(path, root, udisk_root, feature_id, destination, digest, mode):
    expected = _companion_payload_stat(path, root, udisk_root, feature_id)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        actual = os.fstat(fd)
        if (actual.st_dev, actual.st_ino, actual.st_size, actual.st_uid, actual.st_gid,
                actual.st_mode) != (expected.st_dev, expected.st_ino, expected.st_size,
                                    expected.st_uid, expected.st_gid, expected.st_mode):
            raise RecoveryError("The companion staging file changed.")
        h, size = hashlib.sha256(), 0
        out = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, mode)
        try:
            os.fchown(out, 0, 0)
            os.fchmod(out, mode)
            with os.fdopen(out, "wb", closefd=False) as target, os.fdopen(fd, "rb", closefd=False) as source:
                for chunk in iter(lambda: source.read(1024 * 1024), b""):
                    size += len(chunk)
                    if size > expected.st_size:
                        raise RecoveryError("The companion staging file grew.")
                    h.update(chunk)
                    target.write(chunk)
                target.flush()
                os.fsync(out)
        finally:
            os.close(out)
        if size != expected.st_size or h.hexdigest() != digest:
            raise RecoveryError("The companion staging file differs from its digest.")
        return size
    finally:
        os.close(fd)


def frontend_recovery_port(feature_id, feature):
    if feature_id in COMPANION_IDS:
        # Companions have no listener; this journal field identifies their native
        # Moonraker dependency. Their procd resource identity governs recovery.
        return 7125
    if feature_id == "github-backup":
        return 0  # Headless service with no listening port.
    default = FRONTEND_DEFAULT_PORTS.get(feature_id)
    if default is None:
        raise RecoveryError("No recovery port is registered for this frontend")
    runtime = feature.get("runtime")
    port = runtime.get("port") if isinstance(runtime, dict) else None
    if type(port) is int and 1 <= port <= 65535:
        return port
    return default


def _stop_owned_frontend(feature_id, feature, app_root):
    if feature_id not in MANAGED_SERVICE_IDS:
        return False
    path = os.path.join(app_root, "scripts", "stock-first-feature-service.py")
    module = importlib.util.spec_from_file_location(
        "stock_first_{}_recovery".format(feature_id), path)
    if module is None or module.loader is None:
        return False
    service = importlib.util.module_from_spec(module)
    module.loader.exec_module(service)
    service.configure_feature(feature_id)
    if feature.get("service_resources"):
        service.stop_procd_feature_resources(feature)
    else:
        service.stop_feature_process(feature, app_root)
    return True


RECOVERY_HANDLERS = {"fluidd": _stop_owned_frontend,
                     "octoeverywhere": _stop_owned_frontend,
                     "mobileraker": _stop_owned_frontend,
                     "github-backup": _stop_owned_frontend,
                     "mainsail": _stop_owned_frontend,
                     "camera": _stop_owned_frontend,
                     "timelapse-standalone": _stop_owned_frontend}
_stop_fluidd = _stop_owned_frontend  # historical internal name retained for regression callers

REVERT_CONFIRMATION = (
    "This will revert your printer to Stock Creality operation.\n"
    "Your printer settings, calibration and personal files will be preserved."
)
UNINSTALL_CONFIRMATION = (
    "This will remove all registered Helper Script components after verified "
    "Stock Creality recovery.\n"
    "Your printer settings, calibration and personal files will be preserved."
)


class RecoveryError(RuntimeError):
    pass


def _load_bootstrap(app_root):
    path = os.path.join(app_root, "bin", "stock-first-bootstrap.py")
    spec = importlib.util.spec_from_file_location("stock_first_recovery_bootstrap", path)
    if spec is None or spec.loader is None:
        raise RecoveryError("The installed recovery support could not be loaded.")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def query_klipper_status(socket_path=KLIPPY_SOCKET, timeout=2.0):
    """Return only allowlisted status fields from Klipper's read-only API."""
    request = {
        "id": 74321,
        "method": "objects/query",
        "params": {"objects": {
            "webhooks": ["state"],
            "print_stats": ["state"],
            "idle_timeout": ["state"],
            "pause_resume": ["is_paused"],
            "manual_probe": ["is_active"],
            # Request only non-identifying connectivity flags. Unit metadata,
            # serials, UUIDs, RFID, and filament data are not needed for a gate.
            "box": ["state", "enable"],
        }},
    }
    payload = (json.dumps(request, separators=(",", ":"), sort_keys=True)
               .encode("utf-8") + b"\x03")
    deadline = time.monotonic() + timeout
    client = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)

    def set_remaining_timeout():
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise socket.timeout("Klipper status deadline expired")
        client.settimeout(remaining)

    try:
        set_remaining_timeout()
        client.connect(socket_path)
        set_remaining_timeout()
        client.sendall(payload)
        data = bytearray()
        while len(data) <= MAX_RESPONSE_BYTES:
            set_remaining_timeout()
            chunk = client.recv(4096)
            if not chunk:
                break
            data.extend(chunk)
            while b"\x03" in data:
                frame, _, rest = data.partition(b"\x03")
                data = bytearray(rest)
                if not frame:
                    continue
                message = json.loads(frame.decode("utf-8"))
                if message.get("id") != request["id"]:
                    continue
                if "error" in message or not isinstance(message.get("result"), dict):
                    raise RecoveryError("Klipper did not return a valid read-only status response.")
                status = message["result"].get("status")
                if not isinstance(status, dict):
                    raise RecoveryError("Klipper status is incomplete.")
                set_remaining_timeout()
                return _sanitize_status(status)
        raise RecoveryError("Klipper status response was incomplete or too large.")
    except (OSError, ValueError, UnicodeError) as error:
        raise RecoveryError("Native Klipper status is unavailable; recovery is blocked.") from error
    finally:
        client.close()


def _sanitize_status(status):
    def field(section, key):
        value = status.get(section)
        return value.get(key) if isinstance(value, dict) else None

    box = status.get("box")
    # Creality's current box object reports connectivity and slot metadata, but
    # the inspected build exposes no verified busy/operation-idle field. Do not
    # infer that a connected or standby CFS is mechanically idle.
    cfs_activity = _verified_cfs_activity(box)
    return {
        "klipper_state": _state_text(field("webhooks", "state")),
        "print_state": _state_text(field("print_stats", "state")),
        "idle_timeout_state": _state_text(field("idle_timeout", "state")),
        "is_paused": field("pause_resume", "is_paused"),
        "manual_probe_active": field("manual_probe", "is_active"),
        "cfs_activity": cfs_activity,
    }


def _state_text(value):
    if isinstance(value, str) and 1 <= len(value) <= 32:
        return value.casefold()
    return "unknown"


def _verified_cfs_activity(box):
    """Fail closed until an approved native CFS busy-state pattern is recorded."""
    if not isinstance(box, dict):
        return "unknown"
    # TEST 01.03 found only connectivity/slot state and metadata in the live
    # object. None is a verified CFS operation-idle indicator.
    return "unknown"


def evaluate_idle_status(status):
    """Return (safe, reason) without treating missing data as idle."""
    if not isinstance(status, dict):
        return False, "The printer operating state is unavailable."
    if status.get("klipper_state") != "ready":
        return False, "Native Klipper is not verified ready."
    if status.get("print_state") not in SAFE_PRINT_STATES:
        return False, "The print state is active or unknown."
    if status.get("idle_timeout_state") not in SAFE_IDLE_TIMEOUT_STATES:
        return False, "Klipper reports active or unknown hardware activity."
    if status.get("is_paused") is not False:
        return False, "The print pause state is active or unknown."
    if status.get("manual_probe_active") is not False:
        return False, "A probe or calibration operation may be active."
    if status.get("cfs_activity") != "idle":
        return False, "Native CFS operation state is unknown; recovery is blocked."
    return True, "Native print and hardware state is idle."


def evaluate_static_uninstall_status(status):
    """Gate owned-file removal without mislabeling CFS as mechanically idle.

    Complete Uninstall runs only after every add-on is disabled and removes
    static Helper Script paths. It does not stop or reconfigure native services
    or invoke hardware. Print, pause, Klipper, idle-timeout and probe state
    remain fail-closed. This predicate deliberately does not classify CFS
    motion, which is not reliable on the inspected native interface.
    """
    if not isinstance(status, dict):
        return False, "The printer operating state is unavailable."
    if status.get("klipper_state") != "ready":
        return False, "Native Klipper is not verified ready."
    if status.get("print_state") not in SAFE_PRINT_STATES:
        return False, "The print state is active or unknown."
    if status.get("idle_timeout_state") not in SAFE_IDLE_TIMEOUT_STATES:
        return False, "Klipper reports active or unknown hardware activity."
    if status.get("is_paused") is not False:
        return False, "The print pause state is active or unknown."
    if status.get("manual_probe_active") is not False:
        return False, "A probe or calibration operation may be active."
    return True, "Static Helper Script removal is safe; no native hardware action is performed."


NATIVE_PROCESS_TOKENS = {
    "Moonraker": b"moonraker.py",
    "Klipper": b"klippy.py",
    "Creality device manager": b"device_manager",
    "Creality discovery": b"/usr/bin/mdns",
    "Creality web server": b"web-server",
    "Creality app server": b"app-server",
    "Creality master server": b"master-server",
    "Creality display server": b"display-server",
}


def native_process_status(proc_root="/proc"):
    """Check required native processes without contacting any web frontend."""
    found = set()
    try:
        names = os.listdir(proc_root)
    except OSError:
        return False, tuple(NATIVE_PROCESS_TOKENS)
    for name in names:
        if not name.isdigit():
            continue
        try:
            with open(os.path.join(proc_root, name, "cmdline"), "rb") as stream:
                command = stream.read(65536).lower()
        except OSError:
            continue
        for label, token in NATIVE_PROCESS_TOKENS.items():
            if token.lower() in command:
                found.add(label)
    missing = tuple(label for label in NATIVE_PROCESS_TOKENS if label not in found)
    return not missing, missing


def _secure_dir(path, mode=None):
    info = os.lstat(path)
    actual_mode = stat.S_IMODE(info.st_mode)
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_gid != 0 or
            actual_mode & 0o022 or (mode is not None and actual_mode != mode)):
        raise RecoveryError("Recovery directory permissions are unsafe.")


def _secure_regular(path, expected=None):
    info = os.lstat(path)
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_gid != 0 or
            info.st_nlink != 1):
        raise RecoveryError("A recovery file is not a safe root-owned regular file.")
    if expected is not None:
        if (stat.S_IMODE(info.st_mode) != expected["mode"] or
                info.st_uid != expected["uid"] or info.st_gid != expected["gid"] or
                _sha256(path) != expected["sha256"]):
            raise RecoveryError("A Helper Script file differs from its ownership record.")
    return info


def _sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _write_atomic(path, document):
    parent = os.path.dirname(path)
    _secure_dir(parent)
    fd, temporary = tempfile.mkstemp(prefix=JOURNAL_NAME + ".new-", dir=parent)
    published = False
    try:
        os.fchown(fd, 0, 0)
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "wb", closefd=False) as stream:
            stream.write(json.dumps(document, sort_keys=True, indent=2,
                                    ensure_ascii=True).encode("utf-8") + b"\n")
            stream.flush()
            os.fsync(fd)
        os.replace(temporary, path)
        published = True
        dir_fd = os.open(parent, os.O_RDONLY)
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)
    finally:
        os.close(fd)
        if not published:
            with contextlib.suppress(FileNotFoundError):
                os.unlink(temporary)


def _validate_snapshot(entries, app_root):
    seen = set()
    root = os.path.abspath(app_root)
    for item in entries:
        if not isinstance(item, dict) or set(item) != {
                "path", "sha256", "mode", "uid", "gid"}:
            raise RecoveryError("Recovery journal ownership manifest is invalid.")
        relative = item["path"]
        if (not isinstance(relative, str) or not relative or os.path.isabs(relative) or
                os.path.normpath(relative) != relative or relative in (".", "..") or
                relative.startswith(".." + os.sep) or "\\" in relative):
            raise RecoveryError("Recovery journal path is outside the Helper Script directory.")
        absolute = os.path.abspath(os.path.join(root, relative))
        if os.path.commonpath((root, absolute)) != root or relative in seen:
            raise RecoveryError("Recovery journal contains an unsafe or duplicate path.")
        seen.add(relative)
        if (not isinstance(item["sha256"], str) or
                not re.fullmatch(r"[0-9a-f]{64}", item["sha256"]) or
                type(item["mode"]) is not int or item["mode"] & 0o022 or
                type(item["uid"]) is not int or item["uid"] != 0 or
                type(item["gid"]) is not int or item["gid"] != 0):
            raise RecoveryError("Recovery journal file metadata is invalid.")
    if "ownership-registry.json" not in seen or "scripts/stock-first-recovery.py" not in seen:
        raise RecoveryError("Recovery journal is missing its recovery core manifest.")


class RecoveryManager:
    def __init__(self, app_root, ui, bootstrap_module=None, state_probe=None,
                 cfs_activity_probe=None, stock_check=None, native_check=None,
                 handlers=None, unlink=None,
                 camera_nginx_path="/etc/nginx/nginx.conf",
                 camera_nginx_journal=None, camera_nginx_runner=None):
        self.app_root = os.path.abspath(app_root)
        self.udisk_root = os.path.dirname(self.app_root)
        self.ui = ui
        self.bootstrap = bootstrap_module or _load_bootstrap(self.app_root)
        self.state_probe = state_probe or query_klipper_status
        self.cfs_activity_probe = cfs_activity_probe
        self.stock_check = stock_check or self._stock_check
        self.native_check = native_check or self._native_check
        self.handlers = RECOVERY_HANDLERS if handlers is None else handlers
        self.unlink = unlink or os.unlink
        self.journal_path = os.path.join(self.udisk_root, JOURNAL_NAME)
        self.camera_nginx_path = camera_nginx_path
        self.camera_nginx_journal = (camera_nginx_journal or os.path.join(
            self.udisk_root, CAMERA_NGINX_JOURNAL))
        self.camera_nginx_runner = camera_nginx_runner
        self.reference_module = None

    def _load_reference_module(self, reference_path):
        spec = importlib.util.spec_from_file_location(
            "stock_first_recovery_history", reference_path)
        if spec is None or spec.loader is None:
            raise RecoveryError("The private operation history support is unavailable.")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.reference_module = module

    def _stock_check(self, app_root):
        return self.bootstrap.run_checker(app_root, print_output=False)

    def _native_check(self):
        try:
            status = self.state_probe()
        except Exception:
            return False, "Native Klipper read-only status is unavailable."
        if status.get("klipper_state") != "ready":
            return False, "Native Klipper is not healthy."
        healthy, missing = native_process_status()
        if not healthy:
            return False, "Native services are not all verified: " + ", ".join(missing)
        return True, "Native Klipper and required Creality services are present."

    def _record_library_event(self, event, details):
        library = os.path.join(self.udisk_root, "stock-reference")
        if self.reference_module is None or not os.path.isdir(library):
            return False
        self.reference_module.append_latest_history(library, event, details)
        return True

    def _verify_library_history(self):
        library = os.path.join(self.udisk_root, "stock-reference")
        if self.reference_module is None or not os.path.isdir(library):
            raise RecoveryError("The device-specific operation history is unavailable.")
        try:
            return self.reference_module.validate_history(library)
        except Exception as error:
            raise RecoveryError("The device-specific operation history failed verification.") from error

    def _activity_status(self):
        try:
            status = self.state_probe()
        except Exception as error:
            return False, str(error)
        if self.cfs_activity_probe is not None:
            try:
                status["cfs_activity"] = self.cfs_activity_probe(status)
            except Exception:
                status["cfs_activity"] = "unknown"
        return evaluate_idle_status(status)

    def _validate_installation(self):
        if os.path.basename(self.app_root) != APP_NAME:
            raise RecoveryError("Recovery target is not the dedicated Helper Script installation.")
        self.bootstrap.reject_symlink_components(self.udisk_root)
        self.bootstrap.secure_directory(self.udisk_root)
        self.bootstrap.secure_directory(self.app_root, exact_mode=0o700)
        registry_path = os.path.join(self.app_root, self.bootstrap.REGISTRY_NAME)
        registry = self.bootstrap.validate_registry(registry_path, self.app_root)
        self.bootstrap.validate_install_layout(self.app_root, registry)
        return registry

    def _verify_preconditions(self):
        self._progress("Checking printer activity before Revert to Stock...")
        idle, reason = self._activity_status()
        if not idle:
            raise RecoveryError(reason)
        self._progress("Checking owned installation and device reference...")
        registry = self._validate_installation()
        reference_path = os.path.join(self.app_root, "scripts",
                                      "stock-first-reference.py")
        self._load_reference_module(reference_path)
        if not self._verify_library_history():
            raise RecoveryError("The device-specific operation history has no verified capture.")
        self._progress("Auditing stock integrity before recovery...")
        if self.stock_check(self.app_root) != 0:
            raise RecoveryError("Stock integrity is not verified; recovery is blocked.")
        self._progress("Checking native Creality services...")
        healthy, reason = self.native_check()
        if not healthy:
            raise RecoveryError(reason)
        return registry

    def _verify_static_uninstall_preconditions(self):
        self._progress("Checking printer activity before Complete Uninstall...")
        calibration_state = os.path.join(self.udisk_root, ".stock-first-input-calibration")
        if any(os.path.lexists(os.path.join(calibration_state, name)) for name in
               ("registration.json", "reload-required.json", "save-transaction.json")):
            raise RecoveryError("Uninstall A Better Input Calibration and verify its native reload first.")
        for kind in ("resonance-graphs", "bed-mesh-comparison"):
            state = os.path.join(self.udisk_root, ".stock-first-" + kind)
            if any(os.path.lexists(os.path.join(state, name)) for name in
                   ("registration.json", "reload-required.json", "package")):
                raise RecoveryError("Remove " + kind + " and verify its native reload before Complete Uninstall.")
        try:
            status = self.state_probe()
        except Exception as error:
            raise RecoveryError("Native printer state is unavailable; uninstall is blocked.") from error
        safe, reason = evaluate_static_uninstall_status(status)
        if not safe:
            raise RecoveryError(reason)
        self._progress("Checking owned installation and device reference...")
        registry = self._validate_installation()
        reference_path = os.path.join(self.app_root, "scripts",
                                      "stock-first-reference.py")
        self._load_reference_module(reference_path)
        if not self._verify_library_history():
            raise RecoveryError("The device-specific operation history has no verified capture.")
        if self._active_features(registry):
            raise RecoveryError("Disable all registered add-ons before Complete Uninstall.")
        if any(feature.get("service_resources")
               for feature in registry["features"].values()):
            raise RecoveryError("Disable and remove all registered add-on startup resources before Complete Uninstall.")
        camera = registry["features"].get("camera")
        if isinstance(camera, dict) and camera.get("nginx_route") is not None:
            service_path = os.path.join(
                self.app_root, "scripts", "stock-first-feature-service.py")
            service_spec = importlib.util.spec_from_file_location(
                "stock_first_camera_route_uninstall_preflight", service_path)
            if service_spec is None or service_spec.loader is None:
                raise RecoveryError("Camera route removal preflight is unavailable.")
            service_module = importlib.util.module_from_spec(service_spec)
            service_spec.loader.exec_module(service_module)
            try:
                route_state = service_module.registered_camera_route_state(
                    self.app_root, registry)
            except Exception as error:
                raise RecoveryError("Camera route state could not be verified.") from error
            if route_state != "original":
                raise RecoveryError("Restore the registered native nginx state before Complete Uninstall.")
        self._progress("Auditing stock integrity before Complete Uninstall...")
        if self.stock_check(self.app_root) != 0:
            raise RecoveryError("Stock integrity is not verified; uninstall is blocked.")
        self._progress("Checking native Creality services and preserved stock data...")
        healthy, reason = self.native_check()
        if not healthy:
            raise RecoveryError(reason)
        return registry

    def _checkpoint(self, stage, message):
        getattr(self.ui, "operation_checkpoint", lambda *_args: None)(stage, message)

    def _progress(self, message):
        reporter = getattr(self.ui, "progress", None)
        if callable(reporter):
            reporter(message)

    def _verify_feature_scope(self, feature_id, *, verify_recovery_support=True,
                              verify_content=True, validated_registry=None, verified_file_stamps=None):
        """Verify one feature's structure and optionally hash its owned files."""
        core = self.bootstrap
        core.secure_directory(self.app_root, exact_mode=0o700)
        if validated_registry is None:
            registry_path = os.path.join(self.app_root, core.REGISTRY_NAME)
            core.secure_file(registry_path)
            registry = core.load_json_unique(registry_path)
            core.validate_registry_data(registry, self.app_root, verify_files=False)
        else:
            # Callers may pass only a registry that they just loaded through
            # _read_registry_metadata in this same scoped health operation.
            registry = validated_registry
        verified_route_helper = None
        if feature_id == "camera":
            camera = registry["features"].get("camera", {})
            route = camera.get("nginx_route") if isinstance(camera, dict) else None
            if route is not None:
                helper_rel = "scripts/stock-first-feature-payload/camera-nginx-routes.py"
                core_feature = registry["features"].get(core.CORE_FEATURE_ID, {})
                helper_entry = next((item for item in core_feature.get("owned_paths", [])
                                     if item.get("path") == helper_rel), None)
                if helper_entry is None:
                    raise RecoveryError("Camera route recovery helper is not registered.")
                if (verify_recovery_support and
                        core._registry_entry(self.app_root, helper_rel) != helper_entry):
                    raise RecoveryError("Camera route recovery helper differs from ownership.")
                if verify_content:
                    core.verify_camera_route_receipt(
                        route, os.path.join(self.app_root, helper_rel), helper_entry,
                        content_verified=not verify_recovery_support)
                else:
                    core._validate_camera_route_metadata(route)
                verified_route_helper = helper_rel
        prefix = "features/{}/".format(feature_id)
        feature = registry["features"].get(feature_id)
        expected = set()
        if feature is not None:
            expected = {item["path"] for item in feature["owned_paths"]
                        if item["path"].startswith(prefix)}
            if expected != {item["path"] for item in feature["owned_paths"]}:
                raise RecoveryError("Feature ownership escapes its exact directory.")
            if verify_content and verified_file_stamps is None:
                with core._OwnedTreeReader(self.app_root) as reader:
                    for item in feature["owned_paths"]:
                        reader.read(item["path"], item["mode"], item["sha256"])
            else:
                for item in feature["owned_paths"]:
                    path = os.path.join(self.app_root, *item["path"].split("/"))
                    if verified_file_stamps is not None:
                        # The complete private directory layout is checked below.
                        # Match the live inode to the file hashed in this transaction.
                        if (verify_content or feature_id not in COMPANION_IDS or
                                verified_file_stamps.get(item["path"]) != _payload_stamp(os.lstat(path))):
                            raise RecoveryError("A published companion file changed after verification.")
                    else:
                        core.reject_symlink_components(path)
                        observed = (core._registry_entry(self.app_root, item["path"])
                                    if verify_content else
                                    core._registry_entry_metadata(self.app_root, item["path"]))
                        expected_entry = (item if verify_content else
                                          {key: item[key] for key in ("path", "mode", "uid", "gid")})
                        if observed != expected_entry:
                            raise RecoveryError("An affected feature file differs from its ownership record.")
        feature_root = os.path.join(self.app_root, "features", feature_id)
        if os.path.lexists(feature_root):
            core.reject_symlink_components(feature_root)
            core.secure_directory(feature_root, exact_mode=0o700)
            actual = set()
            directories = set()
            for root, dirs, names in os.walk(feature_root, followlinks=False):
                for name in list(dirs):
                    path = os.path.join(root, name)
                    if os.path.islink(path):
                        raise RecoveryError("An unregistered feature directory link was found.")
                    directories.add(os.path.relpath(path, self.app_root).replace(os.sep, "/"))
                for name in names:
                    path = os.path.join(root, name)
                    if os.path.islink(path):
                        raise RecoveryError("An unregistered feature file link was found.")
                    actual.add(os.path.relpath(path, self.app_root).replace(os.sep, "/"))
            expected_dirs = set()
            for relative in expected:
                parent = os.path.dirname(relative)
                while parent:
                    expected_dirs.add(parent)
                    parent = os.path.dirname(parent)
            feature_root_rel = "features/" + feature_id
            nested_dirs = expected_dirs - {"features", feature_root_rel}
            if actual != expected or directories != nested_dirs:
                raise RecoveryError("The affected feature contains missing or unowned files.")
            for relative in nested_dirs | {"features", feature_root_rel}:
                core.secure_directory(os.path.join(self.app_root, *relative.split("/")),
                                      exact_mode=0o700)
        elif expected:
            raise RecoveryError("An owned feature directory is missing.")
        elif os.path.lexists(feature_root):
            raise RecoveryError("An unregistered feature directory already exists.")

        # Recovery code is part of the safety boundary. Check the exact retained
        # support components without hashing unrelated add-on payloads.
        core_feature = registry["features"].get(CORE_FEATURE, {})
        core_entries = {item["path"]: item for item in core_feature.get("owned_paths", [])}
        support = [relative for relative in core.RECOVERY_SUPPORT
                   if verify_recovery_support and relative != verified_route_helper]
        for relative in support:
            if relative not in core_entries:
                raise RecoveryError("An independent recovery component is not registered.")
        # Prepared payload evidence never substitutes for checking recovery code.
        # Share anchored directory descriptors for this one live verification.
        if support and (verify_content or verified_file_stamps is not None):
            with core._OwnedTreeReader(self.app_root) as reader:
                for relative in support:
                    item = core_entries[relative]
                    reader.read(relative, item["mode"], item["sha256"])
        else:
            for relative in support:
                item = core_entries[relative]
                path = os.path.join(self.app_root, *relative.split("/"))
                core.reject_symlink_components(path)
                observed = core._registry_entry_metadata(self.app_root, relative)
                if observed != {key: item[key] for key in ("path", "mode", "uid", "gid")}:
                    raise RecoveryError("An independent recovery component changed unexpectedly.")
        return registry

    def _verify_static_feature_preconditions(self, feature_id, *, return_context=False):
        """Run operation-specific checks; full stock audits remain an escalation."""
        core = self.bootstrap
        try:
            status = self.state_probe()
        except Exception as error:
            raise RecoveryError(
                "Native printer state is unavailable; feature transaction is blocked.") from error
        safe, reason = evaluate_static_uninstall_status(status)
        if not safe:
            raise RecoveryError(reason)
        registry = self._verify_feature_scope(feature_id)
        reference_path = os.path.join(self.app_root, "scripts",
                                      "stock-first-reference.py")
        self._load_reference_module(reference_path)
        history = self._verify_library_history()
        if not history:
            raise RecoveryError("The device-specific operation history has no verified capture.")
        identity = core.load_approved_identity(self.app_root)
        healthy, reason = self.native_check()
        if not healthy:
            raise RecoveryError(reason)
        return (registry, history, identity) if return_context else registry

    def _timelapse_coordinator(self, independent_root=None):
        relative = "scripts/stock-first-timelapse.py"
        registry_path = os.path.join(self.app_root, self.bootstrap.REGISTRY_NAME)
        self.bootstrap.secure_file(registry_path)
        registry = self.bootstrap.load_json_unique(registry_path)
        entries = [item for item in registry["features"][CORE_FEATURE]["owned_paths"]
                   if item.get("path") == relative]
        if (len(entries) != 1 or (independent_root is None and
                self.bootstrap._registry_entry(self.app_root, relative) != entries[0])):
            raise RecoveryError("Timelapse recovery support differs from ownership.")
        root = independent_root or self.app_root
        path = os.path.join(root, relative)
        self.bootstrap.reject_symlink_components(path)
        self.bootstrap.secure_file(path, exact_mode=0o700)
        if _sha256(path) != entries[0]["sha256"]:
            raise RecoveryError("Independent timelapse recovery support differs.")
        spec = importlib.util.spec_from_file_location("stock_first_timelapse_recovery", path)
        if spec is None or spec.loader is None:
            raise RecoveryError("Timelapse recovery support is unavailable.")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module.Coordinator(self.app_root, self, recovery_root=independent_root)

    def _active_features(self, registry):
        active = []
        for feature_id, feature in registry["features"].items():
            if feature_id == CORE_FEATURE or feature["transaction_state"] == "disabled":
                continue
            if feature_id in ("timelapse", "timelapse-standalone"):
                active.insert(0, (feature_id, feature))
                continue
            if feature_id not in self.handlers:
                raise RecoveryError("No verified recovery handler exists for installed feature: " +
                                    feature_id)
            active.append((feature_id, feature))
        return active

    def revert_to_stock(self, confirm=None):
        with self.bootstrap.operation_lock(self.udisk_root):
            self._require_no_owned_exchange()
            registry = self._verify_preconditions()
            calibration_state = os.path.join(self.udisk_root, ".stock-first-input-calibration")
            if os.path.lexists(os.path.join(calibration_state, "registration.json")):
                relative = "scripts/stock-first-input-calibration.py"
                direct = sys.modules.get("stock_first_direct_loader")
                path = direct.core_path(relative) if direct else None
                if not path:
                    entries = [e for e in registry["features"][CORE_FEATURE]["owned_paths"]
                               if e["path"] == relative]
                    if len(entries) != 1 or self.bootstrap._registry_entry(self.app_root, relative) != entries[0]:
                        raise RecoveryError("Calibration recovery support is not verified.")
                    path = os.path.join(self.app_root, *relative.split("/"))
                spec = importlib.util.spec_from_file_location("stock_first_input_recovery", path)
                calibration = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(calibration)
                registration = calibration.Registration()
                if not (confirm or self.ui.confirm)(
                        "Remove the exact A Better Input Calibration native block and module link? "
                        "Saved shaper settings and history will be retained."):
                    return False
                registration.remove()
                self.ui.final_result("Native reload pending",
                    "Verify the separately authorized native reload in Option 06 before continuing Revert to Stock.",
                    success=False)
                return False
            if os.path.lexists(os.path.join(calibration_state, "reload-required.json")):
                raise RecoveryError("Verify the pending native calibration reload in Option 06 first.")
            for kind in ("resonance-graphs", "bed-mesh-comparison"):
                state = os.path.join(self.udisk_root, ".stock-first-" + kind)
                if os.path.lexists(os.path.join(state, "reload-required.json")):
                    raise RecoveryError("Verify the pending " + kind + " reload in Advanced Klipper Macros first.")
                if os.path.lexists(os.path.join(state, "registration.json")):
                    relative = "scripts/stock-first-input-calibration.py"
                    direct = sys.modules.get("stock_first_direct_loader")
                    path = direct.core_path(relative) if direct else None
                    if not path:
                        entries = [e for e in registry["features"][CORE_FEATURE]["owned_paths"]
                                   if e["path"] == relative]
                        if len(entries) != 1 or self.bootstrap._registry_entry(self.app_root, relative) != entries[0]:
                            raise RecoveryError("Advanced macro recovery support is not verified.")
                        path = os.path.join(self.app_root, *relative.split("/"))
                    spec = importlib.util.spec_from_file_location("stock_first_advanced_recovery", path)
                    helper = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(helper)
                    helper.inspect_advanced_registered(self.app_root, registry)
                    if not (confirm or self.ui.confirm)(
                            "Remove the exact " + kind + " registration and module link? Generated results remain."):
                        return False
                    helper.AdvancedRegistration(kind).remove()
                    self.ui.final_result("Native reload pending",
                        "Verify the separately authorized reload in Advanced Klipper Macros before continuing Stock Mode.",
                        success=False)
                    return False
            active = self._active_features(registry)
            if not (confirm or self.ui.confirm)(REVERT_CONFIRMATION):
                self.ui.final_result("Operation cancelled", "The Helper Script installation is unchanged.")
                return False
            if not self._record_library_event("recovery", {"state": "started",
                                                             "mode": "revert-to-stock"}):
                raise RecoveryError("The Revert operation could not be recorded in private history.")
            operation_started = time.monotonic()
            self._checkpoint(1, "Recovery prerequisites verified")
            for index, (feature_id, feature) in enumerate(active):
                self._progress("Disabling registered {} feature...".format(feature_id))
                if feature_id == "timelapse":
                    coordinator = self._timelapse_coordinator()
                    if coordinator.disable(_lock_held=True) is not True:
                        return False
                    registry = coordinator._registry()
                    continue
                lifecycle = {
                    "schema": 1, "transaction": secrets.token_hex(16),
                    "operation": "disable", "feature": feature_id,
                    "phase": "prepared",
                    "prior_registry_digest": self.bootstrap.registry_digest(registry),
                    "prior_feature": json.loads(json.dumps(feature)),
                    "runtime": feature.get("runtime"),
                    "port": frontend_recovery_port(feature_id, feature),
                    "package_sha256": feature.get("runtime", {}).get(
                        "package_sha256", "0" * 64),
                }
                self._write_lifecycle_journal(lifecycle)
                handler = self.handlers[feature_id]
                if handler(feature_id, feature, self.app_root) is not True:
                    raise RecoveryError("Recovery handler did not verify feature disablement: " +
                                        feature_id)
                if feature_id == "camera":
                    service_path = os.path.join(
                        self.app_root, "scripts", "stock-first-feature-service.py")
                    service = importlib.util.spec_from_file_location(
                        "stock_first_camera_revert_registry", service_path)
                    if service is None or service.loader is None:
                        raise RecoveryError("Camera webcam recovery support is unavailable")
                    service_module = importlib.util.module_from_spec(service)
                    service.loader.exec_module(service_module)
                    service_module.restore_camera_route(self.app_root, feature)
                    saved = service_module.update_camera_record_enabled(
                        self.app_root, False)
                    if isinstance(saved, dict):
                        feature["webcam"] = saved
                replacement = json.loads(json.dumps(registry))
                replacement["features"][feature_id]["transaction_state"] = "disabled"
                replacement["features"][feature_id].pop("runtime", None)
                if "service_resources" in replacement["features"][feature_id]:
                    replacement["features"][feature_id]["service_resources"] = []
                registry_path = os.path.join(self.app_root, self.bootstrap.REGISTRY_NAME)
                digest = self.bootstrap.registry_digest(replacement)
                self.bootstrap.atomic_registry_update(registry_path, self.app_root,
                                                      replacement, digest)
                registry = replacement
                reporter = getattr(self.ui, "operation_progress", None)
                if callable(reporter):
                    reporter("Revert to Stock", feature_id, "Feature disabled",
                             elapsed=time.monotonic() - operation_started,
                             completed=index + 1, total=len(active), finished=True)
            camera = registry["features"].get("camera")
            if camera is not None and camera.get("transaction_state") == "disabled":
                service_path = os.path.join(
                    self.app_root, "scripts", "stock-first-feature-service.py")
                service = importlib.util.spec_from_file_location(
                    "stock_first_camera_revert_disabled_registry", service_path)
                if service is None or service.loader is None:
                    raise RecoveryError("Camera webcam recovery support is unavailable")
                service_module = importlib.util.module_from_spec(service)
                service.loader.exec_module(service_module)
                service_module.restore_camera_route(self.app_root, camera)
                saved = service_module.update_camera_record_enabled(
                    self.app_root, False)
                if isinstance(saved, dict):
                    camera["webcam"] = saved
            self._checkpoint(2, "Owned add-ons disabled")
            self._verify_postconditions()
            if not self._record_library_event("recovery", {"state": "verified",
                                                             "mode": "revert-to-stock"}):
                raise RecoveryError("Revert verification could not be recorded in private history.")
            self._clear_lifecycle_journal()
            self._checkpoint(3, "Native recovery checks completed")
            self.ui.final_result(
                "Stock recovery verified",
                "All registered optional features are disabled; native Creality files and settings were preserved.",
                success=True,
            )
            return True

    def _verify_postconditions(self):
        self._progress("Verifying restored stock integrity...")
        registry = self._validate_installation()
        if self.stock_check(self.app_root) != 0:
            raise RecoveryError("Stock integrity verification failed after recovery.")
        self._progress("Verifying native Creality services...")
        healthy, reason = self.native_check()
        if not healthy:
            raise RecoveryError("Native recovery could not be verified: " + reason)
        idle, reason = self._activity_status()
        if not idle:
            raise RecoveryError("Printer state changed during recovery: " + reason)
        camera = registry["features"].get("camera")
        if isinstance(camera, dict) and camera.get("nginx_route") is not None:
            service_path = os.path.join(
                self.app_root, "scripts", "stock-first-feature-service.py")
            service_spec = importlib.util.spec_from_file_location(
                "stock_first_camera_route_metadata_recovery", service_path)
            if service_spec is None or service_spec.loader is None:
                raise RecoveryError("Camera route metadata recovery is unavailable.")
            service_module = importlib.util.module_from_spec(service_spec)
            service_spec.loader.exec_module(service_module)
            try:
                service_module.restore_camera_route_timestamps(self.app_root, camera)
            except Exception as error:
                raise RecoveryError("Original native nginx timestamps were not restored.") from error
        return registry

    def complete_uninstall(self, confirm=None, fault_hook=None):
        with self.bootstrap.operation_lock(self.udisk_root):
            self._require_no_owned_exchange()
            registry = self._verify_static_uninstall_preconditions()
            self._reject_unowned_bytecode()
            self._progress("Verifying the independent recovery bundle...")
            bundle, manifest = self._retained_bundle()
            if not (confirm or self.ui.confirm)(UNINSTALL_CONFIRMATION):
                self.ui.final_result("Operation cancelled", "The verified Stock Creality recovery remains installed.")
                return False
            if not self._record_library_event("recovery", {"state": "started",
                                                             "mode": "complete-uninstall"}):
                raise RecoveryError("The uninstall operation could not be recorded in private history.")
            self._checkpoint(1, "Independent recovery and uninstall prerequisites verified")
            return self._begin_uninstall(registry, bundle, manifest, fault_hook)

    def _validate_camera_webcam_removal_journal(self):
        path = os.path.join(self.udisk_root, CAMERA_WEBCAM_JOURNAL)
        self.bootstrap.secure_file(path)
        journal = self.bootstrap.load_json_unique(path)
        required = {"schema", "transaction", "operation", "owner_id",
                    "printer_host", "enabled", "create_if_missing"}
        if (not isinstance(journal, dict) or
                type(journal.get("schema")) is not int or journal["schema"] not in (1, 2) or
                set(journal) != (required | ({"prior_registry_digest"} if journal["schema"] == 2 else set())) or
                (journal["schema"] == 2 and not self.bootstrap.SHA_RE.fullmatch(
                    str(journal.get("prior_registry_digest", "")))) or
                not isinstance(journal.get("transaction"), str) or
                not re.fullmatch(r"[0-9a-f]{32}", journal["transaction"]) or
                journal.get("operation") != "remove" or
                journal.get("enabled") is not False or
                journal.get("create_if_missing") is not False or
                not re.fullmatch(
                    r"[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}",
                    str(journal.get("owner_id"))) or
                not isinstance(journal.get("printer_host"), str) or
                not re.fullmatch(r"[A-Za-z0-9.-]{1,253}", journal["printer_host"])):
            raise RecoveryError("The pending camera-removal intent is not the exact supported transaction.")
        identity_path = os.path.join(self.app_root, "features", "camera", "camera.json")
        self.bootstrap.secure_file(identity_path)
        identity = self.bootstrap.load_json_unique(identity_path)
        registry_path = os.path.join(self.app_root, self.bootstrap.REGISTRY_NAME)
        self.bootstrap.secure_file(registry_path)
        registry = self.bootstrap.validate_registry(registry_path, self.app_root)
        camera = registry.get("features", {}).get("camera")
        if (not isinstance(identity, dict) or set(identity) !=
                {"schema", "owner_id", "printer_host"} or
                type(identity.get("schema")) is not int or identity["schema"] != 1 or
                identity.get("owner_id") != journal["owner_id"] or
                identity.get("printer_host") != journal["printer_host"] or
                not isinstance(camera, dict) or
                camera.get("transaction_state") not in ("active", "disabled") or
                (camera.get("webcam") is not None and
                 (not isinstance(camera["webcam"], dict) or
                  camera["webcam"].get("owner_id") != journal["owner_id"]))):
            raise RecoveryError("The camera-removal intent does not match the installed owned feature.")
        return journal

    def _require_no_owned_exchange(self, allow_procd_removal=False,
                                   allow_camera_webcam_removal=False):
        if os.path.lexists(os.path.join(self.udisk_root, ".stock-first-direct", "transaction.json")):
            raise RecoveryError("Resume the pending direct Git transaction from independent recovery.")
        if self.bootstrap.timelapse_pending(self.app_root):
            raise RecoveryError("Resume the pending timelapse transaction from independent recovery.")
        names = (".stock-first-core-update-transaction.json",
                 ".stock-first-feature-transaction.json",
                 LIFECYCLE_JOURNAL, PROCD_JOURNAL,
                 CAMERA_WEBCAM_JOURNAL, CAMERA_NGINX_JOURNAL, CONFIG_RESTORE_JOURNAL)
        pending = [name for name in names
                   if os.path.lexists(os.path.join(self.udisk_root, name))]
        if allow_procd_removal and pending == [PROCD_JOURNAL]:
            path = os.path.join(self.udisk_root, PROCD_JOURNAL)
            self.bootstrap.secure_file(path)
            journal = self.bootstrap.load_json_unique(path)
            if (isinstance(journal, dict) and journal.get("schema") == 1 and
                    journal.get("operation") == "remove" and
                    isinstance(journal.get("prior_feature"), dict)):
                return
        if allow_camera_webcam_removal and pending == [CAMERA_WEBCAM_JOURNAL]:
            self._validate_camera_webcam_removal_journal()
            return
        if pending:
            raise RecoveryError("Resolve the pending ownership transaction before recovery or removal.")

    def _write_lifecycle_journal(self, journal):
        path = os.path.join(self.udisk_root, LIFECYCLE_JOURNAL)
        if os.path.lexists(path):
            raise RecoveryError("A feature lifecycle recovery is already pending.")
        self.bootstrap.write_exclusive(path, self.bootstrap.canonical(journal), 0o600)
        self.bootstrap._sync_directory(self.udisk_root)
        return path

    def _clear_lifecycle_journal(self):
        path = os.path.join(self.udisk_root, LIFECYCLE_JOURNAL)
        if os.path.lexists(path):
            self.bootstrap.secure_file(path)
            os.unlink(path)
            self.bootstrap._sync_directory(self.udisk_root)

    def transact_feature_components(self, feature_id, files, *, version=None,
                                    presentation=None, confirm=None, phase_hook=None):
        """Replace only changed files in an existing, disabled, same-layout feature.

        Structural changes use transact_static_feature instead. The independent
        bootstrap can restore every changed file from immutable snapshots.
        """
        core = self.bootstrap
        with core.operation_lock(self.udisk_root):
            self._require_no_owned_exchange()
            if os.path.lexists(self.journal_path):
                raise RecoveryError("Complete Uninstall is already pending.")
            registry, history, identity = self._verify_static_feature_preconditions(
                feature_id, return_context=True)
            self._reject_unowned_bytecode()
            self._retained_bundle(audit_live=False, installed_support_verified=True,
                                  history=history, identity=identity)
            old_feature = registry["features"].get(feature_id)
            if not old_feature or old_feature["transaction_state"] != "disabled":
                raise RecoveryError("Component updates require a disabled owned feature.")
            if not isinstance(files, dict) or not files:
                raise RecoveryError("The component update has no files.")
            replacement = json.loads(json.dumps(registry))
            feature = replacement["features"][feature_id]
            entries = {item["path"]: item for item in feature["owned_paths"]}
            for path, payload in files.items():
                if (path not in entries or not isinstance(payload, tuple) or len(payload) != 3):
                    raise RecoveryError("A component is outside the registered feature.")
                data, digest, mode = payload
                if (not isinstance(data, bytes) or mode != entries[path]["mode"] or
                        hashlib.sha256(data).hexdigest() != digest):
                    raise RecoveryError("A component's content or metadata is invalid.")
                entries[path]["sha256"] = digest
            if version is not None:
                feature["version"] = version
            if presentation is not None:
                feature["presentation"] = json.loads(json.dumps(presentation))
            old, new, changed = core._component_registry_plan(
                registry, replacement, feature_id, self.app_root)
            if not changed:
                if replacement != registry:
                    raise RecoveryError("Metadata-only changes require the full feature transaction.")
                return True
            if not (confirm or self.ui.confirm)("Update the changed owned components of '{}'?".format(feature_id)):
                return False
            self._checkpoint(1, "Feature prerequisites and ownership verified")
            stage = tempfile.mkdtemp(prefix=".stock-first-feature-", dir=self.udisk_root)
            journal_path = os.path.join(self.udisk_root, core.FEATURE_UPDATE_JOURNAL)
            journal_created = False
            try:
                prior_path = os.path.join(self.app_root, core.REGISTRY_NAME)
                core.secure_file(prior_path, 0o600)
                with open(prior_path, "rb") as stream:
                    prior_bytes = stream.read()
                incoming_bytes = core.canonical(replacement)
                core.write_exclusive(os.path.join(stage, "registry.previous"), prior_bytes)
                core.write_exclusive(os.path.join(stage, "registry.incoming"), incoming_bytes)
                core.write_exclusive(os.path.join(stage, "registry.publish"), incoming_bytes)
                for index, relative in enumerate(changed):
                    target = os.path.join(self.app_root, *relative.split("/"))
                    core.reject_symlink_components(target)
                    if core._registry_entry(self.app_root, relative) != old[relative]:
                        raise RecoveryError("An owned component changed before staging.")
                    with open(target, "rb") as stream:
                        previous = stream.read()
                    if hashlib.sha256(previous).hexdigest() != old[relative]["sha256"]:
                        raise RecoveryError("A component changed while taking its snapshot.")
                    core.write_exclusive(os.path.join(stage, "old-{:04d}".format(index)),
                                         previous, old[relative]["mode"])
                    core.write_exclusive(os.path.join(stage, "new-{:04d}".format(index)),
                                         files[relative][0], new[relative]["mode"])
                core._sync_directory(stage)
                core._sync_directory(self.udisk_root)
                journal = {
                    "schema": 3, "kind": "scoped-components",
                    "transaction_dir": os.path.basename(stage), "feature_id": feature_id,
                    "paths": changed, "prior_registry": hashlib.sha256(prior_bytes).hexdigest(),
                    "incoming_registry": hashlib.sha256(incoming_bytes).hexdigest(),
                }
                core.write_exclusive(journal_path, core.canonical(journal))
                journal_created = True
                core._sync_directory(self.udisk_root)
                if phase_hook:
                    phase_hook("journal-published")
                for index, relative in enumerate(changed):
                    target = os.path.join(self.app_root, *relative.split("/"))
                    core.reject_symlink_components(target)
                    if core._registry_entry(self.app_root, relative) != old[relative]:
                        raise RecoveryError("An owned component changed before publication.")
                    staged = os.path.join(stage, "new-{:04d}".format(index))
                    core.secure_file(staged, new[relative]["mode"])
                    if core.sha256_file(staged) != new[relative]["sha256"]:
                        raise RecoveryError("A staged component changed.")
                    os.replace(staged, target)
                    core._sync_directory(os.path.dirname(target))
                    core._sync_directory(stage)
                    if phase_hook:
                        phase_hook("component-published")
                os.replace(os.path.join(stage, "registry.publish"), prior_path)
                core._sync_directory(self.app_root)
                self._checkpoint(2, "Owned components published")
                core._sync_directory(stage)
                if phase_hook:
                    phase_hook("registry-published")
                if self._verify_feature_scope(feature_id, verify_recovery_support=False) != replacement:
                    raise RecoveryError("The component update did not verify.")
                if not self._record_library_event("feature_update", {
                        "feature": feature_id, "state": "verified"}):
                    raise RecoveryError("The component update could not be recorded.")
                core._verify_component_stage(stage, old, new, changed, journal)
                core._clear_core_update_journal(journal_path)
                journal_created = False
                self._checkpoint(3, "Feature verification and journal completion finished")
                return True
            finally:
                if not journal_created and not os.path.lexists(journal_path) and os.path.isdir(stage):
                    shutil.rmtree(stage)
                    core._sync_directory(self.udisk_root)

    def transact_static_feature(self, action, feature_id, *, version=None, files=None,
                                payload_root=None, adopt_prepared_tree=False,
                                confirm=None, fault_hook=None, feature_metadata=None,
                                phase_hook=None, verified_output=None):
        """Publish only dormant files supplied by a verified development caller."""
        events = {"install": "feature_install", "update": "feature_update",
                  "remove": "feature_removal"}
        core = self.bootstrap
        if (action not in events or not isinstance(feature_id, str) or
                not core.FEATURE_ID_RE.fullmatch(feature_id) or feature_id == CORE_FEATURE):
            raise RecoveryError("Invalid optional feature transaction.")
        if action == "remove":
            if version is not None or files is not None or feature_metadata is not None:
                raise RecoveryError("Removal uses the verified installed manifest.")
        elif not isinstance(files, dict) or not files or not isinstance(version, str) or not version:
            raise RecoveryError("The verified optional package is incomplete.")
        metadata_valid = (
            feature_metadata is None or
            (feature_id == "fluidd" and isinstance(feature_metadata, dict) and
             set(feature_metadata) == {"presentation"}) or
            (feature_id == "camera" and isinstance(feature_metadata, dict) and
             set(feature_metadata) in ({"webcam"}, {"webcam", "nginx_route"})))
        if not metadata_valid:
            raise RecoveryError("Optional feature metadata is outside its exact allowlist.")
        payloads = []
        for relative, entry in (files or {}).items():
            if not isinstance(entry, tuple) or len(entry) != 3:
                raise RecoveryError("Optional package file metadata is invalid.")
            data, digest, mode = entry
            if (not isinstance(relative, str) or
                    not relative.startswith("features/" + feature_id + "/") or
                    os.path.normpath(relative) != relative or "\\" in relative or
                    mode not in (0o600, 0o700) or not isinstance(digest, str) or
                    not re.fullmatch(r"[0-9a-f]{64}", digest)):
                raise RecoveryError("Optional package path, mode or digest is invalid.")
            if isinstance(data, bytes):
                if hashlib.sha256(data).hexdigest() != digest:
                    raise RecoveryError("Optional package content differs from its digest.")
            elif not adopt_prepared_tree:
                _companion_payload_stat(data, payload_root, self.udisk_root, feature_id)
            payloads.append((relative, data, mode))
        operation_started = time.monotonic()
        with core.operation_lock(self.udisk_root):
            self._require_no_owned_exchange(
                allow_procd_removal=(action == "remove" and
                                     feature_id in MANAGED_SERVICE_IDS))
            if os.path.lexists(self.journal_path):
                raise RecoveryError("Complete Uninstall is already pending.")
            preflight_started = time.monotonic()
            getattr(self.ui, "progress", lambda _message: None)(
                "Checking idle state, affected ownership, native readiness and history...")
            registry, verified_history, verified_identity = \
                self._verify_static_feature_preconditions(feature_id, return_context=True)
            self._reject_unowned_bytecode()
            getattr(self.ui, "progress", lambda _message: None)("Verifying independent recovery assets...")
            bundle, _manifest = self._retained_bundle(
                audit_live=False, installed_support_verified=True,
                history=verified_history, identity=verified_identity)
            getattr(self.ui, "progress", lambda _message: None)(
                "[TIME] {} prerequisites: {:.3f}s".format(
                    feature_id, time.monotonic() - preflight_started))
            old = registry["features"].get(feature_id)
            if feature_id == "entware" and "github-backup" in registry["features"]:
                manifest = (files or {}).get("features/entware/manifest.json")
                if (action == "remove" or not manifest or
                        "git" not in json.loads(manifest[0]).get("packages", [])):
                    raise RecoveryError("Remove the Git Backup dependency first.")
                github = registry["features"]["github-backup"]
                settings = next((e for e in github["owned_paths"]
                                 if e["path"] == "features/github-backup/settings.json"), None)
                if not settings or core._registry_entry(self.app_root, settings["path"]) != settings:
                    raise RecoveryError("The GitHub backup dependency settings changed.")
                with open(os.path.join(self.app_root, *settings["path"].split("/")), "rb") as stream:
                    config = json.loads(stream.read(262145))
                if config.get("mode") in ("encrypted", "both") and (
                        "age" not in json.loads(manifest[0]).get("packages", [])):
                    raise RecoveryError("The encrypted GitHub backup requires the age package.")
            if (action == "install") != (old is None):
                raise RecoveryError("The feature's installed state does not match the request.")
            if not (confirm or self.ui.confirm)(
                    "{} the dormant optional feature '{}'?".format(action.capitalize(), feature_id)):
                return False
            self._checkpoint(1, "Feature prerequisites and recovery verified")
            stage = tempfile.mkdtemp(prefix=".stock-first-feature-", dir=self.udisk_root)
            journal_path = os.path.join(self.udisk_root, core.FEATURE_UPDATE_JOURNAL)
            journal_created = False
            try:
                feature_prefix = "features/" + feature_id
                target = os.path.join(self.app_root, *feature_prefix.split("/"))
                prior_registry_path = os.path.join(self.app_root, core.REGISTRY_NAME)
                with open(prior_registry_path, "rb") as stream:
                    prior_registry_bytes = stream.read()
                transaction_root = stage
                incoming_root = os.path.join(transaction_root, "incoming")
                os.mkdir(incoming_root, 0o700)
                os.mkdir(os.path.join(incoming_root, "features"), 0o700)
                incoming_feature = os.path.join(incoming_root, *feature_prefix.split("/"))
                incoming_parent = os.path.dirname(incoming_feature)
                os.makedirs(incoming_parent, mode=0o700, exist_ok=True)
                stage_started = time.monotonic()
                total_bytes = (0 if adopt_prepared_tree else sum(
                    len(data) if isinstance(data, bytes) else os.stat(data).st_size
                    for _relative, data, _mode in payloads))
                bytes_done = 0
                last_progress = stage_started
                prepared_stamps, prepared_mount = None, None
                if adopt_prepared_tree:
                    if not files or feature_id not in COMPANION_IDS:
                        raise RecoveryError("Invalid prepared companion transaction.")
                    getattr(self.ui, "progress", lambda _message: None)(
                        "Verifying and synchronizing {} v{}: {} scoped files...".format(
                            feature_id, version, len(payloads)))
                    verified, prepared_stamps, prepared_mount = _stage_companion_tree(
                        files, payload_root, self.udisk_root, feature_id, incoming_parent, core)
                    os.rename(os.path.join(payload_root, "tree"), incoming_feature)
                    core._sync_directory(payload_root)
                    entries = [verified[relative] for relative in sorted(verified)]
                elif files:
                    getattr(self.ui, "progress", lambda _message: None)(
                        "Staging {} v{}: {} scoped files...".format(
                            feature_id, version, len(payloads)))
                    entries = []
                    for index, (relative, data, mode) in enumerate(sorted(payloads), 1):
                        target_path = os.path.join(incoming_root, *relative.split("/"))
                        os.makedirs(os.path.dirname(target_path), mode=0o700, exist_ok=True)
                        if isinstance(data, bytes):
                            core.write_exclusive(target_path, data, mode)
                            written = len(data)
                        else:
                            written = _copy_companion_payload(
                                data, payload_root, self.udisk_root, feature_id, target_path,
                                files[relative][1], mode)
                        entries.append(core._registry_entry(incoming_root, relative))
                        bytes_done += written
                        now = time.monotonic()
                        if now - last_progress >= 0.5 or index == len(payloads):
                            reporter = getattr(self.ui, "operation_progress", None)
                            if callable(reporter):
                                elapsed = now - stage_started
                                reporter(action.capitalize(), "{} v{}".format(feature_id, version),
                                         "Staging owned files", elapsed=elapsed,
                                         completed=index, total=len(payloads),
                                         bytes_done=bytes_done, bytes_total=total_bytes,
                                         speed=(bytes_done / elapsed if elapsed > 0 else None),
                                         finished=index == len(payloads))
                            last_progress = now
                    for root, dirs, _names in os.walk(incoming_root, topdown=False):
                        for name in dirs:
                            path = os.path.join(root, name)
                            os.chown(path, 0, 0)
                            os.chmod(path, 0o700)
                replacement = json.loads(json.dumps(registry))
                if old:
                    del replacement["features"][feature_id]
                if files:
                    replacement["features"][feature_id] = {
                        "version": version, "transaction_state": "disabled", "owned_paths": entries,
                    }
                    if feature_metadata is not None:
                        replacement["features"][feature_id].update(
                            json.loads(json.dumps(feature_metadata)))
                    elif old and "presentation" in old:
                        raise RecoveryError("A Fluidd update must replace its presentation manifest atomically.")
                    elif old and "webcam" in old:
                        replacement["features"][feature_id]["webcam"] = (
                            json.loads(json.dumps(old["webcam"])))
                    if old and "nginx_route" in old and "nginx_route" not in replacement["features"][feature_id]:
                        replacement["features"][feature_id]["nginx_route"] = (
                            json.loads(json.dumps(old["nginx_route"])))
                    if old and "service_resources" in old:
                        replacement["features"][feature_id]["service_resources"] = (
                            json.loads(json.dumps(old["service_resources"])))
                core.validate_registry_data(replacement, self.app_root, verify_files=False)
                prefix = "features/{}/".format(feature_id)
                prior_digests = ({item["path"][len(prefix):]: item["sha256"]
                                  for item in old["owned_paths"]
                                  if item["path"].startswith(prefix)} if old else None)
                incoming_digests = {
                    os.path.relpath(os.path.join(incoming_root, item["path"]),
                                    incoming_feature).replace(os.sep, "/"): item["sha256"]
                    for item in entries
                } if files else None
                prior_tree = (core._feature_tree_digest(
                    target, verified_file_digests=prior_digests)
                    if os.path.lexists(target) else None)
                incoming_tree = (core._feature_tree_digest(
                    incoming_feature, verified_file_digests=incoming_digests)
                    if files else None)
                registry_incoming = os.path.join(transaction_root, "registry.incoming")
                with open(registry_incoming, "xb") as stream:
                    os.fchown(stream.fileno(), 0, 0)
                    os.fchmod(stream.fileno(), 0o600)
                    stream.write(core.canonical(replacement))
                    stream.flush()
                    os.fsync(stream.fileno())
                registry_previous = os.path.join(transaction_root, "registry.previous")
                with open(registry_previous, "xb") as stream:
                    os.fchown(stream.fileno(), 0, 0)
                    os.fchmod(stream.fileno(), 0o600)
                    stream.write(prior_registry_bytes)
                    stream.flush()
                    os.fsync(stream.fileno())
                with open(registry_previous, "rb") as stream:
                    prior_snapshot_digest = hashlib.sha256(stream.read()).hexdigest()
                if prior_snapshot_digest != hashlib.sha256(prior_registry_bytes).hexdigest():
                    raise RecoveryError("The prior ownership registry snapshot failed verification.")
                registry_digest = hashlib.sha256(prior_registry_bytes).hexdigest()
                with open(registry_incoming, "rb") as stream:
                    incoming_registry_digest = hashlib.sha256(stream.read()).hexdigest()
                # write_exclusive() has already fsynced each feature payload.
                # Keep directory durability here; do not fsync the same files again.
                for root, _dirs, _names in os.walk(incoming_root, topdown=False):
                    core._sync_directory(root)
                core._sync_directory(transaction_root)
                getattr(self.ui, "progress", lambda _message: None)(
                    "[TIME] {} staging and durable snapshots: {:.3f}s".format(
                        feature_id, time.monotonic() - stage_started))
                journal = {
                    "schema": 2, "kind": "scoped-feature",
                    "transaction_dir": os.path.basename(transaction_root),
                    "feature_id": feature_id, "action": action,
                    "target": feature_prefix, "prior_tree": prior_tree,
                    "incoming_tree": incoming_tree,
                    "prior_registry": registry_digest,
                    "incoming_registry": incoming_registry_digest,
                }
                core.write_exclusive(journal_path, core.canonical(journal), 0o600)
                journal_created = True
                core._sync_directory(self.udisk_root)
                if phase_hook:
                    phase_hook("journal-published")
                getattr(self.ui, "progress", lambda _message: None)(
                    "Publishing {}-only transaction...".format(feature_id))
                previous = os.path.join(transaction_root, "previous")
                os.makedirs(os.path.dirname(target), mode=0o700, exist_ok=True)
                if prior_tree is not None:
                    os.rename(target, previous)
                    core._sync_directory(os.path.dirname(target))
                    core._sync_directory(transaction_root)
                    if phase_hook:
                        phase_hook("previous-feature-moved")
                if incoming_tree is not None:
                    os.rename(incoming_feature, target)
                    core._sync_directory(os.path.dirname(target))
                    if phase_hook:
                        phase_hook("new-feature-published")
                elif os.path.isdir(os.path.join(self.app_root, "features")):
                    with contextlib.suppress(OSError):
                        os.rmdir(os.path.join(self.app_root, "features"))
                registry_publish = os.path.join(transaction_root, "registry.publish")
                with open(registry_incoming, "rb") as source, open(registry_publish, "xb") as output:
                    os.fchown(output.fileno(), 0, 0)
                    os.fchmod(output.fileno(), 0o600)
                    shutil.copyfileobj(source, output)
                    output.flush()
                    os.fsync(output.fileno())
                os.replace(registry_publish, prior_registry_path)
                core._sync_directory(self.app_root)
                self._checkpoint(2, "Owned feature and registry published")
                if phase_hook:
                    phase_hook("registry-published")
                if fault_hook:
                    fault_hook()
                getattr(self.ui, "progress", lambda _message: None)(
                    "Verifying affected ownership, feature files and native readiness...")
                verify_started = time.monotonic()
                if prepared_stamps is not None:
                    if core._update_mount_identity(target) != prepared_mount:
                        raise RecoveryError("The published companion mount changed.")
                    _reject_nested_payload_mounts(target)
                if self._verify_feature_scope(
                        feature_id, verify_recovery_support=False,
                        verify_content=prepared_stamps is None,
                        verified_file_stamps=prepared_stamps) != replacement:
                    raise RecoveryError("Optional feature publication could not be verified.")
                getattr(self.ui, "progress", lambda _message: None)(
                    "[TIME] {} scoped post-verification: {:.3f}s".format(
                        feature_id, time.monotonic() - verify_started))
                if not self._record_library_event(
                        events[action], {"feature": feature_id, "state": "verified"}):
                    raise RecoveryError("The optional feature transaction could not be recorded.")
                core._clear_core_update_journal(journal_path)
                journal_created = False
                self._checkpoint(3, "Feature and native checks completed")
                if verified_output is not None and prepared_stamps is not None:
                    verified_output.update(feature_id=feature_id, registry=replacement,
                                           stamps=prepared_stamps, mount=prepared_mount)
                return True
            finally:
                try:
                    if not journal_created and not os.path.lexists(journal_path) and os.path.isdir(stage):
                        cleanup_started = time.monotonic()
                        shutil.rmtree(stage)
                        core._sync_directory(self.udisk_root)
                        getattr(self.ui, "progress", lambda _message: None)(
                            "[TIME] {} transaction cleanup: {:.3f}s".format(
                                feature_id, time.monotonic() - cleanup_started))
                finally:
                    getattr(self.ui, "progress", lambda _message: None)(
                        "[TIME] {} total elapsed: {:.3f}s".format(
                            feature_id, time.monotonic() - operation_started))

    def _resume_static_feature(self, independent_root, confirm):
        core = self.bootstrap
        self._load_reference_module(os.path.join(independent_root, "scripts", "stock-first-reference.py"))
        with core.operation_lock(self.udisk_root):
            safe, reason = evaluate_static_uninstall_status(self.state_probe())
            healthy, native_reason = self.native_check()
            if not safe or not healthy:
                raise RecoveryError(reason if not safe else native_reason)
            if not self._verify_library_history() or self._run_checker_bundle(independent_root) != 0:
                raise RecoveryError("The independent stock reference could not be verified.")
            if not (confirm or self.ui.confirm)("Restore the verified pre-transaction feature state?"):
                return False
            if not core._recover_core_update_journal(
                    self.udisk_root, self.app_root,
                    lambda _path: self._run_checker_bundle(independent_root), feature=True):
                raise RecoveryError("No matching optional feature transaction was found.")
            if not self._record_library_event("operation_failure", {
                    "operation": "interrupted_feature", "recovery_verified": True}):
                raise RecoveryError("The optional feature rollback could not be recorded.")
            return True

    def _reject_unowned_bytecode(self):
        """Avoid deleting the core before discovering tolerated legacy caches."""
        found = []
        for relative in self.bootstrap.LEGACY_BYTECODE_PATHS:
            path = os.path.join(self.app_root, *relative.split("/"))
            if os.path.lexists(path):
                found.append(relative)
        if found:
            raise RecoveryError(
                "Complete Uninstall is blocked by preserved legacy bytecode artifacts; "
                "review them separately before removing the recovery core.")

    def _retained_bundle(self, *, audit_live=True, installed_support_verified=False,
                         history=None, identity=None):
        history = self._verify_library_history() if history is None else history
        identity = (self.bootstrap.load_approved_identity(self.app_root)
                    if identity is None else identity)
        key = history[-1]["firmware_identity_sha256"]
        build = identity["build_fingerprint"]
        library = os.path.join(self.udisk_root, "stock-reference")
        bundle = self.bootstrap.retained_recovery_path(library, key)
        manifest = self.bootstrap.verify_retained_recovery(bundle, key, build)
        for name in self.bootstrap._retained_paths():
            if self.bootstrap.sha256_file(os.path.join(self.app_root, name)) != manifest["files"][name]:
                raise RecoveryError("Permanent approved recovery differs from the installed bundle.")
        if not installed_support_verified:
            for name in self.bootstrap.RECOVERY_SUPPORT:
                if self.bootstrap.sha256_file(os.path.join(self.app_root, name)) != manifest["files"][name]:
                    raise RecoveryError("The installed and independent recovery versions differ.")
        if audit_live and self._run_checker_bundle(bundle) != 0:
            raise RecoveryError("The independent stock integrity checker did not pass.")
        return bundle, manifest

    def _begin_uninstall(self, registry, bundle, manifest, fault_hook=None):
        if os.path.lexists(self.journal_path):
            raise RecoveryError("Resume the existing uninstall from the independent entry point.")
        owned = [dict(item) for feature in registry["features"].values()
                 for item in feature["owned_paths"]]
        owned.append(self.bootstrap._registry_entry(self.app_root, self.bootstrap.REGISTRY_NAME))
        if self.bootstrap.load_json_unique(os.path.join(
                self.app_root, self.bootstrap.REGISTRY_NAME)) != registry:
            raise RecoveryError("The ownership registry changed before uninstall.")
        _validate_snapshot(owned, self.app_root)
        journal = {
            "schema": 2,
            "transaction": secrets.token_hex(16),
            "operation": "complete-uninstall",
            "phase": "removing",
            "app_name": APP_NAME,
            "registry_digest": self.bootstrap.registry_digest(registry),
            "registry_snapshot": registry,
            "entries": owned,
            "cursor": 0,
            "checker_bundle": os.path.basename(bundle),
            "checker_manifest_digest": self.bootstrap.sha256_file(os.path.join(bundle, "manifest.json")),
            "build_fingerprint": manifest["build_fingerprint"],
        }
        self._write_journal(journal)
        return self._resume_uninstall(journal, fault_hook=fault_hook)

    def _write_journal(self, journal):
        _write_atomic(self.journal_path, journal)

    def _load_journal(self):
        self.bootstrap.reject_symlink_components(self.journal_path)
        self.bootstrap.secure_file(self.journal_path)
        journal = self.bootstrap.load_json_unique(self.journal_path)
        if (not isinstance(journal, dict) or set(journal) != {
                "schema", "transaction", "operation", "phase", "app_name", "registry_digest",
                "registry_snapshot", "entries", "cursor", "checker_bundle",
                "checker_manifest_digest", "build_fingerprint"} or
                journal["schema"] != 2 or journal["operation"] != "complete-uninstall" or
                not re.fullmatch(r"[0-9a-f]{32}", str(journal["transaction"])) or
                journal["app_name"] != APP_NAME or
                journal["phase"] not in ("removing", "unlinking", "verifying", "finalizing") or
                not re.fullmatch(r"[0-9a-f]{64}", str(journal["registry_digest"])) or
                type(journal["cursor"]) is not int or
                not isinstance(journal["entries"], list) or
                not self.bootstrap.SHA_RE.fullmatch(str(journal["checker_manifest_digest"])) or
                not self.bootstrap.SHA_RE.fullmatch(str(journal["build_fingerprint"]))):
            raise RecoveryError("Interrupted recovery journal is invalid; preserve it for review.")
        _validate_snapshot(journal["entries"], self.app_root)
        registry = journal["registry_snapshot"]
        if (not isinstance(registry, dict) or
                self.bootstrap.registry_digest(registry) != journal["registry_digest"] or
                registry.get("schema") != 1 or
                registry.get("transaction_state") != "committed" or
                not isinstance(registry.get("features"), dict)):
            raise RecoveryError("Interrupted recovery registry snapshot is invalid.")
        try:
            self.bootstrap.validate_registry_data(registry, self.app_root, verify_files=False)
        except Exception as error:
            raise RecoveryError("Interrupted recovery registry snapshot is invalid.") from error
        if any(feature_id != CORE_FEATURE and
               feature.get("transaction_state") != "disabled"
               for feature_id, feature in registry["features"].items()):
            raise RecoveryError(
                "Interrupted uninstall journal includes an add-on that was not disabled.")
        snapshot_entries = [item for feature in registry["features"].values()
                            for item in feature.get("owned_paths", [])]
        if sorted(snapshot_entries, key=lambda item: item["path"]) != sorted(
                (item for item in journal["entries"] if item["path"] != self.bootstrap.REGISTRY_NAME),
                key=lambda item: item["path"]):
            raise RecoveryError("Interrupted recovery manifest does not match the registry snapshot.")
        if (not isinstance(journal["checker_bundle"], str) or
                not self.bootstrap.SHA_RE.fullmatch(journal["checker_bundle"])):
            raise RecoveryError("Interrupted recovery checker path is invalid.")
        if not 0 <= journal["cursor"] <= len(journal["entries"]) or (
                journal["phase"] == "unlinking" and journal["cursor"] == len(journal["entries"])):
            raise RecoveryError("Interrupted recovery cursor is outside its manifest.")
        return journal

    def _verify_checker_bundle(self, journal):
        key = journal["checker_bundle"]
        bundle = self.bootstrap.retained_recovery_path(
            os.path.join(self.udisk_root, "stock-reference"), key)
        self.bootstrap.verify_retained_recovery(bundle, key, journal["build_fingerprint"])
        if self.bootstrap.sha256_file(os.path.join(bundle, "manifest.json")) != journal["checker_manifest_digest"]:
            raise RecoveryError("Interrupted recovery checker/reference copy changed.")
        return bundle

    def _run_checker_bundle(self, bundle):
        checker = os.path.join(bundle, "scripts", "integrity",
                               "stock-integrity-check.py")
        reference = os.path.join(bundle, *self.bootstrap.APPROVED_DIR.split("/"))
        return self.bootstrap.run_checker_file(checker, reference,
                                               print_output=False)

    def _remove_owned_camera_record(self, journal, bundle):
        feature = journal["registry_snapshot"]["features"].get("camera")
        if not isinstance(feature, dict):
            return True
        relative = "features/camera/camera.json"
        entry = next((item for item in feature.get("owned_paths", [])
                      if item.get("path") == relative), None)
        path = os.path.join(self.app_root, *relative.split("/"))
        if entry is None:
            raise RecoveryError("The owned camera identity is absent from the uninstall manifest.")
        if not os.path.lexists(path):
            ordered_index = next((index for index, item in enumerate(journal["entries"])
                                  if item.get("path") == relative), None)
            if (ordered_index is not None and ordered_index < journal["cursor"]):
                return True
            raise RecoveryError("The owned camera identity disappeared before webcam cleanup.")
        self.bootstrap.reject_symlink_components(path)
        _secure_regular(path, entry)
        try:
            with open(path, "r", encoding="ascii") as stream:
                identity = json.load(stream)
        except (OSError, UnicodeError, ValueError) as error:
            raise RecoveryError("The owned camera identity is invalid during uninstall.") from error
        if (not isinstance(identity, dict) or set(identity) != {
                "schema", "owner_id", "printer_host"} or identity.get("schema") != 1 or
                not re.fullmatch(
                    r"[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}",
                    str(identity.get("owner_id"))) or
                not isinstance(identity.get("printer_host"), str)):
            raise RecoveryError("The owned camera identity failed its strict schema check.")
        registry_module_path = os.path.join(
            bundle, "scripts", "stock-first-feature-payload",
            "camera-webcam-registry.py")
        module = importlib.util.spec_from_file_location(
            "stock_first_independent_camera_webcam_registry", registry_module_path)
        if module is None or module.loader is None:
            raise RecoveryError("Independent camera webcam recovery support is unavailable.")
        camera_registry = importlib.util.module_from_spec(module)
        module.loader.exec_module(camera_registry)
        client = camera_registry.MoonrakerWebcamRegistry()
        saved = feature.get("webcam")
        try:
            if saved is not None:
                client.remove_owned(identity["owner_id"], saved)
            else:
                client.remove_by_owner(identity["owner_id"], identity["printer_host"])
        except Exception as error:
            raise RecoveryError(
                "The exact owned native webcam row could not be removed; uninstall remains pending.") from error
        return True

    def _resume_uninstall(self, journal, fault_hook=None):
        operation_started = time.monotonic()
        self._progress("Verifying independent recovery, printer state and stock integrity...")
        bundle = self._verify_checker_bundle(journal)
        self._load_reference_module(os.path.join(bundle, "scripts",
                                                  "stock-first-reference.py"))
        if not self._verify_library_history():
            raise RecoveryError("The device-specific operation history has no verified capture.")
        try:
            status = self.state_probe()
        except Exception as error:
            raise RecoveryError("Native printer state is unavailable; uninstall is blocked.") from error
        safe, reason = evaluate_static_uninstall_status(status)
        if not safe:
            raise RecoveryError(reason)
        self._progress("Checking native Creality services before removal...")
        healthy, reason = self.native_check()
        if not healthy:
            raise RecoveryError(reason)
        self._progress("Auditing stock integrity before removing owned files...")
        if self._run_checker_bundle(bundle) != 0:
            raise RecoveryError("Stock integrity is not verified; removal is blocked.")
        app_root = self.app_root
        camera = journal["registry_snapshot"]["features"].get("camera")
        if isinstance(camera, dict) and camera.get("nginx_route") is not None:
            service_path = os.path.join(
                app_root, "scripts", "stock-first-feature-service.py")
            service_spec = importlib.util.spec_from_file_location(
                "stock_first_camera_route_uninstall_resume", service_path)
            if service_spec is None or service_spec.loader is None:
                raise RecoveryError("Camera route removal recovery support is unavailable.")
            service_module = importlib.util.module_from_spec(service_spec)
            service_spec.loader.exec_module(service_module)
            if service_module.registered_camera_route_state(app_root, journal["registry_snapshot"]) != "original":
                raise RecoveryError("Complete Uninstall is paused because the native camera route is not restored.")
        registry_path = os.path.join(app_root, self.bootstrap.REGISTRY_NAME)
        recovery_rel = "scripts/stock-first-recovery.py"
        registry_rel = self.bootstrap.REGISTRY_NAME
        # Keep the recovery code and registry until every other registered file
        # has been removed and the copied stock checker has passed post-checks.
        ordered = [item for item in journal["entries"]
                   if item["path"] not in (registry_rel, recovery_rel)]
        ordered += [item for item in journal["entries"] if item["path"] == registry_rel]
        ordered += [item for item in journal["entries"] if item["path"] == recovery_rel]
        if len(ordered) != len(journal["entries"]):
            raise RecoveryError("Recovery manifest ordering is invalid.")
        cursor = journal["cursor"]
        if journal["entries"] != ordered:
            journal["entries"] = ordered
            journal["cursor"] = cursor
            self._write_journal(journal)
        known_dirs = {"bin", "scripts/integrity", "scripts",
                      "scripts/stock-first-feature-payload", "references/approved-v3",
                      "references", "review-candidate"}
        # The companion wheels are core-owned files. Accept their directory
        # only when the verified uninstall journal contains an exact mapped file.
        if any(item["path"] in ("scripts/companion-native-wheels/pillow-11.3.0-cp311-cp311-linux_armv7l.whl",
                                "scripts/companion-native-wheels/websockets-10.1-cp311-cp311-linux_armv7l.whl")
               for item in ordered):
            known_dirs.add("scripts/companion-native-wheels")
        known_dirs.update(self.bootstrap.feature_directories(journal["registry_snapshot"]))
        known_files = {item["path"] for item in ordered}
        if os.path.lexists(app_root):
            _secure_dir(app_root, 0o700)
        for root, dirs, files in os.walk(app_root, followlinks=False):
            for name in dirs:
                path = os.path.join(root, name)
                if os.path.relpath(path, app_root) not in known_dirs:
                    raise RecoveryError("An unowned installation directory blocks uninstall.")
                _secure_dir(path, 0o700)
            if any(os.path.relpath(os.path.join(root, name), app_root) not in known_files
                   for name in files):
                raise RecoveryError("An unowned installation file blocks uninstall.")
        self._progress("Removing only registered Helper Script records and files...")
        self._remove_owned_camera_record(journal, bundle)
        # A committed cursor is the only evidence that an earlier unlink was
        # intentional. Missing future files or reappeared prior files fail shut.
        for index, item in enumerate(ordered):
            path = os.path.join(app_root, *item["path"].split("/"))
            exists = os.path.lexists(path)
            if index < cursor and exists:
                raise RecoveryError("Interrupted recovery state differs from its journal.")
            pending = journal["phase"] == "unlinking" and index == cursor
            if index >= cursor and not exists and not pending:
                raise RecoveryError("A registered Helper Script file disappeared during recovery.")
            if exists:
                self.bootstrap.reject_symlink_components(path)
                _secure_regular(path, item)
        reporter = getattr(self.ui, "operation_progress", None)
        last_progress = time.monotonic()
        if callable(reporter) and cursor:
            reporter("Complete Uninstall", "Helper Script",
                     "Resuming registered file removal",
                     elapsed=last_progress - operation_started,
                     completed=cursor, total=len(ordered))
        for index in range(cursor, len(ordered)):
            item = ordered[index]
            path = os.path.join(app_root, *item["path"].split("/"))
            journal["phase"] = "unlinking"
            self._write_journal(journal)
            if os.path.lexists(path):
                self.bootstrap.reject_symlink_components(path)
                _secure_regular(path, item)
                self.unlink(path)
                self.bootstrap._sync_directory(os.path.dirname(path))
            journal["cursor"] = index + 1
            journal["phase"] = "removing"
            self._write_journal(journal)
            if fault_hook is not None:
                fault_hook(index, item)
            now = time.monotonic()
            completed = index + 1
            if callable(reporter) and (now - last_progress >= 0.5 or
                                       completed == len(ordered)):
                reporter("Complete Uninstall", "Helper Script",
                         "Removing registered files", elapsed=now - operation_started,
                         completed=completed, total=len(ordered),
                         finished=False)
                last_progress = now
        journal["phase"] = "verifying"
        self._write_journal(journal)
        self._checkpoint(2, "Registered Helper Script files removed")
        self._progress("Verifying stock integrity after removal...")
        if self._run_checker_bundle(bundle) != 0:
            raise RecoveryError("Post-recovery stock integrity verification failed.")
        self._progress("Verifying native Creality services after removal...")
        healthy, reason = self.native_check()
        if not healthy:
            raise RecoveryError("Native Creality services could not be verified after recovery: " + reason)
        try:
            status = self.state_probe()
        except Exception as error:
            raise RecoveryError("Native printer state is unavailable after uninstall.") from error
        safe, reason = evaluate_static_uninstall_status(status)
        if not safe:
            raise RecoveryError("Printer state changed during recovery: " + reason)
        # Only known installation directories are removed; unknown artifacts are
        # never recursively deleted. The manifest validation required a closed
        # layout before publication of this transaction.
        for relative in sorted(known_dirs, key=lambda value: (-value.count("/"), value)):
            path = os.path.join(app_root, *relative.split("/"))
            if os.path.isdir(path) and not os.path.islink(path):
                os.rmdir(path)
                self.bootstrap._sync_directory(os.path.dirname(path))
        if os.path.isdir(app_root) and not os.path.islink(app_root):
            os.rmdir(app_root)
            self.bootstrap._sync_directory(self.udisk_root)
        journal["phase"] = "finalizing"
        self._write_journal(journal)
        if self._run_checker_bundle(bundle) != 0:
            raise RecoveryError("Final stock integrity verification failed.")
        healthy, reason = self.native_check()
        if not healthy:
            raise RecoveryError("Final native service verification failed: " + reason)
        transaction = journal["transaction"]
        recorded = any(entry["event"] == "complete_uninstall" and
                       entry["details"].get("transaction") == transaction
                       for entry in self._verify_library_history())
        if not recorded and not self._record_library_event("complete_uninstall", {
            "transaction": transaction,
            "result": "owned-components-removed",
            "stock_integrity_verified": True,
            "native_services_verified": True,
        }):
            raise RecoveryError("The completed uninstall could not be recorded in private history.")
        os.unlink(self.journal_path)
        self.bootstrap._sync_directory(self.udisk_root)
        self._checkpoint(3, "Stock integrity and native readiness verified")
        if callable(reporter):
            reporter("Complete Uninstall", "Helper Script",
                     "Stock integrity and native services verified",
                     elapsed=time.monotonic() - operation_started,
                     completed=len(ordered), total=len(ordered), finished=True)
        self.ui.final_result(
            "Complete Uninstall verified",
            "Registered Helper Script files were removed; native services and stock integrity verified.",
            success=True,
        )
        return True

    def run(self, confirm=None, complete_confirm=None, independent_root=None):
        direct_journal = os.path.join(self.udisk_root, ".stock-first-direct", "transaction.json")
        if os.path.lexists(direct_journal):
            if independent_root is None:
                raise RecoveryError("Resume the direct Git transaction from retained independent recovery.")
            bundle, manifest = self._retained_bundle(audit_live=False)
            if os.path.abspath(bundle) != os.path.abspath(independent_root):
                raise RecoveryError("The direct Git transaction requires its retained recovery bundle.")
            def support(relative, name):
                path = os.path.join(independent_root, *relative.split("/"))
                if _sha256(path) != manifest["files"].get(relative):
                    raise RecoveryError("Independent Git recovery support differs from its manifest.")
                spec = importlib.util.spec_from_file_location(name, path)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                return module
            direct = support("scripts/stock-first-direct.py", "stock_first_direct_recovery")
            updates = support("scripts/stock-first-git-updates.py", "stock_first_git_recovery")
            library = support("scripts/stock-first-modular.py", "stock_first_modular_recovery")
            runtime_module = support("scripts/stock-first-git-runtime.py", "stock_first_runtime_recovery")
            registry = self._validate_installation()
            runtime = runtime_module.installed(self.bootstrap, self.app_root, registry)
            if not runtime:
                raise RecoveryError("The verified Git runtime is unavailable; the transaction is preserved.")
            store = direct.DirectStore(self.bootstrap, updates, os.path.dirname(direct_journal), runtime)
            if not (confirm or self.ui.confirm)("Restore the previous verified Git revision?"):
                return False
            with self.bootstrap.operation_lock(self.udisk_root), store.lock():
                direct.safety_gate(self.bootstrap, sys.modules[__name__], self.app_root)
                store.resume(library)
            self.ui.final_result("Git recovery verified", "The direct Git transaction was reconciled.",
                                 success=True)
            return True
        core_journal = os.path.join(self.udisk_root, self.bootstrap.CORE_UPDATE_JOURNAL)
        if os.path.lexists(core_journal):
            self.bootstrap.secure_file(core_journal, 0o600)
            journal = self.bootstrap.load_json_unique(core_journal)
            if isinstance(journal, dict) and journal.get("schema") == 4:
                if independent_root is None:
                    raise RecoveryError("Resume the core transaction from its retained independent recovery.")
                library = os.path.join(self.udisk_root, "stock-reference")
                key = journal.get("recovery_key")
                if (journal.get("recovery_store") != self.bootstrap.RECOVERY_STORE or
                        not isinstance(key, str) or
                        self.bootstrap.retained_recovery_path(library, key) != independent_root):
                    raise RecoveryError("The core transaction requires its exact retained recovery.")
                with self.bootstrap.operation_lock(self.udisk_root):
                    safe, reason = evaluate_static_uninstall_status(self.state_probe())
                    healthy, native_reason = self.native_check()
                    if not safe or not healthy:
                        raise RecoveryError(reason if not safe else native_reason)
                    if not self._verify_library_history():
                        raise RecoveryError("The device-specific operation history failed verification.")
                    self._load_reference_module(os.path.join(
                        independent_root, "scripts", "stock-first-reference.py"))
                    if not (confirm or self.ui.confirm)("Restore the previous verified core?"):
                        return False
                    if not self.bootstrap._recover_core_update_journal(
                            self.udisk_root, self.app_root,
                            lambda _path: self._run_checker_bundle(independent_root)):
                        raise RecoveryError("The core transaction was not recovered.")
                    self.ui.final_result("Core recovery verified",
                                         "The previous core and native integrity were restored.",
                                         success=True)
                    return True
        if os.path.lexists(os.path.join(self.udisk_root, CONFIG_RESTORE_JOURNAL)):
            if independent_root is None:
                raise RecoveryError("Resume the pending configuration restore from independent recovery.")
            return self._resume_config_restore(independent_root)
        if (os.path.isfile(os.path.join(self.app_root, self.bootstrap.REGISTRY_NAME)) and
                not os.path.lexists(os.path.join(self.udisk_root, self.bootstrap.CORE_UPDATE_JOURNAL)) and
                os.path.lexists(os.path.join(self.udisk_root, ".stock-first-timelapse-state",
                                             "receipt.json"))):
            if independent_root is None:
                if self.bootstrap.timelapse_pending(self.app_root):
                    raise RecoveryError("Resume the pending timelapse transaction from independent recovery.")
            else:
                self._load_reference_module(os.path.join(
                    independent_root, "scripts", "stock-first-reference.py"))
                bundle, _manifest = self._retained_bundle(audit_live=False)
                if os.path.abspath(bundle) != os.path.abspath(independent_root):
                    raise RecoveryError("The independent timelapse recovery bundle does not match.")
                coordinator = self._timelapse_coordinator(independent_root)
                if coordinator.pending():
                    return coordinator.recover()
        nginx_path = self.camera_nginx_journal
        if os.path.lexists(nginx_path):
            if independent_root is None:
                raise RecoveryError("Resume the pending native camera route transaction from independent recovery.")
            self._load_reference_module(os.path.join(
                independent_root, "scripts", "stock-first-reference.py"))
            bundle, _manifest = self._retained_bundle()
            if os.path.abspath(bundle) != os.path.abspath(independent_root):
                raise RecoveryError("The independent route recovery bundle does not match the approved retained bundle.")
            helper_path = os.path.join(
                bundle, "scripts", "stock-first-feature-payload", "camera-nginx-routes.py")
            helper = importlib.util.spec_from_file_location(
                "stock_first_independent_camera_nginx_recovery", helper_path)
            if helper is None or helper.loader is None:
                raise RecoveryError("Independent native camera route recovery is unavailable.")
            module = importlib.util.module_from_spec(helper)
            helper.loader.exec_module(module)
            def verify_camera_route_recovery():
                if self._run_checker_bundle(bundle) != 0:
                    return False
                return self._record_library_event("recovery", {
                    "state": "verified", "mode": "camera-nginx-route-transaction"})
            try:
                with self.bootstrap.operation_lock(self.udisk_root):
                    status = self.state_probe()
                    safe, reason = evaluate_static_uninstall_status(status)
                    if not safe:
                        raise RecoveryError(reason)
                    if not module.recover_route_journal(
                            path=self.camera_nginx_path,
                            journal_path=self.camera_nginx_journal,
                            runner=self.camera_nginx_runner or module._default_runner,
                            post_verify=verify_camera_route_recovery):
                        raise RecoveryError("The native camera route transaction was not recovered.")
            except Exception as error:
                raise RecoveryError("Native nginx route recovery failed: " + str(error)) from error
            return True
        camera_webcam_path = os.path.join(self.udisk_root, CAMERA_WEBCAM_JOURNAL)
        if os.path.lexists(camera_webcam_path):
            if independent_root is None:
                raise RecoveryError("Resume the pending camera registry transaction from independent recovery.")
            return self._resume_camera_webcam_journal(independent_root)
        procd_path = os.path.join(self.udisk_root, PROCD_JOURNAL)
        if os.path.lexists(procd_path):
            if independent_root is None:
                raise RecoveryError("Resume the pending procd service transaction from independent recovery.")
            with self.bootstrap.operation_lock(self.udisk_root):
                return self._resume_procd_lifecycle(independent_root)
        lifecycle_path = os.path.join(self.udisk_root, LIFECYCLE_JOURNAL)
        if os.path.lexists(lifecycle_path):
            if independent_root is None:
                raise RecoveryError("Resume the pending feature lifecycle from independent recovery.")
            return self._resume_lifecycle(independent_root)
        if os.path.lexists(os.path.join(self.udisk_root, ".stock-first-feature-transaction.json")):
            if independent_root is None:
                raise RecoveryError("Resume the pending feature transaction from independent recovery.")
            return self._resume_static_feature(independent_root, complete_confirm)
        if os.path.lexists(self.journal_path):
            with self.bootstrap.operation_lock(self.udisk_root):
                journal = self._load_journal()
                bundle = self._verify_checker_bundle(journal)
                if independent_root is not None and bundle != independent_root:
                    raise RecoveryError("The independent entry point does not match the journal.")
                self._load_reference_module(os.path.join(
                    bundle, "scripts", "stock-first-reference.py"))
                if not self._verify_library_history():
                    raise RecoveryError("The device-specific operation history has no verified capture.")
                if self._run_checker_bundle(bundle) != 0:
                    raise RecoveryError("Stock integrity is not verified; recovery is blocked.")
                try:
                    status = self.state_probe()
                except Exception as error:
                    raise RecoveryError("Native printer state is unavailable; uninstall is blocked.") from error
                safe, reason = evaluate_static_uninstall_status(status)
                if not safe:
                    raise RecoveryError(reason)
                if not (complete_confirm or self.ui.confirm)(UNINSTALL_CONFIRMATION):
                    self.ui.final_result("Operation cancelled", "The recovery journal was preserved.")
                    return False
                if not self._record_library_event("recovery", {
                        "state": "started", "mode": "complete-uninstall-resume"}):
                    raise RecoveryError("The resumed uninstall could not be recorded in private history.")
                return self._resume_uninstall(journal)
        if independent_root is not None:
            raise RecoveryError("There is no Complete Uninstall journal to resume.")

    def _resume_config_restore(self, independent_root):
        """Recover from the protected bundle without loading the installed menu."""
        library = os.path.join(self.udisk_root, "stock-reference")
        key = os.path.basename(independent_root)
        if self.bootstrap.retained_recovery_path(library, key) != os.path.abspath(independent_root):
            raise RecoveryError("Configuration recovery must use the protected bundle.")
        manifest_path = os.path.join(independent_root, "manifest.json")
        self.bootstrap.secure_file(manifest_path)
        manifest = self.bootstrap.load_json_unique(manifest_path)
        build = manifest["build_fingerprint"]
        self.bootstrap.verify_retained_recovery(independent_root, key, build)
        def load(relative, name):
            path = os.path.join(independent_root, "scripts", relative)
            spec = importlib.util.spec_from_file_location(name, path)
            if spec is None or spec.loader is None:
                raise RecoveryError("Independent configuration recovery is unavailable.")
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            return module
        backup = load("stock-first-config-backup.py", "stock_first_independent_config_backup")
        restore = load("stock-first-config-restore.py", "stock_first_independent_config_restore")
        journal_path = os.path.join(self.udisk_root, CONFIG_RESTORE_JOURNAL)
        self.bootstrap.secure_file(journal_path, 0o600)
        journal = self.bootstrap.load_json_unique(journal_path)
        ident = journal.get("id", "")
        if not isinstance(ident, str) or not re.fullmatch(r"[0-9a-f]{32}", ident):
            raise RecoveryError("Invalid configuration recovery identity.")
        support = os.path.join(self.udisk_root, ".stock-first-config-restore-support", ident)
        if os.path.lexists(support):
            for path in (os.path.dirname(support), support):
                _secure_dir(path, 0o700)
            manifest_path = os.path.join(support, "manifest.json")
            source_path = os.path.join(support, "restore.py")
            self.bootstrap.secure_file(manifest_path, 0o600)
            manifest = self.bootstrap.load_json_unique(manifest_path)
            self.bootstrap.secure_file(source_path, 0o600)
            if (manifest.get("schema") != 1 or manifest.get("id") != ident or
                    manifest.get("build") != build or _sha256(source_path) != manifest.get("sha256") or
                    os.path.join(library, str(manifest.get("store")), str(manifest.get("key"))) != independent_root):
                raise RecoveryError("The native restore support differs from its retained identity.")
            spec = importlib.util.spec_from_file_location("stock_first_retained_native_restore", source_path)
            restore = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(restore)
        with self.bootstrap.operation_lock(self.udisk_root, allow_config_restore_recovery=True):
            def idle():
                safe, _reason = self._activity_status()
                return safe
            restore.recover_transaction(backup, self.udisk_root,
                                        os.path.join(self.udisk_root, "printer_data", "config"),
                                        build, idle, verify_build=lambda:
                                        self.bootstrap.verify_config_restore_build(independent_root, build),
                                        policy_context=(self.bootstrap, independent_root))
        self.ui.final_result("Configuration rollback verified",
                             "The exact prior configuration files were restored.", success=True)
        return True

    def _resume_camera_webcam_journal(self, independent_root, *, _lock_held=False):
        self._load_reference_module(os.path.join(
            independent_root, "scripts", "stock-first-reference.py"))
        if not self._verify_library_history():
            raise RecoveryError("The device-specific operation history failed verification.")
        service_path = os.path.join(
            independent_root, "scripts", "stock-first-feature-service.py")
        service = importlib.util.spec_from_file_location(
            "stock_first_independent_camera_webcam_recovery", service_path)
        if service is None or service.loader is None:
            raise RecoveryError("Independent camera transaction recovery is unavailable.")
        module = importlib.util.module_from_spec(service)
        service.loader.exec_module(module)
        if self._run_checker_bundle(independent_root) != 0:
            raise RecoveryError("Approved stock integrity failed before camera transaction recovery.")
        try:
            with (contextlib.nullcontext() if _lock_held else
                  self.bootstrap.operation_lock(self.udisk_root)):
                # The durable camera-removal intent means recovery must leave
                # the optional service disabled. Stop it before the webcam
                # record is removed; otherwise registry validation correctly
                # rejects an active camera with no owned webcam row.
                procd_path = os.path.join(self.udisk_root, PROCD_JOURNAL)
                if os.path.lexists(procd_path):
                    # This pair exists only if a power/process interruption
                    # occurred during the exact service disable below. The
                    # independent helper validates both journals before it
                    # completes the requested disabled state.
                    pending = [name for name in (
                        ".stock-first-core-update-transaction.json",
                        ".stock-first-feature-transaction.json",
                        LIFECYCLE_JOURNAL, PROCD_JOURNAL,
                        CAMERA_WEBCAM_JOURNAL, CAMERA_NGINX_JOURNAL)
                        if os.path.lexists(os.path.join(self.udisk_root, name))]
                    if set(pending) != {PROCD_JOURNAL, CAMERA_WEBCAM_JOURNAL}:
                        raise RecoveryError(
                            "Only the exact camera-removal and camera-service journals may be paired.")
                    self._validate_camera_webcam_removal_journal()
                else:
                    self._require_no_owned_exchange(
                        allow_camera_webcam_removal=True)
                module.configure_feature("camera")
                if os.path.lexists(procd_path):
                    recovered_service = module.recover_procd_transaction(
                        independent_root, self.app_root,
                        _camera_removal_pending=True)
                    if not recovered_service:
                        raise RecoveryError("The camera service transaction was not recovered.")
                else:
                    registry = self._validate_installation()
                    camera = registry["features"].get("camera")
                    if camera and camera.get("transaction_state") == "active":
                        module.disable_procd(
                            self.app_root, self, confirm=lambda _message: True,
                            _lock_held=True,
                            _allow_camera_webcam_removal=True)
                recovered = module.recover_camera_webcam_journal(
                    independent_root, self.app_root)
        except Exception as error:
            raise RecoveryError("The native camera record could not be reconciled: " +
                                str(error)) from error
        if not recovered:
            raise RecoveryError("The pending camera registry transaction was not recovered.")
        if self._run_checker_bundle(independent_root) != 0:
            raise RecoveryError("Approved stock integrity failed after camera transaction recovery.")
        healthy, reason = self.native_check()
        if not healthy:
            raise RecoveryError("Native services could not be verified after camera recovery: " + reason)
        if not self._verify_library_history():
            raise RecoveryError("The device-specific operation history failed verification.")
        if not self._record_library_event("feature_recovery", {
                "feature": "camera", "result": "webcam-registry-disabled-or-removed"}):
            raise RecoveryError("The camera transaction recovery could not be recorded.")
        self.ui.final_result("Camera transaction recovery verified",
                             "The exact owned webcam row is reconciled and interrupted camera service is disabled.",
                             success=True)
        return True

    def _resume_procd_lifecycle(self, independent_root):
        self._load_reference_module(os.path.join(independent_root, "scripts",
                                                 "stock-first-reference.py"))
        if not self._verify_library_history():
            raise RecoveryError("The device-specific operation history failed verification.")
        service_path = os.path.join(independent_root, "scripts",
                                    "stock-first-feature-service.py")
        service = importlib.util.spec_from_file_location(
            "stock_first_independent_procd_recovery", service_path)
        if service is None or service.loader is None:
            raise RecoveryError("Independent procd recovery support is unavailable.")
        module = importlib.util.module_from_spec(service)
        service.loader.exec_module(module)
        procd_journal_path = os.path.join(
            os.path.dirname(self.app_root), PROCD_JOURNAL)
        self.bootstrap.secure_file(procd_journal_path)
        procd_journal = self.bootstrap.load_json_unique(procd_journal_path)
        if procd_journal.get("feature") in MANAGED_SERVICE_IDS:
            module.configure_feature(procd_journal["feature"])
        else:
            module.configure_from_service_resources(
                procd_journal["prior_feature"].get("service_resources", []),
                self.bootstrap)
        try:
            recovered = module.recover_procd_transaction(
                independent_root, self.app_root)
        except Exception as error:
            raise RecoveryError("The procd service transaction could not be recovered: " +
                                str(error)) from error
        if not recovered:
            raise RecoveryError("The pending procd transaction was not recovered.")
        if procd_journal.get("feature") == "camera":
            module.update_camera_record_enabled(self.app_root, False)
        if self._run_checker_bundle(independent_root) != 0:
            raise RecoveryError("Approved stock integrity failed after procd recovery.")
        healthy, reason = self.native_check()
        if not healthy:
            raise RecoveryError("Native services could not be verified after procd recovery: " + reason)
        if not self._verify_library_history():
            raise RecoveryError("The device-specific operation history failed verification.")
        if not self._record_library_event("feature_recovery", {
                "feature": module.FEATURE_ID, "result": "prior-service-state-verified"}):
            raise RecoveryError("The verified procd recovery could not be recorded.")
        self.ui.final_result("Service recovery verified",
                             "The prior exact procd service state and stock integrity were restored.",
                             success=True)
        return True
        if not self.revert_to_stock(confirm=confirm):
            return True
        if not (complete_confirm or self.ui.confirm)(UNINSTALL_CONFIRMATION):
            self.ui.final_result("Stock recovery verified", "The Helper Script core remains available.",
                                 success=True)
            return True
        return self.complete_uninstall(confirm=lambda _message: True)

    def _resume_lifecycle(self, independent_root):
        self._load_reference_module(os.path.join(
            independent_root, "scripts", "stock-first-reference.py"))
        if not self._verify_library_history():
            raise RecoveryError("The device-specific operation history failed verification.")
        service_path = os.path.join(
            independent_root, "scripts", "stock-first-feature-service.py")
        service = importlib.util.spec_from_file_location(
            "stock_first_independent_feature_recovery", service_path)
        if service is None or service.loader is None:
            raise RecoveryError("Independent feature recovery support is unavailable.")
        service_module = importlib.util.module_from_spec(service)
        service.loader.exec_module(service_module)
        lifecycle_journal_path = os.path.join(
            os.path.dirname(self.app_root), LIFECYCLE_JOURNAL)
        self.bootstrap.secure_file(lifecycle_journal_path)
        lifecycle_journal = self.bootstrap.load_json_unique(lifecycle_journal_path)
        if lifecycle_journal.get("feature") in MANAGED_SERVICE_IDS:
            service_module.configure_feature(lifecycle_journal["feature"])
        try:
            recovered = service_module.recover_lifecycle_journal(
                independent_root, self.app_root)
        except Exception as error:
            raise RecoveryError("The interrupted feature could not be safely stopped: " +
                                str(error)) from error
        if not recovered:
            raise RecoveryError("The pending feature lifecycle was not recovered.")
        if lifecycle_journal.get("feature") == "camera":
            service_module.update_camera_record_enabled(self.app_root, False)
        self._record_library_event("feature_recovery", {
            "feature": lifecycle_journal.get("feature", "fluidd"),
            "result": "verified-disabled"})
        if self._run_checker_bundle(independent_root) != 0:
            raise RecoveryError("Approved stock integrity failed after lifecycle recovery.")
        if not self._verify_library_history():
            raise RecoveryError("The lifecycle recovery history failed verification.")
        self.ui.final_result(
            "Feature recovery verified",
            "The exact Helper Script process is stopped and native files remain verified.",
            success=True,
        )
        return True


def run(app_root, ui=None, **kwargs):
    if not hasattr(os, "geteuid") or os.geteuid() != 0:
        raise RecoveryError("Stock First recovery must run as root.")
    bootstrap = kwargs.pop("bootstrap_module", None) or _load_bootstrap(app_root)
    ui = ui or bootstrap._load_ui(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__)))).TerminalUI()
    manager = RecoveryManager(app_root, ui, bootstrap_module=bootstrap, **kwargs)
    return ui.perform("Resume Stock First recovery", manager.run)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app-root", default="/mnt/UDISK/" + APP_NAME)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--resume", action="store_true")
    modes.add_argument("--verify", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.resume or args.verify:
            if os.geteuid() != 0:
                raise RecoveryError("Stock First recovery must run as root.")
            independent = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            manifest_path = os.path.join(independent, "manifest.json")
            _secure_dir(independent, 0o700)
            if stat.S_IMODE(_secure_regular(manifest_path).st_mode) != 0o600:
                raise RecoveryError("The independent recovery manifest permissions are unsafe.")
            with open(manifest_path, encoding="utf-8") as stream:
                manifest = json.load(stream)
            bootstrap_path = os.path.join(independent, "bin", "stock-first-bootstrap.py")
            _secure_dir(os.path.dirname(bootstrap_path), 0o700)
            if stat.S_IMODE(_secure_regular(bootstrap_path).st_mode) != 0o700:
                raise RecoveryError("The independent bootstrap permissions are unsafe.")
            if _sha256(bootstrap_path) != manifest["files"]["bin/stock-first-bootstrap.py"]:
                raise RecoveryError("The independent bootstrap failed digest verification.")
            bootstrap = _load_bootstrap(independent)
            key = os.path.basename(independent)
            library = os.path.join(os.path.dirname(os.path.abspath(args.app_root)), "stock-reference")
            if bootstrap.retained_recovery_path(library, key) != independent:
                raise RecoveryError("Independent recovery must run from its protected library location.")
            bootstrap.verify_retained_recovery(independent, key, manifest["build_fingerprint"])
            manager = RecoveryManager(args.app_root, bootstrap._load_ui(independent).TerminalUI(),
                                      bootstrap_module=bootstrap)
            if args.verify:
                if manager._run_checker_bundle(independent) != 0:
                    raise RecoveryError("The independent stock integrity checker did not pass.")
                print("Independent recovery and approved stock integrity verified.")
                return 0
            return 0 if manager.ui.perform("Resume Stock First recovery", manager.run,
                                           independent_root=independent) else 1
        return 0 if run(args.app_root) else 1
    except (RuntimeError, OSError, ValueError, KeyError, TypeError) as error:
        print("Recovery could not be verified; no stock files were changed.",
              file=sys.stderr)
        print(str(error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

# changed incoming recovery fixture
