"""Shared lock, registry and interruption recovery for option 1."""
import fcntl
import json
from contextlib import contextmanager
from pathlib import Path

from moonraker_journal import digest, verify_backup
from moonraker_ownership import load, register, retire_owned, unclassified_commits, verify_retirement
from moonraker_recovery import recover_pending
from moonraker_removal import restoration_plan
from moonraker_transaction import atomic_replace

MARKER = b"moonraker_extensions"


@contextmanager
def locked(root):
    root.mkdir(parents=True, exist_ok=True)
    with (root / ".moonraker.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise RuntimeError("Another Moonraker operation is running. Wait and try again.") from error
        yield


def registry_bytes(path):
    if path.is_symlink():
        raise RuntimeError("Unexpected installed registry link")
    return path.read_bytes() if path.exists() else b""


def set_installed(path, installed):
    exists = path.exists()
    before = registry_bytes(path)
    lines = [line for line in before.splitlines(keepends=True) if line.rstrip(b"\r\n") != MARKER]
    if installed and len(lines) == len(before.splitlines()) - 1:
        return
    after = b"".join(lines)
    if installed:
        after += (b"" if not after or after.endswith(b"\n") else b"\n") + MARKER + b"\n"
    if before != after:
        if registry_bytes(path) != before:
            raise RuntimeError("Installed registry changed during the operation")
        atomic_replace(path, after, create=not exists)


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
    committed = unclassified_commits(root, paths) - ({installation} if installation else set())
    pending = {p.parent for p in root.glob("moonraker-*/PENDING")}
    outstanding = committed | pending
    if not outstanding:
        return
    if len(outstanding) != 1 or committed & pending:
        raise RuntimeError("Multiple or conflicting Moonraker journals. Manual review is required.")
    journal = outstanding.pop()
    intent_path = journal / "intent.json"
    state = journal / ("COMMITTED" if journal in committed else "PENDING")
    if (journal.is_symlink() or state.is_symlink() or not state.is_file()
            or (journal / "ROLLED_BACK").exists() or intent_path.is_symlink() or not intent_path.is_file()):
        raise RuntimeError("Unrecognized Moonraker journal. Preserve the backups and request review.")
    intent = json.loads(intent_path.read_text())
    records = verify_backup(journal)
    names = {r["path"] for r in records}
    if (not names.issubset({str(path) for path in paths})
            or intent.get("manifest") != digest((journal / "manifest.json").read_bytes())):
        raise RuntimeError("Journal paths or manifest changed")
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
        removal_guard()
    else:
        raise RuntimeError("Unexpected transaction ownership. Manual review is required.")
    expected["manifest"] = intent["manifest"]
    if intent != expected:
        raise RuntimeError("Unexpected operation or startup service fingerprint")
    guard()
    if journal in pending:
        recover_pending(journal, [Path(name) for name in names],
                        lambda: recover_service(baseline, service))
        print("Recovered an interrupted Moonraker operation. Original files and backups were preserved.")
    elif action == "install":
        restoration_plan(journal, paths)
        verify_install(True)
        register(root, journal, baseline)
        set_installed(registry, True)
    else:
        finish_removal(root, registry, paths, journal, record["baseline"], verify_processing, removal_guard)


def finish_removal(root, registry, paths, journal, baseline, verify, removal_guard):
    removal_guard()
    verify_retirement(root, journal, paths)
    verify(baseline)
    set_installed(registry, False)
    retire_owned(root, journal, paths)
