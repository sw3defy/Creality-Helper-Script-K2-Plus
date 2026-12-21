#!/usr/bin/env python3
"""Remove only verified direct-Git state after the normal stock uninstall.

The temporary copy and plan live outside both the application and Git trees.
They permit an interrupted cleanup to resume without either tree. No native
file, backup, credential or retained recovery bundle is a cleanup target.
"""
import contextlib
import hashlib
import importlib.util
import json
import os
import re
import stat
import sys
import tempfile

sys.dont_write_bytecode = True

STATE = ".stock-first-direct"
CLEANUP = ".stock-first-direct-cleanup"
APP = "stock-first-helper"
SCRIPT = "resume.py"
PLAN = "plan.json"
HEX = r"[0-9a-f]{40}"


def _stamp(info):
    return [info.st_dev, info.st_ino, stat.S_IMODE(info.st_mode), info.st_uid,
            info.st_gid, info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns]


def _directory(path):
    if os.path.realpath(path) != os.path.abspath(path):
        raise ValueError("A cleanup path contains a symbolic link.")
    info = os.lstat(path)
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_gid != 0 or info.st_mode & 0o022:
        raise ValueError("A cleanup directory is not protected.")
    return [info.st_dev, info.st_ino, stat.S_IMODE(info.st_mode), info.st_uid, info.st_gid]


def _file(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_gid != 0 or
                info.st_nlink != 1 or info.st_mode & 0o022):
            raise ValueError("A cleanup file is not protected.")
        stamp = _stamp(info)
        digest = hashlib.sha256()
        with os.fdopen(fd, "rb", closefd=False) as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
        if stamp != _stamp(os.fstat(fd)) or stamp != _stamp(os.lstat(path)):
            raise ValueError("A cleanup file changed while being checked.")
        return [stamp, digest.hexdigest()]
    finally:
        os.close(fd)


def _inventory(root):
    directories = {".": _directory(root)}
    files = {}
    for parent, dirs, names in os.walk(root, followlinks=False):
        for name in dirs:
            path = os.path.join(parent, name)
            directories[os.path.relpath(path, root)] = _directory(path)
        for name in names:
            path = os.path.join(parent, name)
            files[os.path.relpath(path, root)] = _file(path)
    return directories, files


def _read_json(path):
    _file(path)
    with open(path, "rb") as stream:
        return json.load(stream)


def _contents(path, limit=1024 * 1024):
    with open(path, "rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError("A Git metadata file exceeds its limit.")
    return data


def _sync(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _save(path, value):
    fd, temporary = tempfile.mkstemp(prefix=".plan-", dir=os.path.dirname(path))
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(json.dumps(value, sort_keys=True, separators=(",", ":")).encode())
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        _sync(os.path.dirname(path))
    finally:
        if os.path.lexists(temporary):
            os.unlink(temporary)


def _git_metadata(repo, relative, record, git, previous=None):
    """Accept only metadata produced by this private, pinned Git checkout."""
    path = os.path.join(repo, ".git", *relative.split("/"))
    if relative == "HEAD":
        return _contents(path) == (record["commit"] + "\n").encode()
    if relative == "ORIG_HEAD":
        return _contents(path) in {(r["commit"] + "\n").encode()
                                   for r in (record, previous) if r}
    if relative in ("config", "index", "info/sparse-checkout"):
        # _check_repo, status and the exact sparse list are checked separately.
        return True
    if relative == "shallow":
        lines = _contents(path).splitlines()
        return bool(lines) and all(re.fullmatch(HEX.encode(), line) and
            git._run(repo, "cat-file", "-t", line.decode(), check=False) == b"commit\n"
            for line in lines)
    if relative == "FETCH_HEAD":
        lines = _contents(path).splitlines()
        url = git.url[:-4] if git.url.endswith(".git") else git.url
        return bool(lines) and all(
            re.fullmatch(HEX.encode(), line[:40]) and
            line[40:] == b"\t\t'" + line[:40] + b"' of " + url.encode("ascii") and
            git._run(repo, "cat-file", "-t", line[:40].decode(), check=False) == b"commit\n"
            for line in lines)
    if relative == "logs/HEAD":
        lines = _contents(path).splitlines()
        return bool(lines) and all(re.fullmatch(
            rb"[0-9a-f]{40} [0-9a-f]{40} .+ [0-9]+ [+-][0-9]{4}\t"
            rb"(checkout: moving from .+ to [0-9a-f]{40}|merge .+: Fast-forward|reset: moving to [0-9a-f]{40})",
            line) for line in lines)
    match = re.fullmatch(r"refs/stock-first/releases/(" + HEX + r")", relative)
    if match:
        return _contents(path) == (match[1] + "\n").encode()
    if relative == "refs/stock-first/verified":
        return _contents(path) == (record["commit"] + "\n").encode()
    match = re.fullmatch(r"objects/pack/pack-(" + HEX + r")\.(pack|idx|promisor|rev)", relative)
    if match:
        name, kind = match.groups()
        prefix = os.path.join(repo, ".git", "objects", "pack", "pack-" + name)
        if kind == "promisor":
            return os.path.getsize(path) == 0 and os.path.isfile(prefix + ".pack") and os.path.isfile(prefix + ".idx")
        if kind == "idx":
            return git._run(repo, "verify-pack", path, check=False) is not None
        if kind == "pack":
            h = hashlib.sha1()
            size = os.path.getsize(path)
            if size < 32:
                return False
            with open(path, "rb") as stream:
                remaining = size - 20
                while remaining:
                    block = stream.read(min(1024 * 1024, remaining))
                    if not block:
                        return False
                    h.update(block)
                    remaining -= len(block)
                return h.hexdigest() == name and stream.read(20).hex() == name
        # Git reverse indexes contain a permutation and checksums for their pack.
        data = _contents(path, 64 * 1024 * 1024)
        with open(prefix + ".idx", "rb") as stream:
            idx = stream.read(1032)
        if len(idx) != 1032 or idx[:8] != b"\xfftOc\x00\x00\x00\x02":
            return False
        count = int.from_bytes(idx[-4:], "big")
        return (len(data) == 52 + 4 * count and data[:12] == b"RIDX\x00\x00\x00\x01\x00\x00\x00\x01"
                and data[-40:-20].hex() == name and hashlib.sha1(data[:-20]).digest() == data[-20:]
                and sorted(int.from_bytes(data[i:i+4], "big") for i in range(12, len(data)-40, 4))
                == list(range(count)))
    match = re.fullmatch(r"objects/([0-9a-f]{2})/([0-9a-f]{38})", relative)
    # fsck below verifies loose object content and its name.
    return bool(match)


def plan_state(core, store, library):
    receipt = store.receipt()
    if set(receipt) != {"schema", "components", "previous"} or receipt["schema"] != 1:
        raise ValueError("The direct Git receipt is invalid.")
    components, previous = receipt["components"], receipt["previous"]
    if "core" not in components or not set(previous).issubset(components):
        raise ValueError("The direct Git component list is invalid.")
    root = store.root
    dirs, files = _inventory(root)
    top_files = {p for p in files if "/" not in p}
    top_dirs = {p for p in dirs if p != "." and "/" not in p}
    if (top_files - {"owner", "active.json", "lock", "refresh.lock"} or
            not {"owner", "active.json", "lock"}.issubset(top_files) or top_dirs != set(components)):
        raise ValueError("Unknown files or directories are preserved in the Git state.")
    for name in ("lock", "refresh.lock"):
        if name in top_files and os.path.getsize(os.path.join(root, name)) != 0:
            raise ValueError("An unexpected Git lock file was preserved.")
    for component, current in components.items():
        repo = store.repo(component)
        git = store.transport
        git._check_repo(repo)
        for record in (current, previous.get(component)):
            if not record:
                continue
            commit = record.get("commit", "")
            if not re.fullmatch(HEX, commit):
                raise ValueError("A Git revision is invalid.")
            manifest = git.manifest(repo, commit, component, library, core)
            selected = git.select(repo, commit, component, manifest, core)
            expected = {}
            for source, entry in selected.items():
                target = core.SOURCE_COMPONENTS[source]
                digest = manifest["files"][source if component == "core" else target]
                expected[target] = {"path": entry["path"], "sha256": digest}
            if record["version"] != manifest["version"] or record["files"] != expected:
                raise ValueError("A Git revision differs from its pinned release.")
        if git._run(repo, "rev-parse", "HEAD").decode().strip() != current["commit"]:
            raise ValueError("The Git checkout is not at its selected revision.")
        if git._run(repo, "status", "--porcelain=v1", "--untracked-files=all", "--ignored"):
            raise ValueError("The Git checkout contains unrecognized changes.")
        store._inspect(repo, store._allowed(component, repo, (current, previous.get(component))),
                       require=current)
        sparse = {e["path"] for e in current["files"].values()}
        sparse.add("manifests/releases/" + component + ".json")
        with open(os.path.join(repo, ".git", "info", "sparse-checkout"), "rb") as stream:
            if stream.read() != "".join("/" + p + "\n" for p in sorted(sparse)).encode("ascii"):
                raise ValueError("The Git sparse checkout differs from its selected revision.")
        if git._run(repo, "fsck", "--strict", "--no-reflogs", "--no-dangling") is None:
            raise ValueError("Git object verification failed.")
        for path in files:
            prefix = component + "/.git/"
            if path.startswith(prefix) and not _git_metadata(
                    repo, path[len(prefix):], current, git, previous.get(component)):
                raise ValueError("Unknown Git metadata is preserved: " + path)
    # Git status can refresh the index. Snapshot after all Git commands.
    final_dirs, final_files = _inventory(root)
    if set(final_dirs) != set(dirs) or set(final_files) != set(files):
        raise ValueError("Git state changed while preparing cleanup.")
    parents = {"."}
    for path in final_files:
        parent = os.path.dirname(path)
        while parent:
            parents.add(parent)
            parent = os.path.dirname(parent)
    for component in components:
        parents.update(component + "/.git/" + p for p in
                       ("refs/heads", "refs/tags", "objects/info", "objects/pack"))
    if set(final_dirs) - parents:
        raise ValueError("Unknown Git directories are preserved for review.")
    return {"directories": final_dirs, "files": final_files}


def prepare(core, store, library, base, source, recovery_relative, recovery_digest):
    """Called under the normal operation lock after the user's confirmation."""
    destination = os.path.join(base, CLEANUP)
    with store.lock():
        inventory = plan_state(core, store, library)
        plan = dict(inventory, schema=1, phase="prepared",
                    script_sha256=hashlib.sha256(source).hexdigest(),
                    recovery=recovery_relative, recovery_sha256=recovery_digest)
        if os.path.lexists(destination):
            _directory(destination)
            old = _read_json(os.path.join(destination, PLAN))
            if (set(os.listdir(destination)) != {SCRIPT, PLAN} or old != plan or
                    _file(os.path.join(destination, SCRIPT))[1] != plan["script_sha256"]):
                raise ValueError("A different Git cleanup is pending; preserve it for review.")
            return
        stage = tempfile.mkdtemp(prefix=".stock-first-direct-cleanup-", dir=base)
        try:
            core.write_exclusive(os.path.join(stage, SCRIPT), source, 0o700)
            core.write_exclusive(os.path.join(stage, PLAN), core.canonical(plan), 0o600)
            core._sync_directory(stage)
            core._import_baseline(os.path.join(base, APP))._rename_noreplace(stage, destination)
            core._sync_directory(base)
        finally:
            if os.path.isdir(stage):
                for name in (SCRIPT, PLAN):
                    path = os.path.join(stage, name)
                    if os.path.isfile(path):
                        os.unlink(path)
                os.rmdir(stage)


def _native_gate(base, plan):
    relative = plan["recovery"]
    if not re.fullmatch(r"stock-reference/approved-recovery-v[0-9]+/[0-9a-f]{64}/scripts/stock-first-recovery\.py",
                        relative):
        raise ValueError("The retained recovery path is invalid.")
    path = os.path.join(base, *relative.split("/"))
    if os.path.realpath(path) != os.path.abspath(path) or _file(path)[1] != plan["recovery_sha256"]:
        raise ValueError("Retained recovery changed; Git state was preserved.")
    spec = importlib.util.spec_from_file_location("stock_first_cleanup_recovery", path)
    recovery = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(recovery)
    safe, reason = recovery.evaluate_static_uninstall_status(recovery.query_klipper_status())
    healthy, missing = recovery.native_process_status()
    if not safe or not healthy:
        raise ValueError("Native readiness is not verified: " + reason + " " + ", ".join(missing))


def finish(base, native_gate=_native_gate, fault=None):
    """Resume only after the normal uninstall has removed its app and journal."""
    if os.geteuid() != 0:
        raise ValueError("Git cleanup requires root.")
    directory = os.path.join(base, CLEANUP)
    _directory(directory)
    if set(os.listdir(directory)) != {SCRIPT, PLAN}:
        raise ValueError("Unknown cleanup artifacts were preserved.")
    plan_path = os.path.join(directory, PLAN)
    plan = _read_json(plan_path)
    if (set(plan) != {"schema", "phase", "directories", "files", "script_sha256",
                      "recovery", "recovery_sha256"} or plan["schema"] != 1 or
            plan["phase"] not in ("prepared", "cleaning") or
            _file(os.path.join(directory, SCRIPT))[1] != plan["script_sha256"]):
        raise ValueError("The Git cleanup plan is invalid.")
    lock_path = os.path.join(base, ".stock-first-helper.lock")
    fd = os.open(lock_path, os.O_RDWR | os.O_NOFOLLOW)
    try:
        import fcntl
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_gid != 0 or
                info.st_nlink != 1 or stat.S_IMODE(info.st_mode) != 0o600):
            raise ValueError("The operation lock is unsafe.")
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if os.path.lexists(os.path.join(base, APP)) or os.path.lexists(
                os.path.join(base, ".stock-first-recovery.json")):
            raise ValueError("Finish the independent Stock Creality uninstall before Git cleanup.")
        native_gate(base, plan)
        root = os.path.join(base, STATE)
        if os.path.lexists(root):
            dirs, files = _inventory(root)
            if (any(plan["directories"].get(p) != value for p, value in dirs.items()) or
                    any(plan["files"].get(p) != value for p, value in files.items()) or
                    (plan["phase"] == "prepared" and
                     (dirs != plan["directories"] or files != plan["files"]))):
                raise ValueError("Git state changed after confirmation; unknown files were preserved.")
            if plan["phase"] == "prepared":
                plan["phase"] = "cleaning"
                _save(plan_path, plan)
            for relative in sorted(files):
                path = os.path.join(root, relative)
                if _file(path) != plan["files"][relative]:
                    raise ValueError("A Git cleanup file changed.")
                os.unlink(path)
                if fault:
                    fault(relative)
            for relative in sorted(dirs, key=len, reverse=True):
                _sync(root if relative == "." else os.path.join(root, relative))
            for relative in sorted(dirs, key=lambda p: p.count("/") + (p != "."), reverse=True):
                path = root if relative == "." else os.path.join(root, relative)
                if _directory(path) != plan["directories"][relative]:
                    raise ValueError("A Git cleanup directory changed.")
                os.rmdir(path)
                _sync(os.path.dirname(path))
            _sync(base)
        elif plan["phase"] != "cleaning":
            raise ValueError("The Git state disappeared before cleanup began.")
        os.unlink(plan_path)
        _sync(directory)
        os.unlink(os.path.join(directory, SCRIPT))
        os.rmdir(directory)
        _sync(base)
    finally:
        os.close(fd)


def run(manager, core, store, library, loader):
    """Reuse the existing stock uninstall and delay success until Git is removed."""
    ui = manager.ui
    base = manager.udisk_root
    source = loader.read_selected(__file__)[1]
    original_final = ui.final_result
    class QuietSuccess:
        def __getattr__(self, name):
            return getattr(ui, name)
        def final_result(self, title, *args, **kwargs):
            if title != "Complete Uninstall verified":
                return original_final(title, *args, **kwargs)
    def confirm(message):
        if not ui.confirm(message):
            return False
        history = manager._verify_library_history()
        key = history[-1]["firmware_identity_sha256"]
        bundle = core.retained_recovery_path(os.path.join(base, "stock-reference"), key)
        recovery = os.path.join(bundle, "scripts", "stock-first-recovery.py")
        relative = os.path.relpath(recovery, base)
        prepare(core, store, library, base, source, relative, _file(recovery)[1])
        ui.line("Git cleanup recovery: python3 -B " +
                os.path.join(base, CLEANUP, SCRIPT) + " --resume")
        return True
    manager.ui = QuietSuccess()
    try:
        result = manager.complete_uninstall(confirm=confirm)
    finally:
        manager.ui = ui
    if result:
        finish(base)
        original_final("Complete Uninstall verified",
                       "Helper Script and its Git state were removed. Stock recovery and user data were preserved.",
                       success=True)
    return result


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    if sys.argv[1:] != ["--resume"]:
        raise SystemExit("Use --resume after the independent stock uninstall has completed.")
    try:
        finish("/mnt/UDISK")
        print("Helper Script Git cleanup completed.")
    except (OSError, ValueError, RuntimeError) as error:
        raise SystemExit("Git cleanup stopped safely: " + str(error))
