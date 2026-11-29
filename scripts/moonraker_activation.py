"""Fresh activation orchestration with injected service checks for testing."""
from moonraker_journal import prepare_backup, verify_backup, finish_backup, mark_rolled_back, check_file, digest
from moonraker_transaction import atomic_replace, snapshot, file_stamp
from moonraker_recovery import recover_pending

def activate(root, changes, preflight, restart, verify, restore_service, intent=None, sources=None):
    snapshots = {path: snapshot(path) for path, _ in changes}
    if sources is not None and any(file_stamp(st) != file_stamp(sources[path])
                                   for path, (_, st) in snapshots.items()):
        raise RuntimeError("Source changed after planning")
    changes = [(p, data) for p, data in changes if snapshots[p][0] != data]
    preflight()
    if not changes:
        verify()
        return None
    journal = prepare_backup(root, changes, intent, {p: st for p, (_, st) in snapshots.items()})
    records = verify_backup(journal)
    attempted = False
    restart_attempted = False
    try:
        preflight()
        if [(r["path"], r["candidate"]) for r in records] != [(str(p), digest(data)) for p, data in changes]:
            raise RuntimeError("Transaction manifest does not match the activation plan")
        for record in records:
            check_file(record, "original")
        for (path, candidate), record in zip(changes, records):
            current = check_file(record, "original")
            attempted = True
            atomic_replace(path, candidate, expected=current)
        for record in records:
            check_file(record, "candidate")
        restart_attempted = True
        restart()
        verify()
        for record in records:
            check_file(record, "candidate")
        finish_backup(journal, records)
    except Exception:
        if (journal / "PENDING").exists() and attempted:
            recover_pending(journal, [p for p, _ in changes],
                            restore_service if restart_attempted else preflight, records)
        elif (journal / "PENDING").exists():
            mark_rolled_back(journal)
        raise
    return journal
