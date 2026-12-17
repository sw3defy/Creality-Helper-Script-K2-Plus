#!/usr/bin/env python3
"""Create a private, verified snapshot of the current configuration tree."""

import contextlib
import hashlib
import json
import os
import stat
import uuid
import zipfile
from datetime import datetime, timezone


BACKUP_DIRECTORY = "stock-first-config-backups"
MAX_ENTRIES = 4096
MAX_FILE_BYTES = 8 * 1024 * 1024
MAX_TOTAL_BYTES = 32 * 1024 * 1024
MAX_DEPTH = 32


def _identity(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,
            info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _open_directory(path):
    """Open every component without following links."""
    if not os.path.isabs(path) or not hasattr(os, "O_NOFOLLOW"):
        raise RuntimeError("A safe absolute directory is required.")
    parts = path.split(os.sep)
    if any(part in (".", "..") for part in parts):
        raise RuntimeError("Unsafe directory path.")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    fd = os.open(os.sep, flags)
    try:
        for part in filter(None, parts):
            child = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd = child
        return fd
    except BaseException:
        os.close(fd)
        raise


def _safe_name(name):
    return (name not in ("", ".", "..") and "/" not in name and "\\" not in name
            and not any(ord(char) < 32 or ord(char) == 127 for char in name))


def _mount_id(fd):
    with open("/proc/self/fdinfo/{}".format(fd), encoding="ascii") as stream:
        for line in stream:
            if line.startswith("mnt_id:"):
                return int(line.split(":", 1)[1].strip())
    raise RuntimeError("The configuration mount identity is unavailable.")


def _inventory(root_fd):
    """Inventory only regular files and directories on the same filesystem."""
    result = {}
    root_info = os.fstat(root_fd)
    root_mount = _mount_id(root_fd)
    total = 0

    def visit(fd, prefix, depth):
        nonlocal total
        if depth > MAX_DEPTH:
            raise RuntimeError("The configuration tree is too deep.")
        before = os.fstat(fd)
        if before.st_dev != root_info.st_dev or _mount_id(fd) != root_mount:
            raise RuntimeError("The configuration crosses a filesystem boundary.")
        for name in sorted(os.listdir(fd)):
            if not _safe_name(name):
                raise RuntimeError("The configuration contains an unsafe filename.")
            path = prefix + name
            info = os.stat(name, dir_fd=fd, follow_symlinks=False)
            if info.st_dev != root_info.st_dev:
                raise RuntimeError("The configuration crosses a filesystem boundary.")
            if len(result) >= MAX_ENTRIES:
                raise RuntimeError("The configuration contains too many entries.")
            if stat.S_ISDIR(info.st_mode):
                result[path] = ("directory", _identity(info))
                child = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
                try:
                    if _identity(os.fstat(child)) != _identity(info):
                        raise RuntimeError("The configuration changed during backup.")
                    visit(child, path + "/", depth + 1)
                finally:
                    os.close(child)
            elif stat.S_ISREG(info.st_mode) and info.st_nlink == 1:
                total += info.st_size
                if info.st_size > MAX_FILE_BYTES or total > MAX_TOTAL_BYTES:
                    raise RuntimeError("The configuration exceeds the backup size limit.")
                result[path] = ("file", _identity(info))
            else:
                raise RuntimeError("The configuration contains a link or unsupported file.")
        if _identity(os.fstat(fd)) != _identity(before):
            raise RuntimeError("The configuration changed during backup.")

    visit(root_fd, "", 0)
    return result, total


def _open_file(root_fd, relative):
    parts = relative.split("/")
    if not all(_safe_name(part) for part in parts):
        raise RuntimeError("Unsafe configuration path.")
    fd = os.dup(root_fd)
    try:
        for part in parts[:-1]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = child
        return os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW |
                       getattr(os, "O_NONBLOCK", 0), dir_fd=fd)
    finally:
        os.close(fd)


def _canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
            + "\n").encode("ascii")


def _verify_archive(stream, manifest, manifest_bytes):
    expected = {"manifest.json"} | {"config/" + path for path, entry in manifest.items()
                                    if entry["kind"] == "file"}
    with zipfile.ZipFile(stream, "r") as archive:
        names = archive.namelist()
        if len(names) != len(expected) or set(names) != expected:
            raise RuntimeError("Backup archive entries failed verification.")
        if archive.read("manifest.json") != manifest_bytes:
            raise RuntimeError("Backup manifest failed verification.")
        for path, entry in manifest.items():
            if entry["kind"] != "file":
                continue
            digest = hashlib.sha256()
            with archive.open("config/" + path) as member:
                for chunk in iter(lambda: member.read(65536), b""):
                    digest.update(chunk)
            if digest.hexdigest() != entry["sha256"]:
                raise RuntimeError("Backup content failed verification.")


def create_backup(udisk_root, source_directory, rename_noreplace, progress=None):
    """Publish a new archive without modifying the source or overwriting backups.

    The caller holds the shared operation lock. The destination contains user
    data and is deliberately outside the removable Helper Script installation.
    """
    with contextlib.ExitStack() as stack:
        source_fd = _open_directory(source_directory)
        stack.callback(os.close, source_fd)
        initial_root = _identity(os.fstat(source_fd))
        source_mount = _mount_id(source_fd)
        inventory, total_bytes = _inventory(source_fd)
        udisk_fd = _open_directory(udisk_root)
        stack.callback(os.close, udisk_fd)
        try:
            os.mkdir(BACKUP_DIRECTORY, 0o700, dir_fd=udisk_fd)
            os.fsync(udisk_fd)
        except FileExistsError:
            pass
        destination_fd = os.open(BACKUP_DIRECTORY, os.O_RDONLY | os.O_DIRECTORY |
                                 os.O_NOFOLLOW, dir_fd=udisk_fd)
        stack.callback(os.close, destination_fd)
        destination_info = os.fstat(destination_fd)
        if (destination_info.st_uid != 0 or destination_info.st_gid != 0 or
                stat.S_IMODE(destination_info.st_mode) != 0o700):
            raise RuntimeError("The private backup directory has unsafe permissions.")
        identifier = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex
        partial = "." + identifier + ".partial"
        final = identifier + ".zip"
        fd = os.open(partial, os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                     0o600, dir_fd=destination_fd)
        created = os.fstat(fd)
        published = False
        try:
            os.fchmod(fd, 0o600)
            if created.st_uid != 0 or created.st_gid != 0 or created.st_nlink != 1:
                raise RuntimeError("The backup file has unsafe ownership.")
            with os.fdopen(fd, "w+b", closefd=False) as stream:
                manifest = {}
                done = 0
                files_done = 0
                file_count = sum(kind == "file" for kind, _ in inventory.values())
                with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_STORED) as archive:
                    for path, (kind, identity) in sorted(inventory.items()):
                        entry = {"kind": kind, "mode": stat.S_IMODE(identity[2]),
                                 "uid": identity[3], "gid": identity[4],
                                 "mtime_ns": identity[7]}
                        manifest[path] = entry
                        if kind != "file":
                            continue
                        file_fd = _open_file(source_fd, path)
                        try:
                            if (_identity(os.fstat(file_fd)) != identity or
                                    _mount_id(file_fd) != source_mount):
                                raise RuntimeError("The configuration changed during backup.")
                            digest = hashlib.sha256()
                            with archive.open("config/" + path, "w") as member:
                                while True:
                                    chunk = os.read(file_fd, 65536)
                                    if not chunk:
                                        break
                                    done += len(chunk)
                                    if done > total_bytes:
                                        raise RuntimeError("The configuration grew during backup.")
                                    digest.update(chunk)
                                    member.write(chunk)
                            if _identity(os.fstat(file_fd)) != identity:
                                raise RuntimeError("The configuration changed during backup.")
                            entry.update(size=identity[6], sha256=digest.hexdigest())
                        finally:
                            os.close(file_fd)
                        files_done += 1
                        if progress:
                            progress(files_done, file_count, done, total_bytes)
                    if (_inventory(source_fd)[0] != inventory or
                            _identity(os.fstat(source_fd)) != initial_root):
                        raise RuntimeError("The configuration changed during backup.")
                    check_fd = _open_directory(source_directory)
                    try:
                        if _identity(os.fstat(check_fd)) != initial_root:
                            raise RuntimeError("The configuration root changed during backup.")
                    finally:
                        os.close(check_fd)
                    manifest_bytes = _canonical({"schema": 1, "entries": manifest})
                    archive.writestr("manifest.json", manifest_bytes)
                stream.flush()
                os.fsync(fd)
                stream.seek(0)
                _verify_archive(stream, manifest, manifest_bytes)
            destination_path = os.path.join(udisk_root, BACKUP_DIRECTORY)
            check_fd = _open_directory(destination_path)
            try:
                if (os.fstat(check_fd).st_dev, os.fstat(check_fd).st_ino) != (
                        destination_info.st_dev, destination_info.st_ino):
                    raise RuntimeError("The backup destination changed.")
            finally:
                os.close(check_fd)
            rename_noreplace(os.path.join(destination_path, partial),
                             os.path.join(destination_path, final))
            published = True
            os.fsync(destination_fd)
            return os.path.join(destination_path, final)
        finally:
            os.close(fd)
            if not published:
                with contextlib.suppress(FileNotFoundError):
                    info = os.stat(partial, dir_fd=destination_fd, follow_symlinks=False)
                    if (info.st_dev, info.st_ino) == (created.st_dev, created.st_ino):
                        os.unlink(partial, dir_fd=destination_fd)
                        os.fsync(destination_fd)
