"""Core-only publication and rollback. Installed add-ons never move or get scanned."""
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import tempfile


def _digest(data):
    return hashlib.sha256(data).hexdigest()


def _read(core, path, mode, *, stamps=None):
    core.reject_symlink_components(path)
    core.secure_file(path, mode)
    info = os.lstat(path)
    if info.st_nlink != 1:
        raise RuntimeError("A core component has an unexpected link count.")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        stamp = core._registry_file_stamp(info)
        if core._registry_file_stamp(os.fstat(fd)) != stamp:
            raise RuntimeError("A core component changed before reading.")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            data = stream.read()
        if (core._registry_file_stamp(os.fstat(fd)) != stamp or
                core._registry_file_stamp(os.lstat(path)) != stamp):
            raise RuntimeError("A core component changed during reading.")
        if stamps is not None:
            stamps[path] = stamp
        return data
    finally:
        os.close(fd)


def _file_stamp(core, path, mode):
    """Revalidate the exact secure file identity without rereading its body."""
    core.reject_symlink_components(path)
    core.secure_file(path, mode)
    before = os.lstat(path)
    if before.st_nlink != 1:
        raise RuntimeError("A core component has an unexpected link count.")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        stamp = core._registry_file_stamp(before)
        if (core._registry_file_stamp(os.fstat(fd)) != stamp or
                core._registry_file_stamp(os.lstat(path)) != stamp):
            raise RuntimeError("A core component changed during verification.")
        return stamp
    finally:
        os.close(fd)


def _paths(core):
    return set(core.SOURCE_COMPONENTS.values())


def _references(core):
    return {os.path.join(d, n) for d, names in (
        (core.APPROVED_DIR, core.REFERENCE_FILES),
        (core.CANDIDATE_DIR, core.CANDIDATE_FILES)) for n in names}


def _entries(core, registry):
    feature = registry["features"][core.CORE_FEATURE_ID]
    entries = {item["path"]: item for item in feature["owned_paths"]}
    if len(entries) != len(feature["owned_paths"]):
        raise RuntimeError("Duplicate core ownership.")
    return entries


def _plan(core, install, before, after):
    for registry in (before, after):
        core.validate_registry_data(registry, install, verify_files=False)
    old, new = _entries(core, before), _entries(core, after)
    refs = _references(core)
    # Layout changes outside the mapped core paths require a migration. Never
    # infer ownership of an unknown file or replace approved reference data.
    if (set(old) - (_paths(core) | refs) or set(new) != _paths(core) | refs or
            not refs.issubset(old) or any(old[p] != new[p] for p in refs)):
        raise RuntimeError("The core layout or protected reference changed.")
    a, b = dict(before["features"]), dict(after["features"])
    old_core, new_core = a.pop(core.CORE_FEATURE_ID), b.pop(core.CORE_FEATURE_ID)
    if (a != b or set(old_core) != {"version", "transaction_state", "owned_paths"} or
            set(new_core) != set(old_core) or
            old_core["transaction_state"] != "committed" or
            new_core["transaction_state"] != "committed"):
        raise RuntimeError("A core update changed unrelated ownership.")
    changed = []
    for path in sorted(_paths(core)):
        if new[path]["mode"] != 0o700 or (path in old and old[path]["mode"] != 0o700):
            raise RuntimeError("The core component mode changed.")
        if path not in old or old[path] != new[path]:
            changed.append(path)
    # Install the bootstrap last. The retained recovery bundle is available
    # throughout the transaction, including before this entry point changes.
    changed.sort(key=lambda p: (p == "bin/stock-first-bootstrap.py", p))
    return old, new, changed


def _target(core, install, relative):
    path = os.path.join(install, *relative.split("/"))
    core.reject_symlink_components(os.path.dirname(path))
    core.secure_directory(os.path.dirname(path), exact_mode=0o700)
    return path


def verify_core(core, install, registry, *, evidence=None, capture_paths=(), recovery_paths=(),
                only_paths=None):
    """Read only positively registered core files, never the features tree."""
    core.secure_directory(install, exact_mode=0o700)
    mount = core._update_mount_identity(install) if evidence is not None else None
    if evidence is not None:
        if not evidence:
            evidence.update(mount=mount, files={})
        elif evidence["mount"] != mount:
            raise RuntimeError("The core verification mount changed.")
    entries = _entries(core, registry)
    refs = _references(core)
    if not refs.issubset(entries) or set(entries) - (_paths(core) | refs):
        raise RuntimeError("The installed core ownership layout is unsupported.")
    with core._OwnedTreeReader(install) as reader:
        for relative, entry in entries.items():
            if only_paths is not None and relative not in only_paths:
                continue
            prior = evidence["files"].get(relative) if evidence is not None else None
            capture = evidence is not None and relative in capture_paths and prior is None
            recovery = (evidence is not None and relative in recovery_paths and prior is None and
                        evidence.get("recovery_bytes_size", 0) < 16 * 1024 * 1024)
            limit = (min(2 * 1024 * 1024, 16 * 1024 * 1024 -
                         evidence.get("recovery_bytes_size", 0)) if recovery and not capture else None)
            stamp, data = reader.read(relative, entry["mode"], entry["sha256"],
                                      verified=prior, capture=capture or recovery,
                                      capture_limit=limit)
            if evidence is not None:
                evidence["files"][relative] = (entry["sha256"], stamp)
                if data is not None and capture:
                    evidence.setdefault("previous_bytes", {})[relative] = (
                        entry["sha256"], stamp, data)
                if data is not None and recovery:
                    evidence.setdefault("recovery_bytes", {})[relative] = (
                        entry["sha256"], stamp, data)
                    evidence["recovery_bytes_size"] = evidence.get("recovery_bytes_size", 0) + len(data)
    if evidence is not None and core._update_mount_identity(install) != mount:
        raise RuntimeError("The core verification mount changed.")
    return entries


def prepare(core, install, source, prior, source_digests, *, evidence=None):
    prior_entries = _entries(core, prior)
    capture = {target for relative, target in core.SOURCE_COMPONENTS.items()
               if target in prior_entries and
               prior_entries[target]["sha256"] != source_digests[relative]}
    incoming = {target: source_digests[relative]
                for relative, target in core.SOURCE_COMPONENTS.items()}
    recovery_paths = {path for path in set(core.RECOVERY_SUPPORT) | _references(core)
                      if path in prior_entries and
                      (path not in incoming or incoming[path] == prior_entries[path]["sha256"])}
    old = verify_core(core, install, prior, evidence=evidence, capture_paths=capture,
                      recovery_paths=recovery_paths)
    replacement = json.loads(json.dumps(prior))
    record = replacement["features"][core.CORE_FEATURE_ID]
    record["version"] = core.APP_VERSION
    entries = {p: dict(e) for p, e in old.items() if p in _references(core)}
    for source_rel, target in core.SOURCE_COMPONENTS.items():
        if target in entries:
            raise RuntimeError("A core component overlaps protected references.")
        entries[target] = {"path": target, "sha256": source_digests[source_rel],
                           "mode": 0o700, "uid": 0, "gid": 0}
    record["owned_paths"] = [entries[p] for p in sorted(entries)]
    old, new, changed = _plan(core, install, prior, replacement)
    return replacement, old, new, changed


def _snapshot_names(changed, old, new):
    files = {"registry.previous": (0o600, None), "registry.incoming": (0o600, None),
             "registry.publish": (0o600, None)}
    for index, path in enumerate(changed):
        if path in old:
            files["old-{:04d}".format(index)] = (old[path]["mode"], old[path]["sha256"])
        files["new-{:04d}".format(index)] = (new[path]["mode"], new[path]["sha256"])
    return files


def _load(core, udisk, install, *, snapshot_evidence=None, prepared_evidence=None):
    journal_path = os.path.join(udisk, core.CORE_UPDATE_JOURNAL)
    core.secure_file(journal_path, 0o600)
    journal = core.load_json_unique(journal_path)
    keys = {"schema", "stage", "root_inode", "mount", "prior_registry",
            "incoming_registry", "paths", "services", "recovery_store",
            "recovery_key", "build_fingerprint"}
    if (not isinstance(journal, dict) or set(journal) != keys or
            type(journal["schema"]) is not int or journal["schema"] != 4 or
            not isinstance(journal["stage"], str) or
            not re.fullmatch(r"\.stock-first-core-[a-z0-9_]+", journal["stage"]) or
            type(journal["root_inode"]) is not int or journal["root_inode"] <= 0 or
            not isinstance(journal["recovery_store"], str) or
            journal["recovery_store"] != core.RECOVERY_STORE or
            any(not isinstance(journal[k], str) or not core.SHA_RE.fullmatch(journal[k])
                for k in ("prior_registry", "incoming_registry", "recovery_key",
                          "build_fingerprint")) or
            not isinstance(journal["services"], list) or
            len(set(journal["services"])) != len(journal["services"]) or
            not set(journal["services"]).issubset(core.PROCD_FEATURE_RESOURCES)):
        raise RuntimeError("The core component journal is invalid.")
    if (core._update_tree_inode(install) != journal["root_inode"] or
            core._update_mount_identity(install) != journal["mount"]):
        raise RuntimeError("The core transaction mount or root changed.")
    stage = os.path.join(udisk, journal["stage"])
    core.reject_symlink_components(stage)
    core.secure_directory(stage, exact_mode=0o700)
    blobs = {}
    stamps = {}
    for name, key in (("registry.previous", "prior_registry"),
                      ("registry.incoming", "incoming_registry")):
        location = os.path.join(stage, name)
        if name == "registry.previous" and not os.path.lexists(location):
            location = os.path.join(install, core.REGISTRY_NAME)
        data = _read(core, location, 0o600, stamps=stamps)
        if _digest(data) != journal[key]:
            raise RuntimeError("A core registry snapshot changed.")
        blobs[name] = data
    before = json.loads(blobs["registry.previous"], object_pairs_hook=core._unique_json_object)
    after = json.loads(blobs["registry.incoming"], object_pairs_hook=core._unique_json_object)
    old, new, changed = _plan(core, install, before, after)
    incoming_hashes = {source: new[target]["sha256"]
                       for source, target in core.SOURCE_COMPONENTS.items()}
    if (changed != journal["paths"] or
            sorted(core._affected_core_services(before, incoming_hashes)) != journal["services"]):
        raise RuntimeError("The core journal does not match its registry snapshots.")
    allowed = _snapshot_names(changed, old, new)
    names = set(os.listdir(stage))
    if not names.issubset(allowed):
        raise RuntimeError("Unknown files exist in the core transaction.")
    for name in names:
        mode, digest = allowed[name]
        if name == "registry.publish":
            digest = journal["incoming_registry"]
        path = os.path.join(stage, name)
        prepared = (prepared_evidence or {}).get(path)
        if prepared is not None:
            # Only the live publisher can supply this evidence. It binds the
            # verified input bytes to the descriptor after the durable write.
            if (digest is None or prepared != (mode, digest, _file_stamp(core, path, mode))):
                raise RuntimeError("A core transaction snapshot changed.")
            stamps[path] = prepared[2]
        elif path in stamps:
            if _file_stamp(core, path, mode) != stamps[path]:
                raise RuntimeError("A core transaction snapshot changed.")
        else:
            data = _read(core, path, mode, stamps=stamps)
            if digest is not None and _digest(data) != digest:
                raise RuntimeError("A core transaction snapshot changed.")
        if snapshot_evidence is not None and digest is not None:
            snapshot_evidence[path] = (mode, digest, stamps[path])
    return journal_path, journal, stage, blobs, before, after, old, new, changed


def _observed(core, install, old, new, changed):
    observed = {}
    # Verify unchanged core entries too, but never visit optional feature paths.
    for path in sorted(set(old) | set(new)):
        target = _target(core, install, path)
        if not os.path.lexists(target):
            if path not in old and path in changed:
                observed[path] = None
                continue
            raise RuntimeError("An owned core component is missing.")
        entry = new.get(path) or old[path]
        digest = _digest(_read(core, target, entry["mode"]))
        possible = {e["sha256"] for e in (old.get(path), new.get(path)) if e}
        if digest not in possible:
            raise RuntimeError("A core component is outside the transaction.")
        observed[path] = digest
    return observed


def recover(core, udisk, install, *, checker=None, hook=None):
    """Restore the prior core from exact snapshots; repeatable after interruption."""
    journal_path, journal, stage, blobs, before, after, old, new, changed = _load(
        core, udisk, install)
    library = os.path.join(udisk, "stock-reference")
    bundle = core.retained_recovery_path(library, journal["recovery_key"])
    core.verify_retained_recovery(bundle, journal["recovery_key"], journal["build_fingerprint"])
    registry_path = os.path.join(install, core.REGISTRY_NAME)
    current = _read(core, registry_path, 0o600)
    if _digest(current) not in (journal["prior_registry"], journal["incoming_registry"]):
        raise RuntimeError("The core registry is outside the transaction.")
    if (_digest(current) == journal["incoming_registry"] and
            journal["incoming_registry"] != journal["prior_registry"] and
            os.path.lexists(os.path.join(stage, "registry.publish"))):
        raise RuntimeError("The incoming registry was not published by this transaction.")
    observed = _observed(core, install, old, new, changed)
    for i, path in enumerate(changed):
        prepared = os.path.lexists(os.path.join(stage, "new-{:04d}".format(i)))
        if (prepared and path in old and observed[path] != old[path]["sha256"]):
            raise RuntimeError("An unowned core change appeared during the transaction.")
        # A new destination belongs to this transaction only after its
        # prepared file was renamed out of the private stage. Equal bytes
        # alone cannot establish ownership of a previously absent path.
        if (path not in old and observed[path] is not None and
                prepared):
            raise RuntimeError("An unowned core destination appeared during the transaction.")
        if path in old and observed[path] != old[path]["sha256"]:
            backup = os.path.join(stage, "old-{:04d}".format(i))
            if _digest(_read(core, backup, old[path]["mode"])) != old[path]["sha256"]:
                raise RuntimeError("A required core rollback snapshot is missing.")
    services = set(journal["services"])
    if services:
        # Only the exact registered affected services are stopped. The same
        # journal authorizes preserving the Fluidd route across the stop.
        core.manage_registered_addon_services(
            before, "stop", install_root=install, feature_ids=services,
            preserve_fluidd_route=("fluidd" in services and
                isinstance(before["features"]["fluidd"].get("presentation"), dict)),
            verified_registry=after if _digest(current) == journal["incoming_registry"] else before,
            verified_mount_identity=journal["mount"])
    for i, path in enumerate(changed):
        target = _target(core, install, path)
        if path in old and observed[path] == old[path]["sha256"]:
            continue
        if path in old:
            backup = os.path.join(stage, "old-{:04d}".format(i))
            # Keep snapshots immutable across repeated recovery attempts.
            _move_snapshot(core, backup, target, old[path]["mode"], old[path]["sha256"])
        elif os.path.lexists(target):
            os.unlink(target)
            core._sync_directory(os.path.dirname(target))
        if hook:
            hook("component-restored")
    if _digest(current) != journal["prior_registry"]:
        _move_snapshot(core, os.path.join(stage, "registry.previous"), registry_path,
                       0o600, journal["prior_registry"])
        if hook:
            hook("registry-restored")
    verify_core(core, install, before)
    if (checker(install) if checker else core.run_checker(install, print_output=False)) != 0:
        raise RuntimeError("Native integrity could not be verified after core rollback.")
    # Older supervisors reject any pending core journal. The previous core,
    # registry and native state are now durable and verified; release the
    # journal before starting them, as in the legacy recovery path. Retain the
    # stage if service verification fails or the process is interrupted.
    core._clear_core_update_journal(journal_path)
    if services:
        core.manage_registered_addon_services(
            before, "start", install_root=install, feature_ids=services,
            verified_registry=before,
            verified_mount_identity=journal["mount"])
    # Preserve the exact transaction directory as recovery evidence if cleanup
    # is interrupted; only remove a fully verified, transaction-owned stage.
    shutil.rmtree(stage)
    core._sync_directory(udisk)
    return True


def _move_snapshot(core, source, target, mode, digest, *, evidence=None, sync_directories=None):
    previous = evidence.get(source) if evidence is not None else None
    if previous is not None:
        if previous != (mode, digest, _file_stamp(core, source, mode)):
            raise RuntimeError("A core publication snapshot changed.")
    elif _digest(_read(core, source, mode)) != digest:
        raise RuntimeError("A core publication snapshot changed.")
    os.replace(source, target)
    directories = {os.path.dirname(target), os.path.dirname(source)}
    if sync_directories is None:
        for directory in sorted(directories):
            core._sync_directory(directory)
    else:
        sync_directories.update(directories)


def publish(core, udisk, install, source, prior, replacement, old, new, changed,
            services, post_verify, *, commit=None, hook=None, recovery_key, build_fingerprint,
            core_evidence=None, staged_evidence=None, compiled_bootstrap_sha256=None,
            source_paths=None, verification_paths=None):
    """Publish changed core files only, with durable independent rollback."""
    for path in changed:
        if path not in old and os.path.lexists(_target(core, install, path)):
            raise RuntimeError("An unowned core destination already exists.")
    stage = tempfile.mkdtemp(prefix=".stock-first-core-", dir=udisk)
    os.chown(stage, 0, 0)
    os.chmod(stage, 0o700)
    journal_path = os.path.join(udisk, core.CORE_UPDATE_JOURNAL)
    journal_written = False
    try:
        registry_path = os.path.join(install, core.REGISTRY_NAME)
        previous_bytes = _read(core, registry_path, 0o600)
        if json.loads(previous_bytes, object_pairs_hook=core._unique_json_object) != prior:
            raise RuntimeError("The core registry changed before staging.")
        incoming_bytes = core.canonical(replacement)
        core.write_exclusive(os.path.join(stage, "registry.previous"), previous_bytes)
        core.write_exclusive(os.path.join(stage, "registry.incoming"), incoming_bytes)
        core.write_exclusive(os.path.join(stage, "registry.publish"), incoming_bytes)
        sources = {v: k for k, v in core.SOURCE_COMPONENTS.items()}
        prepared = {}
        def stage_snapshot(name, data, mode, digest):
            destination = os.path.join(stage, name)
            stamp = core.write_exclusive(destination, data, mode, capture_identity=True)
            prepared[destination] = (mode, digest, stamp)
        for i, path in enumerate(changed):
            if path in old:
                target = _target(core, install, path)
                previous = (core_evidence or {}).get("previous_bytes", {}).pop(path, None)
                if previous is not None:
                    digest, stamp, data = previous
                    if digest != old[path]["sha256"] or _file_stamp(core, target, old[path]["mode"]) != stamp:
                        raise RuntimeError("An owned core component changed before staging.")
                else:
                    data = _read(core, target, old[path]["mode"])
                    if _digest(data) != old[path]["sha256"]:
                        raise RuntimeError("An owned core component changed before staging.")
                stage_snapshot("old-{:04d}".format(i), data, old[path]["mode"],
                               old[path]["sha256"])
            src = (source_paths[path] if source_paths is not None else
                   os.path.join(source, *sources[path].split("/")))
            data = core._verified_staged_bytes(src, new[path]["sha256"], staged_evidence)
            if data is None:
                data = _read(core, src, stat.S_IMODE(os.lstat(src).st_mode))
                if _digest(data) != new[path]["sha256"]:
                    raise RuntimeError("The incoming core component changed.")
            if (path == "bin/stock-first-bootstrap.py" and
                    compiled_bootstrap_sha256 == new[path]["sha256"]):
                # The exact bootstrap bytes were already compiled while validating
                # recovery metadata. The digest above binds that result here.
                pass
            elif path.endswith(".py"):
                compile(data, path, "exec", dont_inherit=True)
            elif path.endswith(".sh"):
                result = subprocess.run(["/bin/sh", "-n"], input=data,
                                        stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                if result.returncode:
                    raise RuntimeError("An incoming shell component failed syntax validation.")
            stage_snapshot("new-{:04d}".format(i), data, new[path]["mode"],
                           new[path]["sha256"])
        core._sync_directory(stage)
        core._sync_directory(udisk)
        journal = {"schema": 4, "stage": os.path.basename(stage),
                   "root_inode": core._update_tree_inode(install),
                   "mount": core._update_mount_identity(install),
                   "prior_registry": _digest(previous_bytes),
                   "incoming_registry": _digest(incoming_bytes),
                   "paths": changed, "services": sorted(services),
                   "recovery_store": core.RECOVERY_STORE, "recovery_key": recovery_key,
                   "build_fingerprint": build_fingerprint}
        core.write_exclusive(journal_path, core.canonical(journal))
        journal_written = True
        core._sync_directory(udisk)
        if hook:
            hook("journal-published")
        # Validate all snapshots before the first mutation.
        snapshots = {}
        _load(core, udisk, install, snapshot_evidence=snapshots,
              prepared_evidence=prepared)
        if services:
            core.manage_registered_addon_services(
                prior, "stop", install_root=install, feature_ids=services,
                preserve_fluidd_route=("fluidd" in services and
                    isinstance(prior["features"]["fluidd"].get("presentation"), dict)),
                verified_registry=prior, verified_mount_identity=journal["mount"])
        directories = set()
        for i, path in enumerate(changed):
            target = _target(core, install, path)
            if path in old:
                previous = (core_evidence or {}).get("files", {}).get(path)
                if previous is not None:
                    if previous != (old[path]["sha256"],
                                    _file_stamp(core, target, old[path]["mode"])):
                        raise RuntimeError("A core component changed before publication.")
                elif _digest(_read(core, target, old[path]["mode"])) != old[path]["sha256"]:
                    raise RuntimeError("A core component changed before publication.")
            elif os.path.lexists(target):
                raise RuntimeError("An unowned core destination already exists.")
            _move_snapshot(core, os.path.join(stage, "new-{:04d}".format(i)),
                           target, new[path]["mode"], new[path]["sha256"], evidence=snapshots,
                           sync_directories=directories)
            if hook:
                hook("component-published")
        # The durable journal and old snapshots already exist. Persist every
        # affected directory before publishing the registry as the commit point.
        for directory in sorted(directories):
            core._sync_directory(directory)
        _move_snapshot(core, os.path.join(stage, "registry.publish"), registry_path,
                       0o600, journal["incoming_registry"], evidence=snapshots)
        if hook:
            hook("registry-published")
        verify_core(core, install, replacement, evidence=core_evidence,
                    only_paths=verification_paths)
        if not post_verify(replacement, journal["mount"]):
            raise RuntimeError("The updated core failed its native verification.")
        if services:
            core.manage_registered_addon_services(
                replacement, "start", install_root=install, feature_ids=services,
                allow_pending_core_update=True, verified_registry=replacement,
                verified_mount_identity=journal["mount"])
        if commit is not None and not commit():
            raise RuntimeError("The core update could not be recorded.")
        core._clear_core_update_journal(journal_path)
        journal_written = False
    except BaseException:
        if journal_written:
            recover(core, udisk, install)
        raise
    finally:
        if not os.path.lexists(journal_path) and os.path.isdir(stage):
            shutil.rmtree(stage)
            core._sync_directory(udisk)
