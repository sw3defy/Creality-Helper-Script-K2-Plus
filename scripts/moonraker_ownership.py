"""Explicit ownership records; never infer ownership from old backups."""
import json
import stat
from pathlib import Path
from moonraker_journal import digest, present, read_json, valid_marker, verify_backup
from moonraker_transaction import atomic_replace, snapshot, sync_directory

def register(root, journal=None, baseline=None):
    root = Path(root)
    target = root / "moonraker-ownership.json"
    if target.exists():
        raise RuntimeError("Ownership already registered")
    record = {"kind": "adopted"}
    if journal is not None:
        journal = Path(journal)
        if (journal.parent != root or journal.is_symlink() or not journal.name.startswith("moonraker-")
                or not valid_marker(journal / "COMMITTED") or (journal / "PENDING").exists()):
            raise RuntimeError("Invalid ownership journal")
        if type(baseline) is not bool:
            raise RuntimeError("Missing original processing state")
        record = {"kind": "owned", "journal": journal.name, "baseline": baseline,
                  "manifest": digest(snapshot(journal / "manifest.json")[0])}
    atomic_replace(target, json.dumps(record).encode(), create=True)
    return record

def load(root):
    root = Path(root)
    path = root / "moonraker-ownership.json"
    if path.is_symlink():
        raise RuntimeError("Unexpected ownership link")
    record = read_json(path)
    if record == {"kind": "adopted"}:
        return record, None
    if (not isinstance(record, dict) or set(record) != {"kind", "journal", "baseline", "manifest"}
            or record.get("kind") != "owned" or type(record.get("baseline")) is not bool):
        raise RuntimeError("Invalid ownership record")
    name = record["journal"]
    if not isinstance(name, str) or Path(name).name != name or not name.startswith("moonraker-"):
        raise RuntimeError("Invalid journal name")
    journal = root / name
    if (journal.is_symlink() or not valid_marker(journal / "COMMITTED")
            or any(present(journal / name) for name in ("PENDING", "ROLLED_BACK", "RETIRED-ownership.json"))):
        raise RuntimeError("Invalid journal state")
    if digest(snapshot(journal / "manifest.json")[0]) != record["manifest"]:
        raise RuntimeError("Ownership manifest changed")
    return record, journal

def verify_retirement(root, removal, allowed_paths):
    record, installation = load(root)
    removal = Path(removal)
    if installation is None or removal.parent != Path(root) or removal == installation:
        raise RuntimeError("Invalid retirement transaction")
    if not valid_marker(removal / "COMMITTED") or (removal / "PENDING").exists():
        raise RuntimeError("Removal not committed")
    installed = verify_backup(installation)
    restored = verify_backup(removal)
    expected = {r["path"]: (r["candidate"], r["original"], r["mode"], r["uid"], r["gid"]) for r in installed}
    actual = {r["path"]: (r["original"], r["candidate"], r["mode"], r["uid"], r["gid"]) for r in restored}
    if expected != actual or not set(expected).issubset({str(p) for p in allowed_paths}):
        raise RuntimeError("Removal journal does not reverse installation")
    for name, (_, original, mode, uid, gid) in expected.items():
        path = Path(name)
        data, st = snapshot(path)
        if (not stat.S_ISREG(st.st_mode) or (stat.S_IMODE(st.st_mode), st.st_uid, st.st_gid) != (mode, uid, gid)
                or digest(data) != original):
            raise RuntimeError("Original file not restored")
    link = installation / "retirement.json"
    expected_link = {"removal": removal.name, "manifest": digest(snapshot(removal / "manifest.json")[0])}
    if present(link) and read_json(link) != expected_link:
        raise RuntimeError("Retirement link changed")
    return installation

def prepare_retirement(root, removal, allowed_paths):
    installation = verify_retirement(root, removal, allowed_paths)
    target = installation / "RETIRED-ownership.json"
    if target.exists() or target.is_symlink():
        raise RuntimeError("Retirement archive already exists")
    link = installation / "retirement.json"
    expected = {"removal": Path(removal).name, "manifest": digest(snapshot(Path(removal) / "manifest.json")[0])}
    if link.exists() or link.is_symlink():
        if read_json(link) != expected:
            raise RuntimeError("Retirement link changed")
        sync_directory(installation)
    else:
        atomic_replace(link, json.dumps(expected).encode(), create=True)
    return target

def retire_owned(root, removal, allowed_paths):
    """Caller must hold the shared Moonraker lock."""
    import os
    root = Path(root)
    target = prepare_retirement(root, removal, allowed_paths)
    os.replace(str(root / "moonraker-ownership.json"), str(target))
    sync_directory(target.parent)
    sync_directory(root)
    return target

def classify_history(root, allowed_paths, active=None):
    root = Path(root)
    committed, pending, rolled_back = set(), set(), set()
    allowed = {str(path) for path in allowed_paths}
    for journal in root.glob("moonraker-*"):
        if journal.is_symlink():
            raise RuntimeError("Unexpected journal link")
        if not journal.is_dir():
            continue
        states = [name for name in ("COMMITTED", "PENDING", "ROLLED_BACK") if present(journal / name)]
        archive, link = (journal / name for name in ("RETIRED-ownership.json", "retirement.json"))
        if any(p.is_symlink() for p in (archive, link)):
            raise RuntimeError("Unexpected retirement link")
        if len(states) > 1:
            raise RuntimeError("Conflicting journal markers")
        if any(present(p) for p in (archive, link)) and states != ["COMMITTED"]:
            raise RuntimeError("Retirement metadata has no committed journal")
        if states == ["COMMITTED"]:
            committed.add(journal)
        elif states == ["PENDING"]:
            pending.add(journal)
        elif states == ["ROLLED_BACK"]:
            if not valid_marker(journal / "ROLLED_BACK"):
                raise RuntimeError("Invalid rolled-back journal marker")
            if any(record["path"] not in allowed for record in verify_backup(journal)):
                raise RuntimeError("Unexpected rolled-back journal path")
            rolled_back.add(journal)
    classified = set()
    for installation in sorted(committed):
        archive = installation / "RETIRED-ownership.json"
        if not present(archive):
            if present(installation / "retirement.json") and installation != active:
                raise RuntimeError("Retirement link has no ownership archive")
            continue
        if archive.is_symlink() or (installation / "retirement.json").is_symlink():
            raise RuntimeError("Unexpected retirement link")
        record = read_json(archive)
        link = read_json(installation / "retirement.json")
        if not isinstance(record, dict) or not isinstance(link, dict) or set(link) != {"removal", "manifest"}:
            raise RuntimeError("Invalid retirement metadata")
        name = link["removal"]
        if not isinstance(name, str) or Path(name).name != name or not name.startswith("moonraker-"):
            raise RuntimeError("Invalid retirement link")
        removal = root / name
        if removal == installation or removal not in committed or installation in classified or removal in classified:
            raise RuntimeError("Invalid retirement pair")
        if any(p.is_symlink() or not valid_marker(p / "COMMITTED") or (p / "PENDING").exists()
               or (p / "ROLLED_BACK").exists() for p in (installation, removal)):
            raise RuntimeError("Invalid retired journal state")
        if (set(record) != {"kind", "journal", "baseline", "manifest"} or record["kind"] != "owned"
                or record["journal"] != installation.name or type(record["baseline"]) is not bool):
            raise RuntimeError("Invalid retired ownership")
        if record["manifest"] != digest(snapshot(installation / "manifest.json")[0]) or link["manifest"] != digest(snapshot(removal / "manifest.json")[0]):
            raise RuntimeError("Retired manifest changed")
        a, b = verify_backup(installation), verify_backup(removal)
        def mapping(records, reverse=False):
            result = {}
            for i, r in enumerate(records):
                name = r["path"]
                if name in result or name not in allowed or r["backup"] != str(i)+".original":
                    raise RuntimeError("Invalid retired record")
                pair = (r["candidate"], r["original"]) if reverse else (r["original"], r["candidate"])
                result[name] = (*pair, r["mode"], r["uid"], r["gid"])
            return result
        if not a or mapping(a) != mapping(b, True):
            raise RuntimeError("Retirement pair mismatch")
        classified.update((installation, removal))
    return committed - classified, pending, classified | rolled_back
