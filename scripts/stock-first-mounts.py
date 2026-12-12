#!/usr/bin/env python3
"""Fail-closed helpers for exact, independently owned Linux bind mounts.

This module intentionally does not choose paths, change native configuration,
or mount anything on import. Callers must bind every path to a fixed feature
allowlist and a verified transaction/ownership record.
"""

import os
import subprocess
import hashlib
import json
import re
import shutil
import tempfile


class MountError(RuntimeError):
    """An exact bind mount could not be verified or safely changed."""


SHA_RE = re.compile(r"^[0-9a-f]{64}$")
PUBLIC_TREE_RE = re.compile(r"^/tmp/stock-first-fluidd-[0-9a-f]{64}$")


def public_tree_path(package_sha256):
    if not SHA_RE.fullmatch(str(package_sha256)):
        raise MountError("The Full Fluidd package identity is invalid")
    return "/tmp/stock-first-fluidd-" + package_sha256


def _helper_script_path_is_safe(path):
    if not isinstance(path, str) or not path.startswith("__stock_first__/"):
        return False
    parts = path.split("/")
    return (len(parts) > 1 and parts[0] == "__stock_first__" and
            all(part not in ("", ".", "..") and
                re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", part)
                for part in parts[1:]))


def _derived_public_files(files, bridge_path, bridge_source, additional_files=None):
    files = dict(files)
    additional_files = {} if additional_files is None else additional_files
    if (not isinstance(additional_files, dict) or
            "index.html" not in files or bridge_path in files):
        raise MountError("The verified Fluidd asset set is incomplete or conflicting")
    if not _helper_script_path_is_safe(bridge_path) or not isinstance(bridge_source, bytes):
        raise MountError("The independently owned Fluidd bridge is invalid")
    page = files["index.html"]
    if not isinstance(page, bytes) or len(page) > 2 * 1024 * 1024:
        raise MountError("The official Fluidd entry document is invalid")
    match = re.search(rb"</head\s*>", page, re.IGNORECASE)
    if match is None:
        raise MountError("The official Fluidd entry document has no head close tag")
    script_paths = [bridge_path]
    for relative, data in additional_files.items():
        if (not _helper_script_path_is_safe(relative) or
                relative in files or relative == bridge_path or
                not isinstance(data, bytes)):
            raise MountError("An independently owned Fluidd script is invalid")
        script_paths.append(relative)
    tags = "".join("<script src=\"/{}\"></script>".format(path)
                   for path in script_paths)
    tag = tags.encode("ascii")
    files["index.html"] = page[:match.start()] + tag + page[match.start():]
    files[bridge_path] = bridge_source
    files.update(additional_files)
    for relative, data in files.items():
        if (not isinstance(relative, str) or not relative or relative.startswith("/") or
                "\\" in relative or "\x00" in relative or
                any(part in ("", ".", "..") for part in relative.split("/")) or
                not isinstance(data, bytes)):
            raise MountError("The official Fluidd file set contains an unsafe entry")
    return files


def public_tree_digest(files, bridge_path, bridge_source, *, uid=0, gid=0,
                       additional_files=None):
    """Compute the expected public tree digest before publishing any files."""
    derived = _derived_public_files(files, bridge_path, bridge_source,
                                   additional_files=additional_files)
    records = {}
    directories = set()
    for relative, data in derived.items():
        parts = relative.split("/")
        for index in range(1, len(parts)):
            directories.add("/".join(parts[:index]))
        records[relative] = ("file", 0o644, uid, gid,
                            hashlib.sha256(data).hexdigest())
    for directory in directories:
        records[directory] = ("directory", 0o755, uid, gid, "")
    normalized = [(path, *records[path]) for path in sorted(records)]
    encoded = json.dumps(normalized, ensure_ascii=True,
                         separators=(",", ":")).encode("ascii")
    return hashlib.sha256(encoded).hexdigest()


def _validate_path(path):
    if (not isinstance(path, str) or not path or not os.path.isabs(path) or
            os.path.normpath(path) != path or ".." in path.split(os.sep)):
        raise MountError("A bind path is not a normalized absolute path")
    current = os.path.sep
    for component in path.strip(os.path.sep).split(os.path.sep):
        if not component:
            continue
        current = os.path.join(current, component)
        try:
            info = os.lstat(current)
        except OSError as error:
            raise MountError(
                "A bind path component is unavailable: {}".format(current)) from error
        if os.path.islink(current):
            raise MountError("Symlink components are not accepted in bind paths")
        if current != path and not os.path.isdir(current):
            raise MountError("A bind path parent is not a directory")
        if current == path and not os.path.isdir(current):
            raise MountError("A bind source or target is not a directory")
    return path


def _unescape_mountinfo(value):
    """Decode the three octal escapes specified for /proc/*/mountinfo."""
    for escaped, decoded in (("\\040", " "), ("\\011", "\t"),
                             ("\\012", "\n"), ("\\134", "\\")):
        value = value.replace(escaped, decoded)
    return value


def mount_targets(mountinfo_text, target):
    """Return mountinfo records whose mount point exactly equals target."""
    target = os.path.normpath(target)
    matches = []
    for line in mountinfo_text.splitlines():
        fields = line.split()
        try:
            separator = fields.index("-")
        except ValueError:
            continue
        if separator < 6 or len(fields) < separator + 3:
            continue
        if os.path.normpath(_unescape_mountinfo(fields[4])) != target:
            continue
        matches.append({
            "mount_id": fields[0],
            "parent_id": fields[1],
            "device": fields[2],
            "root": _unescape_mountinfo(fields[3]),
            "target": _unescape_mountinfo(fields[4]),
            "mount_options": fields[5],
            "filesystem": fields[separator + 1],
            "source": _unescape_mountinfo(fields[separator + 2]),
            "super_options": " ".join(fields[separator + 3:]),
        })
    return matches


def _read_mountinfo(path="/proc/self/mountinfo"):
    with open(path, "r", encoding="utf-8") as stream:
        return stream.read()


def _same_bind_source(source, target, stat_fn=os.stat):
    try:
        source_info = stat_fn(source)
        target_info = stat_fn(target)
    except OSError as error:
        raise MountError("The registered bind source or target is unavailable") from error
    return (source_info.st_dev == target_info.st_dev and
            source_info.st_ino == target_info.st_ino)


def tree_digest(root):
    """Hash a regular-file/directory tree, rejecting links and special files."""
    _validate_path(root)
    records = []
    for current, dirs, files in os.walk(root, topdown=True, followlinks=False):
        dirs.sort()
        files.sort()
        for name in dirs + files:
            path = os.path.join(current, name)
            info = os.lstat(path)
            relative = os.path.relpath(path, root).replace(os.sep, "/")
            mode = info.st_mode
            if os.path.islink(path):
                raise MountError("Links are not accepted in a mounted web tree")
            if os.path.isdir(path):
                kind = "directory"
                digest = ""
            elif os.path.isfile(path):
                kind = "file"
                hasher = hashlib.sha256()
                with open(path, "rb") as stream:
                    for block in iter(lambda: stream.read(1024 * 1024), b""):
                        hasher.update(block)
                digest = hasher.hexdigest()
            else:
                raise MountError("Special files are not accepted in a mounted web tree")
            records.append((relative, kind, mode & 0o777, info.st_uid, info.st_gid, digest))
    records.sort(key=lambda item: item[0])
    encoded = json.dumps(records, ensure_ascii=True, separators=(",", ":")).encode("ascii")
    return hashlib.sha256(encoded).hexdigest()


def publish_public_tree(files, destination, bridge_path, bridge_source, *,
                        expected_digest=None, uid=None, gid=None,
                        additional_files=None):
    """Atomically publish a public static tree from verified in-memory assets.

    The caller must pass assets already checked against the official release
    manifest. The official index bytes are derived only in the staged copy.
    Existing destinations are accepted only when their complete tree digest
    already matches; unknown trees are never replaced.
    """
    if not isinstance(destination, str) or not PUBLIC_TREE_RE.fullmatch(destination):
        raise MountError("The public Fluidd staging path is outside its fixed allowlist")
    _validate_path(os.path.dirname(destination))
    if not isinstance(bridge_path, str) or not bridge_path.startswith("__stock_first__/"):
        raise MountError("The authentication bridge path is invalid")
    if uid is None:
        uid = os.geteuid()
    if gid is None:
        gid = os.getegid()
    if type(uid) is not int or type(gid) is not int:
        raise MountError("Public tree ownership is invalid")
    files = _derived_public_files(files, bridge_path, bridge_source,
                                  additional_files=additional_files)

    if os.path.lexists(destination):
        if os.path.islink(destination) or not os.path.isdir(destination):
            raise MountError("The public Fluidd destination is occupied by an unknown path")
        existing_digest = tree_digest(destination)
        if not expected_digest or existing_digest != expected_digest:
            raise MountError("The existing public Fluidd tree differs from its manifest")
        return existing_digest

    parent = os.path.dirname(destination)
    stage = tempfile.mkdtemp(prefix=".stock-first-fluidd-stage-", dir=parent)
    try:
        os.chown(stage, uid, gid)
        os.chmod(stage, 0o755)
        for relative, data in sorted(files.items()):
            target = os.path.join(stage, *relative.split("/"))
            directory = os.path.dirname(target)
            os.makedirs(directory, mode=0o755, exist_ok=True)
            os.chown(directory, uid, gid)
            os.chmod(directory, 0o755)
            fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
            try:
                os.fchown(fd, uid, gid)
                os.fchmod(fd, 0o644)
                with os.fdopen(fd, "wb", closefd=False) as stream:
                    stream.write(data)
                    stream.flush()
                    os.fsync(stream.fileno())
            finally:
                os.close(fd)
        digest = tree_digest(stage)
        if expected_digest and digest != expected_digest:
            raise MountError("The staged public Fluidd tree differs from its manifest")
        os.rename(stage, destination)
        stage = None
        if tree_digest(destination) != digest:
            raise MountError("The published public Fluidd tree failed verification")
        return digest
    finally:
        if stage and os.path.isdir(stage) and not os.path.islink(stage):
            shutil.rmtree(stage)


def remove_public_tree(destination, expected_digest):
    """Remove only the exact, digest-verified public staging directory."""
    if not SHA_RE.fullmatch(str(expected_digest)):
        raise MountError("The public Fluidd removal digest is invalid")
    _validate_path(os.path.dirname(destination))
    if not PUBLIC_TREE_RE.fullmatch(destination):
        raise MountError("The public Fluidd removal path is outside its fixed allowlist")
    if not os.path.lexists(destination):
        return False
    actual = tree_digest(destination)
    if actual != expected_digest:
        raise MountError("The public Fluidd tree changed; it was preserved for review")
    shutil.rmtree(destination)
    if os.path.lexists(destination):
        raise MountError("The public Fluidd staging tree remains after removal")
    return True


def verify_bind(source, target, *, mountinfo_reader=_read_mountinfo,
                stat_fn=os.stat, read_only=False):
    """Verify one exact target mount and that its root is the source inode."""
    _validate_path(source)
    _validate_path(target)
    if source == target:
        raise MountError("A directory cannot be bound onto itself")
    records = mount_targets(mountinfo_reader(), target)
    if len(records) != 1:
        raise MountError("The mount target is absent or has stacked/ambiguous mounts")
    if not _same_bind_source(source, target, stat_fn=stat_fn):
        raise MountError("The mounted target does not resolve to the registered source")
    record = records[0]
    options = set(record["mount_options"].split(","))
    if read_only and "ro" not in options:
        raise MountError("The registered bind mount is not read-only")
    return record


def ensure_bind(source, target, *, runner=subprocess.run,
                mountinfo_reader=_read_mountinfo, stat_fn=os.stat,
                read_only=True):
    """Create the exact bind mount or accept an already verified one."""
    _validate_path(source)
    _validate_path(target)
    if source == target:
        raise MountError("A directory cannot be bound onto itself")
    records = mount_targets(mountinfo_reader(), target)
    if records:
        return verify_bind(source, target, mountinfo_reader=mountinfo_reader,
                           stat_fn=stat_fn, read_only=read_only)
    result = runner(["mount", "-o", "bind", source, target], check=False,
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if result.returncode != 0:
        raise MountError("The bind mount command failed")
    if read_only:
        result = runner(["mount", "-o", "remount,bind,ro", source, target],
                        check=False, stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE, text=True)
        if result.returncode != 0:
            try:
                runner(["umount", target], check=False,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                       text=True)
            finally:
                raise MountError("The bind mount could not be made read-only")
    return verify_bind(source, target, mountinfo_reader=mountinfo_reader,
                       stat_fn=stat_fn, read_only=read_only)


def remove_bind(source, target, *, runner=subprocess.run,
                mountinfo_reader=_read_mountinfo, stat_fn=os.stat):
    """Unmount only when the live mount is the exact registered bind mount."""
    _validate_path(source)
    _validate_path(target)
    if source == target:
        raise MountError("A directory cannot be bound onto itself")
    records = mount_targets(mountinfo_reader(), target)
    if not records:
        return False
    verify_bind(source, target, mountinfo_reader=mountinfo_reader,
                stat_fn=stat_fn, read_only=True)
    result = runner(["umount", target], check=False,
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if result.returncode != 0:
        raise MountError("The registered bind mount could not be removed")
    if mount_targets(mountinfo_reader(), target):
        raise MountError("The mount target remains mounted after unmount")
    return True


def fluidd_mount_active(native_view, full_source, target, *,
                        expected_native_digest=None, expected_full_digest=None,
                        mountinfo_reader=_read_mountinfo, stat_fn=os.stat):
    """Verify the complete two-mount Fluidd presentation, without mutation."""
    view_records = mount_targets(mountinfo_reader(), native_view)
    target_records = mount_targets(mountinfo_reader(), target)
    if len(view_records) != 1 or len(target_records) != 1:
        return False
    verify_bind(full_source, target, mountinfo_reader=mountinfo_reader,
                stat_fn=stat_fn, read_only=True)
    if "ro" not in set(view_records[0]["mount_options"].split(",")):
        raise MountError("The native verification view is not read-only")
    if expected_native_digest and tree_digest(native_view) != expected_native_digest:
        raise MountError("The preserved native Fluidd tree differs from its reference")
    if expected_full_digest and tree_digest(target) != expected_full_digest:
        raise MountError("The active Full Fluidd tree differs from its package")
    return True


def _fluidd_view_marker(expected_full_digest):
    if not SHA_RE.fullmatch(str(expected_full_digest)):
        raise MountError("The Full Fluidd mountpoint identity is invalid")
    return ("Stock First Fluidd native view\n" + expected_full_digest + "\n").encode("ascii")


def _prepare_fluidd_view(native_view, expected_full_digest):
    """Create and verify the exact, empty native-view mountpoint."""
    expected = _fluidd_view_marker(expected_full_digest)
    marker = os.path.join(native_view, ".stock-first-fluidd-route-owner")
    created = False
    if not os.path.lexists(native_view):
        _validate_path(os.path.dirname(native_view))
        os.mkdir(native_view, 0o700)
        created = True
        os.chown(native_view, os.geteuid(), os.getegid())
        os.chmod(native_view, 0o700)
    try:
        _validate_path(native_view)
        directory_info = os.lstat(native_view)
        if (directory_info.st_uid != os.geteuid() or
                directory_info.st_gid != os.getegid() or
                (directory_info.st_mode & 0o777) != 0o700):
            raise MountError("The native Fluidd mountpoint ownership is not verified")
        if created:
            flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
            if hasattr(os, "O_NOFOLLOW"):
                flags |= os.O_NOFOLLOW
            fd = os.open(marker, flags, 0o600)
            try:
                os.fchown(fd, os.geteuid(), os.getegid())
                os.fchmod(fd, 0o600)
                with os.fdopen(os.dup(fd), "wb") as stream:
                    stream.write(expected)
                    stream.flush()
                    os.fsync(stream.fileno())
                os.fsync(fd)
            finally:
                os.close(fd)
        elif not os.path.lexists(marker):
            raise MountError("An unowned directory blocks the native Fluidd mountpoint")
        marker_info = os.lstat(marker)
        if (not os.path.isfile(marker) or os.path.islink(marker) or
                marker_info.st_uid != os.geteuid() or marker_info.st_gid != os.getegid() or
                (marker_info.st_mode & 0o777) != 0o600):
            raise MountError("The native Fluidd mountpoint marker is not verified")
        with open(marker, "rb") as stream:
            if stream.read(len(expected) + 1) != expected:
                raise MountError("The native Fluidd mountpoint marker identity changed")
        if set(os.listdir(native_view)) != {os.path.basename(marker)}:
            raise MountError("Unknown content blocks the native Fluidd mountpoint")
    except BaseException:
        if created:
            try:
                if os.path.isdir(native_view) and not os.listdir(native_view):
                    os.rmdir(native_view)
            except OSError:
                pass
        raise


def _remove_fluidd_view_marker(native_view, expected_full_digest):
    """Remove only the verified route marker and its now-empty mountpoint."""
    if not os.path.lexists(native_view):
        return False
    _validate_path(native_view)
    directory_info = os.lstat(native_view)
    if (directory_info.st_uid != os.geteuid() or directory_info.st_gid != os.getegid() or
            (directory_info.st_mode & 0o777) != 0o700):
        raise MountError("The native Fluidd mountpoint ownership is not verified")
    marker = os.path.join(native_view, ".stock-first-fluidd-route-owner")
    expected = _fluidd_view_marker(expected_full_digest)
    if not os.path.lexists(marker):
        raise MountError("The native Fluidd mountpoint marker is not verified")
    marker_info = os.lstat(marker)
    if (not os.path.isfile(marker) or os.path.islink(marker) or
            marker_info.st_uid != os.geteuid() or marker_info.st_gid != os.getegid() or
            (marker_info.st_mode & 0o777) != 0o600):
        raise MountError("The native Fluidd mountpoint marker is not verified")
    with open(marker, "rb") as stream:
        if stream.read(len(expected) + 1) != expected:
            raise MountError("The native Fluidd mountpoint marker identity changed")
    if set(os.listdir(native_view)) != {os.path.basename(marker)}:
        raise MountError("Unknown content blocks native Fluidd mountpoint cleanup")
    os.unlink(marker)
    os.rmdir(native_view)
    return True


def activate_fluidd(native_root, native_view, full_source, target,
                    expected_native_digest, expected_full_digest, *,
                    runner=subprocess.run, mountinfo_reader=_read_mountinfo,
                    stat_fn=os.stat):
    """Expose Full Fluidd while retaining a read-only verified native view."""
    for path in (native_root, full_source, target):
        _validate_path(path)
    if len(expected_native_digest) != 64 or len(expected_full_digest) != 64:
        raise MountError("A pinned tree digest is malformed")
    if (tree_digest(full_source) != expected_full_digest):
        raise MountError("The Full Fluidd source tree differs from its manifest")

    view_records = mount_targets(mountinfo_reader(), native_view)
    target_records = mount_targets(mountinfo_reader(), target)
    if len(view_records) > 1 or len(target_records) > 1:
        raise MountError("A Fluidd route contains stacked or ambiguous mounts")
    if target_records:
        if not view_records:
            raise MountError("A Full Fluidd mount has no registered native verification view")
        _validate_path(native_view)
        verify_bind(full_source, target, mountinfo_reader=mountinfo_reader,
                    stat_fn=stat_fn, read_only=True)
        if tree_digest(native_view) != expected_native_digest:
            raise MountError("The preserved native Fluidd tree differs from its reference")
        if tree_digest(target) != expected_full_digest:
            raise MountError("The mounted Full Fluidd tree differs from its package")
        return True

    if view_records:
        _validate_path(native_view)
        if tree_digest(native_view) != expected_native_digest:
            raise MountError("An existing native verification mount is not the approved tree")
    else:
        if tree_digest(native_root) != expected_native_digest:
            raise MountError("The live native Fluidd tree differs from its approved reference")
    try:
        if not view_records:
            _prepare_fluidd_view(native_view, expected_full_digest)
            ensure_bind(native_root, native_view, runner=runner,
                        mountinfo_reader=mountinfo_reader, stat_fn=stat_fn,
                        read_only=True)
            if tree_digest(native_view) != expected_native_digest:
                raise MountError("The native verification view failed its digest check")
        ensure_bind(full_source, target, runner=runner,
                    mountinfo_reader=mountinfo_reader, stat_fn=stat_fn,
                    read_only=True)
        if tree_digest(native_view) != expected_native_digest:
            raise MountError("The native verification view changed during activation")
        if tree_digest(target) != expected_full_digest:
            raise MountError("The active Full Fluidd tree failed verification")
    except BaseException as error:
        try:
            restore_fluidd(native_root, native_view, full_source, target,
                           expected_native_digest, expected_full_digest,
                           runner=runner, mountinfo_reader=mountinfo_reader,
                           stat_fn=stat_fn)
        except MountError as rollback_error:
            raise MountError("Fluidd activation failed and exact-route rollback needs review") from rollback_error
        raise error
    return True


def restore_fluidd(native_root, native_view, full_source, target,
                    expected_native_digest, expected_full_digest, *,
                    runner=subprocess.run, mountinfo_reader=_read_mountinfo,
                    stat_fn=os.stat):
    """Restore native Fluidd only after both exact owned mount checks pass."""
    for path in (native_root, target):
        _validate_path(path)
    view_records = mount_targets(mountinfo_reader(), native_view)
    target_records = mount_targets(mountinfo_reader(), target)
    if os.path.lexists(native_view):
        _validate_path(native_view)
    if len(view_records) > 1 or len(target_records) > 1:
        raise MountError("A Fluidd route contains stacked or ambiguous mounts")
    if target_records:
        if not view_records:
            raise MountError("A foreign or stale Full Fluidd mount blocks restoration")
        _validate_path(full_source)
        verify_bind(full_source, target, mountinfo_reader=mountinfo_reader,
                    stat_fn=stat_fn, read_only=True)
        # A digest failure must not keep native Fluidd hidden when the live
        # mount is still the exact registered, read-only Full Fluidd source.
        remove_bind(full_source, target, runner=runner,
                    mountinfo_reader=mountinfo_reader, stat_fn=stat_fn)
        if tree_digest(native_root) != expected_native_digest:
            raise MountError("The original native Fluidd tree did not reappear intact")
    elif not view_records:
        if tree_digest(native_root) != expected_native_digest:
            raise MountError("The unmounted native Fluidd tree differs from its reference")
        _remove_fluidd_view_marker(native_view, expected_full_digest)
        return False
    if view_records:
        verify_bind(native_root, native_view, mountinfo_reader=mountinfo_reader,
                    stat_fn=stat_fn, read_only=True)
        if tree_digest(native_view) != expected_native_digest:
            raise MountError("The preserved native Fluidd view failed verification")
        remove_bind(native_root, native_view, runner=runner,
                    mountinfo_reader=mountinfo_reader, stat_fn=stat_fn)
    if tree_digest(native_root) != expected_native_digest:
        raise MountError("Native Fluidd failed its post-restoration digest check")
    _remove_fluidd_view_marker(native_view, expected_full_digest)
    return True
