
import os
import re
import json
import uuid
import fcntl
import ctypes
import hashlib
import tempfile
from pathlib import Path
from contextlib import contextmanager

from web_ui_release import fluidd_manifest


def fingerprint(path):
    manifest = fluidd_manifest(path)

    if manifest.get("index.html", ("", ""))[0] != "file":
        raise RuntimeError("Invalid index.html")

    data = json.dumps(
        manifest,
        sort_keys=True,
        separators=(",", ":")
    ).encode("utf-8")

    return hashlib.sha256(data).hexdigest()


def sync_directory(path):
    fd = os.open(str(path), os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def exchange(first, second):
    if first.is_symlink() or second.is_symlink():
        raise RuntimeError("Symlinked exchange path")

    if not first.is_dir() or not second.is_dir():
        raise RuntimeError("Missing exchange directory")

    if first.parent != second.parent:
        raise RuntimeError("Exchange requires common parent")

    libc = ctypes.CDLL(None, use_errno=True)
    rename = getattr(libc, "renameat2", None)

    if rename is None:
        raise RuntimeError("Atomic exchange unavailable")

    rename.argtypes = [
        ctypes.c_int,
        ctypes.c_char_p,
        ctypes.c_int,
        ctypes.c_char_p,
        ctypes.c_uint
    ]

    rename.restype = ctypes.c_int

    result = rename(
        -100, os.fsencode(str(first)),
        -100, os.fsencode(str(second)),
        2
    )

    if result != 0:
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error))

    sync_directory(first.parent)


@contextmanager
def transaction_lock(root):
    path = root / ".fluidd-transaction.lock"

    fd = os.open(
        str(path),
        os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW,
        0o600
    )

    try:
        fcntl.flock(
            fd, fcntl.LOCK_EX | fcntl.LOCK_NB
        )
        yield
    finally:
        os.close(fd)


def journal_path(root):
    return root / ".fluidd-transaction.json"


def write_journal(root, record):
    fd, temporary = tempfile.mkstemp(
        prefix=".fluidd-journal-", dir=str(root)
    )

    try:
        with os.fdopen(fd, "w") as output:
            json.dump(record, output, sort_keys=True)
            output.flush()
            os.fsync(output.fileno())

        os.replace(temporary, str(journal_path(root)))
        sync_directory(root)

    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def read_journal(root):
    path = journal_path(root)

    if path.is_symlink() or not path.is_file():
        raise RuntimeError("Invalid transaction journal")

    record = json.loads(path.read_text())

    if not isinstance(record, dict):
        raise RuntimeError("Invalid transaction record")

    required = {
        "schema", "id", "phase",
        "original", "candidate"
    }

    if set(record) != required:
        raise RuntimeError("Incomplete transaction record")

    if record["schema"] != 1:
        raise RuntimeError("Unsupported journal schema")

    if not isinstance(record["id"], str) or not re.fullmatch(
        r"[0-9a-f]{32}", record["id"]
    ):
        raise RuntimeError("Invalid transaction identifier")

    if record["phase"] not in (
        "prepared", "committed", "rollback"
    ):
        raise RuntimeError("Invalid transaction phase")

    for key in ("original", "candidate"):
        value = record[key]

        if not isinstance(value, str) or not re.fullmatch(
            r"[0-9a-f]{64}", value
        ):
            raise RuntimeError("Invalid transaction fingerprint")

    return record


def clear_journal(root):
    journal_path(root).unlink()
    sync_directory(root)


def transaction_paths(root, record):
    return (
        root / "fluidd",
        root / (".fluidd-candidate-" + record["id"]),
        root / ("fluidd.previous-helper-" + record["id"])
    )


def present(path):
    return path.exists() or path.is_symlink()


def prepare(root, stage):
    if present(journal_path(root)):
        raise RuntimeError("Pending transaction requires recovery")

    record = {
        "schema": 1,
        "id": uuid.uuid4().hex,
        "phase": "prepared",
        "original": fingerprint(root / "fluidd"),
        "candidate": fingerprint(stage)
    }

    active, candidate, backup = transaction_paths(
        root, record
    )

    if present(candidate) or present(backup):
        raise RuntimeError("Transaction path collision")

    if stage.parent != root:
        raise RuntimeError("Stage must be on target parent")

    stage.rename(candidate)

    os.sync()
    sync_directory(root)

    write_journal(root, record)

    return record


def recover(root, health):
    if not present(journal_path(root)):
        return "no-pending-transaction"

    record = read_journal(root)

    active, candidate, backup = transaction_paths(
        root, record
    )

    current = fingerprint(active)
    original = record["original"]
    new = record["candidate"]

    if record["phase"] == "committed":
        if current != new:
            raise RuntimeError("Committed active tree changed")

        if present(candidate) and not present(backup):
            if fingerprint(candidate) != original:
                raise RuntimeError("Original tree changed")

            health(active)

            candidate.rename(backup)
            sync_directory(root)

        elif present(backup) and not present(candidate):
            if fingerprint(backup) != original:
                raise RuntimeError("Rollback backup changed")

            health(active)

        else:
            raise RuntimeError("Ambiguous committed layout")

        clear_journal(root)
        return "committed"

    if present(backup):
        raise RuntimeError("Unexpected rollback backup")

    other = fingerprint(candidate)

    if current == original and other == new:
        pass

    elif current == new and other == original:
        record["phase"] = "rollback"
        write_journal(root, record)
        exchange(active, candidate)

    else:
        raise RuntimeError("Unrecognized transaction contents")

    if fingerprint(active) != original:
        raise RuntimeError("Original restoration mismatch")

    if fingerprint(candidate) != new:
        raise RuntimeError("Candidate preservation mismatch")

    health(active)

    # Retain the candidate for inspection.
    # Do not delete uncommitted release data.
    clear_journal(root)

    return "original-restored"


def commit(root, health):
    record = read_journal(root)

    if record["phase"] != "prepared":
        raise RuntimeError("Transaction is not prepared")

    active, candidate, backup = transaction_paths(
        root, record
    )

    if present(backup):
        raise RuntimeError("Unexpected rollback backup")

    if fingerprint(active) != record["original"]:
        raise RuntimeError("Active tree changed")

    if fingerprint(candidate) != record["candidate"]:
        raise RuntimeError("Candidate tree changed")

    exchange(active, candidate)

    try:
        if fingerprint(active) != record["candidate"]:
            raise RuntimeError("Promoted tree mismatch")

        if fingerprint(candidate) != record["original"]:
            raise RuntimeError("Original tree mismatch")

        health(active)

    except Exception:
        recover(root, health)
        raise

    record["phase"] = "committed"
    write_journal(root, record)

    return recover(root, health)
