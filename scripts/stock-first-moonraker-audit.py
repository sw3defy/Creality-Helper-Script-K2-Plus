#!/usr/bin/env python3
"""Read-only Moonraker configuration topology audit; never edits printer files."""

import os
import re
import stat


STOCK_CONFIG = "/usr/share/moonraker/moonraker.conf"
ACTIVE_CONFIG = "/mnt/UDISK/printer_data/config/moonraker.conf"
INIT_SCRIPT = "/etc/init.d/moonraker"
BOOT_LINK = "/etc/rc.d/S56moonraker"
INCLUDE_RE = re.compile(r"^\s*\[include\s+([^\]]+)\s*\]", re.I)
CONF_RE = re.compile(r"^\s*CONF\s*=\s*['\"]?([^'\"\s;]+)", re.M)


def _full(root, path):
    return os.path.join(root, path.lstrip("/")) if root != "/" else path


def _regular_file(root, path):
    full = _full(root, path)
    try:
        info = os.lstat(full)
    except OSError:
        return False
    return stat.S_ISREG(info.st_mode)


def _read_regular_text(root, path, limit=256 * 1024):
    """Read only the same regular file identified by lstat, without following links."""
    full = _full(root, path)
    try:
        before = os.lstat(full)
        if not stat.S_ISREG(before.st_mode):
            return None
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
        flags |= getattr(os, "O_NONBLOCK", 0)
        descriptor = os.open(full, flags)
        try:
            opened = os.fstat(descriptor)
            if (not stat.S_ISREG(opened.st_mode) or
                    (before.st_dev, before.st_ino) != (opened.st_dev, opened.st_ino)):
                return None
            with os.fdopen(descriptor, "r", encoding="utf-8",
                           errors="replace", closefd=False) as stream:
                return stream.read(limit)
        finally:
            os.close(descriptor)
    except OSError:
        return None


def _include_targets(root, path):
    content = _read_regular_text(root, path)
    if content is None:
        return []
    return [match.group(1).strip().strip("'\"")
            for line in content.splitlines()
            if (match := INCLUDE_RE.match(line))]


def inspect(root="/"):
    """Return sanitized file presence and narrowly scoped topology facts."""
    root = os.path.abspath(root)
    files = {
        "stock_config": _regular_file(root, STOCK_CONFIG),
        "active_config": _regular_file(root, ACTIVE_CONFIG),
        "init_script": _regular_file(root, INIT_SCRIPT),
    }
    init_reference = "UNKNOWN"
    if files["init_script"]:
        content = _read_regular_text(root, INIT_SCRIPT)
        match = CONF_RE.search(content) if content is not None else None
        if match:
            init_reference = ("ACTIVE CONFIG" if
                              os.path.normpath(match.group(1)) ==
                              os.path.normpath(ACTIVE_CONFIG) else "OTHER")

    boot = _full(root, BOOT_LINK)
    try:
        os.lstat(boot)
        boot_link = (os.path.islink(boot) and
                     os.readlink(boot) == "../init.d/moonraker")
        boot_state = "EXPECTED LINK" if boot_link else (
            "UNEXPECTED LINK" if os.path.islink(boot) else "NOT A LINK")
    except OSError:
        boot_state = "MISSING"

    known = {STOCK_CONFIG, ACTIVE_CONFIG}
    includes = {path: _include_targets(root, path) for path in known}
    direct_recursive = any(
        any(os.path.normpath(target) == os.path.normpath(other)
            for target in includes[path]) and
        any(os.path.normpath(target) == os.path.normpath(path)
            for target in includes[other])
        for path in known for other in known if other != path)
    uninspected = sum(
        1 for targets in includes.values()
        for target in targets
        if os.path.normpath(target) not in {os.path.normpath(item) for item in known})

    return {
        "files": files,
        "init_config_reference": init_reference,
        "boot_link": boot_state,
        "direct_recursive_include": direct_recursive,
        "uninspected_include_count": uninspected,
    }


def report(result):
    """Render only bounded facts; never print config lines or raw include paths."""
    lines = ["Moonraker configuration topology (read-only)"]
    for label, key in (("Stock configuration", "stock_config"),
                       ("Active configuration", "active_config"),
                       ("Native service script", "init_script")):
        lines.append("{}: {}".format(label,
                                     "regular file" if result["files"][key]
                                     else "missing or non-regular"))
    lines.append("Service config reference: {}".format(
        result["init_config_reference"]))
    lines.append("Native boot link: {}".format(result["boot_link"]))
    lines.append("Direct recursive include: {}".format(
        "DETECTED" if result["direct_recursive_include"] else "not detected"))
    lines.append("Includes outside the two known config files: {} (not followed)".format(
        result["uninspected_include_count"]))
    lines.append("This checks file topology only; it does not validate config semantics or runtime health.")
    return lines


if __name__ == "__main__":
    for line in report(inspect()):
        print(line)
