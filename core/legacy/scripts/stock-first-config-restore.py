#!/usr/bin/env python3
"""Prepare private selective reviews and recover explicitly approved restores.

Native application requires a separately approved, exact build/path/byte pair.
The production allowlist is empty until such an approval is incorporated.
"""

import contextlib
import base64
import difflib
import hashlib
import json
import os
import re
import stat
import uuid
import zipfile

REVIEW_DIRECTORY = "stock-first-config-restore-reviews"
BACKUP_NAME = re.compile(r"^[0-9]{8}T[0-9]{6}Z-[0-9a-f]{32}\.zip$")
MAX_MANIFEST = 2 * 1024 * 1024
MAX_SELECTION = 16
MAX_REVIEW_BYTES = 16 * 1024 * 1024
MAX_DIFF_BYTES = 64 * 1024
RESTORE_JOURNAL = ".stock-first-config-restore-transaction.json"
# Entries are (verified build fingerprint, relative path, current SHA, requested
# SHA). Add only after a separate path-specific native change approval. Never
# populate this from a review, backup, environment variable or user input.
APPROVED_NATIVE_RESTORES = frozenset()
MAX_JOURNAL_BYTES = 48 * 1024 * 1024


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise RuntimeError("The backup contains duplicate metadata keys.")
        result[key] = value
    return result


def _private_directory(backup, parent_fd, name, create=False):
    if create:
        try:
            os.mkdir(name, 0o700, dir_fd=parent_fd)
            os.fsync(parent_fd)
        except FileExistsError:
            pass
    fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent_fd)
    info = os.fstat(fd)
    if (info.st_uid != 0 or info.st_gid != 0 or stat.S_IMODE(info.st_mode) != 0o700
            or backup._mount_id(fd) != backup._mount_id(parent_fd)):
        os.close(fd)
        raise RuntimeError("The private restore directory has unsafe metadata.")
    return fd


def _private_file(fd, maximum):
    info = os.fstat(fd)
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_gid != 0 or
            stat.S_IMODE(info.st_mode) != 0o600 or info.st_nlink != 1 or
            info.st_size > maximum):
        raise RuntimeError("The private backup has unsafe metadata.")
    return info


def list_backups(backup, udisk_root):
    with contextlib.ExitStack() as stack:
        root = backup._open_directory(udisk_root)
        stack.callback(os.close, root)
        folder = _private_directory(backup, root, backup.BACKUP_DIRECTORY)
        stack.callback(os.close, folder)
        names = []
        for name in sorted(os.listdir(folder), reverse=True):
            if not BACKUP_NAME.fullmatch(name):
                continue
            fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=folder)
            try:
                _private_file(fd, backup.MAX_TOTAL_BYTES + MAX_MANIFEST + 1024 * 1024)
                if backup._mount_id(fd) != backup._mount_id(folder):
                    raise RuntimeError("The backup crosses a mount boundary.")
                names.append(name)
            finally:
                os.close(fd)
        return names


def _manifest(backup, archive):
    infos = archive.infolist()
    if len(infos) > backup.MAX_ENTRIES + 1 or len({i.filename for i in infos}) != len(infos):
        raise RuntimeError("The backup has duplicate or excessive entries.")
    members = {i.filename: i for i in infos}
    if "manifest.json" not in members or members["manifest.json"].file_size > MAX_MANIFEST:
        raise RuntimeError("The backup manifest is missing or too large.")
    if any(i.compress_type != zipfile.ZIP_STORED or i.flag_bits & 1 for i in infos):
        raise RuntimeError("The backup contains unsupported archive entries.")
    data = json.loads(archive.read("manifest.json"), object_pairs_hook=_unique_pairs)
    if not isinstance(data, dict) or set(data) != {"schema", "entries"} or data["schema"] != 1:
        raise RuntimeError("The backup manifest is invalid.")
    entries = data["entries"]
    if not isinstance(entries, dict) or len(entries) > backup.MAX_ENTRIES:
        raise RuntimeError("The backup inventory is invalid.")
    expected, total = {"manifest.json"}, 0
    for path, entry in entries.items():
        parts = path.split("/")
        if (len(parts) > backup.MAX_DEPTH + 1 or not all(backup._safe_name(p) for p in parts)
                or not isinstance(entry, dict)):
            raise RuntimeError("The backup contains an unsafe path.")
        kind = entry.get("kind")
        fields = {"kind", "mode", "uid", "gid", "mtime_ns"}
        if kind == "file":
            fields |= {"size", "sha256"}
        elif kind != "directory":
            raise RuntimeError("The backup contains an unsupported entry.")
        if (set(entry) != fields or any(type(entry[k]) is not int or entry[k] < 0
                                      for k in (fields - {"kind", "sha256"})) or
                entry["mode"] > 0o7777):
            raise RuntimeError("The backup metadata is invalid.")
        if kind == "file":
            member = "config/" + path
            if (not re.fullmatch(r"[0-9a-f]{64}", str(entry["sha256"])) or
                    entry["size"] > backup.MAX_FILE_BYTES or member not in members or
                    members[member].file_size != entry["size"]):
                raise RuntimeError("The backup file metadata is invalid.")
            expected.add(member)
            total += entry["size"]
    if set(members) != expected or total > backup.MAX_TOTAL_BYTES:
        raise RuntimeError("The backup inventory does not match the archive.")
    return entries


@contextlib.contextmanager
def _open_backup(backup, udisk_root, name):
    if not isinstance(name, str) or not BACKUP_NAME.fullmatch(name):
        raise RuntimeError("Choose a listed private backup.")
    with contextlib.ExitStack() as stack:
        root = backup._open_directory(udisk_root)
        stack.callback(os.close, root)
        folder = _private_directory(backup, root, backup.BACKUP_DIRECTORY)
        stack.callback(os.close, folder)
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=folder)
        stack.callback(os.close, fd)
        before = _private_file(fd, backup.MAX_TOTAL_BYTES + MAX_MANIFEST + 1024 * 1024)
        if backup._mount_id(fd) != backup._mount_id(folder):
            raise RuntimeError("The backup crosses a mount boundary.")
        stream = stack.enter_context(os.fdopen(os.dup(fd), "rb"))
        digest = hashlib.sha256()
        for chunk in iter(lambda: stream.read(65536), b""):
            digest.update(chunk)
        stream.seek(0)
        archive = stack.enter_context(zipfile.ZipFile(stream, "r"))
        entries = _manifest(backup, archive)
        yield archive, entries, digest.hexdigest()
        if backup._identity(os.fstat(fd)) != backup._identity(before):
            raise RuntimeError("The backup changed while it was being read.")


def inspect_backup(backup, udisk_root, name):
    with _open_backup(backup, udisk_root, name) as (_archive, entries, digest):
        return sorted(path for path, entry in entries.items() if entry["kind"] == "file"), digest


def _current_file(backup, root_fd, path):
    fd = backup._open_file(root_fd, path)
    try:
        before = os.fstat(fd)
        if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or
                before.st_size > backup.MAX_FILE_BYTES or
                backup._mount_id(fd) != backup._mount_id(root_fd)):
            raise RuntimeError("A selected current file has unsafe metadata.")
        chunks, size = [], 0
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            size += len(chunk)
            if size > backup.MAX_FILE_BYTES:
                raise RuntimeError("A selected current file grew during review.")
            chunks.append(chunk)
        check = backup._open_file(root_fd, path)
        try:
            if (backup._identity(os.fstat(fd)) != backup._identity(before) or
                    backup._identity(os.fstat(check)) != backup._identity(before)):
                raise RuntimeError("A selected current file changed during review.")
        finally:
            os.close(check)
        return b"".join(chunks), {"kind": "file", "mode": stat.S_IMODE(before.st_mode),
                                  "uid": before.st_uid, "gid": before.st_gid,
                                  "mtime_ns": before.st_mtime_ns, "size": size}
    finally:
        os.close(fd)


def _private_diff(path, current, requested):
    """Bounded, private comparison; binary/large files retain hash summaries."""
    header = ("Current: {} bytes, SHA-256 {}\nRequested: {} bytes, SHA-256 {}\n"
              .format(len(current), _sha(current), len(requested), _sha(requested)))
    if max(len(current), len(requested)) > 128 * 1024:
        return (header + "Text comparison omitted for large files.\n").encode("utf-8")
    try:
        a, b = current.decode("utf-8"), requested.decode("utf-8")
        if "\x00" in a or "\x00" in b or max(a.count("\n"), b.count("\n")) > 2000:
            raise ValueError()
        diff = "".join(difflib.unified_diff(a.splitlines(keepends=True),
                                          b.splitlines(keepends=True),
                                          fromfile="current/" + path,
                                          tofile="requested/" + path))
        data = (header + diff).encode("utf-8")
        if len(data) <= MAX_DIFF_BYTES:
            return data
    except (UnicodeError, ValueError):
        pass
    return (header + "Text comparison omitted for binary or large differences.\n").encode("utf-8")


def prepare_review(backup, udisk_root, config_directory, name, expected_digest,
                   selected, rename_noreplace):
    """Publish a private review with selected backup and current bytes only.

    The caller holds the shared operation lock. No native path is opened for
    writing, and the original backup is never changed.
    """
    if (not isinstance(selected, (list, tuple)) or not 1 <= len(selected) <= MAX_SELECTION
            or len(set(selected)) != len(selected) or
            any(not isinstance(p, str) for p in selected)):
        raise RuntimeError("Choose distinct files from the backup inventory.")
    with contextlib.ExitStack() as stack:
        archive, entries, digest = stack.enter_context(_open_backup(backup, udisk_root, name))
        if digest != expected_digest:
            raise RuntimeError("The selected backup changed. Select it again.")
        if any(p not in entries or entries[p]["kind"] != "file" for p in selected):
            raise RuntimeError("A selected file is not in the backup.")
        config = backup._open_directory(config_directory)
        stack.callback(os.close, config)
        root = backup._open_directory(udisk_root)
        stack.callback(os.close, root)
        folder = _private_directory(backup, root, REVIEW_DIRECTORY, create=True)
        stack.callback(os.close, folder)
        ident = uuid.uuid4().hex
        partial, final = "." + ident + ".partial", ident + ".zip"
        fd = os.open(partial, os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                     0o600, dir_fd=folder)
        created = os.fstat(fd)
        published = False
        try:
            _private_file(fd, 0)
            with os.fdopen(os.dup(fd), "w+b") as stream:
                manifest = {"schema": 2, "backup_sha256": digest, "files": []}
                total = 0
                with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_STORED) as out:
                    for index, path in enumerate(selected):
                        try:
                            current, current_meta = _current_file(backup, config, path)
                        except FileNotFoundError:
                            # A replacement printer may not have this file. Review it
                            # as absent; application still requires an exact approved
                            # target and never creates native files implicitly.
                            current, current_meta = b"", {"kind": "missing", "size": 0}
                        requested = archive.read("config/" + path)
                        if hashlib.sha256(requested).hexdigest() != entries[path]["sha256"]:
                            raise RuntimeError("Selected backup content failed verification.")
                        total += len(current) + len(requested)
                        if total > MAX_REVIEW_BYTES:
                            raise RuntimeError("The selected review exceeds the size limit.")
                        current_meta["sha256"] = hashlib.sha256(current).hexdigest()
                        out.writestr("requested/{:04d}".format(index), requested)
                        out.writestr("previous/{:04d}".format(index), current)
                        out.writestr("diff/{:04d}".format(index), _private_diff(path, current, requested))
                        manifest["files"].append({"path": path, "requested": entries[path],
                                                  "previous": current_meta})
                    manifest_bytes = backup._canonical(manifest)
                    out.writestr("manifest.json", manifest_bytes)
                stream.flush()
                os.fsync(fd)
                stream.seek(0)
                with zipfile.ZipFile(stream, "r") as check:
                    if check.read("manifest.json") != manifest_bytes:
                        raise RuntimeError("The review manifest failed verification.")
                    for index, item in enumerate(manifest["files"]):
                        for label, key in (("requested", "requested"), ("previous", "previous")):
                            data = check.read("{}/{:04d}".format(label, index))
                            if hashlib.sha256(data).hexdigest() != item[key]["sha256"]:
                                raise RuntimeError("The review content failed verification.")
                        if check.read("diff/{:04d}".format(index)) != _private_diff(
                                item["path"], check.read("previous/{:04d}".format(index)),
                                check.read("requested/{:04d}".format(index))):
                            raise RuntimeError("The review comparison failed verification.")
            # Publish only into the verified private directory, without overwriting.
            destination = os.path.join(udisk_root, REVIEW_DIRECTORY)
            check_folder = _private_directory(backup, root, REVIEW_DIRECTORY)
            try:
                if backup._identity(os.fstat(check_folder)) != backup._identity(os.fstat(folder)):
                    raise RuntimeError("The review directory changed.")
            finally:
                os.close(check_folder)
            rename_noreplace(os.path.join(destination, partial), os.path.join(destination, final))
            published = True
            os.fsync(folder)
            return os.path.join(destination, final)
        finally:
            os.close(fd)
            if not published:
                with contextlib.suppress(FileNotFoundError):
                    info = os.stat(partial, dir_fd=folder, follow_symlinks=False)
                    if (info.st_dev, info.st_ino) == (created.st_dev, created.st_ino):
                        os.unlink(partial, dir_fd=folder)
                        os.fsync(folder)


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _approved(build, path, previous, requested):
    # Native motion, safety, calibration and CFS files are never restore
    # targets. An exact reviewed byte pair is also mandatory for every file.
    protected = ("printer", "macro", "motion", "motor", "stepper", "hom",
                 "calibr", "probe", "safety", "cfs", "sensor", "endstop",
                 "mesh", "offset", "extrud", "box", "kinematic")
    return (isinstance(build, str) and re.fullmatch(r"[0-9a-f]{64}", build)
            and isinstance(path, str) and len(path) <= 256
            and all(part not in ("", ".", "..") and
                    re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]*", part)
                    for part in path.split("/"))
            and path.lower().endswith((".json", ".txt"))
            and not any(word in path.lower() for word in protected)
            and previous != requested
            and (build, path, previous, requested) in APPROVED_NATIVE_RESTORES)


def _target_parent(backup, root, path):
    parts = path.split("/")
    if not all(backup._safe_name(part) for part in parts):
        raise RuntimeError("Unsafe restore target.")
    fd = backup._open_directory(root)
    try:
        mount = backup._mount_id(fd)
        for part in [None] + parts[:-1]:
            if part is not None:
                child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
                os.close(fd)
                fd = child
            info = os.fstat(fd)
            if info.st_uid != 0 or info.st_mode & 0o022 or backup._mount_id(fd) != mount:
                raise RuntimeError("Restore target directory is unsafe.")
        return fd, parts[-1]
    except BaseException:
        os.close(fd)
        raise


def _read_target(backup, parent, name):
    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
    try:
        before = os.fstat(fd)
        if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_uid != 0
                or before.st_size > backup.MAX_FILE_BYTES or before.st_mode & 0o7022
                or backup._mount_id(fd) != backup._mount_id(parent)):
            raise RuntimeError("Unsafe restore target file.")
        data = bytearray()
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            data.extend(chunk)
            if len(data) > backup.MAX_FILE_BYTES:
                raise RuntimeError("Restore target exceeds the size limit.")
        current = os.stat(name, dir_fd=parent, follow_symlinks=False)
        if (backup._identity(before) != backup._identity(os.fstat(fd)) or
                backup._identity(before) != backup._identity(current)):
            raise RuntimeError("Restore target changed while being read.")
        metadata = {"mode": stat.S_IMODE(before.st_mode), "uid": before.st_uid,
                    "gid": before.st_gid, "mtime_ns": before.st_mtime_ns}
        return bytes(data), metadata, backup._identity(before)
    finally:
        os.close(fd)


def _stage_cleanup(backup, parent, stage, possibilities, metadata):
    try:
        fd = os.open(stage, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
    except FileNotFoundError:
        return
    try:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or
                backup._mount_id(fd) != backup._mount_id(parent) or
                info.st_size > max(map(len, possibilities))):
            raise RuntimeError("An unexpected restore staging file requires review.")
        data = bytearray()
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            data.extend(chunk)
            if len(data) > max(map(len, possibilities)):
                raise RuntimeError("Restore staging file grew unexpectedly.")
        private_partial = (info.st_uid == info.st_gid == 0 and
                           stat.S_IMODE(info.st_mode) == 0o600 and
                           any(value.startswith(data) for value in possibilities))
        complete = (bytes(data) in possibilities and info.st_uid == metadata["uid"] and
                    info.st_gid == metadata["gid"] and
                    stat.S_IMODE(info.st_mode) in (0o600, metadata["mode"]))
        if not (private_partial or complete):
            raise RuntimeError("An unrecognized restore staging file requires review.")
        if (backup._identity(info) != backup._identity(os.fstat(fd)) or
                backup._identity(info) != backup._identity(
                    os.stat(stage, dir_fd=parent, follow_symlinks=False))):
            raise RuntimeError("Restore staging file changed.")
        os.unlink(stage, dir_fd=parent)
        os.fsync(parent)
    finally:
        os.close(fd)


def _replace_target(backup, parent, name, stage, prior, requested, metadata, desired):
    _stage_cleanup(backup, parent, stage, (prior, requested), metadata)
    current, actual_meta, identity = _read_target(backup, parent, name)
    if current not in (prior, requested) or actual_meta != metadata:
        raise RuntimeError("Restore target no longer matches the approved state.")
    if current == desired:
        return
    fd = os.open(stage, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                 0o600, dir_fd=parent)
    try:
        with os.fdopen(os.dup(fd), "wb") as stream:
            stream.write(desired)
            stream.flush()
        os.fsync(fd)
        os.fchown(fd, metadata["uid"], metadata["gid"])
        os.fchmod(fd, metadata["mode"])
        os.utime(fd, ns=(metadata["mtime_ns"], metadata["mtime_ns"]))
        os.fsync(fd)
        if backup._identity(os.stat(name, dir_fd=parent, follow_symlinks=False)) != identity:
            raise RuntimeError("Restore target changed before publication.")
        os.replace(stage, name, src_dir_fd=parent, dst_dir_fd=parent)
        os.fsync(parent)
    finally:
        os.close(fd)
    result, actual_meta, _ = _read_target(backup, parent, name)
    if result != desired or actual_meta != metadata:
        raise RuntimeError("Published restore target failed verification.")


def _decode_transaction(data):
    if (not isinstance(data, dict) or set(data) != {"schema", "id", "build", "files"} or
            data["schema"] != 1 or not isinstance(data["id"], str) or
            not re.fullmatch(r"[0-9a-f]{32}", data["id"]) or
            not isinstance(data["files"], list) or not 1 <= len(data["files"]) <= MAX_SELECTION):
        raise RuntimeError("Invalid configuration restore journal.")
    result, seen, total = [], set(), 0
    for item in data["files"]:
        if not isinstance(item, dict) or set(item) != {"path", "metadata", "prior", "requested"}:
            raise RuntimeError("Invalid restore journal entry.")
        path, meta = item["path"], item["metadata"]
        if (not isinstance(path, str) or path in seen or not isinstance(meta, dict) or
                set(meta) != {"mode", "uid", "gid", "mtime_ns"} or
                any(type(v) is not int or v < 0 for v in meta.values()) or meta["mode"] > 0o777):
            raise RuntimeError("Invalid restore journal metadata.")
        seen.add(path)
        try:
            prior = base64.b64decode(item["prior"], validate=True)
            requested = base64.b64decode(item["requested"], validate=True)
        except (ValueError, TypeError) as error:
            raise RuntimeError("Invalid restore journal content.") from error
        total += len(prior) + len(requested)
        if total > MAX_REVIEW_BYTES or not _approved(data["build"], path, _sha(prior), _sha(requested)):
            raise RuntimeError("Restore journal is not an approved exact change.")
        result.append((path, meta, prior, requested))
    return data["id"], result


def _load_transaction(backup, udisk_root, build):
    root = backup._open_directory(udisk_root)
    try:
        fd = os.open(RESTORE_JOURNAL, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=root)
        try:
            before = _private_file(fd, MAX_JOURNAL_BYTES)
            if backup._mount_id(fd) != backup._mount_id(root):
                raise RuntimeError("Restore journal crosses a mount boundary.")
            with os.fdopen(os.dup(fd), "rb") as stream:
                data = json.loads(stream.read(MAX_JOURNAL_BYTES + 1), object_pairs_hook=_unique_pairs)
            if (backup._identity(before) != backup._identity(os.fstat(fd)) or
                    backup._identity(before) != backup._identity(
                        os.stat(RESTORE_JOURNAL, dir_fd=root, follow_symlinks=False))):
                raise RuntimeError("Restore journal changed while being read.")
        finally:
            os.close(fd)
    finally:
        os.close(root)
    if not isinstance(data, dict) or data.get("build") != build:
        raise RuntimeError("Restore journal belongs to a different verified build.")
    return _decode_transaction(data)


def _clear_transaction(backup, udisk_root, build):
    # Revalidate the exact journal before removing the durable rollback record.
    _load_transaction(backup, udisk_root, build)
    root = backup._open_directory(udisk_root)
    try:
        os.unlink(RESTORE_JOURNAL, dir_fd=root)
        os.fsync(root)
    finally:
        os.close(root)


def _publish_transaction(backup, bootstrap, udisk_root, journal):
    root = backup._open_directory(udisk_root)
    temporary = "." + RESTORE_JOURNAL + "." + journal["id"] + ".new"
    try:
        info = os.fstat(root)
        if info.st_uid != 0 or info.st_mode & 0o022:
            raise RuntimeError("The restore journal directory is unsafe.")
        if os.path.lexists(os.path.join(udisk_root, RESTORE_JOURNAL)):
            raise RuntimeError("A configuration restore is already pending.")
        path = os.path.join(udisk_root, temporary)
        bootstrap.write_exclusive(path, bootstrap.canonical(journal), 0o600)
        # The shared lock and protected parent serialize publication. A crash
        # before this rename leaves only a private, non-active .new file.
        os.rename(temporary, RESTORE_JOURNAL, src_dir_fd=root, dst_dir_fd=root)
        os.fsync(root)
    finally:
        os.close(root)


def _run_transaction(backup, config_directory, ident, entries, rollback, check_idle, hook):
    # Check every target before changing any. A third state is never overwritten.
    with contextlib.ExitStack() as stack:
        targets = []
        for index, (path, meta, prior, requested) in enumerate(entries):
            parent, name = _target_parent(backup, config_directory, path)
            stack.callback(os.close, parent)
            data, actual_meta, _ = _read_target(backup, parent, name)
            if actual_meta != meta or data not in (prior, requested):
                raise RuntimeError("A restore target has an unrelated change: " + path)
            targets.append((path, parent, name, ".stock-first-restore-{}-{}".format(ident, index),
                            prior, requested, meta))
        def verify_parent(path, parent):
            current, _name = _target_parent(backup, config_directory, path)
            try:
                a, b = os.fstat(current), os.fstat(parent)
                if (a.st_dev, a.st_ino) != (b.st_dev, b.st_ino):
                    raise RuntimeError("Restore target directory changed.")
            finally:
                os.close(current)
        for path, parent, name, stage, prior, requested, meta in targets:
            if not check_idle():
                raise RuntimeError("Native printer state is not safe for restoration.")
            verify_parent(path, parent)
            _replace_target(backup, parent, name, stage, prior, requested, meta,
                            prior if rollback else requested)
            if hook:
                hook("rollback-published" if rollback else "published")
        for path, parent, name, _stage, prior, requested, meta in targets:
            verify_parent(path, parent)
            data, actual_meta, _ = _read_target(backup, parent, name)
            if data != (prior if rollback else requested) or actual_meta != meta:
                raise RuntimeError("Final restore verification failed: " + path)


def recover_transaction(backup, udisk_root, config_directory, build, check_idle, hook=None,
                        *, verify_build):
    """Roll back an exact approved journal. Caller holds the shared operation lock."""
    ident, entries = _load_transaction(backup, udisk_root, build)
    verify_build()
    if not check_idle():
        raise RuntimeError("Native printer state is not safe for restore recovery.")
    _run_transaction(backup, config_directory, ident, entries, True, check_idle, hook)
    _clear_transaction(backup, udisk_root, build)


def apply_review(backup, bootstrap, udisk_root, config_directory, review_name,
                 review_sha, build, check_idle, confirm, hook=None, *, reference_root):
    """Apply only separately approved exact bytes; never changes the backup.

    Production callers must supply the verified build, fixed configuration root,
    a live native safety check and the shared confirmation implementation.
    """
    if not isinstance(review_name, str) or not re.fullmatch(r"[0-9a-f]{32}\.zip", review_name):
        raise RuntimeError("Choose a private restore review.")
    with bootstrap.operation_lock(udisk_root):
        with contextlib.ExitStack() as stack:
            root = backup._open_directory(udisk_root)
            stack.callback(os.close, root)
            folder = _private_directory(backup, root, REVIEW_DIRECTORY)
            stack.callback(os.close, folder)
            fd = os.open(review_name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=folder)
            stack.callback(os.close, fd)
            before = _private_file(fd, MAX_REVIEW_BYTES + MAX_MANIFEST + 1024 * 1024)
            if backup._mount_id(fd) != backup._mount_id(folder):
                raise RuntimeError("Restore review crosses a mount boundary.")
            with os.fdopen(os.dup(fd), "rb") as stream:
                payload = stream.read(MAX_REVIEW_BYTES + MAX_MANIFEST + 1024 * 1024 + 1)
            if _sha(payload) != review_sha or backup._identity(before) != backup._identity(os.fstat(fd)):
                raise RuntimeError("Restore review changed.")
            import io
            with zipfile.ZipFile(io.BytesIO(payload)) as archive:
                infos = archive.infolist()
                if (len(infos) > 3 * MAX_SELECTION + 1 or len({i.filename for i in infos}) != len(infos)
                        or any(i.compress_type != zipfile.ZIP_STORED or i.flag_bits & 1 for i in infos)):
                    raise RuntimeError("Unsupported restore review.")
                members = {i.filename: i for i in infos}
                if "manifest.json" not in members or members["manifest.json"].file_size > MAX_MANIFEST:
                    raise RuntimeError("Invalid restore review manifest.")
                manifest = json.loads(archive.read("manifest.json"), object_pairs_hook=_unique_pairs)
                if (not isinstance(manifest, dict) or set(manifest) != {"schema", "backup_sha256", "files"}
                        or manifest["schema"] not in (1, 2) or not re.fullmatch(r"[0-9a-f]{64}", str(manifest["backup_sha256"]))
                        or not isinstance(manifest["files"], list)
                        or not 1 <= len(manifest["files"]) <= MAX_SELECTION):
                    raise RuntimeError("Invalid restore review manifest.")
                expected, files, total = {"manifest.json"}, [], 0
                for index, item in enumerate(manifest["files"]):
                    if not isinstance(item, dict) or set(item) != {"path", "previous", "requested"}:
                        raise RuntimeError("Invalid restore review entry.")
                    prior_name, new_name = ("previous/{:04d}".format(index), "requested/{:04d}".format(index))
                    expected.update((prior_name, new_name))
                    if any(n not in members or members[n].file_size > backup.MAX_FILE_BYTES
                           for n in (prior_name, new_name)):
                        raise RuntimeError("Invalid restore review content.")
                    prior, requested = archive.read(prior_name), archive.read(new_name)
                    if manifest["schema"] == 2:
                        diff_name = "diff/{:04d}".format(index)
                        expected.add(diff_name)
                        if (diff_name not in members or members[diff_name].file_size > MAX_DIFF_BYTES
                                or archive.read(diff_name) != _private_diff(item["path"], prior, requested)):
                            raise RuntimeError("Invalid restore comparison.")
                    total += len(prior) + len(requested)
                    old, new = item["previous"], item["requested"]
                    if (total > MAX_REVIEW_BYTES or not isinstance(old, dict) or not isinstance(new, dict)
                            or old.get("sha256") != _sha(prior) or new.get("sha256") != _sha(requested)
                            or not _approved(build, item["path"], _sha(prior), _sha(requested))):
                        raise RuntimeError("This exact native change has not been approved.")
                    files.append((item["path"], old, prior, requested))
                if set(members) != expected or len({f[0] for f in files}) != len(files):
                    raise RuntimeError("Restore review inventory is invalid.")
        entries = []
        for path, old, prior, requested in files:
            parent, name = _target_parent(backup, config_directory, path)
            try:
                current, meta, _ = _read_target(backup, parent, name)
            finally:
                os.close(parent)
            if current != prior or old != dict(meta, kind="file", size=len(prior), sha256=_sha(prior)):
                raise RuntimeError("Current configuration changed since review: " + path)
            entries.append({"path": path, "metadata": meta, "prior": base64.b64encode(prior).decode("ascii"),
                            "requested": base64.b64encode(requested).decode("ascii")})
        journal = {"schema": 1, "id": uuid.uuid4().hex, "build": build, "files": entries}
        ident, decoded = _decode_transaction(journal)
        details = "\n".join("{}  {} -> {}".format(path, _sha(prior), _sha(requested))
                            for path, _meta, prior, requested in decoded)
        if not check_idle() or not confirm("Apply these separately approved configuration changes?\n"
                                            + details):
            return False
        def verify_build():
            return bootstrap.verify_config_restore_build(reference_root, build)
        verify_build()
        if not check_idle():
            raise RuntimeError("Native printer state changed before restoration.")
        _publish_transaction(backup, bootstrap, udisk_root, journal)
        try:
            if hook:
                hook("journal-published")
            _run_transaction(backup, config_directory, ident, decoded, False, check_idle, hook)
            _clear_transaction(backup, udisk_root, build)
            return True
        except BaseException:
            recover_transaction(backup, udisk_root, config_directory, build, check_idle,
                                verify_build=verify_build)
            raise
