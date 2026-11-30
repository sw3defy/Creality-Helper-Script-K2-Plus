#!/usr/bin/env python3

import os
import sys
import stat
import json
import hashlib
import configparser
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

def digest(path):
    h = hashlib.sha256()

    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1048576), b""):
            h.update(chunk)

    return h.hexdigest()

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

    if entry["type"] != "file":
        raise RuntimeError("Invalid reference file")

    if entry["uid"] != 0 or entry["mode"] & 0o022:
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

    with open(baseline_path, encoding="utf-8") as f:
        baseline = json.load(f)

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

    for path, checksum in identity["build_files"].items():
        if digest(path) != checksum:
            raise RuntimeError("Firmware build changed")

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

    with open(inventory_path, encoding="utf-8") as f:
        expected_inventory = json.load(f)

    if expected_inventory.get(CONFIG_ROOT, {}).get(
        "type"
    ) != "directory":
        raise RuntimeError("Invalid configuration root")

    for path in expected_inventory:
        if os.path.normpath(path) != path:
            raise RuntimeError("Invalid inventory path")

        if os.path.commonpath(
            [CONFIG_ROOT, path]
        ) != CONFIG_ROOT:
            raise RuntimeError("Inventory outside scope")

    for path, entry in configs.items():
        if expected_inventory.get(path) != entry:
            raise RuntimeError(
                "Inventory conflicts with protected config"
            )

    # The inventory is the complete configuration-directory reference.
    if expected_inventory.get(CONFIG_ROOT, {}).get("type") != "directory":
        raise RuntimeError("Invalid configuration inventory root")
    for path, entry in expected_inventory.items():
        if (os.path.normpath(path) != path or
                (path != CONFIG_ROOT and
                 not path.startswith(CONFIG_ROOT + os.sep))):
            raise RuntimeError("Invalid inventory path")
        if entry.get("type") not in ("file", "directory", "symlink"):
            raise RuntimeError("Invalid inventory entry")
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
