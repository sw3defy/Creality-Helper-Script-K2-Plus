"""Plan restoration of explicitly selected installer-owned changes."""
import stat
from pathlib import Path
from moonraker_journal import verify_backup, digest, valid_marker
from moonraker_transaction import snapshot

def restoration_plan(journal, allowed_paths):
    journal = Path(journal)
    if not valid_marker(journal / "COMMITTED") or (journal / "PENDING").exists():
        raise RuntimeError("Expected committed installation journal")
    records = verify_backup(journal)
    allowed = {str(p) for p in allowed_paths}
    seen = set()
    changes = []
    for i, record in enumerate(records):
        name = record["path"]
        if name not in allowed or name in seen or record["backup"] != str(i) + ".original":
            raise RuntimeError("Unexpected journal record")
        seen.add(name)
        path = Path(name)
        data, st = snapshot(path)
        if (stat.S_IMODE(st.st_mode), st.st_uid, st.st_gid) != (record["mode"], record["uid"], record["gid"]):
            raise RuntimeError("File metadata changed")
        if digest(data) != record["candidate"]:
            raise RuntimeError("Installed file changed")
        original, _ = snapshot(journal / record["backup"])
        if digest(original) != record["original"]:
            raise RuntimeError("Backup changed")
        changes.append((path, original))
    if not changes:
        raise RuntimeError("Empty ownership journal")
    return changes

def restore_owned(root, journal, allowed_paths, preflight, restart, verify, recover, intent=None):
    from moonraker_activation import activate
    from moonraker_journal import check_file
    sources = {Path(record["path"]): check_file(record, "candidate")
               for record in verify_backup(journal) if record["path"] in {str(path) for path in allowed_paths}}
    changes = restoration_plan(journal, allowed_paths)
    def check():
        preflight()
        if restoration_plan(journal, allowed_paths) != changes:
            raise RuntimeError("Restoration plan changed")
    return activate(root, changes, check, restart, verify, recover, intent, sources)

def dependency_guard(registry, api):
    from moonraker_lifecycle import registry_bytes
    installed = registry_bytes(registry).splitlines()
    for dependency, label in ((b"kamp", "KAMP"), (b"moonraker_timelapse", "Moonraker Timelapse")):
        if dependency in installed:
            raise RuntimeError("Remove " + label + " first")
    active_dependency_guard(api)

def active_dependency_guard(api):
    info = api("/server/info")
    config = api("/server/config")["config"]
    settings = api("/printer/objects/query?configfile")["status"]["configfile"]["settings"]
    names = [name.lower() for name in settings]
    if ("timelapse" in info["components"] or "timelapse" in config
            or any("timelapse" in name for name in names)):
        raise RuntimeError("Remove active Moonraker Timelapse first")
    if any(any(token in name for token in ("kamp", "adaptive_mesh", "line_purge", "voron_purge", "smart_park")) for name in names):
        raise RuntimeError("Remove active KAMP or adaptive macros first")
    return True
