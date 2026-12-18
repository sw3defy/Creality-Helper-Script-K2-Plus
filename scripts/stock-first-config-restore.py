#!/usr/bin/env python3
"""Prepare private, selective restore reviews without changing native files.

Applying a review to native configuration requires a separately approved,
path-specific change. This module deliberately has no native write operation.
"""

import contextlib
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
                manifest = {"schema": 1, "backup_sha256": digest, "files": []}
                total = 0
                with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_STORED) as out:
                    for index, path in enumerate(selected):
                        current, current_meta = _current_file(backup, config, path)
                        requested = archive.read("config/" + path)
                        if hashlib.sha256(requested).hexdigest() != entries[path]["sha256"]:
                            raise RuntimeError("Selected backup content failed verification.")
                        total += len(current) + len(requested)
                        if total > MAX_REVIEW_BYTES:
                            raise RuntimeError("The selected review exceeds the size limit.")
                        current_meta["sha256"] = hashlib.sha256(current).hexdigest()
                        out.writestr("requested/{:04d}".format(index), requested)
                        out.writestr("previous/{:04d}".format(index), current)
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
