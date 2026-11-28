"""Shared lock, registry and interruption recovery for option 1."""
import fcntl
import os
import stat
from contextlib import contextmanager
from pathlib import Path

from moonraker_journal import digest, present, read_json, valid_marker, verify_backup
from moonraker_ownership import load, register, retire_owned, classify_history, prepare_retirement, verify_retirement
from moonraker_recovery import inspect_pending, recover_pending
from moonraker_removal import restoration_plan
from moonraker_transaction import atomic_replace, snapshot, sync_directory

MARKER = b"moonraker_extensions"


def mounted_udisk(mount, managed, mountinfo):
    mounts = []
    for line in mountinfo.splitlines():
        left, sep, right = line.partition(" - ")
        fields = left.split()
        if not sep or len(fields) < 6 or len(right.split()) < 3:
            raise RuntimeError("Cannot interpret mount table")
        point = Path(fields[4])
        if point == mount:
            mounts.append((fields, right.split()))
        elif any(point == path or path in point.parents for path in managed):
            raise RuntimeError("Nested mount under Moonraker managed storage")
    if len(mounts) != 1:
        raise RuntimeError("UDISK mount missing or ambiguous")
    fields, filesystem = mounts[0]
    if (fields[3] != "/" or filesystem[0] != "ext4"
            or any("rw" not in options.split(",") for options in (fields[5], filesystem[2]))):
        raise RuntimeError("UDISK is not the expected writable ext4 filesystem")
    return fields[2]


def storage_preflight(root, registry, create=False):
    mount = root.parent
    managed = (root, registry.parent)
    if (registry.parent.parent != mount or mount.resolve() != mount
            or any(path.resolve() != path for path in managed)):
        raise RuntimeError("Unexpected UDISK storage path or symbolic link")
    mounted_device = mounted_udisk(mount, managed, Path("/proc/self/mountinfo").read_text())
    device = Path("/dev/by-name/UDISK").stat()
    mount_stat = mount.stat()
    if not stat.S_ISBLK(device.st_mode) or any(
            mounted_device != f"{os.major(dev)}:{os.minor(dev)}" for dev in (device.st_rdev, mount_stat.st_dev)):
        raise RuntimeError("UDISK device does not match the mounted filesystem")
    fs = os.statvfs(mount)
    if fs.f_flag & os.ST_RDONLY or fs.f_bavail * fs.f_frsize < 1024 * 1024:
        raise RuntimeError("UDISK is read-only or has less than 1 MiB available")
    def check_directory(path):
        st = path.lstat()
        if (not stat.S_ISDIR(st.st_mode) or st.st_dev != mount_stat.st_dev
                or st.st_uid != os.geteuid() or st.st_mode & 0o022):
            raise RuntimeError("Unexpected Moonraker storage directory: " + str(path))
    check_directory(registry.parent)
    if create:
        try:
            root.mkdir(mode=0o700)
        except FileExistsError:
            pass
    check_directory(root)
    if create:
        sync_directory(mount)


@contextmanager
def locked(root):
    fd = os.open(root / ".moonraker.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    with os.fdopen(fd, "rb+") as lock:
        if not stat.S_ISREG(os.fstat(lock.fileno()).st_mode):
            raise RuntimeError("Unexpected Moonraker lock file")
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise RuntimeError("Another Moonraker operation is running. Wait and try again.") from error
        yield


def registry_bytes(path):
    if path.is_symlink():
        raise RuntimeError("Unexpected installed registry link")
    return snapshot(path)[0] if path.exists() else b""


def set_installed(path, installed):
    exists = path.exists()
    before, stamp = snapshot(path) if exists else (registry_bytes(path), None)
    lines = [line for line in before.splitlines(keepends=True) if line.rstrip(b"\r\n") != MARKER]
    if installed and len(lines) == len(before.splitlines()) - 1:
        sync_directory(path.parent)
        return
    after = b"".join(lines)
    if installed:
        after += (b"" if not after or after.endswith(b"\n") else b"\n") + MARKER + b"\n"
    if before != after:
        if registry_bytes(path) != before:
            raise RuntimeError("Installed registry changed during the operation")
        atomic_replace(path, after, create=not exists, expected=stamp)
        if (MARKER in registry_bytes(path).splitlines()) != installed:
            raise RuntimeError("Installed registry could not be verified")
    elif exists:
        sync_directory(path.parent)


def ownership(root):
    path = root / "moonraker-ownership.json"
    return load(root) if path.exists() or path.is_symlink() else (None, None)


def intent_for(action, baseline, service, installation=None):
    if type(baseline) is not bool:
        raise RuntimeError("Unknown baseline object processing state")
    return {"action": action, "baseline": baseline, "service": digest(service),
            "installation": installation.name if installation else None}


def record_mapping(records, inverse=False):
    return {r["path"]: (r["candidate"] if inverse else r["original"],
                        r["original"] if inverse else r["candidate"],
                        r["mode"], r["uid"], r["gid"]) for r in records}


def recover_interruption(root, registry, paths, service, guard, removal_guard, verify_install,
                         verify_processing, recover_service, verify_install_intent):
    record, installation = ownership(root)
    committed, pending, retired = classify_history(root, paths, installation)
    if installation:
        committed.remove(installation)
        if any(r["path"] not in {str(path) for path in paths} for r in verify_backup(installation)):
            raise RuntimeError("Unexpected active ownership journal path")
    outstanding = committed | pending
    if not outstanding:
        if installation and present(installation / "retirement.json"):
            raise RuntimeError("Retirement link has no outstanding removal journal")
        sync_retired_history(root, retired)
        return
    if len(outstanding) != 1 or committed & pending:
        raise RuntimeError("Multiple or conflicting Moonraker journals. Manual review is required.")
    journal = outstanding.pop()
    intent_path = journal / "intent.json"
    state = journal / ("COMMITTED" if journal in committed else "PENDING")
    if (journal.is_symlink() or not valid_marker(state)
            or (journal / "ROLLED_BACK").exists() or intent_path.is_symlink() or not intent_path.is_file()):
        raise RuntimeError("Unrecognized Moonraker journal. Preserve the backups and request review.")
    intent = read_json(intent_path)
    if not isinstance(intent, dict):
        raise RuntimeError("Invalid transaction intent")
    records = verify_backup(journal)
    names = {r["path"] for r in records}
    if (not names.issubset({str(path) for path in paths})
            or intent.get("manifest") != digest(snapshot(journal / "manifest.json")[0])):
        raise RuntimeError("Journal paths or manifest changed")
    recovery_paths = [Path(name) for name in names]
    action = intent.get("action")
    baseline = intent.get("baseline")
    if action == "install" and record is None:
        expected = intent_for("install", baseline, service)
        verify_install_intent(journal, records)
        if MARKER in registry_bytes(registry).splitlines():
            raise RuntimeError("Unexpected installed marker during installation recovery")
    elif action == "remove" and installation is not None:
        expected = intent_for("remove", True, service, installation)
        if record_mapping(records) != record_mapping(verify_backup(installation), inverse=True):
            raise RuntimeError("Interrupted removal does not reverse the owned installation")
        if journal in pending and present(installation / "retirement.json"):
            raise RuntimeError("Pending removal conflicts with retirement link")
    else:
        raise RuntimeError("Unexpected transaction ownership. Manual review is required.")
    expected["manifest"] = intent["manifest"]
    if intent != expected:
        raise RuntimeError("Unexpected operation or startup service fingerprint")
    try:
        guard()
    except (OSError, RuntimeError, ValueError, KeyError, TypeError) as error:
        if journal not in pending:
            raise RuntimeError("Cannot finalize committed Moonraker state until health and idle checks pass") from error
        try:
            _, changed = inspect_pending(journal, recovery_paths, records)
        except (OSError, RuntimeError, ValueError, KeyError, TypeError) as invalid:
            raise RuntimeError("Pending transaction needs manual review: " + str(invalid)) from invalid
        raise RuntimeError(
            f"Pending {action} has verified offline rollback inputs ({changed}/{len(records)} candidate files). "
            "Live recovery remains blocked until health and idle checks pass. "
            "Preserve the journal and request review if the service cannot recover."
        ) from error
    if action == "remove":
        removal_guard()
    if journal in pending:
        inspect_pending(journal, recovery_paths, records)
        sync_retired_history(root, retired)
        recover_pending(journal, recovery_paths,
                        lambda: recover_service(baseline, service), records)
        print("Recovered an interrupted Moonraker operation. Original files and backups were preserved.")
        return
    # A previous rename may be visible even if its directory fsync failed.
    # Establish durability before publishing ownership or registry changes.
    if action == "install":
        restoration_plan(journal, paths)
        verify_install(True)
        sync_retired_history(root, retired)
        sync_directory(journal)
        register(root, journal, baseline)
        set_installed(registry, True)
    else:
        verify_retirement(root, journal, paths)
        sync_retired_history(root, retired)
        sync_directory(journal)
        finish_removal(root, registry, paths, journal, record["baseline"], verify_processing, removal_guard)


def finish_removal(root, registry, paths, journal, baseline, verify, removal_guard):
    removal_guard()
    verify(baseline)
    prepare_retirement(root, journal, paths)
    set_installed(registry, False)
    retire_owned(root, journal, paths)


def sync_retired_history(root, retired):
    for journal in sorted(retired):
        sync_directory(journal)
    if retired:
        sync_directory(root)
