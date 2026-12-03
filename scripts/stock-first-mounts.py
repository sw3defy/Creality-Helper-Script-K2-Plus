#!/usr/bin/env python3
"""Fail-closed helpers for exact, independently owned Linux bind mounts.

This module intentionally does not choose paths, change native configuration,
or mount anything on import. Callers must bind every path to a fixed feature
allowlist and a verified transaction/ownership record.
"""

import os
import subprocess


class MountError(RuntimeError):
    """An exact bind mount could not be verified or safely changed."""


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
            raise MountError("A bind path component is unavailable") from error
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


def verify_bind(source, target, *, mountinfo_reader=_read_mountinfo,
                stat_fn=os.stat):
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
    return records[0]


def ensure_bind(source, target, *, runner=subprocess.run,
                mountinfo_reader=_read_mountinfo, stat_fn=os.stat):
    """Create the exact bind mount or accept an already verified one."""
    _validate_path(source)
    _validate_path(target)
    if source == target:
        raise MountError("A directory cannot be bound onto itself")
    records = mount_targets(mountinfo_reader(), target)
    if records:
        return verify_bind(source, target, mountinfo_reader=mountinfo_reader,
                           stat_fn=stat_fn)
    result = runner(["mount", "-o", "bind", source, target], check=False,
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if result.returncode != 0:
        raise MountError("The bind mount command failed")
    return verify_bind(source, target, mountinfo_reader=mountinfo_reader,
                       stat_fn=stat_fn)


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
                stat_fn=stat_fn)
    result = runner(["umount", target], check=False,
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if result.returncode != 0:
        raise MountError("The registered bind mount could not be removed")
    if mount_targets(mountinfo_reader(), target):
        raise MountError("The mount target remains mounted after unmount")
    return True
