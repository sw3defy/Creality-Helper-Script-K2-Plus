#!/usr/bin/env python3
"""Generate and explicitly approve a schema-3 Stock First baseline.

Run this on the target printer after reviewing the candidate and config files.
It is read-only until final publication. No printer files are changed.
"""

import argparse
import datetime
import hashlib
import importlib.util
import json
import os
import re
import shutil
import sys
import tempfile
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location(
    "stock_integrity_checker",
    os.path.join(HERE, "stock-integrity-check.py"),
)
checker = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(checker)

ROOTS = checker.ROOTS
CONFIG_ROOT = checker.CONFIG_ROOT
CONFIG_NAMES = checker.CONFIG_NAMES
SUPPORT_NAMES = tuple(n for n in CONFIG_NAMES if n != "printer.cfg")
CALIBRATION = {
    "auto_addr": {"mb_addr_table_uniids"},
    "input_shaper": {
        "shaper_type_x", "shaper_freq_x", "shaper_type_y", "shaper_freq_y"
    },
    "box": {"cut_pos_x"},
}
BACKUP_RE = re.compile(r"^printer.*\.cfg(?:\.bak|\.backup)?$", re.I)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True).encode("utf-8")


def sha_bytes(data):
    return hashlib.sha256(data).hexdigest()


def digest_object(value):
    return sha_bytes(canonical(value))


def bundle_digest(baseline, inventory):
    return digest_object({"baseline": baseline, "inventory": inventory})


def mapped(system_root, logical):
    return os.path.join(system_root, logical.lstrip("/"))


def safe_load(path):
    def pairs(items):
        out = {}
        for key, value in items:
            if key in out:
                raise ValueError("Duplicate JSON key")
            out[key] = value
        return out
    with open(path, encoding="utf-8") as f:
        return json.load(f, object_pairs_hook=pairs)


def walk_tree(system_root, logical):
    real = mapped(system_root, logical)
    if not os.path.lexists(real):
        raise RuntimeError("Protected ROM root is missing: " + logical)
    entries = {}
    checker.collect(real, entries, mapped(system_root, "/rom"))
    if any(entry["type"] == "unsupported" for entry in entries.values()):
        raise RuntimeError("Unsupported object in protected ROM tree")
    return entries


def rom_is_readonly(system_root):
    rom = mapped(system_root, "/rom")
    if not os.path.isdir(rom):
        raise RuntimeError("ROM mount is missing")
    if system_root != "/":
        marker = os.path.join(rom, ".stock-first-test-readonly")
        if not os.path.isfile(marker):
            raise RuntimeError("Fixture ROM read-only marker missing")
    elif hasattr(os, "ST_RDONLY"):
        flags = os.statvfs(rom).f_flag
        if not flags & os.ST_RDONLY:
            raise RuntimeError("ROM is not read-only")
    else:
        raise RuntimeError("Cannot verify ROM read-only state")


def firmware_snapshot(system_root):
    rom_is_readonly(system_root)
    result = {}
    for root in ROOTS:
        result.update(walk_tree(system_root, "/rom" + root))
    actual = {}
    for root in ROOTS:
        live = mapped(system_root, root)
        if os.path.lexists(live):
            subtree = {}
            checker.collect(live, subtree, live)
            for relative, entry in subtree.items():
                actual[root + relative] = entry
    issues = []
    counts = Counter()
    checker.compare(result, actual, "FIRMWARE", issues, counts)
    for path in sorted(set(actual) - set(result)):
        if system_root == "/" and checker.valid_native_backup(path, result):
            continue
        issues.append(("ADDED", "FIRMWARE", path))
    if issues:
        raise RuntimeError("Live protected firmware differs from ROM")
    return result


def config_snapshot(system_root):
    path = mapped(system_root, CONFIG_ROOT)
    if not os.path.isdir(path) or os.path.islink(path):
        raise RuntimeError("Active configuration root is not a directory")
    entries = {}
    def visit(real, logical):
        entry = checker.metadata(real)
        entries[logical] = entry
        if entry["type"] == "directory":
            for name in sorted(os.listdir(real)):
                visit(os.path.join(real, name), os.path.join(logical, name))
    visit(path, CONFIG_ROOT)
    for entry in entries.values():
        if entry["type"] == "unsupported":
            raise RuntimeError("Unsupported object in configuration inventory")
    protected = {os.path.join(CONFIG_ROOT, name): checker.metadata(
        os.path.join(path, name)) for name in CONFIG_NAMES
        if os.path.lexists(os.path.join(path, name))}
    if set(protected) != {os.path.join(CONFIG_ROOT, n) for n in CONFIG_NAMES}:
        raise RuntimeError("One or more protected configuration files are missing")
    protected_names = set(CONFIG_NAMES)
    for logical, entry in entries.items():
        name = os.path.basename(logical)
        if name in protected_names or entry["type"] == "directory":
            continue
        if name.lower().endswith(".cfg"):
            if entry["type"] != "file" or not BACKUP_RE.match(name):
                raise RuntimeError("Unexpected executable configuration file")
    return entries, protected


def identity_snapshot(system_root):
    files = {}
    for path in ("/rom/etc/openwrt_release", "/rom/etc/openwrt_version",
                 "/rom/etc/os-release"):
        real = mapped(system_root, path)
        if not os.path.isfile(real) or os.path.islink(real):
            raise RuntimeError("Firmware identity file is missing")
        files[path] = checker.digest(real)
    return {
        "architecture": os.uname().machine,
        "build_files": files,
        "kernel": os.uname().release,
    }


def template_matches(system_root, protected):
    root = mapped(system_root, "/rom/usr/share/klipper/config")
    if not os.path.isdir(root):
        raise RuntimeError("ROM template directory is missing")
    active = {name: protected[os.path.join(CONFIG_ROOT, name)]["sha256"]
              for name in SUPPORT_NAMES}
    matches = []
    for template in sorted(os.listdir(root)):
        path = os.path.join(root, template)
        if not os.path.isdir(path) or os.path.islink(path):
            continue
        if all(os.path.isfile(os.path.join(path, name)) and
               not os.path.islink(os.path.join(path, name)) and
               checker.digest(os.path.join(path, name)) == active[name]
               for name in SUPPORT_NAMES):
            matches.append(template)
    if len(matches) != 1:
        raise RuntimeError("ROM template match is missing or ambiguous")
    return matches[0]


def read_save_config(path):
    """Return field names only; never render calibration or address values."""
    section = None
    found = {}
    in_save = False
    with open(path, encoding="utf-8") as f:
        for raw in f:
            line = raw.rstrip("\r\n")
            if "SAVE_CONFIG" in line:
                in_save = True
                continue
            if not in_save:
                continue
            if not line.startswith("#*#"):
                continue
            payload = line[3:].strip()
            if not payload:
                continue
            if payload.startswith("<") or payload.startswith(">"):
                continue
            if payload.startswith("[") and payload.endswith("]"):
                section = payload[1:-1].strip()
                if section not in CALIBRATION or section in found:
                    raise RuntimeError("Unexpected or duplicate SAVE_CONFIG section")
                found[section] = set()
                continue
            if "=" not in payload or section is None:
                raise RuntimeError("Malformed SAVE_CONFIG entry")
            key = payload.split("=", 1)[0].strip()
            if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key):
                raise RuntimeError("Malformed SAVE_CONFIG field")
            if key not in CALIBRATION.get(section, set()):
                raise RuntimeError("Unexpected SAVE_CONFIG field")
            if key in found[section]:
                raise RuntimeError("Duplicate SAVE_CONFIG field")
            found[section].add(key)
    return found


def validate_main_config(system_root, template, protected):
    active = mapped(system_root, os.path.join(CONFIG_ROOT, "printer.cfg"))
    stock = os.path.join(mapped(system_root, "/rom/usr/share/klipper/config"),
                         template, "printer.cfg")
    if not os.path.isfile(stock):
        raise RuntimeError("ROM template printer.cfg is missing")
    found = read_save_config(active)
    # Compare the executable portion byte-for-byte, allowing only the four
    # documented input-shaper defaults to be commented and blank lines added.
    marker = "SAVE_CONFIG"
    def main_lines(path):
        lines = []
        with open(path, encoding="utf-8") as source:
            for line in source:
                raw = line.rstrip("\r\n")
                if marker in raw:
                    break
                if not raw.strip():
                    continue
                lines.append(raw)
        return lines
    stock_lines = main_lines(stock)
    active_lines = main_lines(active)
    allowed = {"shaper_type_x", "shaper_freq_x", "shaper_type_y", "shaper_freq_y"}
    def shaper_default(line):
        stripped = line.strip()
        commented = stripped.startswith("#")
        if commented:
            stripped = stripped[1:].strip()
        if "=" not in stripped:
            return None
        key, value = stripped.split("=", 1)
        if key.strip() not in allowed:
            return None
        return (key.strip(), value.strip(), commented)
    normalized_stock = []
    normalized_active = []
    stock_shapes = {}
    active_shapes = {}
    stock_comment_states = []
    for line in stock_lines:
        shape = shaper_default(line)
        if shape:
            key, value, commented = shape
            if key in stock_shapes:
                raise RuntimeError("Duplicate ROM input-shaper default")
            stock_shapes[key] = value
            stock_comment_states.append(commented)
            normalized_stock.append(("SHAPER", key, value))
        else:
            normalized_stock.append(("LINE", line))
    shape_comment_states = []
    for line in active_lines:
        shape = shaper_default(line)
        if shape:
            key, value, commented = shape
            if key in active_shapes:
                raise RuntimeError("Unexpected input-shaper default difference")
            active_shapes[key] = value
            shape_comment_states.append(commented)
            normalized_active.append(("SHAPER", key, value))
        else:
            normalized_active.append(("LINE", line))
    if normalized_active != normalized_stock:
        raise RuntimeError("Main printer.cfg differs from ROM template")
    documented_comment_change = (
        set(stock_comment_states) == {False} and
        set(shape_comment_states) == {True}
    )
    if (set(stock_shapes) != allowed or active_shapes != stock_shapes or
            len(set(shape_comment_states)) > 1 or
            (shape_comment_states != stock_comment_states and
             not documented_comment_change)):
        raise RuntimeError("Unexpected input-shaper default differences")
    return found


def candidate(system_root):
    firmware = firmware_snapshot(system_root)
    inventory, protected = config_snapshot(system_root)
    template = template_matches(system_root, protected)
    calibration_fields = validate_main_config(system_root, template, protected)
    identity = identity_snapshot(system_root)
    identity["rom_template"] = template
    configuration_hashes = {
        path: entry["sha256"] for path, entry in sorted(protected.items())
    }
    backup_hashes = {
        path: entry["sha256"] for path, entry in sorted(inventory.items())
        if os.path.basename(path).lower().startswith("printer") and
        os.path.basename(path).lower() not in CONFIG_NAMES and
        entry["type"] == "file"
    }
    baseline = {
        "build_fingerprint": digest_object(identity),
        "configuration": protected,
        "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "firmware": firmware,
        "identity": identity,
        "schema": 3,
    }
    return baseline, inventory, {
        "candidate_digest": bundle_digest(baseline, inventory),
        "firmware_identity_digest": digest_object(identity),
        "configuration_hashes_digest": digest_object(configuration_hashes),
        "backup_hashes_digest": digest_object(backup_hashes),
        "backup_count": len(backup_hashes),
        "calibration_fields": {k: sorted(v) for k, v in calibration_fields.items()},
        "inventory_digest": digest_object(inventory),
    }


def atomic_publish(output_dir, baseline, inventory, approvals, args):
    if os.path.lexists(output_dir):
        raise RuntimeError("Baseline destination already exists")
    parent = os.path.dirname(os.path.abspath(output_dir))
    os.makedirs(parent, exist_ok=True)
    stage = tempfile.mkdtemp(prefix=".stock-baseline-", dir=parent)
    try:
        docs = {
            "stock-baseline-v3.json": baseline,
            "stock-config-inventory-v3.json": inventory,
        }
        for name, value in docs.items():
            data = json.dumps(value, sort_keys=True, indent=2,
                              ensure_ascii=False).encode("utf-8") + b"\n"
            path = os.path.join(stage, name)
            with open(path, "xb") as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
            with open(path + ".sha256", "x", encoding="ascii") as f:
                f.write(sha_bytes(data) + "\n")
                f.flush()
                os.fsync(f.fileno())
        stage_fd = os.open(stage, os.O_RDONLY)
        try:
            os.fsync(stage_fd)
        finally:
            os.close(stage_fd)
        os.replace(stage, output_dir)
        parent_fd = os.open(parent, os.O_RDONLY)
        try:
            os.fsync(parent_fd)
        finally:
            os.close(parent_fd)
    except Exception:
        shutil.rmtree(stage, ignore_errors=True)
        raise


def write_candidate(directory, baseline, inventory, approvals):
    os.makedirs(directory, exist_ok=False)
    for filename, value in (("candidate.json", baseline),
                            ("inventory.json", inventory),
                            ("approval-digests.json", approvals)):
        with open(os.path.join(directory, filename), "x", encoding="utf-8") as f:
            json.dump(value, f, sort_keys=True, indent=2, ensure_ascii=False)
            f.write("\n")


def cmd_candidate(args):
    baseline, inventory, approvals = candidate(args.system_root)
    write_candidate(args.output, baseline, inventory, approvals)
    print("Candidate created.")
    for key in ("candidate_digest", "firmware_identity_digest",
                "configuration_hashes_digest", "backup_hashes_digest",
                "inventory_digest"):
        print(key + ": " + approvals[key])
    print("Native printer backups requiring review:", approvals["backup_count"])
    print("Calibration field names detected (values withheld):",
          json.dumps(approvals["calibration_fields"], sort_keys=True))


def cmd_finalize(args):
    if not hasattr(os, "geteuid") or os.geteuid() != 0:
        raise RuntimeError("Finalization must run as root for V3.1 references")
    baseline_path = os.path.join(args.candidate, "candidate.json")
    inventory_path = os.path.join(args.candidate, "inventory.json")
    approvals_path = os.path.join(args.candidate, "approval-digests.json")
    baseline = safe_load(baseline_path)
    inventory = safe_load(inventory_path)
    approvals = safe_load(approvals_path)
    if bundle_digest(baseline, inventory) != approvals["candidate_digest"]:
        raise RuntimeError("Candidate digest mismatch or tampering")
    expected = {
        "candidate_digest": args.approve_candidate,
        "firmware_identity_digest": args.approve_identity,
        "configuration_hashes_digest": args.approve_configs,
    }
    for key, value in expected.items():
        if value != approvals[key]:
            raise RuntimeError("Approval does not match candidate " + key)
    if approvals["backup_count"] and args.approve_backups != approvals["backup_hashes_digest"]:
        raise RuntimeError("Native printer backups require content review and approval")
    # Rebuild from live state immediately before publishing, then bind approval
    # to every byte represented by candidate and inventory.
    fresh, fresh_inventory, fresh_approvals = candidate(args.system_root)
    fresh["created_utc"] = baseline["created_utc"]
    if (bundle_digest(fresh, fresh_inventory) != approvals["candidate_digest"] or
            digest_object(fresh_inventory) != approvals["inventory_digest"] or
            fresh_approvals["configuration_hashes_digest"] != approvals["configuration_hashes_digest"] or
            fresh_approvals["backup_hashes_digest"] != approvals["backup_hashes_digest"]):
        raise RuntimeError("Live state changed after approval")
    atomic_publish(args.output, baseline, inventory, approvals, args)
    print("Approved schema-3 baseline published.")


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    c = sub.add_parser("candidate", help="read-only inspect and create candidate")
    c.set_defaults(system_root="/")
    c.add_argument("--output", required=True, help="new candidate directory")
    c.set_defaults(run=cmd_candidate)
    f = sub.add_parser("finalize", help="publish after explicit digest approval")
    f.set_defaults(system_root="/")
    f.add_argument("--candidate", required=True)
    f.add_argument("--output", required=True, help="new destination directory")
    f.add_argument("--approve-candidate", required=True)
    f.add_argument("--approve-identity", required=True)
    f.add_argument("--approve-configs", required=True)
    f.add_argument("--approve-backups", default="")
    f.set_defaults(run=cmd_finalize)
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    args.run(args)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:
        print("ERROR:", error, file=sys.stderr)
        sys.exit(1)
