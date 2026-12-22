#!/usr/bin/env python3

import os
import sys
import datetime
import math

sys.dont_write_bytecode = True

import stat
import json
import hashlib
import configparser
import importlib.util
import io
import re
from collections import Counter

ROOTS = (
    "/etc/nginx",
    "/usr/share/klipper/klippy",
    "/usr/share/klipper/config",
    "/usr/share/moonraker",
    "/etc/init.d",
    "/etc/rc.d",
    "/etc/rc.local",
)
NGINX_ROOT = "/etc/nginx"
NGINX_CONFIG_PATH = "/etc/nginx/nginx.conf"
NGINX_ROM_CONFIG_PATH = "/rom/etc/nginx/nginx.conf"
NGINX_RUNTIME_DIRECTORIES = (
    "/etc/nginx/scgi_temp",
    "/etc/nginx/uwsgi_temp",
)

CONFIG_ROOT = "/mnt/UDISK/printer_data/config"

CONFIG_NAMES = (
    "printer.cfg",
    "gcode_macro.cfg",
    "motor_control.cfg",
    "sensorless.cfg",
    "printer_params.cfg",
    "box.cfg",
)

NATIVE_CONFIG = "/usr/share/moonraker/moonraker.conf"
NATIVE_BACKUP = "/usr/share/moonraker/.moonraker.conf.bkp"
IDENTITY_FILES = (
    "/etc/openwrt_release",
    "/etc/openwrt_version",
    "/etc/os-release",
)
OS_RELEASE_TARGET = "../usr/lib/os-release"
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
SAVE_CONFIG_MARKER = "#*# <---------------------- SAVE_CONFIG ---------------------->"
SAVE_CONFIG_NOTICE = (
    "#*# DO NOT EDIT THIS BLOCK OR BELOW. The contents are auto-generated.")
SAVE_CONFIG_FIELDS = {
    "auto_addr": {"mb_addr_table_uniids"},
    "input_shaper": {
        "shaper_type_x", "shaper_freq_x", "shaper_type_y", "shaper_freq_y"
    },
    "box": {"cut_pos_x"},
    "bed_mesh default": {
        "version", "points", "x_count", "y_count", "mesh_x_pps",
        "mesh_y_pps", "algo", "tension", "min_x", "max_x", "min_y",
        "max_y",
    },
}
BACKUP_RE = re.compile(r"^printer-([0-9]{8})_([0-9]{6})\.cfg$")
PROCD_PATHS = {
    "/etc/init.d/stock-first-github-backup": ("file", 0o755, None),
    "/etc/rc.d/S99stock-first-github-backup": ("symlink", 0o777, "../init.d/stock-first-github-backup"),
    "/etc/rc.d/K15stock-first-github-backup": ("symlink", 0o777, "../init.d/stock-first-github-backup"),
    "/etc/init.d/stock-first-octoeverywhere": ("file", 0o755, None),
    "/etc/rc.d/S100stock-first-octoeverywhere": ("symlink", 0o777, "../init.d/stock-first-octoeverywhere"),
    "/etc/rc.d/K16stock-first-octoeverywhere": ("symlink", 0o777, "../init.d/stock-first-octoeverywhere"),
    "/etc/init.d/stock-first-mobileraker": ("file", 0o755, None),
    "/etc/rc.d/S101stock-first-mobileraker": ("symlink", 0o777, "../init.d/stock-first-mobileraker"),
    "/etc/rc.d/K17stock-first-mobileraker": ("symlink", 0o777, "../init.d/stock-first-mobileraker"),
    "/etc/init.d/stock-first-fluidd": ("file", 0o755, None),
    "/etc/rc.d/S95stock-first-fluidd": ("symlink", 0o777,
                                          "../init.d/stock-first-fluidd"),
    "/etc/rc.d/K10stock-first-fluidd": ("symlink", 0o777,
                                          "../init.d/stock-first-fluidd"),
    "/etc/init.d/stock-first-mainsail": ("file", 0o755, None),
    "/etc/rc.d/S96stock-first-mainsail": ("symlink", 0o777,
                                            "../init.d/stock-first-mainsail"),
    "/etc/rc.d/K11stock-first-mainsail": ("symlink", 0o777,
                                            "../init.d/stock-first-mainsail"),
    "/etc/init.d/stock-first-camera": ("file", 0o755, None),
    "/etc/rc.d/S97stock-first-camera": ("symlink", 0o777,
                                          "../init.d/stock-first-camera"),
    "/etc/rc.d/K12stock-first-camera": ("symlink", 0o777,
                                          "../init.d/stock-first-camera"),
    "/etc/init.d/stock-first-timelapse-standalone": ("file", 0o755, None),
    "/etc/rc.d/S98stock-first-timelapse-standalone": (
        "symlink", 0o777, "../init.d/stock-first-timelapse-standalone"),
    "/etc/rc.d/K13stock-first-timelapse-standalone": (
        "symlink", 0o777, "../init.d/stock-first-timelapse-standalone"),
}
FLOAT_RE = re.compile(r"^[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?$")
INTEGER_RE = re.compile(r"^[0-9]+$")
SHAPER_TYPES = {"zv", "mzv", "zvd", "ei", "2hump_ei", "3hump_ei"}
# Verified in this firmware's Creality auto_addr_wrapper.py: the active MB
# table has four entries, and each UNIID is limited to twelve bytes.
AUTO_ADDR_TABLE_SIZE = 4
AUTO_ADDR_MAX_UNIID_BYTES = 12
AUTO_ADDR_BYTE_ROW_RE = re.compile(
    r"(?:  )?0x[0-9A-F]{2}(?:, 0x[0-9A-F]{2}){0,11}$")

def _unique_pairs(items):
    value = {}
    for key, item in items:
        if key in value:
            raise RuntimeError("Duplicate JSON key")
        value[key] = item
    return value


def load_json_unique(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f, object_pairs_hook=_unique_pairs)

def validate_entry(entry):
    if not isinstance(entry, dict):
        raise RuntimeError("Malformed reference metadata")
    kind = entry.get("type")
    fields = {
        "file": {"type", "mode", "uid", "gid", "sha256"},
        "directory": {"type", "mode", "uid", "gid"},
        "symlink": {"type", "mode", "uid", "gid", "target"},
    }
    if kind not in fields or set(entry) != fields[kind]:
        raise RuntimeError("Malformed reference metadata")
    if (type(entry["mode"]) is not int or entry["mode"] < 0 or
            entry["mode"] > 0o7777 or type(entry["uid"]) is not int or
            entry["uid"] < 0 or type(entry["gid"]) is not int or
            entry["gid"] < 0):
        raise RuntimeError("Malformed reference metadata")
    if kind == "file" and (not isinstance(entry["sha256"], str) or
                            not SHA256_RE.fullmatch(entry["sha256"])):
        raise RuntimeError("Malformed reference metadata")
    if kind == "symlink" and not isinstance(entry["target"], str):
        raise RuntimeError("Malformed reference metadata")

def validate_reference_metadata(baseline):
    if (not isinstance(baseline, dict) or
            set(baseline) != {"schema", "created_utc", "firmware",
                              "configuration", "identity", "build_fingerprint"}):
        raise RuntimeError("Malformed baseline metadata")
    if (type(baseline["schema"]) is not int or baseline["schema"] != 3 or
            not isinstance(baseline["created_utc"], str) or
            not SHA256_RE.fullmatch(str(baseline["build_fingerprint"]))):
        raise RuntimeError("Malformed baseline metadata")
    for label in ("firmware", "configuration"):
        entries = baseline[label]
        if not isinstance(entries, dict):
            raise RuntimeError("Malformed baseline metadata")
        for path, entry in entries.items():
            if not isinstance(path, str) or not path.startswith("/"):
                raise RuntimeError("Malformed reference path")
            validate_entry(entry)
    identity = baseline["identity"]
    if (not isinstance(identity, dict) or
            set(identity) != {"architecture", "kernel", "build_files", "rom_template"} or
            not isinstance(identity["architecture"], str) or
            not isinstance(identity["kernel"], str) or
            not isinstance(identity["rom_template"], str) or
            not isinstance(identity["build_files"], dict)):
        raise RuntimeError("Malformed baseline identity")
    for path, checksum in identity["build_files"].items():
        if (not isinstance(path, str) or not path.startswith("/") or
                not isinstance(checksum, str) or not SHA256_RE.fullmatch(checksum)):
            raise RuntimeError("Malformed baseline identity")

def digest(path):
    h = hashlib.sha256()

    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1048576), b""):
            h.update(chunk)

    return h.hexdigest()

def _secure_rom_directory(rom_root, relative):
    path = rom_root
    components = [part for part in relative.split(os.sep) if part]
    for component in components:
        path = os.path.join(path, component)
        try:
            info = os.lstat(path)
        except FileNotFoundError as error:
            raise RuntimeError("Invalid firmware identity destination directory: " + path) from error
        if stat.S_ISLNK(info.st_mode):
            raise RuntimeError("Invalid firmware identity destination: symlinked directory " + path)
        if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or
                info.st_gid != 0 or stat.S_IMODE(info.st_mode) & 0o022):
            raise RuntimeError("Invalid firmware identity destination directory: " + path)
    return path

def validate_identity_files(rom_root="/rom"):
    """Validate the known ROM identity files and return their content hashes."""
    try:
        root_info = os.lstat(rom_root)
    except FileNotFoundError as error:
        raise RuntimeError("Missing read-only ROM root") from error
    if (stat.S_ISLNK(root_info.st_mode) or not stat.S_ISDIR(root_info.st_mode) or
            root_info.st_uid != 0 or root_info.st_gid != 0 or
            stat.S_IMODE(root_info.st_mode) & 0o022):
        raise RuntimeError("Invalid firmware identity ROM root")

    _secure_rom_directory(rom_root, "etc")
    result = {}
    for logical in IDENTITY_FILES:
        path = os.path.join(rom_root, logical.lstrip("/"))
        try:
            info = os.lstat(path)
        except FileNotFoundError as error:
            raise RuntimeError("Missing firmware identity file: " + logical) from error
        if logical == "/etc/os-release" and stat.S_ISLNK(info.st_mode):
            target = os.readlink(path)
            if target != OS_RELEASE_TARGET:
                raise RuntimeError("Unsupported firmware identity symlink target: " + logical)
            usr_lib = _secure_rom_directory(
                rom_root, os.path.join("usr", "lib"))
            resolved = os.path.realpath(path)
            real_root = os.path.realpath(rom_root)
            expected = os.path.join(real_root, "usr", "lib", "os-release")
            try:
                inside_rom = os.path.commonpath((real_root, resolved)) == real_root
            except ValueError:
                inside_rom = False
            if not inside_rom or resolved != os.path.realpath(expected):
                raise RuntimeError("Invalid firmware identity symlink destination: " + logical)
            destination = os.path.join(usr_lib, "os-release")
            try:
                destination_info = os.lstat(destination)
            except FileNotFoundError as error:
                raise RuntimeError("Invalid firmware identity symlink destination: missing " + destination) from error
            if stat.S_ISLNK(destination_info.st_mode) or not stat.S_ISREG(destination_info.st_mode):
                raise RuntimeError("Invalid firmware identity symlink destination: not a regular file " + destination)
            result["/rom" + logical] = digest(destination)
            continue
        if stat.S_ISLNK(info.st_mode):
            raise RuntimeError("Unsupported firmware identity symlink: " + logical)
        if not stat.S_ISREG(info.st_mode):
            raise RuntimeError("Invalid firmware identity file destination: " + logical)
        result["/rom" + logical] = digest(path)
    return result

def check_parents(path):
    parent = os.path.dirname(path)

    while parent != "/":
        info = os.lstat(parent)

        if not stat.S_ISDIR(info.st_mode):
            raise RuntimeError(
                "Invalid parent directory: " + parent
            )

        parent = os.path.dirname(parent)

def metadata(path):
    check_parents(path)

    info = os.lstat(path)

    entry = {
        "mode": stat.S_IMODE(info.st_mode),
        "uid": info.st_uid,
        "gid": info.st_gid,
    }

    if stat.S_ISREG(info.st_mode):
        entry["type"] = "file"
        entry["sha256"] = digest(path)

    elif stat.S_ISDIR(info.st_mode):
        entry["type"] = "directory"

    elif stat.S_ISLNK(info.st_mode):
        entry["type"] = "symlink"
        entry["target"] = os.readlink(path)

    else:
        entry["type"] = "unsupported"

    return entry

def _stat_identity(info):
    try:
        return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,
                info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns)
    except AttributeError:
        return tuple(getattr(info, field, None) for field in (
            "st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
            "st_size", "st_mtime_ns", "st_ctime_ns"))

def _stat_object_identity(info):
    try:
        return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid)
    except AttributeError:
        return tuple(getattr(info, field, None) for field in (
            "st_dev", "st_ino", "st_mode", "st_uid", "st_gid"))

def _entry_metadata(info):
    return {
        "mode": stat.S_IMODE(info.st_mode),
        "uid": info.st_uid,
        "gid": info.st_gid,
    }


def _native_code_path(path):
    # Configuration, databases, startup scripts and nginx are always hashed
    # live. ROM-identical code and static web assets can reuse a digest only
    # after checking the same open-file identity within this transaction.
    return (path.startswith(("/usr/share/klipper/klippy/",
                              "/usr/share/moonraker/")) and
        (path.endswith((".py", ".so", ".js", ".css", ".html", ".svg", ".png",
                        ".jpg", ".jpeg", ".gif", ".ico", ".woff", ".woff2")) or
         re.search(r"\.so(?:\.[0-9]+)+$", os.path.basename(path)) is not None))


def _active_mount_identity():
    """Bind transaction evidence to the live mount namespace, or disable reuse."""
    try:
        with open("/proc/self/mountinfo", "rb") as stream:
            data = stream.read(2 * 1024 * 1024 + 1)
        if not data or len(data) > 2 * 1024 * 1024:
            return None
        root = os.stat("/")
        return (root.st_dev, root.st_ino, hashlib.sha256(data).hexdigest())
    except OSError:
        return None


def _transaction_code_evidence(cache, rom, mount_identity):
    """Never carry code evidence across a mount or transaction boundary."""
    if cache is None or mount_identity is None or not _descriptor_walk_supported():
        return None
    previous = cache.get("files", {}) if cache.get("identity") == mount_identity else {}
    return {"previous": previous, "next": {}, "rom": rom, "reused": 0}

def _descriptor_walk_supported():
    return (
        os.name == "posix" and hasattr(os, "O_NOFOLLOW") and
        hasattr(os, "O_DIRECTORY") and os.open in os.supports_dir_fd and
        os.stat in os.supports_dir_fd and os.readlink in os.supports_dir_fd and
        os.listdir in os.supports_fd)

def _open_directory_chain(path):
    """Open an absolute directory without following any path symlink."""
    if not os.path.isabs(path):
        raise RuntimeError("Invalid integrity scan root")
    flags = os.O_RDONLY | os.O_DIRECTORY | getattr(os, "O_CLOEXEC", 0)
    descriptors = [os.open("/", flags)]
    links = []
    try:
        for component in (part for part in path.split(os.sep) if part):
            parent_fd = descriptors[-1]
            before = os.stat(component, dir_fd=parent_fd, follow_symlinks=False)
            if not stat.S_ISDIR(before.st_mode):
                raise RuntimeError("Invalid parent directory: " + path)
            child_fd = os.open(component, flags | os.O_NOFOLLOW,
                               dir_fd=parent_fd)
            descriptors.append(child_fd)
            opened = os.fstat(child_fd)
            if _stat_identity(before) != _stat_identity(opened):
                raise RuntimeError("Integrity scan directory changed during open")
            links.append((parent_fd, component, _stat_object_identity(opened)))
        return descriptors, links
    except BaseException:
        for descriptor in reversed(descriptors):
            os.close(descriptor)
        raise

def _verify_directory_link(parent_fd, name, identity):
    try:
        current = os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
    except OSError as error:
        raise RuntimeError("Integrity scan directory changed during traversal") from error
    if _stat_object_identity(current) != identity:
        raise RuntimeError("Integrity scan directory changed during traversal")

def _collect_descriptor_directory(path, dir_fd, entries, prefix, code_evidence=None):
    before = os.fstat(dir_fd)
    if not stat.S_ISDIR(before.st_mode):
        raise RuntimeError("Invalid parent directory: " + path)
    key = path[len(prefix):] if prefix else path
    root_entry = _entry_metadata(before)
    root_entry["type"] = "directory"
    entries[key] = root_entry
    _collect_descriptor_children(path, dir_fd, entries, prefix, code_evidence)
    if _stat_identity(before) != _stat_identity(os.fstat(dir_fd)):
        raise RuntimeError("Integrity scan directory changed during traversal")

def _collect_descriptor_children(path, dir_fd, entries, prefix, code_evidence=None):
    """Add a pre-opened directory's children without repeating ancestor stats."""
    before = os.fstat(dir_fd)
    if os.scandir in os.supports_fd:
        # Directory type hints avoid a separate lstat for every regular file.
        # They never authorize access: O_NOFOLLOW and fstat below establish
        # the opened type, and the directory identity is checked afterward.
        with os.scandir(dir_fd) as iterator:
            children = sorted((entry.name, entry.is_file(follow_symlinks=False))
                              for entry in iterator)
    else:
        children = [(name, False) for name in sorted(os.listdir(dir_fd))]
    for name, regular_hint in children:
        before_child = (None if regular_hint else
                        os.stat(name, dir_fd=dir_fd, follow_symlinks=False))
        child_path = os.path.join(path, name)
        child_key = child_path[len(prefix):] if prefix else child_path
        entry = _entry_metadata(before_child) if before_child is not None else {}
        mode = before_child.st_mode if before_child is not None else stat.S_IFREG
        if stat.S_ISDIR(mode):
            child_fd = os.open(
                name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW |
                getattr(os, "O_CLOEXEC", 0), dir_fd=dir_fd)
            try:
                opened = os.fstat(child_fd)
                if _stat_identity(before_child) != _stat_identity(opened):
                    raise RuntimeError("Integrity scan directory changed during open")
                entry["type"] = "directory"
                entries[child_key] = entry
                _collect_descriptor_children(child_path, child_fd, entries, prefix, code_evidence)
                _verify_directory_link(dir_fd, name, _stat_object_identity(opened))
            finally:
                os.close(child_fd)
        elif stat.S_ISREG(mode):
            # Reuse a digest only for a file already verified in this scoped
            # transaction. The live no-follow identity includes ctime and
            # link count; a changed identity takes the descriptor/hash path.
            cached = None
            all_files = (code_evidence is not None and
                         code_evidence.get("scope") in ("presentation", "core"))
            if code_evidence is not None and (all_files or _native_code_path(child_path)):
                cached = code_evidence["previous"].get(child_path)
            if cached is not None:
                current = (before_child if before_child is not None else
                           os.stat(name, dir_fd=dir_fd, follow_symlinks=False))
                identity = _stat_identity(current)
                if (stat.S_ISREG(current.st_mode) and current.st_nlink == 1 and
                        None not in identity and cached[0] == identity):
                    entry = _entry_metadata(current)
                    entry.update(type="file", sha256=cached[1])
                    entries[child_key] = entry
                    code_evidence["next"][child_path] = cached
                    code_evidence["reused"] += 1
                    continue
            flags = (os.O_RDONLY | os.O_NOFOLLOW |
                     getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NONBLOCK", 0))
            file_fd = os.open(name, flags, dir_fd=dir_fd)
            try:
                opened = os.fstat(file_fd)
                opened_identity = _stat_identity(opened)
                if (not stat.S_ISREG(opened.st_mode) or (before_child is not None and
                        _stat_identity(before_child) != opened_identity)):
                    raise RuntimeError("Integrity scan file changed during open")
                entry = _entry_metadata(opened)
                cached = None
                all_files = (code_evidence is not None and
                             code_evidence.get("scope") in ("presentation", "core"))
                eligible = (code_evidence is not None and
                            (all_files or _native_code_path(child_path)) and opened.st_nlink == 1 and
                            None not in opened_identity)
                if eligible:
                    cached = code_evidence["previous"].get(child_path)
                    if cached is not None and cached[0] != opened_identity:
                        cached = None
                if cached is None:
                    hasher = hashlib.sha256()
                    chunk_size = max(4096, min(1048576, opened.st_size))
                    while True:
                        chunk = os.read(file_fd, chunk_size)
                        if not chunk:
                            break
                        hasher.update(chunk)
                    checksum = hasher.hexdigest()
                else:
                    checksum = cached[1]
                    code_evidence["reused"] += 1
                after = os.fstat(file_fd)
                after_identity = _stat_identity(after)
                if opened_identity != after_identity:
                    raise RuntimeError("Integrity scan file changed while hashing")
                entry["type"] = "file"
                entry["sha256"] = checksum
                # Core transactions may reuse any live digest, including mutable
                # configuration, only with the same secure descriptor identity.
                # Ordinary scoped checks retain their narrower ROM-code policy.
                if eligible and (all_files or entry == code_evidence["rom"].get(child_path)):
                    code_evidence["next"][child_path] = (after_identity, checksum)
            finally:
                os.close(file_fd)
            entries[child_key] = entry
        elif stat.S_ISLNK(mode):
            target = os.readlink(name, dir_fd=dir_fd)
            after = os.stat(name, dir_fd=dir_fd, follow_symlinks=False)
            if _stat_identity(before_child) != _stat_identity(after):
                raise RuntimeError("Integrity scan symlink changed during read")
            entry["type"] = "symlink"
            entry["target"] = target
            entries[child_key] = entry
        else:
            entry["type"] = "unsupported"
            entries[child_key] = entry
    if _stat_identity(before) != _stat_identity(os.fstat(dir_fd)):
        raise RuntimeError("Integrity scan directory changed during traversal")

def collect(path, entries, prefix="", code_evidence=None):
    check_parents(path)
    root_info = os.lstat(path)
    if not stat.S_ISDIR(root_info.st_mode):
        entry = metadata(path)
        key = path[len(prefix):] if prefix else path
        entries[key] = entry
        return
    if _descriptor_walk_supported():
        descriptors, links = _open_directory_chain(path)
        try:
            _collect_descriptor_directory(path, descriptors[-1], entries, prefix, code_evidence)
            for parent_fd, component, identity in links:
                _verify_directory_link(parent_fd, component, identity)
        finally:
            for descriptor in reversed(descriptors):
                os.close(descriptor)
        return

    collect_path_based(path, entries, prefix)

def collect_path_based(path, entries, prefix=""):
    """Compatibility walker for platforms without safe descriptor APIs."""
    entry = metadata(path)

    key = path[len(prefix):] if prefix else path
    entries[key] = entry

    if entry["type"] == "directory":
        for name in sorted(os.listdir(path)):
            collect_path_based(
                os.path.join(path, name),
                entries,
                prefix
            )


def nginx_worker_identity(proc_root="/proc"):
    """Return the unique effective uid/gid used by live nginx workers."""
    identities = set()
    try:
        names = os.listdir(proc_root)
    except OSError:
        return None
    for name in names:
        if not name.isdigit():
            continue
        process = os.path.join(proc_root, name)
        try:
            with open(os.path.join(process, "cmdline"), "rb") as stream:
                command = stream.read(4096).replace(b"\0", b" ")
            if b"nginx: worker process" not in command:
                continue
            info = os.stat(process)
            identities.add((info.st_uid, info.st_gid))
        except OSError:
            continue
    return next(iter(identities)) if len(identities) == 1 else None


def valid_nginx_runtime_directory(path, entry, worker_identity):
    """Accept the exact stock temp-dir metadata for the live nginx worker uid."""
    if (path not in NGINX_RUNTIME_DIRECTORIES or worker_identity is None or
            not isinstance(entry, dict) or entry.get("type") != "directory" or
            entry.get("mode") != 0o700 or
            entry.get("uid") != worker_identity[0] or entry.get("gid") != 0):
        return False
    try:
        info = os.lstat(path)
        return (stat.S_ISDIR(info.st_mode) and not stat.S_ISLNK(info.st_mode) and
                not os.listdir(path))
    except OSError:
        return False


def verify_nginx_receipt_original(original, rom_path=NGINX_ROM_CONFIG_PATH):
    """Require the receipt's saved native nginx bytes to match immutable ROM."""
    try:
        with open(rom_path, "rb") as stream:
            rom_original = stream.read(2 * 1024 * 1024 + 1)
    except OSError as error:
        raise RuntimeError("The ROM nginx configuration is unavailable") from error
    if original != rom_original:
        raise RuntimeError("Camera nginx receipt does not match the ROM stock file")


def is_within(path, root):
    return path == root or path.startswith(root.rstrip("/") + "/")


def reconcile_reference_scope(rom, firmware, active, worker_identity=None):
    """Keep old approved schema-3 scopes valid as checker roots expand.

    `/etc/nginx` was added to this checker's roots after existing references
    had already been approved. For those references, validate the unchanged
    old scope byte-for-byte, then compare the new nginx scope against ROM and
    the exact ownership receipt instead of regenerating the approved baseline.
    """
    expected = dict(firmware)
    if rom != firmware:
        if any(is_within(path, NGINX_ROOT) for path in firmware):
            raise RuntimeError("Saved firmware reference differs from ROM")

        legacy_rom = {path: entry for path, entry in rom.items()
                      if not is_within(path, NGINX_ROOT)}
        if legacy_rom != firmware:
            raise RuntimeError("Saved firmware reference differs from ROM")

        nginx_rom = {path: entry for path, entry in rom.items()
                     if is_within(path, NGINX_ROOT)}
        if not nginx_rom:
            raise RuntimeError("ROM nginx scope is unavailable")
        expected.update(nginx_rom)

    for path in NGINX_RUNTIME_DIRECTORIES:
        if path in active and path not in expected:
            if not valid_nginx_runtime_directory(path, active[path], worker_identity):
                raise RuntimeError("Unverified native nginx runtime directory: " + path)
            expected[path] = active[path]

    return expected


def registered_procd_additions(app_root="/mnt/UDISK/stock-first-helper",
                               native_nginx_path="/etc/nginx/nginx.conf",
                               reference_scope="comprehensive", presentation_cache=None,
                               mount_identity=None, manifest_cache=None,
                               core_update=False):
    """Return only exact, hash-verified procd additions in the ownership registry."""
    registry_path = os.path.join(app_root, "ownership-registry.json")
    try:
        info = os.lstat(registry_path)
    except FileNotFoundError:
        return set()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_gid != 0 or
            stat.S_IMODE(info.st_mode) != 0o600 or info.st_nlink != 1):
        raise RuntimeError("Helper Script service ownership registry is insecure")
    registry = load_json_unique(registry_path)
    if (not isinstance(registry, dict) or registry.get("schema") != 1 or
            registry.get("transaction_state") != "committed" or
            not isinstance(registry.get("features"), dict)):
        raise RuntimeError("Helper Script service ownership registry is invalid")
    result = set()
    for feature_id, feature in registry["features"].items():
        if isinstance(feature, dict) and "presentation" in feature:
            verify_fluidd_presentation(feature, app_root,
                                       reference_scope=reference_scope,
                                       presentation_cache=presentation_cache,
                                       mount_identity=mount_identity,
                                       manifest_cache=manifest_cache,
                                       core_update=core_update)
        if isinstance(feature, dict) and "nginx_route" in feature:
            if feature_id != "camera" or feature.get("version") != "1.9.15":
                raise RuntimeError("Native nginx change has an unrecognized Helper Script owner")
            helper_rel = "scripts/stock-first-feature-payload/camera-nginx-routes.py"
            core_feature = registry["features"].get("stock-first-core", {})
            helper_entry = next((entry for entry in core_feature.get("owned_paths", [])
                                 if entry.get("path") == helper_rel), None)
            helper_path = os.path.join(app_root, helper_rel)
            helper_info = os.lstat(helper_path)
            if (helper_entry is None or not stat.S_ISREG(helper_info.st_mode) or
                    helper_info.st_nlink != 1 or
                    helper_info.st_uid != 0 or helper_info.st_gid != 0 or
                    stat.S_IMODE(helper_info.st_mode) not in (0o600, 0o700) or
                    digest(helper_path) != helper_entry.get("sha256")):
                raise RuntimeError("Camera nginx recovery helper is not verified")
            spec = importlib.util.spec_from_file_location(
                "stock_integrity_camera_nginx_routes", helper_path)
            if spec is None or spec.loader is None:
                raise RuntimeError("Camera nginx recovery helper is unavailable")
            helper = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(helper)
            receipt = feature["nginx_route"]
            original = helper.receipt_original(
                receipt, expected_path=native_nginx_path)
            if native_nginx_path == NGINX_CONFIG_PATH:
                verify_nginx_receipt_original(
                    original, NGINX_ROM_CONFIG_PATH)
            native_path = native_nginx_path
            current, state = helper._validate_live(native_path, receipt)
            if state == "routed" and helper.remove_route(current) != original:
                raise RuntimeError("Native nginx contains changes outside the exact camera route")
            result.add(native_path)
        resources = feature.get("service_resources", []) if isinstance(feature, dict) else None
        if not isinstance(resources, list):
            raise RuntimeError("Helper Script service resource registry is invalid")
        if not resources:
            continue
        if (feature_id not in ("fluidd", "mainsail", "camera", "timelapse-standalone",
                               "octoeverywhere", "mobileraker", "github-backup") or
                feature.get("transaction_state") not in ("active", "disabled") or
                (feature_id in ("octoeverywhere", "mobileraker") and feature.get("version") != "1.0.0") or
                (feature_id == "github-backup" and feature.get("version") != "1.0.0") or
                (feature_id == "timelapse-standalone" and feature.get("version") != "2.1.0")):
            raise RuntimeError("Unrecognized Helper Script service owner")
        paths = set()
        for item in resources:
            if not isinstance(item, dict):
                raise RuntimeError("Helper Script service resource entry is invalid")
            path = item.get("path")
            expected = PROCD_PATHS.get(path)
            if expected is None or path in paths:
                raise RuntimeError("Helper Script service path is outside the exact allowlist")
            paths.add(path)
            kind, mode, target = expected
            fields = {"path", "type", "sha256", "mode", "uid", "gid"}
            if target is not None:
                fields.add("target")
            if (set(item) != fields or item["type"] != kind or item["mode"] != mode or
                    item["uid"] != 0 or item["gid"] != 0 or
                    not isinstance(item["sha256"], str) or
                    not SHA256_RE.fullmatch(item["sha256"])):
                raise RuntimeError("Helper Script service resource metadata is invalid")
            if target is not None and item["target"] != target:
                raise RuntimeError("Helper Script service link target is invalid")
            current = metadata(path)
            if (current.get("type") != kind or current.get("mode") != mode or
                    current.get("uid") != 0 or current.get("gid") != 0):
                raise RuntimeError("Helper Script service resource metadata changed")
            actual_hash = (hashlib.sha256(target.encode("utf-8")).hexdigest()
                           if kind == "symlink" else current.get("sha256"))
            if actual_hash != item["sha256"]:
                raise RuntimeError("Helper Script service resource hash changed")
            result.add(path)
        expected_paths = {"/etc/init.d/stock-first-" + feature_id}
        if feature["transaction_state"] == "active":
            expected_paths.update({
                "github-backup": ("/etc/rc.d/S99stock-first-github-backup",
                                  "/etc/rc.d/K15stock-first-github-backup"),
                "octoeverywhere": ("/etc/rc.d/S100stock-first-octoeverywhere",
                                   "/etc/rc.d/K16stock-first-octoeverywhere"),
                "mobileraker": ("/etc/rc.d/S101stock-first-mobileraker",
                                "/etc/rc.d/K17stock-first-mobileraker"),
                "fluidd": ("/etc/rc.d/S95stock-first-fluidd",
                           "/etc/rc.d/K10stock-first-fluidd"),
                "mainsail": ("/etc/rc.d/S96stock-first-mainsail",
                             "/etc/rc.d/K11stock-first-mainsail"),
                "camera": ("/etc/rc.d/S97stock-first-camera",
                           "/etc/rc.d/K12stock-first-camera"),
                "timelapse-standalone": (
                    "/etc/rc.d/S98stock-first-timelapse-standalone",
                    "/etc/rc.d/K13stock-first-timelapse-standalone"),
            }[feature_id])
        if paths != expected_paths:
            raise RuntimeError("Helper Script service resources do not match enabled state")
    journal_path = "/mnt/UDISK/.stock-first-procd-transaction.json"
    if os.path.lexists(journal_path):
        info = os.lstat(journal_path)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_gid != 0 or
                stat.S_IMODE(info.st_mode) != 0o600 or info.st_nlink != 1):
            raise RuntimeError("Helper Script procd transaction journal is insecure")
        journal = load_json_unique(journal_path)
        if (not isinstance(journal, dict) or journal.get("schema") != 1 or
                journal.get("operation") not in ("enable", "disable", "remove") or
                journal.get("phase") not in ("prepared", "registry-enabled",
                                               "registry-disabled") or
                not re.fullmatch(r"[0-9a-f]{32}", str(journal.get("transaction", ""))) or
                not SHA256_RE.fullmatch(str(journal.get("prior_registry_digest", ""))) or
                not isinstance(journal.get("prior_feature"), dict)):
            raise RuntimeError("Helper Script procd transaction journal is invalid")
        for item in journal["prior_feature"].get("service_resources", []):
            path = item.get("path") if isinstance(item, dict) else None
            if path not in PROCD_PATHS:
                raise RuntimeError("Procd recovery journal contains an unapproved path")
            kind, mode, target = PROCD_PATHS[path]
            fields = {"path", "type", "sha256", "mode", "uid", "gid"}
            if target is not None:
                fields.add("target")
            if (set(item) != fields or item["type"] != kind or item["mode"] != mode or
                    item["uid"] != 0 or item["gid"] != 0 or
                    not isinstance(item["sha256"], str) or
                    not SHA256_RE.fullmatch(item["sha256"]) or
                    (target is not None and item["target"] != target)):
                raise RuntimeError("Procd recovery journal metadata is invalid")
            if not os.path.lexists(path):
                continue
            current = metadata(path)
            actual_hash = (hashlib.sha256(target.encode("utf-8")).hexdigest()
                           if kind == "symlink" else current.get("sha256"))
            if (item.get("type") != kind or item.get("mode") != mode or
                    item.get("uid") != 0 or item.get("gid") != 0 or
                    item.get("sha256") != actual_hash or current.get("mode") != mode or
                    current.get("uid") != 0 or current.get("gid") != 0 or
                    (kind == "symlink" and
                     (item.get("target") != target or current.get("target") != target))):
                raise RuntimeError("Procd recovery journal does not match the live resource")
            result.add(path)
    return result


def registered_input_calibration(app_root="/mnt/UDISK/stock-first-helper"):
    state = "/mnt/UDISK/.stock-first-input-calibration"
    module_path = "/usr/share/klipper/klippy/extras/stock_first_input_calibration"
    if not any(os.path.lexists(p) for p in (os.path.join(state, "registration.json"),
                                           os.path.join(state, "package"), module_path)):
        return None
    registry_path = os.path.join(app_root, "ownership-registry.json")
    check_parents(registry_path)
    registry = load_json_unique(registry_path)
    relative = "scripts/stock-first-input-calibration.py"
    direct = sys.modules.get("stock_first_direct_loader")
    if direct:
        path = direct.core_path(relative)
        if not path:
            raise RuntimeError("The calibration coordinator is missing from the selected revision")
    else:
        entries = [e for e in registry["features"]["stock-first-core"]["owned_paths"]
                   if e["path"] == relative]
        path = os.path.join(app_root, relative)
        check_parents(path)
        info = os.lstat(path)
        if (len(entries) != 1 or not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or
                info.st_uid != 0 or info.st_gid != 0 or info.st_mode & 0o022 or
                digest(path) != entries[0]["sha256"]):
            raise RuntimeError("The calibration coordinator is not verified")
    spec = importlib.util.spec_from_file_location("stock_integrity_input_calibration", path)
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    evidence = helper.inspect_registered(app_root, registry)
    if not evidence or evidence["state"] != "installed":
        raise RuntimeError("The native calibration registration needs recovery")
    return {"module": helper.MODULE_LINK, "block": helper.BLOCK}


def registered_advanced(app_root="/mnt/UDISK/stock-first-helper"):
    states = ("/mnt/UDISK/.stock-first-resonance-graphs",
              "/mnt/UDISK/.stock-first-bed-mesh-comparison")
    links = ("/usr/share/klipper/klippy/extras/stock_first_resonance_graphs",
             "/usr/share/klipper/klippy/extras/stock_first_bed_mesh_comparison")
    if not any(os.path.lexists(p) for p in links + tuple(
            os.path.join(s, "registration.json") for s in states)):
        return []
    registry_path = os.path.join(app_root, "ownership-registry.json")
    check_parents(registry_path)
    registry = load_json_unique(registry_path)
    relative = "scripts/stock-first-input-calibration.py"
    direct = sys.modules.get("stock_first_direct_loader")
    path = direct.core_path(relative) if direct else None
    if not path:
        entries = [e for e in registry["features"]["stock-first-core"]["owned_paths"]
                   if e["path"] == relative]
        path = os.path.join(app_root, relative)
        check_parents(path)
        info = os.lstat(path)
        if (len(entries) != 1 or not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or
                info.st_uid != 0 or info.st_gid != 0 or info.st_mode & 0o022 or
                digest(path) != entries[0]["sha256"]):
            raise RuntimeError("The advanced macro coordinator is not verified")
    spec = importlib.util.spec_from_file_location("stock_integrity_advanced", path)
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    return helper.inspect_advanced_registered(app_root, registry)


def registered_timelapse(app_root="/mnt/UDISK/stock-first-helper"):
    """Validate the exact native timelapse receipt before allowing any difference."""
    registry_path = os.path.join(app_root, "ownership-registry.json")
    if not os.path.lexists(registry_path):
        return None
    registry = load_json_unique(registry_path)
    if "timelapse" not in registry.get("features", {}):
        return None
    relative = "scripts/stock-first-timelapse.py"
    entries = [item for item in registry["features"].get("stock-first-core", {}).get(
        "owned_paths", []) if item.get("path") == relative]
    path = os.path.join(app_root, relative)
    check_parents(path)
    info = os.lstat(path)
    if (len(entries) != 1 or not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or
            info.st_uid != 0 or info.st_gid != 0 or
            stat.S_IMODE(info.st_mode) != entries[0].get("mode") or
            info.st_mode & 0o022 or digest(path) != entries[0].get("sha256")):
        raise RuntimeError("Timelapse recovery helper is not verified")
    spec = importlib.util.spec_from_file_location("stock_integrity_timelapse", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Timelapse recovery helper is unavailable")
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    evidence = helper.inspect_registered(app_root, registry)
    if evidence is not None:
        evidence.update(config=helper.CONFIG, module=helper.MODULE)
    return evidence


def _load_owned_module(path, name, *, package_component=False):
    info = os.lstat(path)
    accepted_modes = (0o600, 0o700, 0o644) if package_component else (0o600, 0o700)
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_gid != 0 or
            stat.S_IMODE(info.st_mode) not in accepted_modes or
            stat.S_IMODE(info.st_mode) & 0o022 or info.st_nlink != 1):
        raise RuntimeError("The retained route verification component is insecure")
    direct = sys.modules.get("stock_first_direct_loader")
    if direct:
        module = direct.load(path, name)
        if module is not None:
            return module
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError("The retained route verification component is unavailable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _presentation_tree_digest(root, expected, mounts, cache=None, mount_identity=None):
    """Verify the complete tree, reusing only unchanged open files in this update.

    Directory membership and metadata are collected live on every pass. A
    previous digest is eligible only after the entire tree matched its approved
    digest, on the same mount and with the same descriptor identity.
    """
    if cache is None or mount_identity is None or not _descriptor_walk_supported():
        return mounts.tree_digest(root)
    prior = cache.get(root, {})
    files = (prior.get("files", {}) if prior.get("identity") == mount_identity and
             prior.get("expected") == expected else {})
    evidence = {"scope": "presentation", "previous": files, "next": {}, "reused": 0}
    entries = {}
    collect(root, entries, code_evidence=evidence)
    records = []
    for path, entry in entries.items():
        if path == root:
            continue
        kind = entry["type"]
        if kind not in ("file", "directory"):
            raise RuntimeError("Links and special files are not accepted in Fluidd trees")
        relative = os.path.relpath(path, root).replace(os.sep, "/")
        records.append((relative, kind, entry["mode"] & 0o777, entry["uid"],
                        entry["gid"], entry.get("sha256", "")))
    records.sort(key=lambda item: item[0])
    encoded = json.dumps(records, ensure_ascii=True, separators=(",", ":")).encode("ascii")
    actual = hashlib.sha256(encoded).hexdigest()
    if actual == expected:
        cache[root] = {"identity": mount_identity, "expected": expected,
                       "files": evidence["next"]}
    else:
        cache.pop(root, None)
    return actual


def _immutable_fluidd_view_identity(root, mounts, mountinfo):
    """Prove this view is the same immutable ROM directory, without nested mounts."""
    if root not in ("/usr/share/fluidd", "/mnt/UDISK/.stock-first-fluidd-native-view"):
        return None
    rom_root = "/rom/usr/share/fluidd"
    try:
        rom = mounts.mount_targets(mountinfo, "/rom")
        view = mounts.mount_targets(mountinfo, root)
        if (len(rom) != 1 or rom[0]["filesystem"] not in ("squashfs", "erofs", "cramfs") or
                "ro" not in rom[0]["mount_options"].split(",") or len(view) > 1 or
                any("ro" not in entry["mount_options"].split(",") for entry in view)):
            return None
        for line in mountinfo.splitlines():
            fields = line.split()
            if len(fields) < 6:
                return None
            target = mounts._unescape_mountinfo(fields[4])
            if target.startswith("/rom/") or target.startswith(root + "/"):
                return None
        if (os.path.realpath(root) != root or os.path.realpath(rom_root) != rom_root or
                not os.statvfs(root).f_flag & os.ST_RDONLY or
                not os.statvfs(rom_root).f_flag & os.ST_RDONLY):
            return None
        current, original = os.lstat(root), os.lstat(rom_root)
        if (not stat.S_ISDIR(current.st_mode) or not stat.S_ISDIR(original.st_mode) or
                (current.st_dev, current.st_ino) != (original.st_dev, original.st_ino)):
            return None
        return (current.st_dev, current.st_ino, tuple(sorted(rom[0].items())),
                tuple(tuple(sorted(entry.items())) for entry in view))
    except (OSError, KeyError, ValueError, AttributeError):
        return None


def _approved_fluidd_tree_digest(manifest):
    """Derive the native tree identity from the verified ROM capture manifest."""
    entries = manifest.get("rom_entries")
    if not isinstance(entries, list):
        raise RuntimeError("The approved native Fluidd inventory is unavailable")
    root = "usr/share/fluidd"
    seen = set()
    directories = set()
    records = []
    for item in entries:
        if not isinstance(item, dict):
            raise RuntimeError("The approved ROM inventory is invalid")
        path = item.get("path")
        if not isinstance(path, str) or not (path == root or path.startswith(root + "/")):
            continue
        if (path in seen or "\\" in path or
                any(part in ("", ".", "..") for part in path.split("/"))):
            raise RuntimeError("The approved native Fluidd paths are invalid")
        seen.add(path)
        kind = item.get("kind")
        mode, uid, gid = (item.get(key) for key in ("mode", "uid", "gid"))
        if (type(mode) is not int or not 0 <= mode <= 0o7777 or
                type(uid) is not int or uid < 0 or type(gid) is not int or gid < 0):
            raise RuntimeError("The approved native Fluidd metadata is invalid")
        if kind == "directory":
            directories.add(path)
            digest = ""
        elif kind in ("file", "hardlink"):
            digest = item.get("sha256")
            if not isinstance(digest, str) or not SHA256_RE.fullmatch(digest):
                raise RuntimeError("The approved native Fluidd digest is invalid")
            kind = "file"
        else:
            raise RuntimeError("Links and special files are not accepted in Fluidd trees")
        if path == root:
            if kind != "directory":
                raise RuntimeError("The approved native Fluidd root is invalid")
            continue
        records.append((path[len(root) + 1:], kind, mode & 0o777, uid, gid, digest))
    if root not in directories or any(
            os.path.dirname(path) not in directories for path in seen if path != root):
        raise RuntimeError("The approved native Fluidd inventory is incomplete")
    records.sort(key=lambda item: item[0])
    return hashlib.sha256(json.dumps(
        records, ensure_ascii=True, separators=(",", ":")).encode("ascii")).hexdigest()


def verify_fluidd_presentation(feature, app_root, *, reference_scope="comprehensive",
                               presentation_cache=None, mount_identity=None,
                               manifest_cache=None, core_update=False):
    """Verify native Fluidd against its approved ROM tree through mount states."""
    presentation = feature.get("presentation")
    if not isinstance(presentation, dict) or set(presentation) != {
            "schema", "native_root", "native_view", "target", "public_source",
            "native_tree_sha256", "public_tree_sha256", "package_sha256",
            "reference_identity_sha256", "reference_manifest_sha256"}:
        raise RuntimeError("Fluidd presentation registry is invalid")
    if (presentation["native_root"] != "/usr/share/fluidd" or
            presentation["target"] != "/usr/share/fluidd" or
            presentation["native_view"] != "/mnt/UDISK/.stock-first-fluidd-native-view" or
            presentation["public_source"] !=
            "/tmp/stock-first-fluidd-" + str(presentation["package_sha256"])):
        raise RuntimeError("Fluidd presentation paths differ from the fixed allowlist")
    for key in ("native_tree_sha256", "public_tree_sha256", "package_sha256",
                "reference_identity_sha256", "reference_manifest_sha256"):
        if not SHA256_RE.fullmatch(str(presentation[key])):
            raise RuntimeError("Fluidd presentation digest is malformed")

    app_root = os.path.abspath(app_root)
    helper_path = os.path.join(app_root, "scripts", "stock-first-feature-payload",
                               "fluidd-mounts.py")
    reference_path = os.path.join(app_root, "scripts", "stock-first-reference.py")
    if reference_scope == "operation":
        # During a core update, this checker runs from the verified incoming
        # package while app_root still contains the previous core. Pair the
        # checker with its incoming reference helper; an older installed
        # helper may not implement manifest-only validation and would turn a
        # safe scoped check into a false stock-integrity failure.
        incoming_reference_path = os.path.abspath(os.path.join(
            os.path.dirname(__file__), os.pardir, "stock-first-reference.py"))
        if not os.path.isfile(incoming_reference_path):
            raise RuntimeError("The operation-scoped reference helper is unavailable")
        reference_path = incoming_reference_path
    mounts = _load_owned_module(helper_path, "stock_first_integrity_fluidd_mounts")
    reference = _load_owned_module(
        reference_path, "stock_first_integrity_reference",
        package_component=(reference_scope == "operation"))
    identity = presentation["reference_identity_sha256"]
    library = os.path.join(os.path.dirname(app_root), "stock-reference")
    reference_root = os.path.join(library, identity)
    if reference_scope == "comprehensive":
        manifest = reference.validate_reference(reference_root)
    elif reference_scope == "operation":
        if manifest_cache is None:
            manifest = reference.validate_reference_manifest(reference_root)
        else:
            manifest = reference.validate_reference_manifest(
                reference_root, cache=manifest_cache, mount_identity=mount_identity)
    else:
        raise RuntimeError("Fluidd presentation reference scope is invalid")
    if core_update and reference_scope != "operation":
        raise RuntimeError("Core update requires operation-scoped native verification")
    if (manifest.get("manifest_sha256") != presentation["reference_manifest_sha256"] or
            manifest.get("firmware_identity_sha256") != identity):
        raise RuntimeError("Fluidd route does not match the approved device reference")
    rom_tree = os.path.join(reference_root, "original-rom", "usr", "share", "fluidd")
    mountinfo = mounts._read_mountinfo()
    def tree_digest(root, expected):
        cache = presentation_cache if reference_scope == "operation" else None
        immutable = (_immutable_fluidd_view_identity(root, mounts, mounts._read_mountinfo())
                     if core_update and cache is not None and mount_identity is not None else None)
        prior = (cache or {}).get(root, {})
        if (immutable is not None and prior.get("identity") == mount_identity and
                prior.get("expected") == expected and prior.get("immutable") == immutable):
            return expected
        actual = _presentation_tree_digest(root, expected, mounts, cache, mount_identity)
        if (immutable is not None and actual == expected and root in cache and
                cache[root].get("identity") == mount_identity):
            current = _immutable_fluidd_view_identity(root, mounts, mounts._read_mountinfo())
            if current != immutable:
                raise RuntimeError("The immutable Fluidd view changed during verification")
            cache[root]["immutable"] = immutable
        return actual

    # Core updates never change the captured ROM or the Fluidd route. The
    # authenticated manifest already contains the original ROM file identities.
    # Compare that inventory with the registry, then verify the live native view
    # below. Feature operations and comprehensive audits still inspect the copy.
    if core_update:
        reference_digest = (manifest_cache.get("fluidd_tree_sha256")
                            if manifest_cache is not None else None)
        if reference_digest is None:
            reference_digest = _approved_fluidd_tree_digest(manifest)
            if manifest_cache is not None:
                # The reference helper clears this cache when the verified
                # manifest identity changes.
                manifest_cache["fluidd_tree_sha256"] = reference_digest
    else:
        reference_digest = tree_digest(rom_tree, presentation["native_tree_sha256"])
    if reference_digest != presentation["native_tree_sha256"]:
        raise RuntimeError("The registered native Fluidd tree differs from approved ROM")

    view_records = mounts.mount_targets(mountinfo, presentation["native_view"])
    target_records = mounts.mount_targets(mountinfo, presentation["target"])
    if len(view_records) > 1 or len(target_records) > 1:
        raise RuntimeError("Fluidd presentation has stacked or ambiguous mounts")
    if target_records:
        if feature.get("transaction_state") != "active":
            raise RuntimeError("A disabled Full Fluidd feature still covers native Fluidd")
        if not view_records:
            raise RuntimeError("A Full Fluidd mount has no preserved native verification view")
        mounts.verify_bind(presentation["public_source"], presentation["target"],
                           read_only=True)
        if "ro" not in set(view_records[0]["mount_options"].split(",")):
            raise RuntimeError("The preserved native Fluidd view is not read-only")
        if (tree_digest(presentation["native_view"], presentation["native_tree_sha256"]) !=
                presentation["native_tree_sha256"]):
            raise RuntimeError("The active Fluidd presentation differs from its manifest")
        if core_update:
            # The core transaction never changes this add-on. Verify the exact
            # read-only bind and its protected source, and fully check the
            # preserved native view above. Content verification of the public
            # add-on belongs to Fluidd operations and explicit audits.
            source = os.lstat(presentation["public_source"])
            if (not stat.S_ISDIR(source.st_mode) or source.st_uid != 0 or
                    source.st_gid != 0 or source.st_mode & 0o022):
                raise RuntimeError("The Fluidd presentation source is insecure")
        elif (tree_digest(presentation["target"], presentation["public_tree_sha256"]) !=
              presentation["public_tree_sha256"]):
            raise RuntimeError("The active Fluidd presentation differs from its manifest")
        return "active"
    if view_records:
        mounts.verify_bind(presentation["native_root"], presentation["native_view"],
                           read_only=True)
        if tree_digest(presentation["native_view"], presentation["native_tree_sha256"]) != presentation["native_tree_sha256"]:
            raise RuntimeError("The preserved native Fluidd view differs from approved ROM")
    elif tree_digest(presentation["native_root"], presentation["native_tree_sha256"]) != presentation["native_tree_sha256"]:
        raise RuntimeError("The visible native Fluidd tree differs from approved ROM")
    return "native-visible"

def config_structure(path):
    parser = configparser.ConfigParser(
        interpolation=None,
        strict=True
    )

    with open(path, encoding="utf-8") as f:
        parser.read_file(f)

    return (
        dict(parser.defaults()),
        {
            section: dict(parser.items(section))
            for section in parser.sections()
        }
    )

def parse_saved_config(path, remove_block=None):
    """Parse Klipper's commented SAVE_CONFIG block without executing it."""
    if os.stat(path).st_size > 2 * 1024 * 1024:
        raise RuntimeError("Configuration file exceeds the validation limit")
    main_lines = []
    save_lines = []
    found_marker = False
    with open(path, encoding="utf-8", newline="") as native:
        text = native.read()
    if remove_block is not None:
        blocks = (remove_block,) if isinstance(remove_block, str) else remove_block
        for block in blocks:
            if not isinstance(block, str) or text.count(block) != 1:
                raise RuntimeError("An exact registered macro block is missing or changed")
            text = text.replace(block, "", 1)
    with io.StringIO(text) as stream:
        for raw in stream:
            if "\x00" in raw:
                raise RuntimeError("NUL byte in native configuration")
            line = raw.rstrip("\r\n")
            if line == SAVE_CONFIG_MARKER:
                if found_marker:
                    raise RuntimeError("Duplicate SAVE_CONFIG marker")
                found_marker = True
                continue
            (save_lines if found_marker else main_lines).append(line)
    if not found_marker:
        return main_lines, {}
    if not save_lines or save_lines[0] != SAVE_CONFIG_NOTICE:
        raise RuntimeError("Malformed native SAVE_CONFIG block")

    sections = {}
    current_section = None
    pending = None
    pending_rows = []
    notice_count = 0

    def finish_pending():
        nonlocal pending, pending_rows
        if pending is None:
            return
        if not pending_rows:
            raise RuntimeError("Malformed multiline SAVE_CONFIG field")
        sections[current_section][pending] = list(pending_rows)
        pending = None
        pending_rows = []

    for line in save_lines:
        if line == "":
            finish_pending()
            continue
        if not line.startswith("#*#"):
            raise RuntimeError("Executable content after SAVE_CONFIG marker")
        if line == SAVE_CONFIG_NOTICE:
            notice_count += 1
            if notice_count > 1:
                raise RuntimeError("Duplicate SAVE_CONFIG notice")
            continue
        payload = line[3:]
        if payload == "":
            continue
        section_match = re.fullmatch(r" \[([A-Za-z_][A-Za-z0-9_ ]*)\]", payload)
        if section_match:
            finish_pending()
            current_section = section_match.group(1)
            if (current_section not in SAVE_CONFIG_FIELDS or
                    current_section in sections):
                raise RuntimeError("Malformed, duplicate, or unauthorized SAVE_CONFIG section")
            sections[current_section] = {}
            continue
        if payload.startswith(" \t"):
            if pending is None:
                raise RuntimeError("Unexpected SAVE_CONFIG continuation")
            fragment = payload[2:]
            if pending == "points":
                if fragment.startswith("  "):
                    fragment = fragment[2:]
                elif fragment.startswith(" "):
                    raise RuntimeError("Malformed native bed-mesh indentation")
                if not fragment or fragment != fragment.strip():
                    raise RuntimeError("Malformed native bed-mesh point row")
                if not re.fullmatch(
                        r"-?[0-9]+\.[0-9]{6}"
                        r"(?:, -?[0-9]+\.[0-9]{6})*",
                        fragment):
                    raise RuntimeError("Malformed native bed-mesh point row")
            elif pending == "mb_addr_table_uniids":
                if not AUTO_ADDR_BYTE_ROW_RE.fullmatch(fragment):
                    raise RuntimeError("Malformed native address-table byte row")
            else:
                raise RuntimeError("Unexpected SAVE_CONFIG continuation")
            pending_rows.append(fragment)
            continue
        finish_pending()
        match = re.fullmatch(r" ([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)", payload)
        if not match or current_section is None:
            raise RuntimeError("Malformed SAVE_CONFIG entry")
        key, value = match.groups()
        if key not in SAVE_CONFIG_FIELDS[current_section]:
            raise RuntimeError("Unauthorized SAVE_CONFIG field")
        if key in sections[current_section]:
            raise RuntimeError("Duplicate SAVE_CONFIG field")
        if key in ("points", "mb_addr_table_uniids"):
            if value.strip():
                raise RuntimeError("Malformed native multiline SAVE_CONFIG field")
            pending = key
            pending_rows = []
        else:
            if not value.strip():
                raise RuntimeError("Empty SAVE_CONFIG field")
            sections[current_section][key] = value.strip()
    finish_pending()
    if notice_count != 1:
        raise RuntimeError("Malformed native SAVE_CONFIG block")
    return main_lines, sections

def split_config(path):
    main_lines, sections = parse_saved_config(path)
    return main_lines, {section: set(values) for section, values in sections.items()}

def _config_section(lines, name):
    section = None
    values = {}
    seen = set()
    for line in lines:
        stripped = line.strip()
        section_match = re.fullmatch(r"\[([^\[\]]+)\]", stripped)
        if stripped.startswith("["):
            if not section_match:
                raise RuntimeError("Malformed main configuration section")
            section = section_match.group(1)
            folded = section.casefold()
            if folded in seen:
                raise RuntimeError("Duplicate main configuration section")
            seen.add(folded)
            continue
        if section != name:
            continue
        if not stripped or stripped.startswith(("#", ";")):
            continue
        match = re.fullmatch(r"([A-Za-z_][A-Za-z0-9_]*)\s*[:=]\s*(.*?)\s*", stripped)
        if not match:
            continue
        key, value = match.groups()
        value = re.split(r"\s+[;#]", value, maxsplit=1)[0].strip()
        if key in values:
            raise RuntimeError("Duplicate native configuration key")
        values[key] = value
    return values

def _number(value, label):
    if not isinstance(value, str) or not FLOAT_RE.fullmatch(value):
        raise RuntimeError("Invalid native numeric field: " + label)
    result = float(value)
    if not math.isfinite(result):
        raise RuntimeError("Non-finite native numeric field: " + label)
    return result

def _integer(value, label, minimum=0):
    if not isinstance(value, str) or not INTEGER_RE.fullmatch(value):
        raise RuntimeError("Invalid native integer field: " + label)
    result = int(value)
    if result < minimum:
        raise RuntimeError("Out-of-range native integer field: " + label)
    return result

def _pair(value, label, parser):
    values = [part.strip() for part in value.split(",")]
    if len(values) == 1:
        values *= 2
    if len(values) != 2:
        raise RuntimeError("Invalid native pair field: " + label)
    return tuple(parser(part, label) for part in values)

def _native_bed_mesh_settings(stock_lines):
    options = _config_section(stock_lines, "bed_mesh")
    required = ("mesh_min", "mesh_max", "probe_count")
    if any(key not in options for key in required):
        raise RuntimeError("ROM bed-mesh configuration is incomplete")
    counts = _pair(options["probe_count"], "probe_count",
                   lambda value, label: _integer(value, label, 3))
    pps = _pair(options.get("mesh_pps", "2"), "mesh_pps", _integer)
    mesh_min = _pair(options["mesh_min"], "mesh_min", _number)
    mesh_max = _pair(options["mesh_max"], "mesh_max", _number)
    if any(mesh_max[index] <= mesh_min[index] for index in (0, 1)):
        raise RuntimeError("ROM bed-mesh measurement boundaries are invalid")
    tension = _number(options.get("bicubic_tension", "0.2"), "bicubic_tension")
    if not 0.0 <= tension <= 2.0:
        raise RuntimeError("ROM bed-mesh tension is outside native limits")
    algorithm = options.get("algorithm", "lagrange").lower()
    if algorithm not in ("lagrange", "bicubic"):
        raise RuntimeError("ROM bed-mesh algorithm is unsupported")
    if max(pps) == 0:
        algorithm = "direct"
    elif algorithm == "bicubic" and min(counts) < 4:
        raise RuntimeError("ROM bicubic mesh probe counts are invalid")
    elif algorithm == "lagrange" and max(counts) > 6:
        raise RuntimeError("ROM Lagrange mesh probe counts are invalid")
    return {"counts": counts, "pps": pps, "mesh_min": mesh_min,
            "mesh_max": mesh_max, "algorithm": algorithm,
            "tension": tension}

def _validate_bed_mesh_profile(profile, stock_lines):
    expected_keys = SAVE_CONFIG_FIELDS["bed_mesh default"]
    if set(profile) != expected_keys:
        raise RuntimeError("Native bed-mesh profile fields are incomplete or unknown")
    settings = _native_bed_mesh_settings(stock_lines)
    if _integer(profile["version"], "bed_mesh version") != 1:
        raise RuntimeError("Unsupported native bed-mesh profile version")
    x_count = _integer(profile["x_count"], "bed_mesh x_count", 3)
    y_count = _integer(profile["y_count"], "bed_mesh y_count", 3)
    x_pps = _integer(profile["mesh_x_pps"], "bed_mesh mesh_x_pps")
    y_pps = _integer(profile["mesh_y_pps"], "bed_mesh mesh_y_pps")
    if (x_count, y_count) != settings["counts"]:
        raise RuntimeError("Native bed-mesh dimensions differ from the ROM configuration")
    if (x_pps, y_pps) != settings["pps"]:
        raise RuntimeError("Native bed-mesh interpolation differs from the ROM configuration")
    if profile["algo"].lower() != settings["algorithm"]:
        raise RuntimeError("Native bed-mesh algorithm differs from the ROM configuration")
    if not math.isclose(_number(profile["tension"], "bed_mesh tension"),
                        settings["tension"], rel_tol=0.0, abs_tol=1e-9):
        raise RuntimeError("Native bed-mesh tension differs from the ROM configuration")
    for key, coord in (("min_x", 0), ("min_y", 1)):
        if not math.isclose(_number(profile[key], "bed_mesh " + key),
                            settings["mesh_min"][coord], rel_tol=0.0, abs_tol=1e-6):
            raise RuntimeError("Native bed-mesh minimum differs from ROM boundaries")
    for key, coord in (("max_x", 0), ("max_y", 1)):
        if not math.isclose(_number(profile[key], "bed_mesh " + key),
                            settings["mesh_max"][coord], rel_tol=0.0, abs_tol=1e-6):
            raise RuntimeError("Native bed-mesh maximum differs from ROM boundaries")
    points = profile["points"]
    if len(points) != y_count:
        raise RuntimeError("Native bed-mesh row count is invalid")
    for row in points:
        values = [part.strip() for part in row.split(",")]
        if len(values) != x_count:
            raise RuntimeError("Native bed-mesh column count is invalid")
        for value in values:
            point = _number(value, "bed_mesh point")
            if not math.isfinite(point):
                raise RuntimeError("Native bed-mesh point is not finite")

def recorded_disabled_shapers(fields, state="/mnt/UDISK/.stock-first-input-calibration"):
    """Accept disabled shapers only when they match an owned prior setting."""
    keys = {"shaper_type_x", "shaper_freq_x", "shaper_type_y", "shaper_freq_y"}
    if set(fields) != keys:
        return False
    expected = {}
    for key, value in fields.items():
        if key.startswith("shaper_type_"):
            if value not in SHAPER_TYPES:
                return False
            expected[key] = value
        else:
            expected[key] = _number(value, key)
    history = os.path.join(state, "history")
    for directory in (state, history):
        try:
            info = os.lstat(directory)
        except FileNotFoundError:
            return False
        if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_gid != 0 or
                stat.S_IMODE(info.st_mode) != 0o700):
            raise RuntimeError("Unsafe calibration history directory")
    names = os.listdir(history)
    if len(names) > 4096:
        raise RuntimeError("Calibration history exceeds the supported limit")
    for name in names:
        if not re.fullmatch(r"[0-9a-f]{32}\.json", name):
            continue
        path = os.path.join(history, name)
        info = os.lstat(path)
        if stat.S_IMODE(info.st_mode) != 0o600 or info.st_size > 65536:
            raise RuntimeError("Unsafe calibration history entry")
        record = json.loads(_read_secure_reference(path), object_pairs_hook=_unique_pairs)
        if (set(record) != {"schema", "id", "time", "previous", "values"} or
                record["schema"] != 1 or record["id"] != name[:-5]):
            raise RuntimeError("Invalid calibration history entry")
        if record["previous"] == expected:
            return True
    return False


def validate_saved_calibration(path, stock_path):
    """Validate the known native SAVE_CONFIG serializations, not provenance."""
    _active_main, sections = parse_saved_config(path)
    stock_main, _stock_saved = parse_saved_config(stock_path)
    stock_steps = _config_section(stock_main, "stepper_x")
    if any(not values for values in sections.values()):
        raise RuntimeError("Empty native SAVE_CONFIG section")
    if ("auto_addr" in sections and
            set(sections["auto_addr"]) != {"mb_addr_table_uniids"}):
        raise RuntimeError("Native address table is incomplete")
    if ("box" in sections and set(sections["box"]) != {"cut_pos_x"}):
        raise RuntimeError("Native cut calibration is incomplete")
    if "input_shaper" in sections:
        disabled = False
        for key, value in sections["input_shaper"].items():
            if key.startswith("shaper_type_"):
                if value.lower() not in SHAPER_TYPES:
                    raise RuntimeError("Unsupported native input-shaper type")
            else:
                frequency = _number(value, key)
                if frequency < 0:
                    raise RuntimeError("Native input-shaper frequency is invalid")
                disabled |= frequency == 0
        if disabled and not recorded_disabled_shapers(sections["input_shaper"]):
            raise RuntimeError("Disabled input shapers lack a verified prior setting")
    if "auto_addr" in sections:
        fragments = sections["auto_addr"].get("mb_addr_table_uniids")
        if (not isinstance(fragments, list) or
                len(fragments) != AUTO_ADDR_TABLE_SIZE):
            raise RuntimeError("Native address table is malformed")
        for row in fragments:
            if not AUTO_ADDR_BYTE_ROW_RE.fullmatch(row):
                raise RuntimeError("Native address table is malformed")
            byte_count = row.strip().count(",") + 1
            if not 1 <= byte_count <= AUTO_ADDR_MAX_UNIID_BYTES:
                raise RuntimeError("Native address table row length is invalid")
    if "box" in sections:
        value = _number(sections["box"]["cut_pos_x"], "box cut_pos_x")
        if "position_min" not in stock_steps or "position_max" not in stock_steps:
            raise RuntimeError("ROM X-axis limits are unavailable for cut calibration")
        lower = _number(stock_steps["position_min"], "stepper_x position_min")
        upper = _number(stock_steps["position_max"], "stepper_x position_max")
        if not lower <= value <= upper:
            raise RuntimeError("Native cut calibration is outside ROM X-axis limits")
    if "bed_mesh default" in sections:
        _validate_bed_mesh_profile(sections["bed_mesh default"], stock_main)
    return sections

def validate_printer_config(path, stock_path, registration_block=None):
    for candidate in (path, stock_path):
        info = os.lstat(candidate)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or
                info.st_gid != 0 or info.st_nlink != 1 or
                stat.S_IMODE(info.st_mode) & 0o022):
            raise RuntimeError("Native printer configuration metadata is insecure")
    stock_lines, _ = parse_saved_config(stock_path)
    active_lines, sections = parse_saved_config(path, registration_block)

    def transform_stock(lines):
        section = None
        shapes = set()
        output = []
        key_re = re.compile(r"^(\s*)([A-Za-z_][A-Za-z0-9_]*)(\s*[=:].*)$")
        for line in lines:
            section_match = re.fullmatch(r"\[([^\[\]]+)\]", line.strip())
            if section_match:
                section = section_match.group(1)
            key_match = key_re.fullmatch(line)
            if key_match and section == "input_shaper" and key_match.group(2) in (
                    "shaper_type_x", "shaper_freq_x", "shaper_type_y", "shaper_freq_y"):
                if key_match.group(2) in shapes:
                    raise RuntimeError("Duplicate ROM input-shaper default")
                shapes.add(key_match.group(2))
                output.append("#" + line)
            else:
                output.append(line)
        if shapes != {"shaper_type_x", "shaper_freq_x", "shaper_type_y", "shaper_freq_y"}:
            raise RuntimeError("ROM template input-shaper defaults are incomplete")
        return output

    def validate_sections(lines):
        seen = set()
        for line in lines:
            stripped = line.strip()
            if stripped.startswith("["):
                match = re.fullmatch(r"\[([^\[\]]+)\]", stripped)
                if not match or match.group(1).casefold() in seen:
                    raise RuntimeError("Malformed or duplicate main configuration section")
                seen.add(match.group(1).casefold())

    validate_sections(stock_lines)
    validate_sections(active_lines)
    expected = transform_stock(stock_lines)
    if active_lines not in (stock_lines, stock_lines + [""],
                            expected, expected + [""]):
        raise RuntimeError("Main printer.cfg differs from ROM template")
    validate_saved_calibration(path, stock_path)
    return sections

def valid_native_backup(path, firmware):
    if path != NATIVE_BACKUP:
        return False

    try:
        entry = metadata(path)

        if entry["type"] != "file":
            return False

        if entry["uid"] != 0 or entry["gid"] != 0:
            return False

        if entry["mode"] & 0o022:
            return False

        if metadata(NATIVE_CONFIG) != firmware.get(
            NATIVE_CONFIG
        ):
            return False

        return (
            config_structure(path)
            == config_structure(NATIVE_CONFIG)
        )

    except (
        OSError,
        RuntimeError,
        UnicodeError,
        configparser.Error
    ):
        return False

def secure_reference(path):
    check_parents(path)
    info = os.lstat(path)
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise RuntimeError("Invalid reference file")
    if info.st_uid != 0 or info.st_gid != 0 or stat.S_IMODE(info.st_mode) & 0o022:
        raise RuntimeError("Insecure reference permissions")


def _read_secure_reference(path, *, with_stamp=False, identity_only=False):
    """Read and validate the same descriptor once, without following a link."""
    secure_reference(path)
    before = os.lstat(path)
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    descriptor = os.open(path, flags)
    try:
        opened = os.fstat(descriptor)
        if (_stat_identity(before) != _stat_identity(opened) or
                not stat.S_ISREG(opened.st_mode) or opened.st_nlink != 1 or
                opened.st_uid != 0 or opened.st_gid != 0 or opened.st_mode & 0o022):
            raise RuntimeError("Reference changed during open")
        chunks = []
        if not identity_only:
            for chunk in iter(lambda: os.read(descriptor, 1048576), b""):
                chunks.append(chunk)
        if (_stat_identity(opened) != _stat_identity(os.fstat(descriptor)) or
                _stat_identity(opened) != _stat_identity(os.lstat(path))):
            raise RuntimeError("Reference changed during read")
        data = b"".join(chunks)
        return (data, _stat_identity(opened)) if with_stamp else data
    finally:
        os.close(descriptor)


def _approved_reference_pair(path, checksum_path, cache, mount_identity):
    """Reuse a verified pair only inside a live, unchanged mount and file identity."""
    if cache is not None and mount_identity is not None and cache.get("proof"):
        _, checksum_stamp = _read_secure_reference(checksum_path, with_stamp=True, identity_only=True)
        _, data_stamp = _read_secure_reference(path, with_stamp=True, identity_only=True)
        proof = (mount_identity, path, checksum_path, data_stamp, checksum_stamp)
        if cache["proof"] == proof:
            return None, cache["sha256"], proof
    checksum, checksum_stamp = _read_secure_reference(checksum_path, with_stamp=True)
    raw, data_stamp = _read_secure_reference(path, with_stamp=True)
    expected = checksum.decode("ascii").strip()
    proof = (mount_identity, path, checksum_path, data_stamp, checksum_stamp)
    return raw, expected, proof


def approved_baseline(path, checksum_path, cache=None, mount_identity=None):
    raw, expected, proof = _approved_reference_pair(path, checksum_path, cache, mount_identity)
    if not SHA256_RE.fullmatch(expected):
        raise RuntimeError("Invalid baseline checksum")
    if raw is not None and hashlib.sha256(raw).hexdigest() != expected:
        raise RuntimeError("Baseline checksum mismatch")
    if cache is not None and cache.get("sha256") == expected:
        cache["proof"] = proof
        return cache["baseline"]
    baseline = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_pairs)
    validate_reference_metadata(baseline)
    if cache is not None:
        cache.clear()
        cache.update(sha256=expected, baseline=baseline, proof=proof)
    return baseline


def approved_inventory(path, checksum_path, cache=None, mount_identity=None):
    raw, expected, proof = _approved_reference_pair(path, checksum_path, cache, mount_identity)
    if not SHA256_RE.fullmatch(expected):
        raise RuntimeError("Invalid inventory checksum")
    if raw is not None and hashlib.sha256(raw).hexdigest() != expected:
        raise RuntimeError("Inventory checksum mismatch")
    if cache is not None and cache.get("sha256") == expected:
        cache["proof"] = proof
        return cache["entries"]
    entries = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_pairs)
    if (not isinstance(entries, dict) or
            entries.get(CONFIG_ROOT, {}).get("type") != "directory"):
        raise RuntimeError("Invalid configuration inventory root")
    for name, entry in entries.items():
        if (not isinstance(name, str) or os.path.normpath(name) != name or
                (name != CONFIG_ROOT and not name.startswith(CONFIG_ROOT + os.sep))):
            raise RuntimeError("Invalid inventory path")
        validate_entry(entry)
    if cache is not None:
        cache.clear()
        cache.update(sha256=expected, entries=entries, proof=proof)
    return entries

def compare(expected, actual, scope, issues, counts):
    for path in sorted(expected):
        if path not in actual:
            issues.append(("MISSING", scope, path))
            continue

        before = expected[path]
        after = actual[path]

        if before == after:
            counts["IDENTICAL"] += 1
            continue

        if before["type"] != after["type"]:
            issues.append(("FILE_TYPE", scope, path))
            continue

        fields = (
            ("sha256", "MODIFIED"),
            ("target", "LINK_TARGET"),
            ("mode", "PERMISSIONS"),
            ("uid", "OWNER"),
            ("gid", "GROUP"),
        )

        for field, kind in fields:
            if before.get(field) != after.get(field):
                issues.append((kind, scope, path))

def valid_native_config_backup(path, template_printer):
    if os.path.dirname(path) != CONFIG_ROOT:
        return False
    match = BACKUP_RE.fullmatch(os.path.basename(path))
    if not match:
        return False
    try:
        datetime.datetime.strptime(
            match.group(1) + match.group(2), "%Y%m%d%H%M%S")
        info = os.lstat(path)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or
                info.st_gid != 0 or info.st_nlink != 1 or
                stat.S_IMODE(info.st_mode) & 0o022):
            return False
        validate_printer_config(path, template_printer)
        return True
    except (OSError, RuntimeError, UnicodeError, ValueError):
        return False

def same_config_metadata_except_digest(reference, current):
    return all(reference.get(key) == current.get(key)
               for key in ("type", "mode", "uid", "gid"))

def readonly_rom_identity():
    """Return a mount identity only for an unambiguous, read-only ROM mount."""
    try:
        info = os.lstat("/rom")
        if not stat.S_ISDIR(info.st_mode) or not os.statvfs("/rom").f_flag & os.ST_RDONLY:
            return None
        with open("/proc/self/mountinfo", encoding="utf-8") as stream:
            mounts = [line.rstrip("\n") for line in stream
                      if len(line.split()) >= 6 and
                      (line.split()[4] == "/rom" or line.split()[4].startswith("/rom/"))]
        if len(mounts) != 1 or mounts[0].split()[4] != "/rom" or \
                "ro" not in mounts[0].split()[5].split(","):
            return None
        return (info.st_dev, info.st_ino, mounts[0])
    except (OSError, AttributeError, ValueError):
        return None


def collect_rom_reference(cache=None):
    """Reuse only an unchanged read-only mount within one locked update."""
    identity = readonly_rom_identity() if cache is not None else None
    if identity is not None and cache.get("identity") == identity and "entries" in cache:
        return cache["entries"]
    entries = {}
    for root in ROOTS:
        collect("/rom" + root, entries, "/rom")
    if identity is not None:
        if readonly_rom_identity() != identity:
            raise RuntimeError("ROM mount changed during integrity verification")
        cache.clear()
        cache.update(identity=identity, entries=entries)
    elif cache is not None:
        cache.clear()
    return entries


def collect_scoped_rom_reference(firmware, cache=None):
    """Use the approved ROM manifest as the expected scoped reference.

    The caller has verified its digest and the live ROM build identity. The
    native active tree is still scanned live. The later-added nginx scope is
    read from ROM because legacy approved manifests may not contain it.
    Ambiguous ROM mounts retain the full comparison path.
    """
    identity = readonly_rom_identity()
    if identity is None:
        return collect_rom_reference(cache)
    if (cache is not None and cache.get("identity") == identity and
            "scoped_nginx" in cache):
        nginx = cache["scoped_nginx"]
    else:
        nginx = {}
        collect("/rom" + NGINX_ROOT, nginx, "/rom")
    if readonly_rom_identity() != identity:
        raise RuntimeError("ROM mount changed during scoped integrity verification")
    if cache is not None and (cache.get("identity") != identity or
                              "scoped_nginx" not in cache):
        cache.clear()
        cache.update(identity=identity, scoped_nginx=nginx)
    entries = {path: entry for path, entry in firmware.items()
               if not is_within(path, NGINX_ROOT)}
    entries.update(nginx)
    return entries


def main(argv=None, *, rom_cache=None, active_cache=None, reference_cache=None,
         presentation_cache=None, manifest_cache=None, timings=None, core_update=False):
    import time
    last_phase = time.monotonic()

    def phase(name):
        nonlocal last_phase
        now = time.monotonic()
        if timings is not None:
            timings[name] = now - last_phase
        last_phase = now

    argv = sys.argv if argv is None else argv
    operation_scoped = len(argv) == 6 and argv[5] == "--operation-scoped"
    if core_update and not operation_scoped:
        raise RuntimeError("Core update requires operation-scoped native verification")
    if len(argv) != (6 if operation_scoped else 5):
        raise RuntimeError(
            "Usage: checker.py baseline.json baseline.sha256 inventory.json inventory.sha256 [--operation-scoped]"
        )
    if operation_scoped:
        print("[SCOPE] Live native roots and relevant feature state; full reference-library content audit not included")

    baseline_path = os.path.abspath(argv[1])
    checksum_path = os.path.abspath(argv[2])

    reference_mount = (_active_mount_identity() if operation_scoped and
                       reference_cache is not None else None)
    baseline = approved_baseline(baseline_path, checksum_path,
                                 reference_cache if operation_scoped else None, reference_mount)

    if baseline.get("schema") != 3:
        raise RuntimeError("Unsupported baseline schema")

    firmware = baseline["firmware"]
    configs = baseline["configuration"]
    identity = baseline["identity"]

    if not os.statvfs("/rom").f_flag & os.ST_RDONLY:
        raise RuntimeError("ROM is not read-only")

    if identity["architecture"] != os.uname().machine:
        raise RuntimeError("Architecture changed")

    if identity["kernel"] != os.uname().release:
        raise RuntimeError("Kernel changed")

    actual_build_files = validate_identity_files("/rom")
    if set(identity["build_files"]) != set(actual_build_files):
        raise RuntimeError("Invalid firmware identity file set")
    for path, checksum in identity["build_files"].items():
        if actual_build_files[path] != checksum:
            raise RuntimeError("Firmware build changed: " + path)

    identity_bytes = json.dumps(
        identity,
        sort_keys=True,
        separators=(",", ":")
    ).encode("utf-8")

    if hashlib.sha256(identity_bytes).hexdigest() != (
        baseline["build_fingerprint"]
    ):
        raise RuntimeError("Build fingerprint mismatch")

    print("[PASS] Baseline and build fingerprint")
    phase("reference and firmware identity")

    if operation_scoped:
        rom = collect_scoped_rom_reference(firmware, rom_cache)
    else:
        rom = collect_rom_reference(rom_cache if operation_scoped else None)
    phase("ROM reference scope")

    mount_identity = (_active_mount_identity() if operation_scoped and
                      active_cache is not None else None)
    evidence = _transaction_code_evidence(active_cache, rom, mount_identity)
    if evidence is not None and core_update:
        # A core transaction never writes native paths. The second pass still
        # inventories the live tree and hashes every changed file. Only exact
        # unchanged descriptor identities can reuse the first pass's digest.
        evidence["scope"] = "core"
    active = {}
    for root in ROOTS:
        if os.path.lexists(root):
            collect(root, active, code_evidence=evidence)
    if evidence is not None:
        if _active_mount_identity() != mount_identity:
            raise RuntimeError("Native mount identity changed during integrity verification")
        if not core_update:
            active_cache.clear()
            active_cache.update(identity=mount_identity, files=evidence["next"])
        print("[SCOPE] Transaction-verified unchanged native code files: {}".format(
            evidence["reused"]))
    elif active_cache is not None:
        active_cache.clear()
    phase("live native filesystem inventory")

    registered_procd = registered_procd_additions(
        reference_scope="operation" if operation_scoped else "comprehensive",
        presentation_cache=presentation_cache if operation_scoped else None,
        mount_identity=mount_identity,
        manifest_cache=manifest_cache if operation_scoped else None,
        core_update=core_update)
    timelapse = registered_timelapse()
    if timelapse and timelapse["linked"]:
        registered_procd.add(timelapse["module"])
    input_calibration = registered_input_calibration()
    if input_calibration:
        registered_procd.add(input_calibration["module"])
    advanced = registered_advanced()
    registered_procd.update(item["module"] for item in advanced)
    phase("registered native routes and presentation")
    needs_worker_identity = any(
        path in active and path not in rom for path in NGINX_RUNTIME_DIRECTORIES)
    firmware = reconcile_reference_scope(
        rom, firmware, active,
        worker_identity=nginx_worker_identity() if needs_worker_identity else None)

    print("[PASS] Saved firmware reference and extended native scope match ROM")

    expected_config_paths = {
        os.path.join(CONFIG_ROOT, name)
        for name in CONFIG_NAMES
    }

    if set(configs) != expected_config_paths:
        raise RuntimeError("Invalid configuration scope")

    template = identity["rom_template"]

    if os.path.basename(template) != template:
        raise RuntimeError("Invalid ROM template name")

    template_root = os.path.join(
        "/rom/usr/share/klipper/config",
        template
    )

    for name in CONFIG_NAMES:
        if name == "printer.cfg":
            continue

        path = os.path.join(CONFIG_ROOT, name)
        original = os.path.join(template_root, name)

        if configs[path]["sha256"] != digest(original):
            raise RuntimeError(
                "Configuration reference differs from ROM: "
                + name
            )

    print("[PASS] Stock configuration references")
    phase("native configuration reference and calibration")

    printer_config_path = os.path.join(CONFIG_ROOT, "printer.cfg")
    stock_printer_path = os.path.join(template_root, "printer.cfg")
    calibration_valid = True
    calibration_sections = {}
    calibration_error = None
    try:
        calibration_sections = validate_printer_config(
            printer_config_path, stock_printer_path,
            ([input_calibration["block"]] if input_calibration else []) +
            [item["block"] for item in advanced])
    except (OSError, RuntimeError, UnicodeError, ValueError) as error:
        calibration_valid = False
        calibration_error = str(error)
        print("Native calibration validation failed:", calibration_error)

    issues = []
    counts = Counter()

    firmware_for_compare = dict(firmware)
    active_for_compare = dict(active)
    native_camera_path = "/etc/nginx/nginx.conf"
    if (native_camera_path in registered_procd and
            native_camera_path in firmware_for_compare and
            native_camera_path in active_for_compare and
            firmware_for_compare[native_camera_path] != active_for_compare[native_camera_path]):
        # Only the exact receipt-validated camera route reaches this branch;
        # every other nginx path and every unrelated native file still compares.
        counts["HELPER_OWNED"] += 1
        firmware_for_compare.pop(native_camera_path)
        active_for_compare.pop(native_camera_path)

    compare(
        firmware_for_compare,
        active_for_compare,
        "FIRMWARE",
        issues,
        counts
    )

    for path in sorted(set(active) - set(firmware)):
        if valid_native_backup(path, firmware):
            counts["NATIVE_RUNTIME"] += 1
        elif path in registered_procd:
            counts["HELPER_OWNED"] += 1
        else:
            issues.append(
                ("ADDED", "FIRMWARE", path)
            )

    # The complete inventory walk also hashes these protected files.
    actual_inventory = {}
    collect(CONFIG_ROOT, actual_inventory, code_evidence=evidence if core_update else None)
    if evidence is not None and core_update:
        if _active_mount_identity() != mount_identity:
            raise RuntimeError("Native mount identity changed during configuration verification")
        active_cache.clear()
        active_cache.update(identity=mount_identity, files=evidence["next"])
    phase("live configuration inventory")
    active_configs = {path: actual_inventory[path] for path in configs
                      if path in actual_inventory}

    calibration_difference = False
    reference_printer = configs.get(printer_config_path)
    current_printer = active_configs.get(printer_config_path)
    if not calibration_valid:
        issues.append(("MODIFIED", "CONFIG", printer_config_path))
    elif (reference_printer is not None and current_printer is not None and
          reference_printer.get("sha256") != current_printer.get("sha256") and
          same_config_metadata_except_digest(reference_printer, current_printer)):
        calibration_difference = True

    config_expected = dict(configs)
    config_actual = dict(active_configs)
    if calibration_difference:
        config_expected.pop(printer_config_path, None)
        config_actual.pop(printer_config_path, None)
        counts["VALIDATED_CALIBRATION"] += 1
    compare(config_expected, config_actual, "CONFIG", issues, counts)

    inventory_path = os.path.abspath(argv[3])
    inventory_checksum = os.path.abspath(argv[4])

    inventory_cache = (reference_cache.setdefault("inventory", {})
                       if operation_scoped and reference_cache is not None else None)
    expected_inventory = approved_inventory(inventory_path, inventory_checksum, inventory_cache,
                                            reference_mount)

    for path, entry in configs.items():
        if expected_inventory.get(path) != entry:
            raise RuntimeError(
                "Inventory conflicts with protected config"
            )

    # The inventory is the complete configuration-directory reference.
    if not set(configs).issubset(expected_inventory):
        raise RuntimeError("Configuration references missing from inventory")
    phase("approved inventory validation")

    inventory_counts = Counter()
    inventory_expected = dict(expected_inventory)
    inventory_actual = dict(actual_inventory)
    if timelapse and timelapse["routed"]:
        path = timelapse["config"]
        before, after = inventory_expected.get(path), inventory_actual.get(path)
        if (not before or not after or before.get("sha256") != timelapse["original_sha256"] or
                after.get("sha256") != timelapse["routed_sha256"] or
                not same_config_metadata_except_digest(before, after)):
            raise RuntimeError("Timelapse configuration differs from the approved original")
        inventory_expected.pop(path)
        inventory_actual.pop(path)
        inventory_counts["HELPER_OWNED"] += 1
    if calibration_difference:
        expected_entry = inventory_expected.get(printer_config_path)
        actual_entry = inventory_actual.get(printer_config_path)
        if (expected_entry is not None and actual_entry is not None and
                same_config_metadata_except_digest(expected_entry, actual_entry)):
            inventory_expected.pop(printer_config_path, None)
            inventory_actual.pop(printer_config_path, None)
            inventory_counts["VALIDATED_CALIBRATION"] += 1
        else:
            calibration_difference = False
            counts["VALIDATED_CALIBRATION"] = 0

    validated_new_backups = set()
    for path in sorted(actual_inventory):
        if os.path.dirname(path) != CONFIG_ROOT or not BACKUP_RE.fullmatch(
                os.path.basename(path)):
            continue
        if not valid_native_config_backup(path, stock_printer_path):
            if path in expected_inventory:
                issues.append(("MODIFIED", "CONFIG_BACKUP", path))
            continue
        if path not in expected_inventory:
            validated_new_backups.add(path)
            inventory_actual.pop(path, None)
            inventory_counts["NATIVE_RUNTIME"] += 1

    compare(inventory_expected, inventory_actual,
            "CONFIG_INVENTORY", issues, inventory_counts)

    for path in sorted(set(actual_inventory) - set(expected_inventory) -
                       validated_new_backups):
        issues.append(("ADDED", "CONFIG_INVENTORY", path))

    print("")
    print("===== CONFIGURATION INVENTORY RESULTS =====")
    print("Expected entries:", len(expected_inventory))
    print("Actual entries:", len(actual_inventory))
    print("Identical entries:",
          inventory_counts["IDENTICAL"])
    print("Validated native calibration differences:",
          inventory_counts["VALIDATED_CALIBRATION"])
    print("Validated native SAVE_CONFIG backups:",
          inventory_counts["NATIVE_RUNTIME"])

    print("")
    print("===== V3.1 INTEGRITY RESULTS =====")

    print("Firmware references:", len(firmware))
    print("Configuration references:", len(configs))
    print("Identical protected entries:", counts["IDENTICAL"])
    print("Validated native calibration differences:",
          counts["VALIDATED_CALIBRATION"])
    print("Approved native runtime:", counts["NATIVE_RUNTIME"])

    if calibration_difference:
        summaries = []
        for section in sorted(calibration_sections):
            summaries.append("[{0}]: {1}".format(
                section, ", ".join(sorted(calibration_sections[section]))))
        print("Validated SAVE_CONFIG fields:", "; ".join(summaries) or "none")

    grouped_issues = {}
    for kind, scope, path in issues:
        grouped_issues.setdefault((kind, path), set()).add(scope)
    kinds = Counter(kind for kind, _path in grouped_issues)

    for kind in (
        "MODIFIED",
        "MISSING",
        "ADDED",
        "FILE_TYPE",
        "LINK_TARGET",
        "PERMISSIONS",
        "OWNER",
        "GROUP",
    ):
        print("{}: {}".format(kind, kinds[kind]))

    if rom_cache and rom_cache.get("identity") != readonly_rom_identity():
        raise RuntimeError("ROM mount changed during integrity verification")
    if mount_identity is not None and _active_mount_identity() != mount_identity:
        raise RuntimeError("Native mount identity changed during integrity verification")
    if reference_mount is not None and _active_mount_identity() != reference_mount:
        raise RuntimeError("Reference mount identity changed during integrity verification")
    phase("comparison and final identity checks")

    if issues:
        print("")
        print("===== DIFFERENCES REQUIRING REVIEW =====")

        for (kind, path), scopes in list(grouped_issues.items())[:30]:
            print("[{}] [{}] {}".format(
                kind, ", ".join(sorted(scopes)), path
            ))

        if len(grouped_issues) > 30:
            print("Additional differences:", len(grouped_issues) - 30)

        print("Stock integrity V3: REVIEW REQUIRED")
        return 2

    print("")
    if operation_scoped:
        print("Stock integrity V3 (operation-scoped): PASS")
        print("Full Stock Reference Library content audit: NOT RUN")
    else:
        print("Stock integrity V3: PASS")
    print("No automatic restoration performed")
    return 0

if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:
        print("ERROR:", error)
        sys.exit(1)
