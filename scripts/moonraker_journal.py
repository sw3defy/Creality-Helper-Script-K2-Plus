"""Durable backup journal for Moonraker extension transactions."""
import os
import json
import re
import hashlib
import stat
import tempfile
from pathlib import Path
from moonraker_transaction import atomic_replace, sync_directory, snapshot, file_stamp

MARKER_BYTES = b"Prepared before modification\n"

def digest(data):
    return hashlib.sha256(data).hexdigest()

def durable_write(path, data):
    with path.open("xb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    sync_directory(path.parent)

def prepare_backup(root, changes, intent=None, sources=None):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    journal = Path(tempfile.mkdtemp(prefix="moonraker-", dir=str(root)))
    sync_directory(root)
    records = []
    for i, (path, candidate) in enumerate(changes):
        path = Path(path)
        original, st = snapshot(path)
        if sources is not None and file_stamp(st) != file_stamp(sources[path]):
            raise RuntimeError("Source changed after planning: " + str(path))
        name = str(i) + ".original"
        durable_write(journal / name, original)
        records.append(dict(path=str(path), backup=name, original=digest(original),
                            candidate=digest(candidate), mode=stat.S_IMODE(st.st_mode),
                            uid=st.st_uid, gid=st.st_gid))
    durable_write(journal / "manifest.json", json.dumps(records, indent=2).encode())
    if intent is not None:
        intent = dict(intent, manifest=digest((journal / "manifest.json").read_bytes()))
        durable_write(journal / "intent.json", json.dumps(intent).encode())
    atomic_replace(journal / "PENDING", MARKER_BYTES, create=True)
    return journal

def read_json(path):
    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise RuntimeError("Duplicate key in " + path.name)
        return result
    data, _ = snapshot(path)
    return json.loads(data, object_pairs_hook=unique)


def verify_backup(journal):
    journal = Path(journal)
    if journal.is_symlink() or (journal / "manifest.json").is_symlink():
        raise RuntimeError("Unexpected journal link")
    records = read_json(journal / "manifest.json")
    if not isinstance(records, list) or not records:
        raise RuntimeError("Empty or invalid manifest")
    seen = set()
    for i, record in enumerate(records):
        if (not isinstance(record, dict)
                or set(record) != {"path", "backup", "original", "candidate", "mode", "uid", "gid"}
                or not isinstance(record["path"], str) or not Path(record["path"]).is_absolute()
                or record["backup"] != str(i) + ".original" or record["path"] in seen
                or any(not isinstance(record[k], str) or not re.fullmatch("[0-9a-f]{64}", record[k])
                       for k in ("original", "candidate"))
                or record["original"] == record["candidate"]
                or any(type(record[k]) is not int or record[k] < 0 for k in ("mode", "uid", "gid"))
                or record["mode"] > 0o7777):
            raise RuntimeError("Unexpected backup record")
        seen.add(record["path"])
        backup = journal / record["backup"]
        if backup.is_symlink() or not backup.is_file() or digest(snapshot(backup)[0]) != record["original"]:
            raise RuntimeError("Backup fingerprint mismatch")
    return records

def finish_backup(journal, expected=None):
    journal = Path(journal)
    records = verify_backup(journal)
    if expected is not None and records != expected:
        raise RuntimeError("Manifest changed before commit")
    if not valid_marker(journal / "PENDING"):
        raise RuntimeError("Expected a regular pending journal marker")
    if any((journal / state).exists() or (journal / state).is_symlink()
           for state in ("COMMITTED", "ROLLED_BACK")):
        raise RuntimeError("Conflicting journal markers")
    os.replace(str(journal / "PENDING"), str(journal / "COMMITTED"))
    sync_directory(journal)

def mark_rolled_back(journal):
    if not valid_marker(journal / "PENDING") or any(
            (journal / state).exists() or (journal / state).is_symlink()
            for state in ("COMMITTED", "ROLLED_BACK")):
        raise RuntimeError("Cannot finalize invalid pending journal")
    os.replace(str(journal / "PENDING"), str(journal / "ROLLED_BACK"))
    sync_directory(journal)


def check_file(record, expected):
    path = Path(record["path"])
    data, st = snapshot(path)
    if (stat.S_IMODE(st.st_mode), st.st_uid, st.st_gid) != (record["mode"], record["uid"], record["gid"]):
        raise RuntimeError("Unexpected file metadata: " + str(path))
    if digest(data) != record[expected]:
        raise RuntimeError("File fingerprint changed: " + str(path))
    return st


def valid_marker(path):
    return path.is_file() and not path.is_symlink() and snapshot(path)[0] == MARKER_BYTES


def present(path):
    return path.exists() or path.is_symlink()
