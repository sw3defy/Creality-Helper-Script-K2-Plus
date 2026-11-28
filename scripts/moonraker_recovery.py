"""Recover a pending transaction only when all files have known fingerprints."""
import stat
from pathlib import Path
from moonraker_journal import verify_backup, digest, mark_rolled_back, check_file, valid_marker
from moonraker_transaction import atomic_replace, snapshot, sync_directory

def inspect_pending(journal, allowed_paths, expected=None):
    """Validate rollback inputs and classify current files without changing them."""
    journal = Path(journal)
    if (not valid_marker(journal / "PENDING")
            or any((journal / state).exists() or (journal / state).is_symlink()
                   for state in ("COMMITTED", "ROLLED_BACK"))):
        raise RuntimeError("Not a pending transaction")
    records = verify_backup(journal)
    if expected is not None and records != expected:
        raise RuntimeError("Manifest changed before rollback. Preserve the journal for review.")
    allowed = {str(Path(p)) for p in allowed_paths}
    if len(records) != len(allowed) or {r["path"] for r in records} != allowed:
        raise RuntimeError("Unexpected recovery paths")
    candidate_count = 0
    for r in records:
        p = Path(r["path"])
        data, s = snapshot(p)
        if (stat.S_IMODE(s.st_mode), s.st_uid, s.st_gid) != (r["mode"], r["uid"], r["gid"]):
            raise RuntimeError("Unexpected file metadata")
        actual = digest(data)
        if actual not in (r["original"], r["candidate"]):
            raise RuntimeError("Independent modification: " + str(p))
        candidate_count += actual == r["candidate"]
    return records, candidate_count


def recover_pending(journal, allowed_paths, verify, expected=None):
    journal = Path(journal)
    records, _ = inspect_pending(journal, allowed_paths, expected)
    for r in reversed(records):
        p = Path(r["path"])
        data, current_st = snapshot(p)
        current = digest(data)
        if current == r["original"]:
            continue
        if current != r["candidate"]:
            raise RuntimeError("Concurrent modification")
        original, _ = snapshot(journal / r["backup"])
        if digest(original) != r["original"]:
            raise RuntimeError("Backup changed during recovery")
        check_file(r, "candidate")
        atomic_replace(p, original, expected=current_st)
    for r in records:
        check_file(r, "original")
    failures = []
    for parent in sorted({Path(r["path"]).parent for r in records}):
        try:
            sync_directory(parent)
        except OSError as error:
            failures.append(f"{parent}: {error}")
    if failures:
        raise RuntimeError("Could not sync restored file directories: " + ", ".join(failures))
    verify()
    for r in records:
        check_file(r, "original")
    mark_rolled_back(journal)
