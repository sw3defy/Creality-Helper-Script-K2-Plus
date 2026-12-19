#!/usr/bin/env python3
"""Private, device-specific Stock Reference Library primitives.

This module intentionally has no printer-side CLI. Callers must supply already
verified source roots and a firmware identity; tests use synthetic trees.
"""

import datetime
import hashlib
import json
import os
import re
import shutil
import stat
import tempfile

try:
    import fcntl
except ImportError:  # pragma: no cover - only used on native Linux targets
    fcntl = None

LIBRARY_NAME = "stock-reference"
SCHEMA = 1
EXCLUDED_PREFIXES = ("proc/", "sys/", "dev/", "run/", "tmp/", "var/tmp/")
DATABASE_SUFFIXES = (".db", ".sqlite", ".sqlite3", ".lmdb")
ROM_EXCLUSION_ALLOWLIST = frozenset(("mnt/UDISK",))
WORKING_VOLATILE_FILE_ALLOWLIST = frozenset((
    "mnt/UDISK/creality/userdata/box/material_box_info.json",
    "mnt/UDISK/creality/userdata/box/tn_data.json",
    "mnt/UDISK/creality/gui/config/upload_data_offset.json",
))
HISTORY_EVENTS = frozenset(("stock_capture", "firmware_change", "integrity_verification",
                           "core_install", "core_update", "feature_install",
                           "feature_update", "feature_removal", "operation_failure",
                           "feature_activation", "feature_disable", "feature_recovery",
                           "recovery", "complete_uninstall", "reference_reuse",
                           "detected_difference", "result"))


class ReferenceError(RuntimeError):
    pass


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True).encode("utf-8")


def _digest(data):
    return hashlib.sha256(data).hexdigest()


def identity_key(identity):
    if not isinstance(identity, dict) or not identity:
        raise ReferenceError("A verified firmware identity is required.")
    return _digest(_canonical(identity))


def _safe_relative(value):
    if not isinstance(value, str) or not value or "\x00" in value:
        raise ReferenceError("Invalid reference path.")
    normalized = value.replace("\\", "/")
    parts = normalized.split("/")
    if normalized.startswith("/") or any(p in ("", ".", "..") for p in parts):
        raise ReferenceError("Reference paths must be normalized relative paths.")
    if any(normalized == p.rstrip("/") or normalized.startswith(p)
           for p in EXCLUDED_PREFIXES):
        raise ReferenceError("Virtual and temporary paths cannot be captured.")
    if normalized == "mnt/UDISK" or normalized.startswith("mnt/UDISK/") and normalized.count("/") < 3:
        raise ReferenceError("The UDISK root cannot be copied recursively.")
    return normalized


def _validated_rom_exclusions(excluded_paths):
    normalized = []
    for path in excluded_paths:
        value = path.replace("\\", "/") if isinstance(path, str) else None
        if value not in ROM_EXCLUSION_ALLOWLIST:
            raise ReferenceError("ROM exclusion is not in the reviewed allowlist.")
        normalized.append(value)
    return frozenset(normalized)


def _is_excluded(logical, excluded_paths):
    return any(logical == path or logical.startswith(path + "/")
               for path in excluded_paths)


def _mount_table():
    entries = []
    try:
        with open("/proc/self/mountinfo", encoding="utf-8") as stream:
            for line in stream:
                fields = line.split()
                if len(fields) < 6 or not fields[4].startswith("/"):
                    raise ReferenceError("The filesystem mount table is malformed.")
                mountpoint = re.sub(
                    r"\\([0-7]{3})",
                    lambda match: chr(int(match.group(1), 8)), fields[4])
                entries.append((os.path.normpath(mountpoint), fields[0]))
    except (OSError, UnicodeError) as error:
        raise ReferenceError("The filesystem mount table is unavailable.") from error
    if not entries:
        raise ReferenceError("The filesystem mount table is empty.")
    return tuple(entries)


def _mount_id(path, entries=None):
    absolute = os.path.abspath(path)
    entries = entries if entries is not None else _mount_table()
    matches = [(len(mountpoint), mount_id) for mountpoint, mount_id in entries
               if (absolute == mountpoint or
                   absolute.startswith(mountpoint.rstrip(os.sep) + os.sep) or
                   mountpoint == os.sep)]
    if not matches:
        raise ReferenceError("A source path is not covered by the filesystem mount table.")
    return max(matches)[1]


def _walk(source_root, selected_paths, excluded_paths=(), socket_exclusions=None):
    root = os.path.abspath(source_root)
    if os.path.islink(root) or not os.path.isdir(root):
        raise ReferenceError("Source root must be a real directory.")
    excluded_paths = _validated_rom_exclusions(excluded_paths)
    mount_entries = _mount_table()
    found = {}
    for selected in selected_paths:
        if isinstance(selected, str) and _is_excluded(
                selected.replace("\\", "/"), excluded_paths):
            continue
        rel = _safe_relative(selected)
        source = os.path.join(root, *rel.split("/"))
        current = root
        components = rel.split("/")
        for component in components[:-1]:
            current = os.path.join(current, component)
            if os.path.islink(current):
                raise ReferenceError("A source path component is a symbolic link: " + rel)
            if os.path.isdir(current):
                logical_parent = os.path.relpath(current, root).replace(os.sep, "/")
                found[logical_parent] = current
        if not os.path.lexists(source):
            continue
        if os.path.islink(source):
            found[rel] = source
            continue
        if os.path.isfile(source):
            found[rel] = source
            continue
        if not os.path.isdir(source):
            raise ReferenceError("Unsupported source object: " + rel)
        selected_mount = _mount_id(source, mount_entries)
        found[rel] = source
        for current, dirs, files in os.walk(source, topdown=True, followlinks=False):
            dirs.sort()
            files.sort()
            for name in list(dirs):
                path = os.path.join(current, name)
                logical = os.path.relpath(path, root).replace(os.sep, "/")
                if _is_excluded(logical, excluded_paths):
                    dirs.remove(name)
                    continue
                _safe_relative(logical)
                if _mount_id(path, mount_entries) != selected_mount:
                    raise ReferenceError("Unexpected mount boundary below selected root: " + logical)
                if os.path.islink(path):
                    found[logical] = path
                    dirs.remove(name)
                else:
                    found[logical] = path
            for name in files:
                path = os.path.join(current, name)
                logical = os.path.relpath(path, root).replace(os.sep, "/")
                if _is_excluded(logical, excluded_paths):
                    continue
                _safe_relative(logical)
                if _mount_id(path, mount_entries) != selected_mount:
                    raise ReferenceError("Unexpected mount boundary below selected root: " + logical)
                if stat.S_ISSOCK(os.lstat(path).st_mode) and socket_exclusions is not None:
                    socket_exclusions.add(logical)
                    continue
                found[logical] = path
    return root, found


def _entry(source, destination, logical, consistent_database_backup=None,
           hardlinks=None):
    info = os.lstat(source)
    mode = stat.S_IMODE(info.st_mode)
    common = {"gid": info.st_gid, "mode": mode, "path": logical,
              "uid": info.st_uid}
    if stat.S_ISLNK(info.st_mode):
        target = os.readlink(source)
        os.symlink(target, destination)
        return dict(common, kind="symlink", target=target)
    if stat.S_ISDIR(info.st_mode):
        os.mkdir(destination, mode or 0o700)
        os.chmod(destination, mode)
        return dict(common, kind="directory")
    if not stat.S_ISREG(info.st_mode):
        raise ReferenceError("Special files cannot be captured: " + logical)
    lower = logical.lower()
    if lower.endswith(DATABASE_SUFFIXES):
        if (consistent_database_backup is None or
                consistent_database_backup is _lmdb_consistent_archive):
            raise ReferenceError("Database requires a verified consistent backup method: " + logical)
        source = consistent_database_backup(source, logical, destination)
        if not os.path.isfile(source) or os.path.islink(source):
            raise ReferenceError("Database backup method did not produce a regular file.")
    source_info = os.stat(source, follow_symlinks=False)
    group = (source_info.st_dev, source_info.st_ino)
    if hardlinks is not None and group in hardlinks:
        first_logical, first_destination = hardlinks[group]
        os.link(first_destination, destination)
        return dict(common, kind="hardlink", target=first_logical,
                    size=os.path.getsize(destination), sha256=_file_hash(destination))
    source_digest = _file_hash(source)
    source_size = os.path.getsize(source)
    with open(source, "rb") as src, open(destination, "xb") as dst:
        shutil.copyfileobj(src, dst, 1024 * 1024)
        dst.flush()
        os.fsync(dst.fileno())
    if source_size != os.path.getsize(source) or source_digest != _file_hash(source):
        raise ReferenceError("Source changed while the reference was being captured: " + logical)
    if source_size != os.path.getsize(destination) or source_digest != _file_hash(destination):
        raise ReferenceError("Source-to-copy verification failed: " + logical)
    os.chmod(destination, mode)
    if hardlinks is not None and source_info.st_nlink > 1:
        hardlinks[group] = (logical, destination)
    return dict(common, kind="file", size=os.path.getsize(destination),
                sha256=_file_hash(destination),
                source_link_count=source_info.st_nlink)


def _file_hash(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _estimate(files):
    return sum(os.lstat(path).st_size for path in files.values()
               if stat.S_ISREG(os.lstat(path).st_mode))


def _socket_parent_directories(socket_paths):
    return {os.path.dirname(path).replace(os.sep, "/") for path in socket_paths
            if os.path.dirname(path)}


def _source_state(root, entries, volatile_directory_metadata=()):
    """Fingerprint selected membership and metadata before/after publication."""
    volatile_directory_metadata = set(volatile_directory_metadata)
    state = {}
    for logical, path in sorted(entries.items()):
        info = os.lstat(path)
        kind = ("symlink" if stat.S_ISLNK(info.st_mode) else
                "directory" if stat.S_ISDIR(info.st_mode) else
                "file" if stat.S_ISREG(info.st_mode) else "special")
        volatile_directory = (kind == "directory" and
                              logical in volatile_directory_metadata)
        item = (kind, info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode),
                None if volatile_directory else info.st_size,
                None if volatile_directory else getattr(
                    info, "st_mtime_ns", int(info.st_mtime * 1e9)))
        if kind == "symlink":
            item += (os.readlink(path),)
        elif kind == "file":
            item += (_file_hash(path),)
        state[logical] = item
    return state


def _is_working_volatile_file(path):
    if path in WORKING_VOLATILE_FILE_ALLOWLIST:
        return True
    return bool(re.fullmatch(
        r"mnt/UDISK/creality/gui/config/pipe-[0-9]{8}\.json", path))


def _validated_working_volatile_changes(before, after):
    changed = {path for path in set(before) | set(after)
               if before.get(path) != after.get(path)}
    for path in changed:
        previous = before.get(path)
        current = after.get(path)
        if (not _is_working_volatile_file(path) or previous is None or
                current is None or previous[:4] != current[:4]):
            raise ReferenceError("Selected source paths changed during reference capture.")
    return sorted(changed)


def _copy_tree(source_root, entries, destination, database_backup=None):
    os.mkdir(destination, 0o700)
    records = []
    hardlinks = {}
    for logical, source in sorted(entries.items()):
        target = os.path.join(destination, *logical.split("/"))
        parent = os.path.dirname(target)
        os.makedirs(parent, mode=0o700, exist_ok=True)
        current = destination
        for part in logical.split("/")[:-1]:
            current = os.path.join(current, part)
            if os.path.islink(current):
                raise ReferenceError("Staging path contains a symlink.")
            os.makedirs(current, mode=0o700, exist_ok=True)
        record = _entry(source, target, logical, database_backup, hardlinks)
        records.append(record)
    return records


def _verify_tree(root, records):
    if os.path.islink(root) or not os.path.isdir(root):
        raise ReferenceError("Reference content root is missing or unsafe.")
    root_info = os.stat(root)
    if stat.S_IMODE(root_info.st_mode) != 0o700:
        raise ReferenceError("Reference content root permissions are not private.")
    expected = {item["path"] for item in records}
    actual = set()
    for current, dirs, files in os.walk(root, topdown=True, followlinks=False):
        for name in list(dirs):
            path = os.path.join(current, name)
            logical = os.path.relpath(path, root).replace(os.sep, "/")
            actual.add(logical)
            if os.path.islink(path):
                dirs.remove(name)
        for name in files:
            actual.add(os.path.relpath(os.path.join(current, name), root).replace(os.sep, "/"))
    if actual != expected:
        raise ReferenceError("Reference contains missing or unrecorded paths: missing={} extra={}".format(
            sorted(expected - actual)[:5], sorted(actual - expected)[:5]))
    for record in records:
        path = os.path.join(root, *record["path"].split("/"))
        info = os.lstat(path)
        if (info.st_uid != root_info.st_uid or info.st_gid != root_info.st_gid):
            raise ReferenceError("Reference content ownership differs from its private root.")
        parent = root
        for component in record["path"].split("/")[:-1]:
            parent = os.path.join(parent, component)
            if os.path.islink(parent):
                raise ReferenceError("Reference path traverses a symbolic link.")
        if record["kind"] in ("file", "database_archive"):
            if not os.path.isfile(path) or os.path.islink(path):
                raise ReferenceError("Captured file is missing or changed type.")
            if stat.S_IMODE(os.stat(path).st_mode) != record["mode"]:
                raise ReferenceError("Captured file permissions differ from the source record.")
            if os.path.getsize(path) != record["size"] or _file_hash(path) != record["sha256"]:
                raise ReferenceError("Captured file failed source-copy verification.")
        elif record["kind"] == "symlink":
            if not os.path.islink(path) or os.readlink(path) != record["target"]:
                raise ReferenceError("Captured symbolic link differs from source.")
        elif record["kind"] == "directory":
            if not stat.S_ISDIR(info.st_mode):
                raise ReferenceError("Captured directory is missing or changed type.")
            if stat.S_IMODE(info.st_mode) != record["mode"]:
                raise ReferenceError("Captured directory permissions differ from the source record.")
        elif record["kind"] == "hardlink":
            target = os.path.join(root, *record["target"].split("/"))
            target_info = os.stat(target, follow_symlinks=False)
            if (not stat.S_ISREG(info.st_mode) or info.st_dev != target_info.st_dev or
                    info.st_ino != target_info.st_ino or
                    stat.S_IMODE(info.st_mode) != record["mode"] or
                    os.path.getsize(path) != record["size"] or
                    _file_hash(path) != record["sha256"]):
                raise ReferenceError("Captured hard-link relationship failed verification.")


def _rom_working_differences(rom_records, working_records, working_paths):
    """Record scoped ROM/active differences without attributing their cause."""
    rom = {item["path"]: item for item in rom_records}
    working = {item["path"]: item for item in working_records}
    selected = tuple(_safe_relative(path) for path in working_paths
                     if not _safe_relative(path).startswith("mnt/UDISK/"))
    paths = sorted(path for path in set(rom) | set(working)
                   if any(path == root or path.startswith(root + "/") for root in selected))
    differences = []
    for path in paths:
        before = rom.get(path)
        after = working.get(path)
        if before is None:
            kind = "active_only"
        elif after is None:
            kind = "rom_only"
        elif before["kind"] != after["kind"]:
            kind = "type_changed"
        elif before["kind"] == "file" and (
                before.get("sha256") != after.get("sha256") or
                before.get("size") != after.get("size")):
            kind = "content_changed"
        elif before["kind"] == "symlink" and before.get("target") != after.get("target"):
            kind = "symlink_target_changed"
        elif any(before.get(key) != after.get(key) for key in ("mode", "uid", "gid")):
            kind = "metadata_changed"
        else:
            continue
        differences.append({"difference": kind, "path": path})
    return differences


def validate_reference(reference_path):
    if os.path.islink(reference_path) or not os.path.isdir(reference_path):
        raise ReferenceError("Reference root is missing or unsafe.")
    reference_info = os.stat(reference_path)
    library_info = os.stat(os.path.dirname(os.path.abspath(reference_path)))
    if (stat.S_IMODE(reference_info.st_mode) != 0o700 or
            reference_info.st_uid != library_info.st_uid or
            reference_info.st_gid != library_info.st_gid):
        raise ReferenceError("Reference root permissions are not private.")
    if set(os.listdir(reference_path)) != {"manifest.json", "original-rom", "working-snapshot"}:
        raise ReferenceError("Reference root contains missing or unrecorded paths.")
    manifest_path = os.path.join(reference_path, "manifest.json")
    if os.path.islink(reference_path) or os.path.islink(manifest_path):
        raise ReferenceError("Reference paths cannot be symbolic links.")
    with open(manifest_path, "rb") as stream:
        raw = stream.read()
    manifest = json.loads(raw.decode("utf-8"))
    if manifest.get("schema") != SCHEMA or manifest.get("state") != "committed":
        raise ReferenceError("Reference manifest is incomplete or unsupported.")
    manifest_info = os.stat(manifest_path)
    if (stat.S_IMODE(manifest_info.st_mode) != 0o600 or
            manifest_info.st_uid != reference_info.st_uid or
            manifest_info.st_gid != reference_info.st_gid or
            manifest.get("firmware_identity_sha256") != os.path.basename(reference_path)):
        raise ReferenceError("Reference manifest identity or permissions are invalid.")
    _verify_tree(os.path.join(reference_path, "original-rom"), manifest["rom_entries"])
    _verify_tree(os.path.join(reference_path, "working-snapshot"), manifest["working_entries"])
    if manifest.get("manifest_sha256") != _digest(_canonical(
            {k: v for k, v in manifest.items() if k != "manifest_sha256"})):
        raise ReferenceError("Reference manifest integrity check failed.")
    return manifest


def validate_reference_manifest(reference_path, cache=None, mount_identity=None):
    """Validate the immutable reference identity/manifest without rehashing its trees.

    This is for routine operations that have already verified the retained recovery
    bundle and need to bind a component to the approved reference identity. Explicit
    integrity audits and recovery must continue to call validate_reference().
    """
    reference_path = os.path.abspath(reference_path)
    try:
        root_info = os.lstat(reference_path)
        library_info = os.lstat(os.path.dirname(reference_path))
        if (not stat.S_ISDIR(root_info.st_mode) or stat.S_ISLNK(root_info.st_mode) or
                not stat.S_ISDIR(library_info.st_mode) or
                stat.S_ISLNK(library_info.st_mode) or
                stat.S_IMODE(library_info.st_mode) != 0o700 or
                stat.S_IMODE(root_info.st_mode) != 0o700 or
                root_info.st_uid != library_info.st_uid or
                root_info.st_gid != library_info.st_gid or
                set(os.listdir(reference_path)) != {
                    "manifest.json", "original-rom", "working-snapshot"}):
            raise ReferenceError("Reference root metadata is invalid.")
        for name in ("original-rom", "working-snapshot"):
            child = os.path.join(reference_path, name)
            info = os.lstat(child)
            if (not stat.S_ISDIR(info.st_mode) or stat.S_ISLNK(info.st_mode) or
                    stat.S_IMODE(info.st_mode) != 0o700 or
                    info.st_uid != root_info.st_uid or info.st_gid != root_info.st_gid):
                raise ReferenceError("Reference content root metadata is invalid.")
        manifest_path = os.path.join(reference_path, "manifest.json")
        info = os.lstat(manifest_path)
        if (not stat.S_ISREG(info.st_mode) or stat.S_ISLNK(info.st_mode) or
                info.st_nlink != 1 or info.st_uid != root_info.st_uid or
                info.st_gid != root_info.st_gid or stat.S_IMODE(info.st_mode) != 0o600):
            raise ReferenceError("Reference manifest metadata is invalid.")
        def file_identity(item):
            return (item.st_dev, item.st_ino, item.st_mode, item.st_uid, item.st_gid,
                    item.st_nlink, item.st_size, item.st_mtime_ns, item.st_ctime_ns)

        descriptor = os.open(manifest_path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) |
                             getattr(os, "O_NONBLOCK", 0))
        try:
            opened = os.fstat(descriptor)
            if file_identity(opened) != file_identity(info):
                raise ReferenceError("Reference manifest changed during open.")
            stamp = (reference_path, root_info.st_dev, root_info.st_ino,
                     library_info.st_dev, library_info.st_ino, file_identity(opened),
                     mount_identity)
            # Only a caller holding transaction-scoped evidence may reuse a
            # previously validated manifest. Metadata and mount identity are
            # checked live; a changed file must be read and validated again.
            if (cache is not None and mount_identity is not None and
                    cache.get("stamp") == stamp):
                if file_identity(os.lstat(manifest_path)) != file_identity(opened):
                    raise ReferenceError("Reference manifest changed during validation.")
                return cache["manifest"]
            with os.fdopen(descriptor, "rb", closefd=False) as stream:
                raw = stream.read()
            if (file_identity(os.fstat(descriptor)) != file_identity(opened) or
                    file_identity(os.lstat(manifest_path)) != file_identity(opened)):
                raise ReferenceError("Reference manifest changed during read.")
        finally:
            os.close(descriptor)
        # Without transaction-scoped identity, read and hash the live bytes.
        identity = (reference_path, root_info.st_dev, root_info.st_ino,
                    file_identity(opened), _digest(raw))
        if cache is not None and cache.get("identity") == identity:
            cache["stamp"] = stamp
            return cache["manifest"]

        def unique_object(pairs):
            value = {}
            for key, item in pairs:
                if key in value:
                    raise ReferenceError("Reference manifest has duplicate keys.")
                value[key] = item
            return value

        manifest = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
        if (not isinstance(manifest, dict) or manifest.get("schema") != SCHEMA or
                manifest.get("state") != "committed" or
                manifest.get("firmware_identity_sha256") != os.path.basename(reference_path) or
                not isinstance(manifest.get("rom_entries"), list) or
                not isinstance(manifest.get("working_entries"), list)):
            raise ReferenceError("Reference manifest identity or structure is invalid.")
        expected = manifest.get("manifest_sha256")
        if (not isinstance(expected, str) or len(expected) != 64 or
                any(char not in "0123456789abcdef" for char in expected) or
                expected != _digest(_canonical(
                    {key: value for key, value in manifest.items()
                     if key != "manifest_sha256"}))):
            raise ReferenceError("Reference manifest integrity check failed.")
        if cache is not None:
            cache.clear()
            cache.update(identity=identity, manifest=manifest, stamp=stamp)
        return manifest
    except (OSError, ValueError, TypeError, KeyError) as error:
        raise ReferenceError("Reference manifest could not be verified.") from error


def append_history(library_root, event, firmware_identity_sha256, details=None,
                   clock=None):
    """Append a chained, private chronology record without raw device data."""
    return _append_history(library_root, event, firmware_identity_sha256, details, clock)


def _append_history(library_root, event, firmware_identity_sha256, details=None,
                    clock=None, *, use_latest_identity=False):
    if event not in HISTORY_EVENTS:
        raise ReferenceError("Unsupported reference history event.")
    if not use_latest_identity and (
            not isinstance(firmware_identity_sha256, str) or len(firmware_identity_sha256) != 64 or
            any(ch not in "0123456789abcdef" for ch in firmware_identity_sha256)):
        raise ReferenceError("A firmware identity digest is required for history.")
    if details is None:
        details = {}
    if not isinstance(details, dict):
        raise ReferenceError("History details must be a mapping.")
    raw_details = _canonical(details)
    if len(raw_details) > 4096:
        raise ReferenceError("History details exceed the private record limit.")
    root_info = os.lstat(library_root)
    if (not stat.S_ISDIR(root_info.st_mode) or stat.S_ISLNK(root_info.st_mode) or
            stat.S_IMODE(root_info.st_mode) != 0o700):
        raise ReferenceError("Reference history directory is not private and verified.")
    path = os.path.join(library_root, "history.jsonl")
    flags = os.O_RDWR | os.O_APPEND | getattr(os, "O_NOFOLLOW", 0)
    if not use_latest_identity:
        flags |= os.O_CREAT
    try:
        fd = os.open(path, flags, 0o600)
    except FileNotFoundError as error:
        raise ReferenceError("There is no captured firmware identity for history.") from error
    try:
        if fcntl is not None:
            fcntl.flock(fd, fcntl.LOCK_EX)
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or
                info.st_uid != root_info.st_uid or info.st_gid != root_info.st_gid or
                (use_latest_identity and stat.S_IMODE(info.st_mode) != 0o600)):
            raise ReferenceError("Reference history file is not a private regular file.")
        os.fchmod(fd, 0o600)
        previous = "0" * 64
        latest_identity = None
        with os.fdopen(os.dup(fd), "rb") as stream:
            for line in stream:
                try:
                    item = json.loads(line.decode("utf-8"))
                    digest = item.pop("sha256")
                    if (item.get("previous_sha256") != previous or
                            item.get("event") not in HISTORY_EVENTS or
                            _digest(_canonical(item)) != digest):
                        raise ReferenceError("Reference history chain is invalid.")
                    previous = digest
                    latest_identity = item.get("firmware_identity_sha256")
                except (ValueError, KeyError, TypeError) as error:
                    raise ReferenceError("Reference history chain is invalid.") from error
        if use_latest_identity:
            if (not isinstance(latest_identity, str) or len(latest_identity) != 64 or
                    any(ch not in "0123456789abcdef" for ch in latest_identity)):
                raise ReferenceError("There is no captured firmware identity for history.")
            firmware_identity_sha256 = latest_identity
        record = {
            "details": details,
            "event": event,
            "firmware_identity_sha256": firmware_identity_sha256,
            "previous_sha256": previous,
            "recorded_utc": (clock or datetime.datetime.now(datetime.timezone.utc)).isoformat(),
        }
        record["sha256"] = _digest(_canonical(record))
        payload = _canonical(record) + b"\n"
        os.write(fd, payload)
        os.fsync(fd)
        directory_fd = os.open(library_root, os.O_RDONLY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
        return record
    finally:
        if fcntl is not None:
            fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)


def validate_history(library_root):
    if not os.path.lexists(library_root):
        return []
    root_info = os.lstat(library_root)
    if (not stat.S_ISDIR(root_info.st_mode) or stat.S_ISLNK(root_info.st_mode) or
            stat.S_IMODE(root_info.st_mode) != 0o700):
        raise ReferenceError("Reference history directory is not private and verified.")
    path = os.path.join(library_root, "history.jsonl")
    if not os.path.lexists(path):
        return []
    if os.path.islink(path) or not os.path.isfile(path):
        raise ReferenceError("Reference history path is unsafe.")
    info = os.lstat(path)
    if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or
            info.st_uid != root_info.st_uid or info.st_gid != root_info.st_gid or
            stat.S_IMODE(info.st_mode) != 0o600):
        raise ReferenceError("Reference history permissions are not private.")
    previous = "0" * 64
    result = []
    with open(path, "rb") as stream:
        for line in stream:
            try:
                record = json.loads(line.decode("utf-8"))
                digest = record.pop("sha256")
                if (record.get("previous_sha256") != previous or
                        record.get("event") not in HISTORY_EVENTS or
                        _digest(_canonical(record)) != digest):
                    raise ReferenceError("Reference history chain is invalid.")
                record["sha256"] = digest
                previous = digest
                result.append(record)
            except (ValueError, KeyError, TypeError) as error:
                raise ReferenceError("Reference history chain is invalid.") from error
    return result


def append_latest_history(library_root, event, details=None, clock=None):
    """Append against the latest known device identity without inventing one."""
    # Resolve the identity during the single locked chain verification.
    return _append_history(library_root, event, None, details, clock,
                           use_latest_identity=True)


def _recover_capture(library_root, identity_digest):
    journal_path = os.path.join(library_root, ".capture-" + identity_digest + ".json")
    journal_tmp = journal_path + ".tmp"
    recovered = False
    if os.path.lexists(journal_tmp):
        info = os.lstat(journal_tmp)
        if (stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode) or
                info.st_uid != os.stat(library_root).st_uid):
            raise ReferenceError("Interrupted capture journal temporary file is unsafe.")
        # This exact identity-scoped temporary name is reserved before the
        # journal's atomic rename. It can contain a partial write after power loss.
        os.unlink(journal_tmp)
        recovered = True
    if not os.path.lexists(journal_path):
        return recovered
    if os.path.islink(journal_path) or not os.path.isfile(journal_path):
        raise ReferenceError("Capture journal is not a trusted regular file.")
    with open(journal_path, "rb") as stream:
        journal = json.loads(stream.read().decode("utf-8"))
    required = {"schema", "identity_sha256", "stage", "state", "sha256"}
    if set(journal) != required:
        raise ReferenceError("Interrupted capture journal is malformed.")
    supplied = journal.pop("sha256")
    if supplied != _digest(_canonical(journal)) or journal["schema"] != SCHEMA:
        raise ReferenceError("Interrupted capture journal failed integrity validation.")
    stage_name = journal["stage"]
    if (journal["identity_sha256"] != identity_digest or journal["state"] != "copying" or
            not stage_name.startswith(".reference-stage-") or
            len(stage_name) != len(".reference-stage-") + 32 or
            any(ch not in "0123456789abcdef" for ch in stage_name[len(".reference-stage-"):])):
        raise ReferenceError("Interrupted capture journal has an unsafe path or state.")
    stage = os.path.join(library_root, stage_name)
    if os.path.lexists(stage):
        info = os.lstat(stage)
        if (stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode) or
                info.st_uid != os.stat(library_root).st_uid or
                stat.S_IMODE(info.st_mode) != 0o700):
            raise ReferenceError("Interrupted capture staging path is unsafe.")
        shutil.rmtree(stage)
    os.unlink(journal_path)
    return True


def _lmdb_consistent_archive(source, logical, destination):
    """Use py-lmdb's documented consistent environment copy API."""
    import tarfile
    try:
        import lmdb
    except ImportError as error:
        raise ReferenceError("Native LMDB backup requires the existing py-lmdb runtime.") from error
    work = tempfile.mkdtemp(prefix=".lmdb-copy-", dir=os.path.dirname(destination))
    environment = None
    try:
        environment = lmdb.open(source, readonly=True, lock=True, create=False,
                                subdir=True, readahead=False)
        environment.copy(work, compact=False)
        environment.close()
        environment = None
        with tarfile.open(destination, "w", format=tarfile.PAX_FORMAT) as archive:
            for name in sorted(os.listdir(work)):
                # LMDB documents that even readonly opens update lock.mdb.
                # It is transient reader coordination, not database content;
                # never carry it into the device-specific reference.
                if name == "lock.mdb":
                    continue
                path = os.path.join(work, name)
                if os.path.islink(path) or not os.path.isfile(path):
                    raise ReferenceError("LMDB snapshot contains an unsupported file type.")
                archive.add(path, arcname=name, recursive=False)
    except Exception as error:
        if isinstance(error, ReferenceError):
            raise
        raise ReferenceError("The native LMDB consistent backup failed.") from error
    finally:
        if environment is not None:
            environment.close()
        shutil.rmtree(work)
    return destination


def capture_reference(library_root, rom_source_root, working_source_root,
                      rom_paths, working_paths, firmware_identity,
                      database_backup=None, database_paths=(), free_bytes=None,
                      clock=None, rom_exclusions=(), progress=None):
    """Publish one immutable ROM/work snapshot for a verified build identity."""
    key = identity_key(firmware_identity)
    library_root = os.path.abspath(library_root)
    if os.path.islink(library_root):
        raise ReferenceError("Library root cannot be a symbolic link.")
    os.makedirs(library_root, mode=0o700, exist_ok=True)
    if stat.S_IMODE(os.stat(library_root).st_mode) != 0o700:
        raise ReferenceError("Library root permissions must be exactly 0700.")
    if fcntl is None:
        raise ReferenceError("Safe serialized reference publication requires flock support.")
    lock_path = os.path.join(library_root, ".capture.lock")
    lock_fd = os.open(lock_path, os.O_RDWR | os.O_CREAT |
                      getattr(os, "O_NOFOLLOW", 0), 0o600)
    try:
        info = os.fstat(lock_fd)
        if (not stat.S_ISREG(info.st_mode) or
                info.st_uid != os.stat(library_root).st_uid):
            raise ReferenceError("Reference capture lock is not a private regular file.")
        os.fchmod(lock_fd, 0o600)
        fcntl.flock(lock_fd, fcntl.LOCK_EX)
        if _recover_capture(library_root, key):
            append_history(library_root, "result", key,
                           {"incomplete_capture_recovered": True})
        return _capture_reference_locked(
            library_root, rom_source_root, working_source_root, rom_paths,
            working_paths, firmware_identity, key, database_backup, free_bytes, clock,
            database_paths, rom_exclusions, progress)
    finally:
        fcntl.flock(lock_fd, fcntl.LOCK_UN)
        os.close(lock_fd)


def _capture_reference_locked(library_root, rom_source_root, working_source_root,
                              rom_paths, working_paths, firmware_identity, key,
                              database_backup, free_bytes, clock, database_paths=(),
                              rom_exclusions=(), progress=None):
    import secrets
    destination = os.path.join(library_root, key)
    if os.path.lexists(destination):
        manifest = validate_reference(destination)
        if (manifest.get("firmware_identity") != firmware_identity or
                manifest.get("firmware_identity_sha256") != key):
            raise ReferenceError("Existing reference identity does not match its directory.")
        append_history(library_root, "reference_reuse", key,
                       {"reference_reused": True,
                        "reference_manifest_sha256": manifest["manifest_sha256"]})
        return {"created": False, "path": destination, "manifest": manifest}
    if progress is not None:
        progress("Scanning native files and checking space for the stock reference...")
    rom_exclusions = _validated_rom_exclusions(rom_exclusions)
    rom_socket_exclusions = set()
    working_socket_exclusions = set()
    rom_root, rom_files = _walk(
        rom_source_root, rom_paths, rom_exclusions, rom_socket_exclusions)
    database_paths = tuple(_safe_relative(path) for path in database_paths)
    working_without_databases = tuple(path for path in working_paths
                                      if _safe_relative(path) not in database_paths)
    work_root, work_files = _walk(
        working_source_root, working_without_databases,
        socket_exclusions=working_socket_exclusions)
    estimated = _estimate(rom_files) + _estimate(work_files)
    database_sources = {}
    for logical in database_paths:
        source = os.path.join(work_root, *logical.split("/"))
        if os.path.lexists(source):
            if os.path.islink(source) or not os.path.isdir(source):
                raise ReferenceError("Native database source must be a real directory.")
            database_sources[logical] = source
            for current, _dirs, files in os.walk(source, followlinks=False):
                estimated += sum(os.lstat(os.path.join(current, name)).st_size
                                 for name in files
                                 if stat.S_ISREG(os.lstat(os.path.join(current, name)).st_mode))
    database_backup = database_backup or _lmdb_consistent_archive
    if free_bytes is None:
        usage = os.statvfs(library_root)
        free_bytes = usage.f_bavail * usage.f_frsize
        free_inodes = usage.f_favail
    else:
        free_inodes = None
    required_entries = len(rom_files) + len(work_files) + len(database_sources) + 32
    # LMDB's consistent copy and archive coexist in the private stage, so
    # reserve another database-sized workspace plus metadata/inode headroom.
    database_bytes = 0
    for source in database_sources.values():
        for current, _dirs, names in os.walk(source, followlinks=False):
            database_bytes += sum(
                os.lstat(os.path.join(current, name)).st_size for name in names
                if stat.S_ISREG(os.lstat(os.path.join(current, name)).st_mode))
    # `estimated` already counted one input copy while walking the database;
    # reserve an additional copy for Environment.copy() staging.
    estimated += database_bytes
    required_bytes = (estimated + max(estimated // 20, 1024 * 1024) +
                      required_entries * 4096)
    if free_bytes < required_bytes or (free_inodes is not None and
                                       free_inodes < required_entries + 64):
        raise ReferenceError("Insufficient space for a verified staged reference.")
    stage_name = ".reference-stage-" + secrets.token_hex(16)
    stage = os.path.join(library_root, stage_name)
    journal_path = os.path.join(library_root, ".capture-" + key + ".json")
    journal = {"identity_sha256": key, "schema": SCHEMA,
               "stage": stage_name, "state": "copying"}
    journal["sha256"] = _digest(_canonical(journal))
    journal_tmp = journal_path + ".tmp"
    with open(journal_tmp, "xb") as stream:
        stream.write(_canonical(journal) + b"\n")
        stream.flush()
        os.fsync(stream.fileno())
    os.chmod(journal_tmp, 0o600)
    os.rename(journal_tmp, journal_path)
    os.mkdir(stage, 0o700)
    staging = stage
    try:
        if progress is not None:
            progress("Checking source file contents before copying...")
        rom_before = _source_state(
            rom_root, rom_files, _socket_parent_directories(rom_socket_exclusions))
        work_before = _source_state(
            work_root, work_files,
            _socket_parent_directories(working_socket_exclusions))
        database_before = {}
        for logical, source in database_sources.items():
            _db_root, db_entries = _walk(work_root, (logical,))
            database_before[logical] = _source_state(
                work_root, {path: value for path, value in db_entries.items()
                            if os.path.basename(path) != "lock.mdb"})
        if progress is not None:
            progress("Copying the original ROM snapshot...")
        rom_entries = _copy_tree(rom_root, rom_files, os.path.join(staging, "original-rom"))
        if progress is not None:
            progress("Copying selected active native files...")
        working_entries = _copy_tree(work_root, work_files,
                                     os.path.join(staging, "working-snapshot"),
                                     database_backup)
        working_root = os.path.join(staging, "working-snapshot")
        if database_sources and progress is not None:
            progress("Creating the native database snapshot...")
        for logical, source in sorted(database_sources.items()):
            relative_archive = logical + ".lmdb.tar"
            destination_archive = os.path.join(working_root, *relative_archive.split("/"))
            os.makedirs(os.path.dirname(destination_archive), mode=0o700, exist_ok=True)
            result = database_backup(source, logical, destination_archive)
            if result not in (None, destination_archive) or not os.path.isfile(destination_archive):
                raise ReferenceError("Native database backup did not produce the expected archive.")
            os.chmod(destination_archive, 0o600)
            working_entries.append({
                "gid": os.lstat(source).st_gid,
                "kind": "database_archive",
                "mode": 0o600,
                "path": relative_archive,
                "sha256": _file_hash(destination_archive),
                "size": os.path.getsize(destination_archive),
                "source_path": logical,
                "source_mode": stat.S_IMODE(os.lstat(source).st_mode),
                "uid": os.lstat(source).st_uid,
            })
        if progress is not None:
            progress("Verifying copied files and rescanning the native sources...")
        _verify_tree(os.path.join(staging, "original-rom"), rom_entries)
        _verify_tree(os.path.join(staging, "working-snapshot"), working_entries)
        rom_socket_exclusions_after = set()
        working_socket_exclusions_after = set()
        _rom_root_after, rom_after_entries = _walk(
            rom_root, rom_paths, rom_exclusions, rom_socket_exclusions_after)
        _work_root_after, work_after_entries = _walk(
            work_root, working_without_databases,
            socket_exclusions=working_socket_exclusions_after)
        rom_after_state = _source_state(
            rom_root, rom_after_entries,
            _socket_parent_directories(rom_socket_exclusions_after))
        work_after_state = _source_state(
            work_root, work_after_entries,
            _socket_parent_directories(working_socket_exclusions_after))
        working_volatile_changes = _validated_working_volatile_changes(
            work_before, work_after_state)
        if (rom_after_state != rom_before or
                rom_socket_exclusions_after != rom_socket_exclusions or
                working_socket_exclusions_after != working_socket_exclusions):
            raise ReferenceError("Selected source paths changed during reference capture.")
        for logical, original_state in database_before.items():
            _db_root_after, db_after_entries = _walk(work_root, (logical,))
            db_after_entries = {path: value for path, value in db_after_entries.items()
                                if os.path.basename(path) != "lock.mdb"}
            if _source_state(work_root, db_after_entries) != original_state:
                raise ReferenceError("Native database source changed during reference capture.")
        if progress is not None:
            progress("Preparing and verifying the final stock reference...")
        differences = _rom_working_differences(rom_entries, working_entries,
                                               working_paths)
        manifest = {
            "captured_utc": (clock or datetime.datetime.now(datetime.timezone.utc)).isoformat(),
            "capture_scope": {"rom_paths": sorted(rom_paths),
                              "rom_exclusions": sorted(rom_exclusions),
                              "rom_runtime_socket_exclusions": sorted(rom_socket_exclusions),
                              "working_paths": sorted(working_paths),
                              "working_volatile_file_changes": working_volatile_changes,
                              "working_runtime_socket_exclusions": sorted(
                                  working_socket_exclusions),
                              "database_paths": sorted(database_paths)},
            "firmware_identity": firmware_identity,
            "firmware_identity_sha256": key,
            "rom_entries": rom_entries,
            "rom_working_differences": differences,
            "schema": SCHEMA,
            "state": "committed",
            "working_entries": working_entries,
        }
        manifest["manifest_sha256"] = _digest(_canonical(manifest))
        manifest_path = os.path.join(staging, "manifest.json")
        with open(manifest_path, "xb") as stream:
            stream.write(json.dumps(manifest, sort_keys=True, indent=2).encode("utf-8") + b"\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(manifest_path, 0o600)
        if os.path.lexists(destination):
            raise ReferenceError("Refusing to overwrite an existing reference.")
        os.rename(staging, destination)
        dir_fd = os.open(library_root, os.O_RDONLY)
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)
        os.unlink(journal_path)
        append_history(library_root, "stock_capture", key,
                       {"reference_manifest_sha256": manifest["manifest_sha256"]})
        if differences:
            append_history(library_root, "detected_difference", key,
                           {"difference_count": len(differences),
                            "reference_manifest_sha256": manifest["manifest_sha256"]})
        return {"created": True, "path": destination,
                "manifest": validate_reference(destination)}
    except BaseException:
        if os.path.isdir(staging) and not os.path.islink(staging):
            shutil.rmtree(staging)
        if os.path.isfile(journal_path) and not os.path.islink(journal_path):
            os.unlink(journal_path)
        raise


def export_reference(reference_path, destination):
    """Create a verified, no-overwrite external copy of a committed reference."""
    manifest = validate_reference(reference_path)
    destination = os.path.abspath(destination)
    if os.path.islink(destination):
        raise ReferenceError("External export destination cannot be a symbolic link.")
    os.makedirs(destination, mode=0o700, exist_ok=True)
    if stat.S_IMODE(os.stat(destination).st_mode) != 0o700:
        raise ReferenceError("External export directory must have private permissions.")
    target = os.path.join(destination, manifest["firmware_identity_sha256"])
    if os.path.lexists(target):
        raise ReferenceError("External export destination already exists.")
    stage = tempfile.mkdtemp(prefix=".reference-export-", dir=destination)
    os.chmod(stage, 0o700)
    try:
        staged_reference = os.path.join(stage, manifest["firmware_identity_sha256"])
        shutil.copytree(reference_path, staged_reference, symlinks=True)
        copied = validate_reference(staged_reference)
        if copied["manifest_sha256"] != manifest["manifest_sha256"]:
            raise ReferenceError("External export verification failed.")
        if os.path.lexists(target):
            raise ReferenceError("Refusing to overwrite an existing external reference.")
        os.rename(staged_reference, target)
    except BaseException:
        shutil.rmtree(stage)
        raise
    shutil.rmtree(stage)
    return copied
