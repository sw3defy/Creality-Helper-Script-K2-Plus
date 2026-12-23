#!/usr/bin/env python3
"""Owned Klipper coordinator and scoped input-shaper transaction.

Importing this module never starts a test. Native loading, explicit confirmation,
the independent motion clearance, and live safety checks are all required.
"""
import base64
import configparser
import contextlib
import ctypes
import fcntl
import hashlib
import io
import inspect
import json
import math
import os
import platform
import re
import secrets
import stat
import tempfile
import time
import glob
import importlib.util
import marshal
import subprocess
import sys
import socket
import copy

UDISK = "/mnt/UDISK"
CONFIG = UDISK + "/printer_data/config/printer.cfg"
STATE = UDISK + "/.stock-first-input-calibration"
MODULE_LINK = "/usr/share/klipper/klippy/extras/stock_first_input_calibration"
PACKAGE = STATE + "/package"
MOTION_CLEARANCE = UDISK + "/.stock-first-motion-clearance.json"
KEYS = ("shaper_type_x", "shaper_freq_x", "shaper_type_y", "shaper_freq_y")
TYPES = frozenset(("zv", "zvd", "mzv", "ei", "2hump_ei", "3hump_ei"))
HEADER = ("\n#*# <---------------------- SAVE_CONFIG ---------------------->\n"
          "#*# DO NOT EDIT THIS BLOCK OR BELOW. The contents are auto-generated.\n"
          "#*#\n")
LIMIT = 2 * 1024 * 1024
VERSION = "2.2.1"
BLOCK = ("\n# BEGIN STOCK-FIRST INPUT CALIBRATION v1\n"
         "[stock_first_input_calibration]\n"
         "[gcode_macro A_BETTER_INPUT_CALIBRATION]\n"
         "description: Measure X and Y and save only validated input shaper settings\n"
         "gcode:\n"
         "  STOCK_FIRST_INPUT_PREPARE\n"
         '  RESPOND TYPE=command MSG="action:prompt_begin A Better Input Calibration"\n'
         '  RESPOND TYPE=command MSG="action:prompt_text Confirm the printer and CFS are idle and the bed is clear. This moves and vibrates both axes and saves the measured shapers."\n'
         '  RESPOND TYPE=command MSG="action:prompt_button Cancel|_SF_ABIC_CANCEL|secondary"\n'
         '  RESPOND TYPE=command MSG="action:prompt_button Start calibration|_SF_ABIC_START|primary"\n'
         '  RESPOND TYPE=command MSG="action:prompt_show"\n'
         "[gcode_macro _SF_ABIC_CANCEL]\n"
         "gcode:\n"
         '  RESPOND TYPE=command MSG="action:prompt_end"\n'
         "[gcode_macro _SF_ABIC_START]\n"
         "gcode:\n"
         '  RESPOND TYPE=command MSG="action:prompt_end"\n'
         '  STOCK_FIRST_INPUT_CALIBRATE TOKEN={printer["stock_first_input_calibration"].nonce}\n'
         "# END STOCK-FIRST INPUT CALIBRATION v1\n")

# Keep the original block readable for recovery of earlier registrations.
LEGACY_BLOCK = BLOCK
BLOCK = (
    "\n# BEGIN STOCK-FIRST INPUT CALIBRATION v2\n"
    "[stock_first_input_calibration]\n"
    "[gcode_macro A_BETTER_INPUT_CALIBRATION]\n"
    "description: Measure X and Y and save only validated input shaper settings\n"
    "gcode:\n  STOCK_FIRST_INPUT_PREPARE\n  _SF_ABIC_SHOW\n"
    "[gcode_macro _SF_ABIC_SHOW]\ngcode:\n"
    '  {action_respond_info("action:prompt_begin A Better Input Calibration")}\n'
    '  {action_respond_info("action:prompt_text Confirm the printer and CFS are idle and the bed is clear. This moves and vibrates both axes and saves the measured shapers.")}\n'
    '  {action_respond_info("action:prompt_button Cancel|_SF_ABIC_CANCEL|secondary")}\n'
    '  {action_respond_info("action:prompt_button Start calibration|_SF_ABIC_START|primary")}\n'
    '  {action_respond_info("action:prompt_show")}\n'
    "[gcode_macro _SF_ABIC_CANCEL]\ngcode:\n"
    '  {action_respond_info("action:prompt_end")}\n'
    "[gcode_macro _SF_ABIC_START]\ngcode:\n"
    '  {action_respond_info("action:prompt_end")}\n'
    '  STOCK_FIRST_INPUT_CALIBRATE TOKEN={printer["stock_first_input_calibration"].nonce}\n'
    "# END STOCK-FIRST INPUT CALIBRATION v2\n"
)
V2_BLOCK = BLOCK
BLOCK = (V2_BLOCK.replace("INPUT CALIBRATION v2", "INPUT CALIBRATION v3")
         .replace('[gcode_macro _SF_ABIC_CANCEL]\ngcode:\n'
                  '  {action_respond_info("action:prompt_end")}\n',
                  '[gcode_macro _SF_ABIC_CANCEL]\ngcode:\n  STOCK_FIRST_INPUT_CANCEL\n'))
CURRENT_BLOCK = BLOCK

# Device-independent source identities from the previously reviewed native build.
# These are code fingerprints, never configuration or device identifiers.
NATIVE = {
    "extras/resonance_tester.py": "aafa0cb0aea7373d60748730ad382fffa6ce7411779c8efdd815a3830b3776f0",
    "extras/shaper_calibrate.py": "0dfc60dcb223dde03b3d821bf2afea7aee42d5d0885473d269bbf547c6a609ed",
    "extras/input_shaper.py": "3e9bf334ee7e8bd2fad8fb56010df9384232a4d2d95f2f96988ecbc2f94612be",
    "configfile.py": "cddc5c81125e599364c8ada6f8dc7cd57e0467c818478c6eabd1f220a3e15d06",
    "gcode.py": "fa0d037602a58d40d8694422ade76613961f2a1b6a71f61668b76a59c34680d5",
    "extras/gcode_macro.py": "e64919333374bfbcbc9c1b0e69d4ba3d7a8f146aba9eaa840fb688a4eeac5f0a",
}
def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def spectrum_record(measured, axes, result):
    """Copy the native normalized spectra before the native helper releases them."""
    spectra = {}
    for axis in axes:
        name, data = axis.get_name(), measured[axis]
        bins, powers = list(data.freq_bins), list(data.get_psd("all"))
        if not 3 <= len(bins) <= 8192 or len(bins) != len(powers):
            raise ValueError("Invalid native resonance spectrum dimensions.")
        pairs = [[float(f), float(p)] for f, p in zip(bins, powers)]
        if any(not math.isfinite(f) or not math.isfinite(p) or f < 0 or p < 0
               for f, p in pairs) or any(a[0] >= b[0] for a, b in zip(pairs, pairs[1:])):
            raise ValueError("Invalid native resonance spectrum.")
        spectra[name] = pairs
    return {"schema": 1, "values": values(result), "spectra": spectra}


def values(result, allowed=TYPES, allow_disabled=False):
    if not isinstance(result, dict) or set(result) != set(KEYS):
        raise ValueError("Both axes must have a shaper type and frequency.")
    out = {}
    for axis in ("x", "y"):
        kind, freq = result["shaper_type_" + axis], result["shaper_freq_" + axis]
        if not isinstance(kind, str) or kind not in allowed:
            raise ValueError("Unsupported shaper type.")
        if isinstance(freq, bool) or not isinstance(freq, (int, float)):
            raise ValueError("Invalid shaper frequency.")
        if not math.isfinite(freq) or not (0 if allow_disabled else 1) <= freq <= 200:
            raise ValueError("Shaper frequency is outside the supported range.")
        out["shaper_type_" + axis] = kind
        out["shaper_freq_" + axis] = float(freq)
    return out


def previous_values(result):
    return values(result, allow_disabled=True)


def split_config(text):
    if "\r" in text or "\x00" in text or text.count(HEADER) > 1:
        raise ValueError("Unsupported or damaged native configuration.")
    regular, marker, saved = text.partition(HEADER)
    if "#*# <" in regular or "\n#*# " in regular:
        raise ValueError("Unrecognized native autosave block.")
    if marker:
        for line in saved.splitlines():
            if line and line != "#*#" and not line.startswith("#*# "):
                raise ValueError("Malformed native autosave block.")
    return regular, marker, saved


def rewrite(text, result, allowed=TYPES):
    """Change only four fields in the native autosave block."""
    result = values(result, allowed, allow_disabled=True)
    regular, marker, saved = split_config(text)
    # Native SAVE_CONFIG comments out conflicting main-file fields. Never
    # rewrite includes; the caller checks their precedence separately.
    section = None
    regular_lines = regular.splitlines(keepends=True)
    seen_main = set()
    for index, line in enumerate(regular_lines):
        header = re.fullmatch(r"\[([^\[\]]+)\]\s*(?:[#;].*)?", line.rstrip("\n"))
        if header:
            section = header.group(1).lower()
        elif section == "input_shaper":
            field = re.match(r"([A-Za-z0-9_]+)\s*[:=]", line)
            if field and field.group(1).lower() in KEYS:
                key = field.group(1).lower()
                if key in seen_main:
                    raise ValueError("Duplicate main input shaper field.")
                seen_main.add(key)
                regular_lines[index] = "#" + line
    regular = "".join(regular_lines)
    if not marker:
        saved = ""
    lines = saved.splitlines(keepends=True)
    section = None
    start = end = None
    found = set()
    replacement = {}
    for index, line in enumerate(lines):
        payload = line.rstrip("\n")
        match = re.fullmatch(r"#\*# \[([^\[\]]+)\]\s*", payload)
        if match:
            if section == "input_shaper" and end is None:
                end = index
            section = match.group(1).lower()
            if section == "input_shaper":
                if start is not None:
                    raise ValueError("Duplicate input_shaper section.")
                start = index
            continue
        if section == "input_shaper" and payload.startswith("#*# "):
            field = re.fullmatch(r"(#\*# ([A-Za-z0-9_]+)\s*[:=]\s*)([^#;\s]+)(\s*(?:[#;].*)?)", payload)
            if field and field.group(2).lower() in KEYS:
                key = field.group(2).lower()
                if key in found:
                    raise ValueError("Duplicate input shaper field.")
                found.add(key)
                replacement[index] = field.group(1) + str(result[key]) + field.group(4) + "\n"
            elif re.match(r"#\*# (?:shaper_type_[xy]|shaper_freq_[xy])\b", payload, re.I):
                raise ValueError("Malformed input shaper field.")
    for index, line in replacement.items():
        lines[index] = line
    missing = [key for key in KEYS if key not in found]
    if start is None:
        if lines and not lines[-1].endswith("\n"):
            lines[-1] += "\n"
        lines += ["#*#\n", "#*# [input_shaper]\n"]
        end = len(lines)
    elif end is None:
        end = len(lines)
    if missing:
        if end and not lines[end - 1].endswith("\n"):
            lines[end - 1] += "\n"
        lines[end:end] = ["#*# {} = {}\n".format(key, result[key]) for key in missing]
    return regular + HEADER + "".join(lines)


def _stamp(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,
            info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def read_file(path, limit=LIMIT, private=False):
    if os.path.realpath(os.path.dirname(path)) != os.path.dirname(path):
        raise ValueError("A configuration path contains a symbolic link.")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_gid != 0 or
                info.st_nlink != 1 or info.st_mode & (0o077 if private else 0o022) or
                info.st_size > limit):
            raise ValueError("Unsafe file metadata.")
        data = stream.read(limit + 1)
        if len(data) > limit or _stamp(info) != _stamp(os.fstat(stream.fileno())):
            raise ValueError("A file changed while being read.")
    return data, info


def _sync(directory):
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _private_dir(path):
    if os.path.realpath(os.path.dirname(path)) != os.path.dirname(path):
        raise ValueError("Unsafe private directory.")
    try:
        os.mkdir(path, 0o700)
        _sync(os.path.dirname(path))
    except FileExistsError:
        pass
    info = os.lstat(path)
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_gid != 0 or
            stat.S_IMODE(info.st_mode) != 0o700):
        raise ValueError("Unsafe private directory.")


def _write_private(path, data):
    parent = os.path.dirname(path)
    if os.path.lexists(path):
        read_file(path, 8 * LIMIT, private=True)
    fd, tmp = tempfile.mkstemp(prefix=".abic-", dir=parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
        _sync(parent)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


@contextlib.contextmanager
def operation_lock(root=UDISK, *, allow_pending=False):
    path = os.path.join(root, ".stock-first-helper.lock")
    fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    try:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_gid != 0 or
                info.st_nlink != 1 or stat.S_IMODE(info.st_mode) != 0o600):
            raise ValueError("The Helper Script lock is unsafe.")
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError("Another Helper Script operation is running.") from None
        for name in (".stock-first-config-restore-transaction.json",
                     ".stock-first-core-update-transaction.json",
                     ".stock-first-feature-transaction.json",
                     ".stock-first-procd-transaction.json",
                     ".stock-first-moonraker-restore/active.json"):
            if os.path.lexists(os.path.join(root, name)):
                raise ValueError("Another Helper Script transaction needs recovery.")
        if not allow_pending and (pending(root) or advanced_pending(root)):
            raise ValueError("The input calibration transaction needs independent recovery.")
        yield
    finally:
        os.close(fd)


def _exchange(left, right):
    libc = ctypes.CDLL(None, use_errno=True)
    a, b = os.fsencode(left), os.fsencode(right)
    if hasattr(libc, "renameat2"):
        result = libc.renameat2(-100, a, -100, b, 2)
    else:
        number = {"armv7l": 382, "armv8l": 382, "aarch64": 276,
                  "x86_64": 316, "i686": 353}.get(platform.machine())
        if number is None:
            raise ValueError("Atomic file exchange is unavailable.")
        result = libc.syscall(number, -100, a, -100, b, 2)
    if result:
        raise OSError(ctypes.get_errno(), "Atomic file exchange failed")


def _metadata(info, path):
    if not all(hasattr(os, x) for x in ("listxattr", "getxattr", "setxattr")):
        raise ValueError("File attributes cannot be preserved.")
    attrs = {key: base64.b64encode(os.getxattr(path, key)).decode("ascii")
             for key in os.listxattr(path)}
    return {"uid": info.st_uid, "gid": info.st_gid, "mode": stat.S_IMODE(info.st_mode),
            "attrs": attrs}


def _stage(path, data, meta, temporary):
    fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(data)
        stream.flush()
        os.fchown(stream.fileno(), meta["uid"], meta["gid"])
        os.fchmod(stream.fileno(), meta["mode"])
        for name, value in meta["attrs"].items():
            os.setxattr(temporary, name, base64.b64decode(value, validate=True))
        os.fsync(stream.fileno())
    _sync(os.path.dirname(path))


def _replace_config(path, before, after, meta, temporary):
    """Exchange only an unchanged file, retaining the displaced inode for rollback."""
    live, info = read_file(path)
    if live != before or _metadata(info, path) != meta:
        raise ValueError("Native configuration changed before publication.")
    _stage(path, after, meta, temporary)
    current, current_info = read_file(path)
    if current != before or _stamp(current_info) != _stamp(info):
        raise ValueError("Native configuration changed during publication.")
    _exchange(path, temporary)
    _sync(os.path.dirname(path))
    displaced, _ = read_file(temporary)
    if displaced != before:
        if read_file(path)[0] == after:
            _exchange(path, temporary)
            _sync(os.path.dirname(path))
        raise ValueError("A concurrent native configuration write was detected.")
    if read_file(path)[0] != after:
        raise ValueError("Native configuration publication did not verify.")
    os.unlink(temporary)
    _sync(os.path.dirname(path))


def _register_block(text, block):
    regular, marker, saved = split_config(text)
    if "STOCK-FIRST INPUT CALIBRATION" in text or re.search(
            r"(?im)^\s*\[(?:stock_first_input_calibration|gcode_macro (?:A_BETTER_INPUT_CALIBRATION|_SF_ABIC_[^\]]+))\]",
            regular):
        raise ValueError("A native or unknown calibration registration already exists.")
    return regular + block + marker + saved


def register_block(text):
    return _register_block(text, CURRENT_BLOCK)


def unregister_block(text):
    regular, marker, saved = split_config(text)
    matches = [block for block in (CURRENT_BLOCK, V2_BLOCK, LEGACY_BLOCK) if regular.count(block)]
    if len(matches) != 1 or regular.count(matches[0]) != 1:
        raise ValueError("The exact registered calibration block is missing or changed.")
    return regular.replace(matches[0], "", 1) + marker + saved


def pending(root=UDISK):
    state = os.path.join(root, ".stock-first-input-calibration")
    if os.path.lexists(os.path.join(state, "save-transaction.json")):
        return True
    receipt = os.path.join(state, "registration.json")
    if not os.path.lexists(receipt):
        return False
    try:
        raw, _ = read_file(receipt, 8 * LIMIT, private=True)
        return json.loads(raw).get("state") != "installed"
    except (OSError, ValueError, TypeError):
        return True


def inspect_registered(root, registry):
    """Bind the native exception to the exact registered Helper Script payload."""
    reg = Registration()
    evidence = reg.inspect()
    feature = registry["features"].get("input-shapers")
    if evidence is None:
        return None
    # The retained checker reads BLOCK after this call. Report only the exact
    # block validated by the receipt, including an older registration.
    global BLOCK
    BLOCK = evidence["block"] or CURRENT_BLOCK
    direct = sys.modules.get("stock_first_direct_loader")
    if direct and root == direct.APP:
        # inspect() verifies the exact registration and its retained source.
        if evidence["state"] != "installed":
            raise ValueError("The native calibration registration needs recovery.")
        return evidence
    if not feature or feature.get("transaction_state") != "disabled":
        raise ValueError("Calibration registration has no verified owner.")
    entries = [e for e in feature["owned_paths"]
               if e["path"] == "features/input-shapers/calibration.py"]
    path = os.path.join(root, "features", "input-shapers", "calibration.py")
    source, info = read_file(path, private=True)
    if (len(entries) != 1 or entries[0]["sha256"] != digest(source) or
            entries[0]["mode"] != stat.S_IMODE(info.st_mode) or
            evidence["source_sha256"] != digest(source)):
        raise ValueError("Calibration registration differs from its owned payload.")
    return evidence


def advanced_pending(root=UDISK):
    for kind in ADVANCED:
        state = os.path.join(root, ".stock-first-" + kind)
        receipt = os.path.join(state, "registration.json")
        if os.path.lexists(receipt):
            try:
                raw, _ = read_file(receipt, 8 * LIMIT, private=True)
                if json.loads(raw).get("state") != "installed":
                    return True
            except (OSError, ValueError, TypeError):
                return True
        elif os.path.lexists(os.path.join(state, "package")):
            return True
    return False


def inspect_advanced_registered(root, registry):
    found = []
    for kind in ADVANCED:
        reg = AdvancedRegistration(kind)
        evidence = reg.inspect()
        if evidence is None:
            continue
        if evidence["state"] != "installed":
            raise ValueError("An advanced macro registration needs recovery.")
        # Direct Git owns the coordinator source. Each registration retains its
        # exact verified source for its entire lifetime, including after a
        # newer Git revision is selected. No checkout files are copied into
        # the legacy feature registry.
        direct = sys.modules.get("stock_first_direct_loader")
        if direct and root == direct.APP:
            found.append({"kind": kind, "module": reg.module, "block": evidence["block"]})
            continue
        feature = registry["features"].get("advanced-macros")
        entries = [e for e in (feature or {}).get("owned_paths", [])
                   if e["path"] == "features/advanced-macros/coordinator.py"]
        source, info = read_file(os.path.join(root, "features", "advanced-macros", "coordinator.py"), private=True)
        if (not feature or feature.get("transaction_state") != "disabled" or len(entries) != 1 or
                entries[0]["sha256"] != digest(source) or entries[0]["mode"] != stat.S_IMODE(info.st_mode) or
                evidence["source_sha256"] != digest(source)):
            raise ValueError("Advanced macro registration has no verified owner.")
        found.append({"kind": kind, "module": reg.module, "block": evidence["block"]})
    return found


class Registration:
    """Exact, reversible native registration. A reload is always a separate action."""
    block = CURRENT_BLOCK
    register = staticmethod(register_block)
    unregister = staticmethod(unregister_block)
    def __init__(self, config=CONFIG, state=STATE, module=MODULE_LINK):
        self.config, self.state, self.module = config, state, module
        self.package = os.path.join(state, "package")
        self.source = os.path.join(self.package, "__init__.py")
        self.receipt = os.path.join(state, "registration.json")
        self.reload_marker = os.path.join(state, "reload-required.json")

    def _temp(self, ident):
        if not re.fullmatch(r"[0-9a-f]{32}", ident):
            raise ValueError("Invalid registration identity.")
        return self.config + ".stock-first-register-" + ident + ".tmp"

    def recovery_path(self, sha):
        if not re.fullmatch(r"[0-9a-f]{64}", sha):
            raise ValueError("Invalid calibration recovery identity.")
        return os.path.join(self.state, "recovery-" + sha + ".py")

    def verify_recovery(self, sha):
        raw, _ = read_file(self.recovery_path(sha), private=True)
        if digest(raw) != sha:
            raise ValueError("Independent calibration recovery differs from its receipt.")

    def require_reload(self, enabled):
        _write_private(self.reload_marker, encode({"schema": 1, "enabled": enabled}))

    def reload_needed(self):
        if not os.path.lexists(self.reload_marker):
            return None
        raw, _ = read_file(self.reload_marker, 8192, private=True)
        record = json.loads(raw)
        if set(record) != {"schema", "enabled"} or record["schema"] != 1 or type(record["enabled"]) is not bool:
            raise ValueError("Invalid native reload record.")
        return record["enabled"]

    def _load(self):
        raw, _ = read_file(self.receipt, 8 * LIMIT, private=True)
        r = json.loads(raw)
        if (set(r) != {"schema", "id", "state", "source_sha256", "before", "after", "metadata",
                       "original_sha256", "original_times_ns"} or
                r["schema"] != 1 or r["state"] not in ("prepared", "installed", "removing") or
                not re.fullmatch(r"[0-9a-f]{64}", r["source_sha256"]) or
                not re.fullmatch(r"[0-9a-f]{64}", r["original_sha256"]) or
                not isinstance(r["original_times_ns"], list) or len(r["original_times_ns"]) != 2 or
                any(type(t) is not int or t < 0 for t in r["original_times_ns"])):
            raise ValueError("Invalid calibration registration receipt.")
        self._temp(r["id"])
        before = base64.b64decode(r["before"], validate=True).decode()
        after = base64.b64decode(r["after"], validate=True).decode()
        if r["state"] == "removing":
            expected = (self.unregister(before),)
        else:
            expected = (self.register(before),)
            if type(self) is Registration:
                expected += (_register_block(before, V2_BLOCK), _register_block(before, LEGACY_BLOCK))
        if (len(before.encode()) > LIMIT or after not in expected or
                (r["state"] != "removing" and digest(before.encode()) != r["original_sha256"])):
            raise ValueError("Registration receipt does not describe the exact approved change.")
        return r, before.encode(), after.encode()

    def plan(self, source):
        if self.reload_needed() is not None:
            raise ValueError("Verify the pending native reload before registering again.")
        if os.path.lexists(self.receipt) or os.path.lexists(self.module) or os.path.lexists(self.package):
            raise ValueError("A calibration resource or transaction already exists.")
        before, _ = read_file(self.config)
        # Inspect native includes as well as the main file for conflicting names.
        files = config_snapshot(None, self.config)["files"]
        for path in files:
            raw, _ = read_file(path)
            if re.search(rb"(?im)^\s*\[(?:stock_first_input_calibration|gcode_macro (?:A_BETTER_INPUT_CALIBRATION|_SF_ABIC_[^\]]+))\]", raw):
                raise ValueError("A native or unknown calibration macro already exists.")
        after = register_block(before.decode()).encode()
        return {"config": self.config, "module": self.module, "package": self.package,
                "before_sha256": digest(before), "after_sha256": digest(after),
                    "source_sha256": digest(source), "diff": BLOCK}

    def _package_files(self, expected):
        _private_dir(self.package)
        names = set(os.listdir(self.package))
        if not names.issubset({"__init__.py", "__pycache__"}) or "__init__.py" not in names:
            raise ValueError("Unexpected calibration package contents.")
        source, _ = read_file(self.source, private=True)
        if digest(source) != expected:
            raise ValueError("Calibration package source changed.")
        cache = os.path.join(self.package, "__pycache__")
        cached = []
        if "__pycache__" in names:
            info = os.lstat(cache)
            if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_gid != 0 or
                    info.st_mode & 0o022):
                raise ValueError("Unsafe calibration bytecode directory.")
            tag = sys.implementation.cache_tag
            expected_name = "__init__." + tag + (".opt-" + str(sys.flags.optimize)
                               if sys.flags.optimize else "") + ".pyc"
            for name in os.listdir(cache):
                if name != expected_name:
                    raise ValueError("Unrecognized calibration bytecode.")
                path = os.path.join(cache, name)
                raw, _ = read_file(path)
                code_path = os.path.join(self.module, "__init__.py")
                if (len(raw) < 16 or raw[:4] != importlib.util.MAGIC_NUMBER or
                        raw[4:8] != b"\0\0\0\0" or
                        marshal.loads(raw[16:]) != compile(source, code_path, "exec", dont_inherit=True)):
                    raise ValueError("Calibration bytecode does not match the owned source.")
                cached.append(path)
        return source, cached

    def inspect(self):
        if not os.path.lexists(self.receipt):
            if os.path.lexists(self.module) or os.path.lexists(self.package):
                raise ValueError("Unregistered calibration resources exist.")
            return None
        r, before, after = self._load()
        self.verify_recovery(r["source_sha256"])
        if os.path.lexists(self.package):
            self._package_files(r["source_sha256"])
        linked = os.path.lexists(self.module)
        if linked:
            info = os.lstat(self.module)
            if (not stat.S_ISLNK(info.st_mode) or info.st_uid != 0 or info.st_gid != 0 or
                    info.st_nlink != 1 or os.readlink(self.module) != self.package):
                raise ValueError("The calibration module link changed.")
        live, info = read_file(self.config)
        if _metadata(info, self.config) != r["metadata"]:
            raise ValueError("Native configuration metadata changed.")
        if r["state"] == "installed":
            self.unregister(live.decode())
            if not linked or not os.path.isdir(self.package):
                raise ValueError("The registered calibration module is missing.")
        elif live not in (before, after):
            raise ValueError("The pending calibration registration has changed.")
        block = self.block
        if type(self) is Registration and r["state"] == "installed":
            for candidate in (V2_BLOCK, LEGACY_BLOCK):
                if after == _register_block(before.decode(), candidate).encode():
                    block = candidate
                    break
        return {"state": r["state"], "linked": linked, "source_sha256": r["source_sha256"],
                "block": block if r["state"] == "installed" else None}

    def install(self, source, approved_plan):
        if self.plan(source) != approved_plan:
            raise ValueError("The approved native registration plan changed.")
        _private_dir(self.state)
        recovery = self.recovery_path(digest(source))
        if os.path.lexists(recovery):
            self.verify_recovery(digest(source))
        else:
            _write_private(recovery, source)
        before, info = read_file(self.config)
        after = self.register(before.decode()).encode()
        if digest(before) != approved_plan["before_sha256"] or digest(after) != approved_plan["after_sha256"]:
            raise ValueError("The approved configuration changed.")
        r = {"schema": 1, "id": secrets.token_hex(16), "state": "prepared",
             "source_sha256": digest(source), "before": base64.b64encode(before).decode(),
             "after": base64.b64encode(after).decode(), "metadata": _metadata(info, self.config),
             "original_sha256": digest(before), "original_times_ns": [info.st_atime_ns, info.st_mtime_ns]}
        _write_private(self.receipt, encode(r))
        self.require_reload(True)
        _private_dir(self.package)
        _write_private(self.source, source)
        os.symlink(self.package, self.module)
        _sync(os.path.dirname(self.module))
        _replace_config(self.config, before, after, r["metadata"], self._temp(r["id"]))
        r["state"] = "installed"
        _write_private(self.receipt, encode(r))
        return self.inspect()

    def remove(self):
        evidence = self.inspect()
        if not evidence or evidence["state"] != "installed":
            raise ValueError("No verified installed calibration registration.")
        r, _, _ = self._load()
        before, info = read_file(self.config)
        after = self.unregister(before.decode()).encode()
        r.update(state="removing", id=secrets.token_hex(16), before=base64.b64encode(before).decode(),
                 after=base64.b64encode(after).decode(), metadata=_metadata(info, self.config))
        _write_private(self.receipt, encode(r))
        self.require_reload(False)
        self.recover()

    def recover(self):
        """Undo an interrupted install or finish an explicitly started removal."""
        r, before, after = self._load()
        self.verify_recovery(r["source_sha256"])
        if r["state"] == "installed":
            return self.inspect()
        live, info = read_file(self.config)
        if _metadata(info, self.config) != r["metadata"] or live not in (before, after):
            raise ValueError("Configuration changed; retain the registration journal.")
        temp = self._temp(r["id"])
        if os.path.lexists(temp):
            staged, _ = read_file(temp)
            if staged not in (before, after) and not after.startswith(staged):
                raise ValueError("Unknown registration staging file.")
            os.unlink(temp)
            _sync(os.path.dirname(temp))
        desired = before if r["state"] == "prepared" else after
        self.require_reload(False)
        if live != desired:
            _replace_config(self.config, live, desired, r["metadata"], temp)
        # Restore the original timestamps only when no other configuration changed.
        if digest(desired) == r["original_sha256"]:
            live, info = read_file(self.config)
            fd = os.open(self.config, os.O_RDONLY | os.O_NOFOLLOW)
            try:
                if live != desired or _stamp(os.fstat(fd)) != _stamp(info):
                    raise ValueError("Native configuration changed during timestamp restoration.")
                os.utime(fd, ns=tuple(r["original_times_ns"]))
                os.fsync(fd)
            finally:
                os.close(fd)
        if os.path.lexists(self.module):
            info = os.lstat(self.module)
            if not stat.S_ISLNK(info.st_mode) or os.readlink(self.module) != self.package:
                raise ValueError("Unknown calibration module link.")
            os.unlink(self.module)
            _sync(os.path.dirname(self.module))
        if os.path.lexists(self.package):
            if not os.listdir(self.package) and r["state"] == "prepared":
                os.rmdir(self.package)
                _sync(self.state)
                os.unlink(self.receipt)
                _sync(self.state)
                os.unlink(self.recovery_path(r["source_sha256"]))
                _sync(self.state)
                return None
            _, caches = self._package_files(r["source_sha256"])
            for path in caches:
                os.unlink(path)
            cache = os.path.join(self.package, "__pycache__")
            if os.path.isdir(cache):
                os.rmdir(cache)
            os.unlink(self.source)
            os.rmdir(self.package)
            _sync(self.state)
        os.unlink(self.receipt)
        _sync(self.state)
        os.unlink(self.recovery_path(r["source_sha256"]))
        _sync(self.state)
        return None


class Store:
    """Journal only exact four-key transformations. Paths never come from a journal."""
    def __init__(self, config=CONFIG, state=STATE):
        self.config, self.state = config, state
        self.journal = os.path.join(state, "save-transaction.json")

    def _init(self):
        _private_dir(self.state)
        _private_dir(os.path.join(self.state, "history"))

    def _temporary(self, ident):
        if not re.fullmatch(r"[0-9a-f]{32}", ident):
            raise ValueError("Invalid calibration transaction identity.")
        return self.config + ".stock-first-abic-" + ident + ".tmp"

    def _load(self):
        raw, _ = read_file(self.journal, 8 * LIMIT, private=True)
        entry = json.loads(raw)
        if set(entry) != {"schema", "id", "state", "before", "after", "values", "metadata", "previous"}:
            raise ValueError("Invalid calibration journal.")
        if entry["schema"] != 1 or entry["state"] not in ("prepared", "committed"):
            raise ValueError("Invalid calibration journal state.")
        self._temporary(entry["id"])
        previous_values(entry["previous"])
        before = base64.b64decode(entry["before"], validate=True).decode("utf-8")
        after = base64.b64decode(entry["after"], validate=True).decode("utf-8")
        if (len(before.encode()) > LIMIT or len(after.encode()) > LIMIT or
                rewrite(before, entry["values"]) != after):
            raise ValueError("Journal is not an exact scoped calibration change.")
        meta = entry["metadata"]
        if (set(meta) != {"uid", "gid", "mode", "attrs"} or meta["uid"] != 0 or
                meta["gid"] != 0 or type(meta["mode"]) is not int or
                meta["mode"] & ~0o777 or not isinstance(meta["attrs"], dict)):
            raise ValueError("Invalid calibration journal metadata.")
        return entry, before.encode(), after.encode()

    def _remove_journal(self):
        os.unlink(self.journal)
        _sync(self.state)

    def begin(self, result, expected, previous):
        self._init()
        if os.path.lexists(self.journal):
            raise ValueError("Recover the pending calibration save first.")
        before, info = read_file(self.config)
        if digest(before) != expected:
            raise ValueError("Printer configuration changed during calibration.")
        after = rewrite(before.decode(), result).encode()
        if len(after) > LIMIT:
            raise ValueError("Configuration exceeds the supported size.")
        entry = {"schema": 1, "id": secrets.token_hex(16), "state": "prepared",
                 "before": base64.b64encode(before).decode(),
                 "after": base64.b64encode(after).decode(), "values": previous_values(result),
                 "metadata": _metadata(info, self.config), "previous": previous_values(previous)}
        _write_private(self.journal, encode(entry))
        temp = self._temporary(entry["id"])
        _stage(self.config, after, entry["metadata"], temp)
        current, current_info = read_file(self.config)
        if _stamp(info) != _stamp(current_info) or current != before:
            raise ValueError("Configuration changed before publication.")
        _exchange(self.config, temp)
        _sync(os.path.dirname(self.config))
        displaced, _ = read_file(temp)
        if displaced != before:
            # Preserve the external writer's file by exchanging back only if ours is still present.
            live, _ = read_file(self.config)
            if live == after:
                _exchange(self.config, temp)
                _sync(os.path.dirname(self.config))
            raise ValueError("A concurrent configuration write was detected.")
        live, live_info = read_file(self.config)
        if live != after or _metadata(live_info, self.config) != entry["metadata"]:
            raise ValueError("Published calibration could not be verified.")
        return entry["id"]

    def commit(self):
        entry, before, after = self._load()
        live, _ = read_file(self.config)
        if live != after or entry["state"] != "prepared":
            raise ValueError("Calibration changed before commit.")
        entry["state"] = "committed"
        _write_private(self.journal, encode(entry))
        _write_private(os.path.join(self.state, "history", entry["id"] + ".json"),
                       encode({"schema": 1, "id": entry["id"], "time": int(time.time()),
                               "previous": entry["previous"],
                               "values": entry["values"]}))
        self.recover()

    def recover(self):
        """Recover disk only. Runtime state must be verified separately."""
        if not os.path.lexists(self.journal):
            return "no transaction"
        entry, before, after = self._load()
        temp = self._temporary(entry["id"])
        live, info = read_file(self.config)
        if _metadata(info, self.config) != entry["metadata"]:
            raise ValueError("Configuration metadata changed; retain the journal.")
        staged = None
        if os.path.lexists(temp):
            staged, _ = read_file(temp)
            if staged not in (before, after) and not (
                    entry["state"] == "prepared" and live == before and after.startswith(staged)):
                raise ValueError("Unrecognized calibration staging file.")
        if entry["state"] == "committed":
            if live != after:
                raise ValueError("Committed calibration changed; retain the journal.")
            # A crash can occur before the history record is written.
            history = os.path.join(self.state, "history", entry["id"] + ".json")
            if not os.path.lexists(history):
                _write_private(history, encode({"schema": 1, "id": entry["id"],
                    "time": int(time.time()), "previous": entry["previous"],
                    "values": entry["values"]}))
        elif live == after:
            if staged != before:
                raise ValueError("Rollback snapshot is missing; retain the journal.")
            _exchange(self.config, temp)
            _sync(os.path.dirname(self.config))
            if read_file(self.config)[0] != before:
                raise ValueError("Calibration rollback could not be verified.")
        elif live != before:
            raise ValueError("Configuration changed outside the transaction; retain the journal.")
        if os.path.lexists(temp):
            remaining, _ = read_file(temp)
            if remaining not in (before, after) and not (
                    entry["state"] == "prepared" and live == before and after.startswith(remaining)):
                raise ValueError("Unrecognized calibration staging file.")
            os.unlink(temp)
            _sync(os.path.dirname(temp))
        self._remove_journal()
        return "committed" if entry["state"] == "committed" else "rolled back"


def _saved_values(text):
    _, marker, saved = split_config(text)
    if not marker:
        return {}
    parser = configparser.RawConfigParser(strict=True)
    data = "\n".join(line[4:] if line.startswith("#*# ") else ""
                     for line in saved.splitlines())
    parser.read_string(data)
    if not parser.has_section("input_shaper"):
        return {}
    return {key: parser.get("input_shaper", key) for key in KEYS
            if parser.has_option("input_shaper", key)}


def _native_file(root, relative):
    raw, _ = read_file(os.path.join(root, relative))
    if digest(raw) != NATIVE[relative]:
        raise ValueError("Native calibration source does not match the reviewed build.")
    return raw


def _autosave(cfg):
    parser = cfg.autosave.fileconfig
    return {section: dict(parser.items(section, raw=True)) for section in parser.sections()}


def set_autosave(cfg, result):
    parser = cfg.autosave.fileconfig
    if not parser.has_section("input_shaper"):
        parser.add_section("input_shaper")
    for key, value in previous_values(result).items():
        parser.set("input_shaper", key, str(value))


def restore_autosave(cfg, snapshot):
    parser = cfg.autosave.fileconfig
    if parser.has_section("input_shaper"):
        for key in KEYS:
            parser.remove_option("input_shaper", key)
    previous = snapshot.get("input_shaper", {})
    if previous:
        if not parser.has_section("input_shaper"):
            parser.add_section("input_shaper")
        for key in KEYS:
            if key in previous:
                parser.set("input_shaper", key, previous[key])
    elif parser.has_section("input_shaper") and not parser.items("input_shaper", raw=True):
        parser.remove_section("input_shaper")


def config_snapshot(cfg, main):
    """Track every native include and its expansion throughout measurement."""
    root = os.path.dirname(main)
    files = {}
    def visit(path):
        if (not os.path.isabs(path) or os.path.commonpath((root, path)) != root or
                os.path.normpath(path) != path or os.path.realpath(path) != path):
            raise ValueError("An included configuration is outside the verified directory.")
        if path in files:
            raise ValueError("Duplicate or recursive configuration include.")
        if len(files) >= 128:
            raise ValueError("Too many native configuration includes.")
        raw, info = read_file(path)
        files[path] = (_stamp(info), digest(raw))
        regular, _, _ = split_config(raw.decode()) if path == main else (raw.decode(), "", "")
        section = None
        for line in regular.splitlines():
            match = configparser.RawConfigParser.SECTCRE.match(line.split("#", 1)[0])
            if match:
                section = match.group("header").lower()
                if section.startswith("include "):
                    spec = match.group("header")[8:].strip()
                    if os.path.isabs(spec) or ".." in spec.split("/"):
                        raise ValueError("An include has an unsafe path.")
                    pattern = os.path.join(os.path.dirname(path), spec)
                    matches = sorted(glob.glob(pattern))
                    if not matches and not glob.has_magic(pattern):
                        raise ValueError("A native include is missing.")
                    for child in matches:
                        visit(child)
                    section = None
            elif section == "input_shaper" and path != main:
                field = re.match(r"\s*([A-Za-z0-9_]+)\s*[:=]", line)
                if field and field.group(1).lower() in KEYS:
                    raise ValueError("Input shaper settings in an include cannot be rewritten safely.")
    visit(main)
    return {"files": files, "autosave": _autosave(cfg) if cfg is not None else {}}


def validate_precedence(cfg, path, result):
    raw, _ = read_file(path)
    candidate = rewrite(raw.decode(), result)
    regular, autosave = cfg._find_autosave_data(candidate)
    normal = cfg._build_config_wrapper(regular, path).fileconfig
    if any(normal.has_option("input_shaper", key) for key in KEYS):
        raise ValueError("A native include overrides the proposed input shaper settings.")
    saved = cfg._strip_duplicates(autosave, cfg._build_config_wrapper(regular, path))
    parsed = cfg._build_config_wrapper(saved, path).fileconfig
    if not parsed.has_section("input_shaper"):
        raise ValueError("Native autosave cannot read the proposed settings.")
    for key, value in result.items():
        if parsed.get("input_shaper", key) != str(value):
            raise ValueError("Native autosave precedence differs from the proposed settings.")


def runtime_values(shaper):
    result = {}
    for item in shaper.get_shapers():
        axis = item.axis
        if axis not in ("x", "y") or "shaper_type_" + axis in result:
            raise ValueError("Unexpected native shaper axes.")
        result["shaper_type_" + axis] = item.params.shaper_type
        result["shaper_freq_" + axis] = item.params.shaper_freq
    return previous_values(result)


def apply_runtime(gcode, result):
    result = previous_values(result)
    command = "SET_INPUT_SHAPER " + " ".join(
        key.upper() + "=" + str(result[key]) for key in KEYS)
    gcode.run_script_from_command(command)


def _code_matches(function, source, class_name, function_name):
    """Compare loaded code to the pinned source, including nested constants."""
    compiled = compile(source, function.__code__.co_filename, "exec", dont_inherit=True)
    cls = next((c for c in compiled.co_consts if inspect.iscode(c) and c.co_name == class_name), None)
    method = next((c for c in cls.co_consts if inspect.iscode(c) and c.co_name == function_name), None) if cls else None
    return method is not None and function.__code__ == method


def _firmware():
    for path in ("/usr/sbin/fw_printenv", "/sbin/fw_printenv",
                 "/usr/bin/fw_printenv", "/bin/fw_printenv"):
        if not os.path.exists(path):
            continue
        info = os.stat(path)
        if info.st_uid != 0 or info.st_gid != 0 or info.st_mode & 0o022:
            raise ValueError("The native firmware reader is unsafe.")
        result = subprocess.run([path, "-n", "version"], check=True, timeout=3,
                                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL)
        return result.stdout[:128].decode("ascii").strip()
    raise ValueError("The native firmware identity is unavailable.")


def check_native_registration():
    if _firmware() != "1.1.8.0":
        raise ValueError("This calibration is only reviewed for firmware 1.1.8.0.")
    for relative in NATIVE:
        _native_file("/usr/share/klipper/klippy", relative)


def reload_native():
    """Request one explicitly authorized native reload. Never replay on ambiguity."""
    _read_only_idle()
    request = {"id": 74322, "method": "gcode/script", "params": {"script": "RESTART"}}
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
        client.settimeout(3)
        client.connect("/tmp/klippy_uds")
        client.sendall(encode(request) + b"\x03")
        data = bytearray()
        while len(data) < 65536:
            part = client.recv(4096)
            if not part:
                break
            data.extend(part)
            while b"\x03" in data:
                frame, _, rest = data.partition(b"\x03")
                data = bytearray(rest)
                reply = json.loads(frame)
                if reply.get("id") == request["id"]:
                    if "error" in reply:
                        raise ValueError("Native reload returned an error; do not retry automatically.")
                    return
    raise ValueError("Native reload outcome is unknown; inspect native readiness before any retry.")


def native_registration_active(plugin_name="stock_first_input_calibration",
                               macro_name="A_BETTER_INPUT_CALIBRATION"):
    request = {"id": 74323, "method": "objects/list"}
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
        client.settimeout(2)
        client.connect("/tmp/klippy_uds")
        client.sendall(encode(request) + b"\x03")
        data = bytearray()
        while len(data) < 262144:
            part = client.recv(4096)
            if not part:
                break
            data.extend(part)
            while b"\x03" in data:
                frame, _, rest = data.partition(b"\x03")
                data = bytearray(rest)
                reply = json.loads(frame)
                if reply.get("id") != request["id"]:
                    continue
                objects = reply.get("result", {}).get("objects")
                if not isinstance(objects, list):
                    raise ValueError("Native calibration registration is unknown.")
                plugin = plugin_name in objects
                macro = "gcode_macro " + macro_name in objects
                if plugin != macro:
                    raise ValueError("Native calibration registration is inconsistent.")
                return plugin
    raise ValueError("Native calibration registration is unknown.")


def check_native_mesh():
    if not os.statvfs("/rom").f_flag & os.ST_RDONLY:
        raise ValueError("The native bed mesh ROM reference is not read-only.")
    relative = "extras/bed_mesh.py"
    live, _ = read_file(os.path.join("/usr/share/klipper/klippy", relative))
    stock, _ = read_file(os.path.join("/rom/usr/share/klipper/klippy", relative))
    if (live != stock or b"class ProfileManager" not in stock or
            b"def get_profiles(" not in stock or b"'mesh_params'" not in stock):
        raise ValueError("The installed native bed mesh implementation is unsupported.")
    request = {"id": 74324, "method": "objects/query",
               "params": {"objects": {"bed_mesh": ["profiles"]}}}
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
        client.settimeout(2)
        client.connect("/tmp/klippy_uds")
        client.sendall(encode(request) + b"\x03")
        data = bytearray()
        while len(data) < 1024 * 1024:
            part = client.recv(4096)
            if not part:
                break
            data.extend(part)
            while b"\x03" in data:
                frame, _, rest = data.partition(b"\x03")
                data = bytearray(rest)
                reply = json.loads(frame)
                if reply.get("id") != request["id"]:
                    continue
                profiles = reply.get("result", {}).get("status", {}).get("bed_mesh", {}).get("profiles")
                if not isinstance(profiles, dict):
                    raise ValueError("The installed native bed mesh does not expose saved profiles.")
                for profile in profiles.values():
                    if not isinstance(profile, dict) or set(profile) != {"points", "mesh_params"}:
                        raise ValueError("The installed native mesh profile format is unsupported.")
                return
    raise ValueError("The installed native mesh status could not be verified.")


def _klippy_read(method):
    if method not in ("gcode/help", "objects/list"):
        raise ValueError("Unsupported native read-only request.")
    request = {"id": 74325, "method": method}
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
        client.settimeout(2)
        client.connect("/tmp/klippy_uds")
        client.sendall(encode(request) + b"\x03")
        data = bytearray()
        while len(data) < 1024 * 1024:
            part = client.recv(4096)
            if not part:
                break
            data.extend(part)
            while b"\x03" in data:
                frame, _, rest = data.partition(b"\x03")
                data = bytearray(rest)
                reply = json.loads(frame)
                if reply.get("id") != request["id"]:
                    continue
                if "error" in reply or not isinstance(reply.get("result"), dict):
                    raise ValueError("The native command information is unavailable.")
                return reply["result"]
    raise ValueError("The native command information could not be verified.")


def check_native_macro_names(kind):
    plugin, macro, command = ADVANCED[kind]
    # Klipper's help contains described commands, including all configured
    # gcode_macro aliases on this reviewed build. It is not a full command list.
    help_entries = _klippy_read("gcode/help")
    objects = _klippy_read("objects/list").get("objects")
    if not help_entries or not isinstance(objects, list) or not all(isinstance(v, str) for v in objects):
        raise ValueError("Native macro information is unavailable.")
    names = {name.upper() for name in help_entries}
    objects = {name.lower() for name in objects}
    if (macro.upper() in names or command.upper() in names or
            "gcode_macro " + macro.lower() in objects or plugin.lower() in objects):
        raise ValueError("A native or unknown macro or command conflicts with this registration.")


def restore_native(ident):
    if not re.fullmatch(r"[0-9a-f]{32}", ident):
        raise ValueError("Invalid calibration history selection.")
    _read_only_idle()
    request = {"id": 74324, "method": "gcode/script",
               "params": {"script": "STOCK_FIRST_INPUT_RESTORE ID=" + ident}}
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
        client.settimeout(5)
        client.connect("/tmp/klippy_uds")
        client.sendall(encode(request) + b"\x03")
        data = bytearray()
        while len(data) < 65536:
            part = client.recv(4096)
            if not part:
                break
            data.extend(part)
            while b"\x03" in data:
                frame, _, rest = data.partition(b"\x03")
                data = bytearray(rest)
                reply = json.loads(frame)
                if reply.get("id") == request["id"]:
                    if "error" in reply:
                        raise ValueError("Native calibration restoration failed: " + str(reply["error"]))
                    return
    raise ValueError("Restoration outcome is unknown. Check the history and native state before retrying.")


class TestArguments:
    """Only native test parameters are exposed. No caller-supplied motion values."""
    def __init__(self, gcmd, start, end, rate):
        self.gcmd = gcmd
        self.options = {"FREQ_START": start, "FREQ_END": end, "HZ_PER_SEC": rate}

    def get_float(self, key, *args, **kwargs):
        if key not in self.options:
            raise ValueError("Unexpected native test parameter.")
        return self.options[key]

    def get_int(self, key, *args, **kwargs):
        if key != "INPUT_SHAPING":
            raise ValueError("Unexpected native test parameter.")
        return 0

    def respond_info(self, message):
        self.gcmd.respond_info(message)

    def error(self, message):
        return self.gcmd.error(message)


class BoundedToolhead:
    """Expose only the native operations needed by the resonance test."""
    def __init__(self, toolhead, limits):
        self.toolhead, self.limits = toolhead, limits

    def get_position(self):
        return self.toolhead.get_position()

    def get_status(self, eventtime):
        return self.toolhead.get_status(eventtime)

    def wait_moves(self):
        return self.toolhead.wait_moves()

    def dwell(self, seconds):
        if not 0 <= seconds <= 1:
            raise ValueError("Unexpected resonance dwell.")
        return self.toolhead.dwell(seconds)

    def _move(self, method, point, speed):
        current = self.get_position()
        if (len(point) not in (3, 4) or not math.isfinite(speed) or
                not 0 < speed <= self.limits["max_velocity"]):
            raise ValueError("Unexpected resonance move.")
        target = list(point) + list(current[len(point):])
        if (any(not math.isfinite(float(v)) for v in target) or
                target[2:] != list(current[2:])):
            raise ValueError("Calibration may move X and Y only.")
        for i in (0, 1):
            if not self.limits["axis_minimum"][i] <= target[i] <= self.limits["axis_maximum"][i]:
                raise ValueError("Resonance move exceeds native travel limits.")
        return method(point, speed)

    def move(self, point, speed):
        return self._move(self.toolhead.move, point, speed)

    def manual_move(self, point, speed):
        return self._move(self.toolhead.manual_move, point, speed)

    def cmd_M204(self, command):
        params = command.get_command_parameters()
        if set(params) != {"S"}:
            raise ValueError("Unexpected resonance acceleration command.")
        value = float(params["S"])
        if not math.isfinite(value) or not 0 < value <= self.limits["max_accel"]:
            raise ValueError("Resonance acceleration exceeds the native limit.")
        return self.toolhead.cmd_M204(command)


class BoundedGcode:
    def __init__(self, gcode, limits):
        self.gcode, self.limits = gcode, limits

    def create_gcode_command(self, name, line, params):
        if name != "M204" or line != "M204" or set(params) != {"S"}:
            raise ValueError("Unexpected resonance command.")
        return self.gcode.create_gcode_command(name, line, params)

    def run_script_from_command(self, command):
        match = re.fullmatch(r"SET_VELOCITY_LIMIT ACCEL=([0-9.]+) ACCEL_TO_DECEL=([0-9.]+)", command)
        if not match:
            raise ValueError("Unexpected resonance command.")
        accel, decel = map(float, match.groups())
        if not (0 < accel <= self.limits["max_accel"] and
                0 < decel <= self.limits["max_accel_to_decel"]):
            raise ValueError("Resonance velocity limits would be increased.")
        return self.gcode.run_script_from_command(command)


class BoundedPrinter:
    def __init__(self, printer, limits):
        self.printer = printer
        self.toolhead = BoundedToolhead(printer.lookup_object("toolhead"), limits)

    def lookup_object(self, name, *default):
        if name == "toolhead":
            return self.toolhead
        if name == "input_shaper":
            return self.printer.lookup_object(name, *default)
        raise ValueError("Unexpected native resonance dependency.")

    def get_reactor(self):
        return self.printer.get_reactor()


def bounded_tester(tester, printer, gcode, limits):
    """Keep the native test implementation and restrict its motion interfaces."""
    test = copy.copy(tester.test)
    instance = copy.copy(tester)
    guarded_printer = BoundedPrinter(printer, limits)
    guarded_gcode = BoundedGcode(gcode, limits)
    test.printer = instance.printer = guarded_printer
    test.gcode = instance.gcode = guarded_gcode
    instance.test = test
    return instance


class Calibration:
    def __init__(self, printer, resonance_module, shaper_module, source_root):
        self.printer, self.resonance, self.shaper = printer, resonance_module, shaper_module
        self.source_root = source_root
        self.gcode = printer.lookup_object("gcode")

    def sources(self):
        contents = {name: _native_file(self.source_root, name) for name in NATIVE}
        tester = self.printer.lookup_object("resonance_tester")
        pulse = type(tester.test)
        for function, source, cls, name in (
                (pulse.run_test, contents["extras/resonance_tester.py"], "VibrationPulseTest", "run_test"),
                (pulse.prepare_test, contents["extras/resonance_tester.py"], "VibrationPulseTest", "prepare_test"),
                (pulse.get_start_test_points, contents["extras/resonance_tester.py"], "VibrationPulseTest", "get_start_test_points"),
                (type(tester)._run_test, contents["extras/resonance_tester.py"], "ResonanceTester", "_run_test"),
                (type(self.shaper.ShaperCalibrate(self.printer)).find_best_shaper,
                 contents["extras/shaper_calibrate.py"], "ShaperCalibrate", "find_best_shaper")):
            if not _code_matches(function, source, cls, name):
                raise ValueError("Loaded native calibration code differs from its reviewed source.")
        return tester

    def ready(self, after=False):
        p = self.printer
        now = p.get_reactor().monotonic()
        if p.get_state_message()[1] != "ready":
            raise ValueError("Klipper is not ready.")
        tool = p.lookup_object("toolhead").get_status(now)
        if set(tool.get("homed_axes", "")) != set("xyz"):
            raise ValueError("All axes must already be homed under an authorized procedure.")
        if p.lookup_object("print_stats").get_status(now).get("state") != "standby":
            raise ValueError("The printer must be in standby.")
        if p.lookup_object("pause_resume").get_status(now).get("is_paused") is not False:
            raise ValueError("The printer is paused or its state is unknown.")
        if p.lookup_object("virtual_sdcard").get_status(now).get("is_active") is not False:
            raise ValueError("A virtual SD print may be active.")
        if p.lookup_object("manual_probe").get_status(now).get("is_active") is not False:
            raise ValueError("A native probe operation may be active.")
        heaters = p.lookup_object("heaters").get_status(now)
        for name in heaters.get("available_heaters", []):
            status = p.lookup_object(name).get_status(now)
            if status.get("target") != 0:
                raise ValueError("A heater is active or its state is unknown.")
        if not heaters.get("available_heaters"):
            raise ValueError("Heater status is unavailable.")
        idle = p.lookup_object("idle_timeout").get_status(now).get("state")
        if idle not in ("Ready", "Idle") and not (after and idle == "Printing"):
            raise ValueError("The native idle state is not safe.")
        for field in ("max_accel", "max_accel_to_decel"):
            if not isinstance(tool.get(field), (int, float)) or not math.isfinite(tool[field]) or tool[field] <= 0:
                raise ValueError("Native acceleration limits are unavailable.")
        return tool

    def run(self, gcmd, config_path=CONFIG, store=None):
        store = store or Store(config_path)
        with operation_lock():
            if os.path.lexists(store.journal):
                raise ValueError("Recover the pending calibration save first.")
            # Clearance is separate from the macro and cannot be created by this feature.
            clearance, _ = read_file(MOTION_CLEARANCE, 8192, private=True)
            clearance = json.loads(clearance)
            if (set(clearance) != {"schema", "home_z_resolved", "firmware", "source_sha256"} or
                    clearance["schema"] != 1 or clearance["home_z_resolved"] is not True or
                    clearance["firmware"] != "1.1.8.0" or _firmware() != clearance["firmware"] or
                    clearance["source_sha256"] != NATIVE["extras/resonance_tester.py"]):
                raise ValueError("The Home-Z safety hold has not been independently cleared.")
            tester = self.sources()
            tool = self.ready()
            cfg = self.printer.lookup_object("configfile")
            if cfg.save_config_pending or cfg.get_status(0).get("save_config_pending") is not False:
                raise ValueError("Unrelated native configuration changes are pending.")
            args = self.printer.get_start_args()
            if args.get("config_file") != config_path:
                raise ValueError("The native primary configuration path is unverified.")
            snapshot = config_snapshot(cfg, config_path)
            shaper = self.printer.lookup_object("input_shaper")
            old = runtime_values(shaper)
            allowed = frozenset(shaper.get_shapers()[0].params.shapers) & TYPES
            pulse = tester.test
            start = float(pulse.min_freq)
            if not math.isfinite(pulse.accel_per_hz) or pulse.accel_per_hz <= 0:
                raise ValueError("Native acceleration settings are invalid.")
            end = min(float(pulse.max_freq), min(tool["max_accel"], tool["max_accel_to_decel"]) /
                      float(pulse.accel_per_hz))
            if not math.isfinite(end) or end < start + 5 or pulse.accel_per_hz <= 0:
                raise ValueError("Native acceleration limits do not permit the resonance sweep.")
            points = pulse.get_start_test_points()
            if (not points or not math.isfinite(tester.move_speed) or tester.move_speed <= 0 or
                    tester.move_speed > tool["max_velocity"] or
                    not 0.1 <= pulse.hz_per_sec <= 2):
                raise ValueError("Native resonance movement settings are unsafe.")
            for point in points:
                if len(point) != 3 or any(not math.isfinite(float(v)) for v in point):
                    raise ValueError("Invalid native resonance test point.")
                for i, axis in enumerate("xyz"):
                    if not tool["axis_minimum"][i] <= point[i] <= tool["axis_maximum"][i]:
                        raise ValueError("A native resonance point is outside the travel limits.")
                if point[2] != self.printer.lookup_object("toolhead").get_position()[2]:
                    raise ValueError("Resonance points would move Z. Use a reviewed XY-only procedure.")
                excursion = 0.03125 * pulse.accel_per_hz / start
                if any(point[i] - excursion < tool["axis_minimum"][i] or
                       point[i] + excursion > tool["axis_maximum"][i] for i in (0, 1)):
                    raise ValueError("The resonance sweep exceeds the native travel limits.")
            helper = self.shaper.ShaperCalibrate(self.printer)
            axes = [self.resonance.TestAxis(axis) for axis in ("x", "y")]
            sweep = TestArguments(gcmd, start, end, float(pulse.hz_per_sec))
            gcmd.respond_info("Measuring X and Y using native resonance testing.")
            guarded = bounded_tester(tester, self.printer, self.gcode, tool)
            try:
                measured = guarded._run_test(sweep, axes, helper)
                result = {}
                for axis in axes:
                    name = axis.get_name()
                    data = measured.get(axis)
                    if data is None or len(data.freq_bins) < 3:
                        raise ValueError("An axis has insufficient resonance samples.")
                    data.normalize_to_frequencies()
                    best, _ = helper.find_best_shaper(data, tester.max_smoothing, gcmd.respond_info)
                    result["shaper_type_" + name] = best.name
                    result["shaper_freq_" + name] = best.freq
                result = values(result, allowed)
                for axis in ("x", "y"):
                    key = "shaper_freq_" + axis
                    result[key] = float(format(result[key], ".1f"))
                spectrum = spectrum_record(measured, axes, result)
                if cfg.save_config_pending or runtime_values(shaper) != old:
                    raise ValueError("Native shaper state changed during measurement.")
                if config_snapshot(cfg, config_path) != snapshot:
                    raise ValueError("Configuration or included files changed during measurement.")
                self.printer.lookup_object("toolhead").wait_moves()
                checked = self.ready(after=True)
                if any(checked[k] != tool[k] for k in ("max_accel", "max_accel_to_decel")):
                    raise ValueError("Native acceleration limits changed during measurement.")
                validate_precedence(cfg, config_path, result)
                before, _ = read_file(config_path)
                ident = store.begin(result, digest(before), old)
                # Update only the native autosave entries, never invoke CXSAVE_CONFIG.
                set_autosave(cfg, result)
                apply_runtime(self.gcode, result)
                if runtime_values(shaper) != result or read_file(config_path)[0] != rewrite(before.decode(), result).encode():
                    raise ValueError("Saved or applied shaper values did not verify.")
                store.commit()
            except BaseException as failure:
                errors = []
                if os.path.lexists(store.journal):
                    try:
                        if store.recover() == "rolled back":
                            restore_autosave(cfg, snapshot["autosave"])
                            if self.printer.get_state_message()[1] == "ready" and runtime_values(shaper) != old:
                                apply_runtime(self.gcode, old)
                    except Exception as error:
                        errors.append("File or runtime rollback needs independent recovery: " + str(error))
                if self.printer.get_state_message()[1] == "ready":
                    try:
                        # The native pulse may exit before restoring its temporary limits.
                        current = self.printer.lookup_object("toolhead").get_status(
                            self.printer.get_reactor().monotonic())
                        keys = ("max_accel", "max_accel_to_decel")
                        if any(current[k] > tool[k] for k in keys):
                            raise ValueError("Acceleration changed unexpectedly; native review is required.")
                        if any(current[k] != tool[k] for k in keys):
                            self.gcode.run_script_from_command(
                                "SET_VELOCITY_LIMIT ACCEL={} ACCEL_TO_DECEL={}".format(
                                    tool["max_accel"], tool["max_accel_to_decel"]))
                    except Exception as error:
                        errors.append("Native acceleration restoration needs review: " + str(error))
                    try:
                        if any(item.saved is not None for item in shaper.get_shapers()):
                            shaper.enable_shaping()
                    except Exception as error:
                        errors.append("Native shaper restoration needs review: " + str(error))
                if errors:
                    raise ValueError("; ".join(errors)) from failure
                raise
            try:
                _write_private(os.path.join(store.state, "history", ident + ".spectrum"), encode(spectrum))
            except (OSError, ValueError, TypeError) as error:
                gcmd.respond_info("Calibration saved, but graph data could not be retained: " + str(error))
            gcmd.respond_info("A Better Input Calibration saved X {shaper_type_x} {shaper_freq_x} Hz, "
                              "Y {shaper_type_y} {shaper_freq_y} Hz.".format(**result))
            return result

    def restore(self, ident):
        """Restore a recorded calibration without measuring or moving."""
        store = Store()
        if not re.fullmatch(r"[0-9a-f]{32}", ident):
            raise ValueError("Invalid calibration history selection.")
        with operation_lock():
            self.ready()
            if os.path.lexists(store.journal):
                raise ValueError("Recover the pending calibration save first.")
            raw, _ = read_file(os.path.join(STATE, "history", ident + ".json"), private=True)
            record = json.loads(raw)
            if set(record) != {"schema", "id", "time", "previous", "values"} or record["id"] != ident:
                raise ValueError("Invalid calibration history.")
            prior = previous_values(record["previous"])
            shaper = self.printer.lookup_object("input_shaper")
            current = runtime_values(shaper)
            if current != previous_values(record["values"]):
                raise ValueError("The current shapers differ from this history entry.")
            cfg = self.printer.lookup_object("configfile")
            if cfg.save_config_pending:
                raise ValueError("Unrelated native configuration changes are pending.")
            snapshot = config_snapshot(cfg, CONFIG)
            validate_precedence(cfg, CONFIG, prior)
            before, _ = read_file(CONFIG)
            try:
                store.begin(prior, digest(before), current)
                set_autosave(cfg, prior)
                apply_runtime(self.gcode, prior)
                if runtime_values(shaper) != prior:
                    raise ValueError("Restored shapers did not verify.")
                store.commit()
            except BaseException:
                if os.path.lexists(store.journal) and store.recover() == "rolled back":
                    restore_autosave(cfg, snapshot["autosave"])
                    if self.printer.get_state_message()[1] == "ready" and runtime_values(shaper) != current:
                        apply_runtime(self.gcode, current)
                raise


class KlipperFeature:
    def __init__(self, config):
        from .. import resonance_tester, shaper_calibrate
        evidence = Registration().inspect()
        if not evidence or evidence["state"] != "installed":
            raise ValueError("Calibration registration is not verified.")
        self.source_sha256 = evidence["source_sha256"]
        self.printer = config.get_printer()
        self.calibration = Calibration(self.printer, resonance_tester, shaper_calibrate,
                                       os.path.dirname(os.path.dirname(resonance_tester.__file__)))
        self.nonce, self.deadline = "", 0
        gcode = self.printer.lookup_object("gcode")
        gcode.register_command("STOCK_FIRST_INPUT_PREPARE", self.prepare)
        gcode.register_command("STOCK_FIRST_INPUT_CANCEL", self.cancel)
        gcode.register_command("STOCK_FIRST_INPUT_CALIBRATE", self.calibrate)
        gcode.register_command("STOCK_FIRST_INPUT_RESTORE", self.restore)

    def get_status(self, eventtime):
        return {"nonce": self.nonce if time.monotonic() < self.deadline else ""}

    def registered(self):
        evidence = Registration().inspect()
        if not evidence or evidence["state"] != "installed" or evidence["source_sha256"] != self.source_sha256:
            raise ValueError("Calibration registration changed. Reload the native configuration.")

    def prepare(self, gcmd):
        try:
            self.registered()
        except Exception as error:
            raise gcmd.error(str(error)) from error
        self.nonce = secrets.token_hex(16)
        self.deadline = time.monotonic() + 120

    def cancel(self, gcmd):
        # Revoke first, including when the UI or registration has changed.
        self.nonce, self.deadline = "", 0
        gcmd.respond_info("action:prompt_end")

    def calibrate(self, gcmd):
        token = gcmd.get("TOKEN", "")
        valid = self.nonce and secrets.compare_digest(token, self.nonce) and time.monotonic() < self.deadline
        self.nonce, self.deadline = "", 0
        if not valid:
            raise gcmd.error("Confirm calibration using the A Better Input Calibration prompt.")
        try:
            self.registered()
            self.calibration.run(gcmd)
        except Exception as error:
            raise gcmd.error("A Better Input Calibration stopped: " + str(error)) from error

    def restore(self, gcmd):
        try:
            self.registered()
            self.calibration.restore(gcmd.get("ID"))
            gcmd.respond_info("Previous input shaper settings restored and verified.")
        except Exception as error:
            raise gcmd.error("Input shaper restoration stopped: " + str(error)) from error


ADVANCED = {
    "resonance-graphs": ("stock_first_resonance_graphs", "RESONANCE_GRAPHS",
                         "STOCK_FIRST_RESONANCE_GRAPHS"),
    "bed-mesh-comparison": ("stock_first_bed_mesh_comparison", "COMPARE_BED_MESH",
                            "STOCK_FIRST_COMPARE_BED_MESH"),
}


class AdvancedRegistration(Registration):
    """Use the same exact-block journal and independent recovery as calibration."""
    def __init__(self, kind, config=CONFIG, udisk=UDISK,
                 extras="/usr/share/klipper/klippy/extras"):
        if kind not in ADVANCED:
            raise ValueError("Unknown advanced macro.")
        self.kind = kind
        self.plugin, self.macro, self.command = ADVANCED[kind]
        self.block = ("\n# BEGIN STOCK-FIRST " + self.macro + " v1\n" +
                      "[" + self.plugin + "]\n" +
                      "[gcode_macro " + self.macro + "]\n" +
                      "description: Read-only Stock First " + kind + "\n" +
                      "gcode:\n  " + self.command +
                      (" A={params.A|default(-1)|int} B={params.B|default(-1)|int}"
                       if kind == "bed-mesh-comparison" else
                       " INDEX={params.INDEX|default(-1)|int}") +
                      "\n# END STOCK-FIRST " + self.macro + " v1\n")
        super().__init__(config, os.path.join(udisk, ".stock-first-" + kind),
                         os.path.join(extras, self.plugin))

    def register(self, text):
        regular, marker, saved = split_config(text)
        if self.block in regular or ("STOCK-FIRST " + self.macro) in text:
            raise ValueError("An existing advanced macro registration needs review.")
        return regular + self.block + marker + saved

    def unregister(self, text):
        regular, marker, saved = split_config(text)
        if regular.count(self.block) != 1:
            raise ValueError("The exact registered advanced macro block changed.")
        return regular.replace(self.block, "", 1) + marker + saved

    def plan(self, source):
        if self.reload_needed() is not None:
            raise ValueError("Verify the pending native reload before registering again.")
        if any(os.path.lexists(p) for p in (self.receipt, self.module, self.package)):
            raise ValueError("An advanced macro resource or transaction already exists.")
        before, _ = read_file(self.config)
        for path in config_snapshot(None, self.config)["files"]:
            raw, _ = read_file(path)
            for name in (self.plugin, self.command, "gcode_macro " + self.macro):
                if re.search(rb"(?im)^\s*\[" + re.escape(name.encode()) + rb"\]\s*(?:#.*)?$", raw):
                    raise ValueError("An existing native or unknown macro conflicts with " + name)
        after = self.register(before.decode()).encode()
        return {"config": self.config, "module": self.module, "package": self.package,
                "before_sha256": digest(before), "after_sha256": digest(after),
                "source_sha256": digest(source), "diff": self.block}


def mesh_comparison(profiles, a, b):
    """Compare native probed grids at identical XY coordinates, in millimetres."""
    if not isinstance(profiles, dict) or a == b or a not in profiles or b not in profiles:
        raise ValueError("Select two different saved native mesh profiles.")
    def grid(profile):
        if not isinstance(profile, dict) or set(profile) != {"points", "mesh_params"}:
            raise ValueError("Unsupported native mesh profile format.")
        params, points = profile["mesh_params"], profile["points"]
        keys = ("min_x", "max_x", "min_y", "max_y", "x_count", "y_count")
        if not isinstance(params, dict) or not all(k in params for k in keys):
            raise ValueError("Native mesh coordinates are unavailable.")
        x0, x1, y0, y1 = [float(params[k]) for k in keys[:4]]
        nx, ny = params["x_count"], params["y_count"]
        if (type(nx) is not int or type(ny) is not int or not 2 <= nx <= 100 or
                not 2 <= ny <= 100 or not all(math.isfinite(v) for v in (x0, x1, y0, y1)) or
                x1 <= x0 or y1 <= y0 or not isinstance(points, (list, tuple)) or len(points) != ny):
            raise ValueError("Invalid native mesh bounds or dimensions.")
        cells = []
        for j, row in enumerate(points):
            if not isinstance(row, (list, tuple)) or len(row) != nx:
                raise ValueError("Invalid native mesh row.")
            for i, value in enumerate(row):
                z = float(value)
                if not math.isfinite(z):
                    raise ValueError("Invalid native mesh height.")
                cells.append((x0 + (x1-x0)*i/(nx-1), y0 + (y1-y0)*j/(ny-1), z))
        return (x0, x1, y0, y1, nx, ny), cells
    bounds_a, cells_a = grid(profiles[a])
    bounds_b, cells_b = grid(profiles[b])
    if bounds_a != bounds_b or profiles[a]["mesh_params"] != profiles[b]["mesh_params"]:
        raise ValueError("Profiles have different coordinates, dimensions or mesh parameters.")
    cells = [(x, y, zb-za) for (x, y, za), (_, _, zb) in zip(cells_a, cells_b)]
    return {"schema": 1, "from": a, "to": b, "units": "mm",
            "minimum": min(cells, key=lambda p: p[2]), "maximum": max(cells, key=lambda p: p[2]),
            "variation": max(p[2] for p in cells)-min(p[2] for p in cells),
            "rms": math.sqrt(sum(p[2]**2 for p in cells)/len(cells)), "points": cells}


def spectrum_svg(pairs, axis, selected):
    """Render a normalized native spectrum without plotting dependencies."""
    if not isinstance(pairs, list) or not 3 <= len(pairs) <= 8192:
        raise ValueError("Invalid saved spectrum.")
    points = [(float(f), float(p)) for f, p in pairs]
    if (any(not math.isfinite(f) or not math.isfinite(p) or f < 0 or p < 0 for f, p in points)
            or any(a[0] >= b[0] for a, b in zip(points, points[1:]))):
        raise ValueError("Invalid saved spectrum.")
    xmax, ymax = points[-1][0], max(p for _, p in points)
    if xmax <= 0 or ymax <= 0 or axis not in ("x", "y"):
        raise ValueError("The saved spectrum has no usable response.")
    def xy(f, p):
        return 65 + 660*f/xmax, 335 - 260*p/ymax
    line = " ".join("{:.2f},{:.2f}".format(*xy(f, p)) for f, p in points)
    peaks = sorted((points[i] for i in range(1, len(points)-1)
                    if points[i][1] > points[i-1][1] and points[i][1] >= points[i+1][1]),
                   key=lambda p: p[1], reverse=True)[:5]
    labels = []
    for f, p in peaks:
        x, y = xy(f, p)
        labels.append('<circle cx="{:.2f}" cy="{:.2f}" r="3" fill="#d55e00"/>'
                      '<text x="{:.2f}" y="{:.2f}" font-size="12">{:.1f} Hz</text>'.format(
                          x, y, min(x+4, 670), max(y-7, 64), f))
    for i in range(6):
        x = 65+132*i
        labels.append('<text x="{}" y="357" font-size="12">{:.0f}</text>'.format(x-7, xmax*i/5))
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="780" height="395" viewBox="0 0 780 395">'
            '<rect width="780" height="395" fill="white"/><g fill="#222" font-family="sans-serif">'
            '<text x="65" y="26" font-size="19">{} axis resonance response</text>'
            '<text x="65" y="48" font-size="13">Selected shaper: {} / {:.1f} Hz</text>'
            '<path d="M65 65 V335 H725" fill="none" stroke="#333"/>'
            '<polyline points="{}" fill="none" stroke="#0072b2" stroke-width="2"/>{}'
            '<text x="330" y="382" font-size="13">Frequency (Hz)</text>'
            '<text x="8" y="65" font-size="11">Normalized PSD</text></g></svg>').format(
                axis.upper(), selected["shaper_type_"+axis], selected["shaper_freq_"+axis],
                line, "".join(labels)).encode()


class AdvancedFeature:
    def __init__(self, config, kind):
        self.registration = AdvancedRegistration(kind)
        evidence = self.registration.inspect()
        if not evidence or evidence["state"] != "installed":
            raise ValueError("Advanced macro registration is not verified.")
        self.source_sha = evidence["source_sha256"]
        self.printer = config.get_printer()
        self.kind = kind
        self.printer.lookup_object("gcode").register_command(self.registration.command, self.run)

    def run(self, gcmd):
        try:
            current = self.registration.inspect()
            if not current or current["source_sha256"] != self.source_sha:
                raise ValueError("Advanced macro registration changed. Reload separately.")
            if self.kind == "resonance-graphs":
                self.graphs(gcmd)
            else:
                self.mesh(gcmd)
        except Exception as error:
            raise gcmd.error("Advanced macro stopped: " + str(error)) from error

    def graphs(self, gcmd):
        history = os.path.join(STATE, "history")
        if not os.path.isdir(history):
            raise ValueError("No retained spectra. Complete an authorized A Better Input Calibration first.")
        names = sorted(n[:-9] for n in os.listdir(history) if re.fullmatch(r"[0-9a-f]{32}\.spectrum", n))
        if not names:
            raise ValueError("No retained spectra. Complete an authorized A Better Input Calibration first.")
        index = gcmd.get_int("INDEX", -1)
        if index == -1:
            ident = max(names, key=lambda n: os.stat(os.path.join(history, n + ".spectrum")).st_mtime_ns)
        elif 1 <= index <= len(names):
            ident = names[index-1]
        else:
            raise ValueError("Select a valid calibration history index.")
        for i, name in enumerate(names, 1):
            gcmd.respond_info("{}: {}".format(i, name))
        raw, _ = read_file(os.path.join(history, ident + ".spectrum"), 8 * LIMIT, private=True)
        record = json.loads(raw)
        selected = values(record["values"])
        if record.get("schema") != 1 or set(record["spectra"]) != {"x", "y"}:
            raise ValueError("Invalid retained resonance data.")
        # A new directory and exclusive names preserve every previous result.
        output = os.path.join(os.path.dirname(CONFIG), "stock-first-resonance-graphs")
        marker = os.path.join(self.registration.state, "graph-output.json")
        if not os.path.lexists(output):
            os.mkdir(output, 0o755)
            _sync(os.path.dirname(output))
            created = os.lstat(output)
            _write_private(marker, encode({"schema": 1, "device": created.st_dev, "inode": created.st_ino}))
        elif not os.path.lexists(marker):
            raise ValueError("An unregistered graph output directory already exists.")
        info = os.lstat(output)
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
            raise ValueError("Unsafe graph output directory.")
        raw, _ = read_file(marker, 8192, private=True)
        if json.loads(raw) != {"schema": 1, "device": info.st_dev, "inode": info.st_ino}:
            raise ValueError("The graph output directory changed.")
        token = secrets.token_hex(16)
        graphs = [(axis, spectrum_svg(record["spectra"][axis], axis, selected)) for axis in ("x", "y")]
        for axis, svg in graphs:
            name = token + "-" + axis + ".svg"
            fd = os.open(os.path.join(output, name), os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644)
            with os.fdopen(fd, "wb") as stream:
                stream.write(svg)
                stream.flush()
                os.fsync(stream.fileno())
            _sync(output)
            gcmd.respond_info("{} graph: /server/files/config/stock-first-resonance-graphs/{}".format(axis.upper(), name))

    def mesh(self, gcmd):
        status = self.printer.lookup_object("bed_mesh").get_status(self.printer.get_reactor().monotonic())
        profiles = status.get("profiles")
        if not isinstance(profiles, dict):
            raise ValueError("Native saved mesh profiles are unavailable.")
        names = sorted(profiles)
        for i, name in enumerate(names, 1):
            gcmd.respond_info("{}: {}".format(i, name))
        a, b = gcmd.get_int("A", -1), gcmd.get_int("B", -1)
        if not 1 <= a <= len(names) or not 1 <= b <= len(names):
            raise ValueError("Use COMPARE_BED_MESH A=<index> B=<index> from the listed profiles.")
        result = mesh_comparison(profiles, names[a-1], names[b-1])
        directory = os.path.join(self.registration.state, "results")
        _private_dir(directory)
        _write_private(os.path.join(directory, secrets.token_hex(16) + ".json"), encode(result))
        gcmd.respond_info("B minus A (mm): min {} at ({:.1f}, {:.1f}), max {} at ({:.1f}, {:.1f}), "
                          "variation {:.4f}, RMS {:.4f}.".format(
                              round(result["minimum"][2], 4), *result["minimum"][:2],
                              round(result["maximum"][2], 4), *result["maximum"][:2],
                              result["variation"], result["rms"]))


def load_config(config):
    name = config.get_name()
    for kind, (plugin, _, _) in ADVANCED.items():
        if name == plugin:
            return AdvancedFeature(config, kind)
    return KlipperFeature(config)


def _read_only_idle():
    """Same static-state boundary as the existing recovery path. No hardware commands."""
    request = {"id": 74321, "method": "objects/query", "params": {"objects": {
        "webhooks": ["state"], "print_stats": ["state"], "idle_timeout": ["state"],
        "pause_resume": ["is_paused"], "manual_probe": ["is_active"],
        "heaters": ["available_heaters"]}}}
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
        client.settimeout(2)
        client.connect("/tmp/klippy_uds")
        client.sendall(encode(request) + b"\x03")
        data = bytearray()
        while len(data) < 65536:
            part = client.recv(4096)
            if not part:
                break
            data.extend(part)
            while b"\x03" in data:
                frame, _, rest = data.partition(b"\x03")
                data = bytearray(rest)
                reply = json.loads(frame)
                if reply.get("id") != request["id"]:
                    continue
                status = reply.get("result", {}).get("status", {})
                if (status.get("webhooks", {}).get("state") == "ready" and
                        status.get("print_stats", {}).get("state", "").lower() in
                        ("standby", "idle", "complete", "cancelled") and
                        status.get("idle_timeout", {}).get("state", "").lower() in ("ready", "idle") and
                        status.get("pause_resume", {}).get("is_paused") is False and
                        status.get("manual_probe", {}).get("is_active") is False):
                    names = status.get("heaters", {}).get("available_heaters")
                    if (not isinstance(names, list) or not names or
                            any(not isinstance(n, str) or not re.fullmatch(r"[A-Za-z0-9_ ]+", n)
                                for n in names)):
                        raise ValueError("Native heater state is unavailable.")
                    request = {"id": 74326, "method": "objects/query",
                               "params": {"objects": {n: ["target"] for n in names}}}
                    client.sendall(encode(request) + b"\x03")
                    data = bytearray()
                    while len(data) < 65536:
                        part = client.recv(4096)
                        if not part:
                            break
                        data.extend(part)
                        while b"\x03" in data:
                            frame, _, rest = data.partition(b"\x03")
                            data = bytearray(rest)
                            reply = json.loads(frame)
                            if reply.get("id") != request["id"]:
                                continue
                            heaters = reply.get("result", {}).get("status", {})
                            if any(heaters.get(n, {}).get("target") != 0 for n in names):
                                raise ValueError("A native heater is active or unknown.")
                            return
                    raise ValueError("Native heater state could not be verified.")
                raise ValueError("Native printer state is active or unknown.")
    raise ValueError("Native printer state could not be verified.")


def recover_interrupted():
    """Disk-only recovery from the independently retained source."""
    with operation_lock(allow_pending=True):
        registration = Registration()
        record, _, _ = registration._load()
        registration.verify_recovery(record["source_sha256"])
        _read_only_idle()
        if os.path.lexists(Store().journal):
            return Store().recover()
        if record["state"] != "installed":
            registration.recover()
            return "registration recovered"
        return "no transaction"


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] in ("--recover-advanced", "--remove-advanced"):
        registration = AdvancedRegistration(sys.argv[2])
        record, _, _ = registration._load()
        registration.verify_recovery(record["source_sha256"])
        if os.path.abspath(__file__) != registration.recovery_path(record["source_sha256"]):
            raise SystemExit("Run the exact retained macro recovery entry point.")
        removing = sys.argv[1] == "--remove-advanced"
        print(("Remove the exact registered macro and module link? Generated results remain."
               if removing else "Recover the interrupted macro registration?") +
              " Native services will not restart.")
        try:
            answer = input("yes (y) / no (n)? ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            answer = ""
        if answer not in ("y", "yes"):
            raise SystemExit("Cancelled.")
        with operation_lock(allow_pending=not removing):
            _read_only_idle()
            registration.remove() if removing else registration.recover()
        print("Disk transaction completed. Verify the separately authorized native reload.")
        raise SystemExit(0)
    if sys.argv[1:] not in (["--recover"], ["--remove-registration"]):
        raise SystemExit("Use --recover or --remove-registration with the retained entry point.")
    registration = Registration()
    record, _, _ = registration._load()
    registration.verify_recovery(record["source_sha256"])
    if os.path.abspath(__file__) != registration.recovery_path(record["source_sha256"]):
        raise SystemExit("Run the exact retained calibration recovery entry point.")
    removing = sys.argv[1] == "--remove-registration"
    print(("Remove the exact registered calibration block and link? Saved settings remain."
           if removing else "Recover the interrupted calibration file transaction?") +
          " Native services will not restart.")
    try:
        answer = input("yes (y) / no (n)? ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        answer = ""
    if answer not in ("y", "yes"):
        raise SystemExit("Cancelled.")
    if removing:
        with operation_lock():
            _read_only_idle()
            registration.remove()
        print("Registration removed. A separately authorized native reload remains pending.")
    else:
        print(recover_interrupted())
    print("Verify native runtime settings separately before further calibration.")
