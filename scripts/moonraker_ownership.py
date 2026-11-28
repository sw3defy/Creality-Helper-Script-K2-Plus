"""Explicit ownership records; never infer ownership from old backups."""
import json
import stat
from pathlib import Path
from moonraker_journal import digest
from moonraker_transaction import atomic_replace

def register(root, journal=None, baseline=None):
    root = Path(root)
    target = root / "moonraker-ownership.json"
    if target.exists():
        raise RuntimeError("Ownership already registered")
    record = {"kind": "adopted"}
    if journal is not None:
        journal = Path(journal)
        if journal.parent != root or not journal.name.startswith("moonraker-") or not (journal / "COMMITTED").is_file() or (journal / "PENDING").exists():
            raise RuntimeError("Invalid ownership journal")
        if type(baseline) is not bool:
            raise RuntimeError("Missing original processing state")
        record = {"kind": "owned", "journal": journal.name, "baseline": baseline,
                  "manifest": digest((journal / "manifest.json").read_bytes())}
    atomic_replace(target, json.dumps(record).encode(), create=True)
    return record

def load(root):
    root = Path(root)
    path = root / "moonraker-ownership.json"
    if path.is_symlink():
        raise RuntimeError("Unexpected ownership link")
    record = json.loads(path.read_text())
    if record == {"kind": "adopted"}:
        return record, None
    if (set(record) != {"kind", "journal", "baseline", "manifest"}
            or record.get("kind") != "owned" or type(record.get("baseline")) is not bool):
        raise RuntimeError("Invalid ownership record")
    name = record["journal"]
    if Path(name).name != name or not name.startswith("moonraker-"):
        raise RuntimeError("Invalid journal name")
    journal = root / name
    if (journal.is_symlink() or (journal / "COMMITTED").is_symlink()
            or not (journal / "COMMITTED").is_file() or (journal / "PENDING").exists()
            or (journal / "ROLLED_BACK").exists()):
        raise RuntimeError("Invalid journal state")
    if digest((journal / "manifest.json").read_bytes()) != record["manifest"]:
        raise RuntimeError("Ownership manifest changed")
    return record, journal

def verify_retirement(root, removal, allowed_paths):
    from moonraker_journal import verify_backup
    record, installation = load(root)
    removal = Path(removal)
    if installation is None or removal.parent != Path(root) or removal == installation:
        raise RuntimeError("Invalid retirement transaction")
    if not (removal / "COMMITTED").is_file() or (removal / "PENDING").exists():
        raise RuntimeError("Removal not committed")
    installed = verify_backup(installation)
    restored = verify_backup(removal)
    expected = {r["path"]: (r["candidate"], r["original"], r["mode"], r["uid"], r["gid"]) for r in installed}
    actual = {r["path"]: (r["original"], r["candidate"], r["mode"], r["uid"], r["gid"]) for r in restored}
    if expected != actual or not set(expected).issubset({str(p) for p in allowed_paths}):
        raise RuntimeError("Removal journal does not reverse installation")
    for name, (_, original, mode, uid, gid) in expected.items():
        path = Path(name)
        st = path.lstat()
        if (not stat.S_ISREG(st.st_mode) or (stat.S_IMODE(st.st_mode), st.st_uid, st.st_gid) != (mode, uid, gid)
                or digest(path.read_bytes()) != original):
            raise RuntimeError("Original file not restored")
    return installation

def retire_owned(root, removal, allowed_paths):
    """Caller must hold the shared Moonraker lock."""
    import os
    from moonraker_transaction import sync_directory
    root = Path(root)
    installation = verify_retirement(root, removal, allowed_paths)
    target = installation / "RETIRED-ownership.json"
    if target.exists():
        raise RuntimeError("Retirement archive already exists")
    link = installation / "retirement.json"
    expected = {"removal": Path(removal).name, "manifest": digest((Path(removal) / "manifest.json").read_bytes())}
    if link.exists():
        if link.is_symlink() or json.loads(link.read_text()) != expected:
            raise RuntimeError("Retirement link changed")
    else:
        atomic_replace(link, json.dumps(expected).encode(), create=True)
    os.replace(str(root / "moonraker-ownership.json"), str(target))
    sync_directory(installation)
    sync_directory(root)
    return target

def unclassified_commits(root, allowed_paths):
    from moonraker_journal import verify_backup
    root = Path(root)
    committed = {p.parent for p in root.glob("moonraker-*/COMMITTED")}
    classified = set()
    for installation in sorted(committed):
        archive = installation / "RETIRED-ownership.json"
        if not archive.is_file():
            continue
        if archive.is_symlink() or (installation / "retirement.json").is_symlink():
            raise RuntimeError("Unexpected retirement link")
        record = json.loads(archive.read_text())
        link = json.loads((installation / "retirement.json").read_text())
        name = link["removal"]
        if Path(name).name != name or not name.startswith("moonraker-"):
            raise RuntimeError("Invalid retirement link")
        removal = root / name
        if removal == installation or removal not in committed or installation in classified or removal in classified:
            raise RuntimeError("Invalid retirement pair")
        if any(p.is_symlink() or (p / "COMMITTED").is_symlink() or (p / "PENDING").exists()
               or (p / "ROLLED_BACK").exists() for p in (installation, removal)):
            raise RuntimeError("Invalid retired journal state")
        if record["kind"] != "owned" or record["journal"] != installation.name or type(record["baseline"]) is not bool:
            raise RuntimeError("Invalid retired ownership")
        if record["manifest"] != digest((installation / "manifest.json").read_bytes()) or link["manifest"] != digest((removal / "manifest.json").read_bytes()):
            raise RuntimeError("Retired manifest changed")
        a, b = verify_backup(installation), verify_backup(removal)
        def mapping(records, reverse=False):
            result = {}
            for i, r in enumerate(records):
                name = r["path"]
                if name in result or name not in {str(p) for p in allowed_paths} or r["backup"] != str(i)+".original":
                    raise RuntimeError("Invalid retired record")
                pair = (r["candidate"], r["original"]) if reverse else (r["original"], r["candidate"])
                result[name] = (*pair, r["mode"], r["uid"], r["gid"])
            return result
        if not a or mapping(a) != mapping(b, True):
            raise RuntimeError("Retirement pair mismatch")
        classified.update((installation, removal))
    return committed - classified
