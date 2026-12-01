#!/usr/bin/env python3

import os
import sys

sys.dont_write_bytecode = True

import stat
import json
import hashlib
import configparser
import re
from collections import Counter

ROOTS = (
    "/usr/share/klipper/klippy",
    "/usr/share/klipper/config",
    "/usr/share/moonraker",
    "/etc/init.d",
    "/etc/rc.d",
    "/etc/rc.local",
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

def load_json_unique(path):
    def pairs(items):
        value = {}
        for key, item in items:
            if key in value:
                raise RuntimeError("Duplicate JSON key")
            value[key] = item
        return value

    with open(path, encoding="utf-8") as f:
        return json.load(f, object_pairs_hook=pairs)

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

def collect(path, entries, prefix=""):
    entry = metadata(path)

    key = path[len(prefix):] if prefix else path
    entries[key] = entry

    if entry["type"] == "directory":
        for name in sorted(os.listdir(path)):
            collect(
                os.path.join(path, name),
                entries,
                prefix
            )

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
    entry = metadata(path)

    info = os.lstat(path)
    if entry["type"] != "file" or info.st_nlink != 1:
        raise RuntimeError("Invalid reference file")

    if (entry["uid"] != 0 or entry["gid"] != 0 or
            entry["mode"] & 0o022):
        raise RuntimeError("Insecure reference permissions")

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

def main():
    if len(sys.argv) != 5:
        raise RuntimeError(
            "Usage: checker.py baseline.json baseline.sha256 inventory.json inventory.sha256"
        )

    baseline_path = os.path.abspath(sys.argv[1])
    checksum_path = os.path.abspath(sys.argv[2])

    secure_reference(baseline_path)
    secure_reference(checksum_path)

    with open(checksum_path, encoding="ascii") as f:
        expected_hash = f.read().strip()

    if len(expected_hash) != 64:
        raise RuntimeError("Invalid baseline checksum")

    int(expected_hash, 16)

    if digest(baseline_path) != expected_hash:
        raise RuntimeError("Baseline checksum mismatch")

    baseline = load_json_unique(baseline_path)
    validate_reference_metadata(baseline)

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

    rom = {}

    for root in ROOTS:
        collect("/rom" + root, rom, "/rom")

    if rom != firmware:
        raise RuntimeError(
            "Saved firmware reference differs from ROM"
        )

    print("[PASS] Saved firmware reference matches ROM")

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

    active = {}
    issues = []
    counts = Counter()

    for root in ROOTS:
        if os.path.lexists(root):
            collect(root, active)

    compare(
        firmware,
        active,
        "FIRMWARE",
        issues,
        counts
    )

    for path in sorted(set(active) - set(firmware)):
        if valid_native_backup(path, firmware):
            counts["NATIVE_RUNTIME"] += 1
        else:
            issues.append(
                ("ADDED", "FIRMWARE", path)
            )

    active_configs = {}

    for path in sorted(configs):
        if os.path.lexists(path):
            active_configs[path] = metadata(path)

    compare(
        configs,
        active_configs,
        "CONFIG",
        issues,
        counts
    )

    inventory_path = os.path.abspath(sys.argv[3])
    inventory_checksum = os.path.abspath(sys.argv[4])

    secure_reference(inventory_path)
    secure_reference(inventory_checksum)

    with open(inventory_checksum, encoding="ascii") as f:
        inventory_hash = f.read().strip()

    if len(inventory_hash) != 64:
        raise RuntimeError("Invalid inventory checksum")

    int(inventory_hash, 16)

    if digest(inventory_path) != inventory_hash:
        raise RuntimeError("Inventory checksum mismatch")

    expected_inventory = load_json_unique(inventory_path)
    if not isinstance(expected_inventory, dict):
        raise RuntimeError("Malformed configuration inventory")

    # Validate the complete inventory once. The later set comparison retains
    # V3.1's explicit detection of entries added since reference creation.
    if expected_inventory.get(CONFIG_ROOT, {}).get("type") != "directory":
        raise RuntimeError("Invalid configuration inventory root")
    for path, entry in expected_inventory.items():
        if (not isinstance(path, str) or os.path.normpath(path) != path or
                (path != CONFIG_ROOT and
                 not path.startswith(CONFIG_ROOT + os.sep))):
            raise RuntimeError("Invalid inventory path")
        validate_entry(entry)

    for path, entry in configs.items():
        if expected_inventory.get(path) != entry:
            raise RuntimeError(
                "Inventory conflicts with protected config"
            )

    # The inventory is the complete configuration-directory reference.
    if not set(configs).issubset(expected_inventory):
        raise RuntimeError("Configuration references missing from inventory")

    actual_inventory = {}
    collect(CONFIG_ROOT, actual_inventory)

    inventory_counts = Counter()

    compare(
        expected_inventory,
        actual_inventory,
        "CONFIG_INVENTORY",
        issues,
        inventory_counts
    )

    for path in sorted(
        set(actual_inventory) - set(expected_inventory)
    ):
        issues.append(
            ("ADDED", "CONFIG_INVENTORY", path)
        )

    print("")
    print("===== CONFIGURATION INVENTORY RESULTS =====")
    print("Expected entries:", len(expected_inventory))
    print("Actual entries:", len(actual_inventory))
    print("Identical entries:",
          inventory_counts["IDENTICAL"])

    print("")
    print("===== V3.1 INTEGRITY RESULTS =====")

    print("Firmware references:", len(firmware))
    print("Configuration references:", len(configs))
    print("Identical protected entries:", counts["IDENTICAL"])
    print("Approved native runtime:", counts["NATIVE_RUNTIME"])

    kinds = Counter(kind for kind, scope, path in issues)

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

    if issues:
        print("")
        print("===== DIFFERENCES REQUIRING REVIEW =====")

        for kind, scope, path in issues[:30]:
            print("[{}] [{}] {}".format(
                kind, scope, path
            ))

        if len(issues) > 30:
            print("Additional differences:", len(issues) - 30)

        print("Stock integrity V3: REVIEW REQUIRED")
        return 2

    print("")
    print("Stock integrity V3: PASS")
    print("No automatic restoration performed")
    return 0

if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:
        print("ERROR:", error)
        sys.exit(1)
