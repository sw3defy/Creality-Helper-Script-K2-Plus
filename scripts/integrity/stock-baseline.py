#!/usr/bin/env python3
"""Generate and explicitly approve a schema-3 Stock First baseline.

Run this on the target printer after reviewing the candidate and config files.
It is read-only until final publication. No printer files are changed.
"""

import argparse
import contextlib
import ctypes
import datetime
import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import stat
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
SAVE_CONFIG_MARKER = "#*# <---------------------- SAVE_CONFIG ---------------------->"
SAVE_CONFIG_NOTICE = "#*# DO NOT EDIT THIS BLOCK OR BELOW. The contents are auto-generated."
BACKUP_RE = re.compile(r"^printer-([0-9]{8})_([0-9]{6})\.cfg$")
PROTECTED_CONFIG_PATHS = {os.path.join(CONFIG_ROOT, name) for name in CONFIG_NAMES}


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


def require_root():
    if not hasattr(os, "geteuid") or os.geteuid() != 0:
        raise RuntimeError("Stock First reference operations must run as root")


def secure_entry(entry, expected_type):
    return (
        entry.get("type") == expected_type and
        entry.get("uid") == 0 and entry.get("gid") == 0 and
        not entry.get("mode", 0) & 0o022
    )


def reject_symlink_components(path):
    absolute = os.path.abspath(path)
    current = os.path.splitdrive(absolute)[0] + os.sep
    for component in absolute[len(current):].split(os.sep):
        if not component:
            continue
        current = os.path.join(current, component)
        info = os.lstat(current)
        if stat.S_ISLNK(info.st_mode):
            raise RuntimeError("Symlinked reference path is not allowed")


def secure_directory(path, allow_sticky=False, exact_mode=None):
    info = os.lstat(path)
    mode = stat.S_IMODE(info.st_mode)
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_gid != 0:
        raise RuntimeError("Reference directory must be root-owned")
    if exact_mode is not None and mode != exact_mode:
        raise RuntimeError("Reference directory permissions are invalid")
    if mode & 0o022 and not (allow_sticky and mode & stat.S_ISVTX):
        raise RuntimeError("Reference directory is writable by other users")


def secure_regular_file(path, exact_mode=0o600):
    info = os.lstat(path)
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or
            info.st_gid != 0 or info.st_nlink != 1 or
            stat.S_IMODE(info.st_mode) != exact_mode):
        raise RuntimeError("Reference file ownership or permissions are invalid")


def _rename_noreplace(source, destination):
    """Use Linux renameat2(RENAME_NOREPLACE); fail closed if unavailable."""
    if not sys.platform.startswith("linux"):
        raise RuntimeError("No-overwrite publication is unavailable on this platform")
    libc = ctypes.CDLL(None, use_errno=True)
    renameat2 = getattr(libc, "renameat2", None)
    if renameat2 is None:
        raise RuntimeError("renameat2 is unavailable; refusing publication")
    renameat2.argtypes = [ctypes.c_int, ctypes.c_char_p,
                          ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
    renameat2.restype = ctypes.c_int
    result = renameat2(-100, os.fsencode(source), -100,
                       os.fsencode(destination), 1)  # RENAME_NOREPLACE
    if result != 0:
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error), destination)


def _write_secure_file(path, data):
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    fd = os.open(path, flags, 0o600)
    try:
        os.fchown(fd, 0, 0)
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "wb", closefd=False) as f:
            f.write(data)
            f.flush()
            os.fsync(fd)
    finally:
        os.close(fd)


def validate_candidate_directory(directory):
    reject_symlink_components(directory)
    secure_directory(directory, exact_mode=0o700)
    required = {"candidate.json", "inventory.json", "approval-digests.json"}
    if set(os.listdir(directory)) != required:
        raise RuntimeError("Candidate directory contents are invalid")
    for name in required:
        secure_regular_file(os.path.join(directory, name), exact_mode=0o600)


def publication_parent(output_dir, allow_sticky=False):
    absolute = os.path.abspath(output_dir)
    reject_symlink_components(os.path.dirname(absolute))
    parent = os.path.dirname(absolute)
    secure_directory(parent, allow_sticky=allow_sticky)
    if os.path.lexists(absolute):
        raise RuntimeError("Baseline destination already exists")
    return absolute, parent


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
    if not secure_entry(entries[CONFIG_ROOT], "directory"):
        raise RuntimeError("Active configuration directory metadata is insecure")
    protected = {}
    for name in CONFIG_NAMES:
        logical = os.path.join(CONFIG_ROOT, name)
        entry = entries.get(logical)
        if not secure_entry(entry or {}, "file"):
            raise RuntimeError("Protected configuration must be a secure regular file")
        protected[logical] = entry

    for logical, entry in entries.items():
        if logical == CONFIG_ROOT or logical in PROTECTED_CONFIG_PATHS:
            continue
        if os.path.dirname(logical) != CONFIG_ROOT:
            raise RuntimeError("Nested configuration additions are not supported")
        name = os.path.basename(logical)
        match = BACKUP_RE.fullmatch(name)
        if not match or not secure_entry(entry, "file"):
            raise RuntimeError("Unknown configuration addition")
        try:
            datetime.datetime.strptime(
                match.group(1) + match.group(2), "%Y%m%d%H%M%S"
            )
        except ValueError as error:
            raise RuntimeError("Native backup timestamp is invalid") from error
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


def split_config(path):
    """Split at the exact native marker; preserve all other source lines."""
    main_lines = []
    save_lines = []
    found = False
    marker_count = 0
    with open(path, encoding="utf-8", newline="") as f:
        for raw in f:
            line = raw.rstrip("\r\n")
            if line == SAVE_CONFIG_MARKER:
                marker_count += 1
                if marker_count > 1:
                    raise RuntimeError("Duplicate SAVE_CONFIG marker")
                found = True
                continue
            (save_lines if found else main_lines).append(line)
    if marker_count == 0:
        return main_lines, {}
    if not save_lines or save_lines[0] != SAVE_CONFIG_NOTICE:
        raise RuntimeError("Malformed native SAVE_CONFIG block")

    section = None
    found = {}
    pending_multiline = None
    continuation_count = 0
    notice_count = 0

    def finish_multiline():
        nonlocal pending_multiline, continuation_count
        if pending_multiline is not None and continuation_count == 0:
            raise RuntimeError("Malformed multiline SAVE_CONFIG field")
        pending_multiline = None
        continuation_count = 0

    for line in save_lines:
        if line == "":
            if pending_multiline is not None:
                finish_multiline()
            continue
        if not line.startswith("#*#"):
            raise RuntimeError("Executable content after SAVE_CONFIG marker")
        if line == SAVE_CONFIG_NOTICE:
            notice_count += 1
            if notice_count > 1:
                raise RuntimeError("Duplicate SAVE_CONFIG notice")
            if pending_multiline is not None:
                finish_multiline()
            continue
        payload = line[3:]
        if payload.startswith(" [") and payload.endswith("]"):
            finish_multiline()
            section = payload[2:-1]
            if (not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", section) or
                    section not in CALIBRATION or section in found):
                raise RuntimeError("Malformed, duplicate, or unauthorized SAVE_CONFIG section")
            found[section] = set()
            continue
        if payload.startswith(" \t"):
            if pending_multiline != ("auto_addr", "mb_addr_table_uniids"):
                raise RuntimeError("Unexpected SAVE_CONFIG continuation")
            fragment = payload[2:].strip()
            if not fragment or not re.fullmatch(r"[A-Za-z0-9, ]+", fragment):
                raise RuntimeError("Malformed SAVE_CONFIG continuation")
            continuation_count += 1
            continue
        if payload.strip() == "":
            if pending_multiline is not None:
                finish_multiline()
            continue
        finish_multiline()
        match = re.fullmatch(r" ([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)", payload)
        if not match or section is None:
            raise RuntimeError("Malformed SAVE_CONFIG entry")
        key, value = match.groups()
        if key not in CALIBRATION.get(section, set()):
            raise RuntimeError("Unauthorized SAVE_CONFIG field")
        if key in found[section]:
            raise RuntimeError("Duplicate SAVE_CONFIG field")
        found[section].add(key)
        if (section, key) == ("auto_addr", "mb_addr_table_uniids"):
            if value.strip():
                raise RuntimeError("Malformed native multiline address field")
            pending_multiline = (section, key)
        elif not value.strip():
            raise RuntimeError("Empty SAVE_CONFIG field")
    finish_multiline()
    if notice_count != 1:
        raise RuntimeError("Malformed native SAVE_CONFIG block")
    return main_lines, found


def validate_main_config(system_root, template, protected):
    if (not isinstance(template, str) or not template or
            os.path.basename(template) != template or template in (".", "..")):
        raise RuntimeError("Invalid ROM template identifier")
    active = mapped(system_root, os.path.join(CONFIG_ROOT, "printer.cfg"))
    stock = os.path.join(mapped(system_root, "/rom/usr/share/klipper/config"),
                         template, "printer.cfg")
    if not os.path.isfile(stock):
        raise RuntimeError("ROM template printer.cfg is missing")
    stock_lines, _ = split_config(stock)
    active_lines, found = split_config(active)
    allowed = {"shaper_type_x", "shaper_freq_x", "shaper_type_y", "shaper_freq_y"}

    def transform_stock(lines):
        section = None
        seen_sections = set()
        shapes = set()
        output = []
        section_re = re.compile(r"^\[([^\[\]]+)\]$")
        key_re = re.compile(r"^(\s*)([A-Za-z_][A-Za-z0-9_]*)(\s*[=:].*)$")
        for line in lines:
            section_line = line.strip()
            section_match = section_re.fullmatch(section_line)
            if section_line.startswith("["):
                if not section_match:
                    raise RuntimeError("Malformed main configuration section")
                section = section_match.group(1)
                folded = section.casefold()
                if folded in seen_sections:
                    raise RuntimeError("Duplicate main configuration section")
                seen_sections.add(folded)
            key_match = key_re.fullmatch(line)
            if key_match and section == "input_shaper" and key_match.group(2) in allowed:
                key = key_match.group(2)
                if key in shapes:
                    raise RuntimeError("Duplicate ROM input-shaper default")
                shapes.add(key)
                output.append("#" + line)
            else:
                output.append(line)
        if shapes != allowed:
            raise RuntimeError("ROM template input-shaper defaults are incomplete")
        return output

    def validate_sections(lines):
        section = None
        seen = set()
        for line in lines:
            section_line = line.strip()
            if section_line.startswith("["):
                match = re.fullmatch(r"\[([^\[\]]+)\]", section_line)
                if not match:
                    raise RuntimeError("Malformed main configuration section")
                section = match.group(1)
                folded = section.casefold()
                if folded in seen:
                    raise RuntimeError("Duplicate main configuration section")
                seen.add(folded)

    validate_sections(stock_lines)
    validate_sections(active_lines)
    expected = transform_stock(stock_lines)
    # Accept either unchanged clean stock or the observed four comments and
    # one trailing blank line immediately before SAVE_CONFIG.
    if active_lines != stock_lines and active_lines != expected and active_lines != expected + [""]:
        raise RuntimeError("Main printer.cfg differs from ROM template")
    return found


def candidate(system_root):
    firmware = firmware_snapshot(system_root)
    inventory, protected = config_snapshot(system_root)
    template = template_matches(system_root, protected)
    identity = identity_snapshot(system_root)
    identity["rom_template"] = template
    baseline = {
        "build_fingerprint": digest_object(identity),
        "configuration": protected,
        "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "firmware": firmware,
        "identity": identity,
        "schema": 3,
    }
    approvals = approval_metadata(baseline, inventory, system_root)
    return baseline, inventory, approvals


def approval_metadata(baseline, inventory, system_root):
    if baseline.get("schema") != 3:
        raise RuntimeError("Unsupported baseline schema")
    identity = baseline.get("identity")
    configs = baseline.get("configuration")
    firmware = baseline.get("firmware")
    if not isinstance(identity, dict) or not isinstance(configs, dict) or not isinstance(firmware, dict):
        raise RuntimeError("Malformed candidate baseline")
    if baseline.get("build_fingerprint") != digest_object(identity):
        raise RuntimeError("Candidate build fingerprint mismatch")
    if set(configs) != PROTECTED_CONFIG_PATHS:
        raise RuntimeError("Candidate configuration scope is invalid")
    actual_inventory, actual_configs = config_snapshot(system_root)
    if actual_inventory != inventory or actual_configs != configs:
        raise RuntimeError("Candidate configuration inventory differs from live state")
    template = identity.get("rom_template")
    calibration_fields = validate_main_config(system_root, template, configs)
    backup_hashes = {}
    for path, entry in sorted(inventory.items()):
        if path == CONFIG_ROOT or path in PROTECTED_CONFIG_PATHS:
            continue
        name = os.path.basename(path)
        match = BACKUP_RE.fullmatch(name)
        if (os.path.dirname(path) != CONFIG_ROOT or not match or
                not secure_entry(entry, "file")):
            raise RuntimeError("Candidate has an unsupported configuration addition")
        backup_hashes[path] = entry["sha256"]
    configuration_hashes = {
        path: entry["sha256"] for path, entry in sorted(configs.items())
    }
    return {
        "candidate_digest": bundle_digest(baseline, inventory),
        "firmware_identity_digest": digest_object(identity),
        "configuration_hashes_digest": digest_object(configuration_hashes),
        "backup_hashes_digest": digest_object(backup_hashes),
        "backup_count": len(backup_hashes),
        "calibration_fields": {k: sorted(v) for k, v in calibration_fields.items()},
        "inventory_digest": digest_object(inventory),
    }


def validate_staged_bundle(directory):
    """Run the committed V3.1 checker against staged reference files."""
    names = (
        "stock-baseline-v3.json",
        "stock-config-inventory-v3.json",
    )
    paths = [os.path.join(directory, name) for name in names]
    argv = ["stock-integrity-check.py"]
    for path in paths:
        argv.extend((path, path + ".sha256"))
    old_argv = sys.argv
    try:
        sys.argv = argv
        with contextlib.redirect_stdout(io.StringIO()):
            result = checker.main()
    finally:
        sys.argv = old_argv
    if result != 0:
        raise RuntimeError("Staged baseline failed V3.1 integrity validation")


def atomic_publish(output_dir, baseline, inventory, approvals,
                   before_publish=None, validate_bundle=None):
    require_root()
    output_dir, parent = publication_parent(output_dir)
    stage = tempfile.mkdtemp(prefix=".stock-baseline-", dir=parent)
    try:
        os.chown(stage, 0, 0)
        os.chmod(stage, 0o700)
        docs = {
            "stock-baseline-v3.json": baseline,
            "stock-config-inventory-v3.json": inventory,
        }
        for name, value in docs.items():
            data = json.dumps(value, sort_keys=True, indent=2,
                              ensure_ascii=True).encode("utf-8") + b"\n"
            path = os.path.join(stage, name)
            _write_secure_file(path, data)
            _write_secure_file(path + ".sha256",
                               (sha_bytes(data) + "\n").encode("ascii"))
            secure_regular_file(path)
            secure_regular_file(path + ".sha256")
        stage_fd = os.open(stage, os.O_RDONLY)
        try:
            os.fsync(stage_fd)
        finally:
            os.close(stage_fd)
        if validate_bundle is not None:
            validate_bundle(stage)
        if before_publish is not None:
            before_publish()
        _rename_noreplace(stage, output_dir)
        secure_directory(output_dir, exact_mode=0o700)
        parent_fd = os.open(parent, os.O_RDONLY)
        try:
            os.fsync(parent_fd)
        finally:
            os.close(parent_fd)
    except Exception:
        shutil.rmtree(stage, ignore_errors=True)
        raise


def write_candidate(directory, baseline, inventory, approvals):
    require_root()
    absolute, parent = publication_parent(directory, allow_sticky=True)
    stage = tempfile.mkdtemp(prefix=".stock-candidate-", dir=parent)
    try:
        os.chown(stage, 0, 0)
        os.chmod(stage, 0o700)
        for filename, value in (("candidate.json", baseline),
                                ("inventory.json", inventory),
                                ("approval-digests.json", approvals)):
            data = (json.dumps(value, sort_keys=True, indent=2,
                               ensure_ascii=True) + "\n").encode("utf-8")
            _write_secure_file(os.path.join(stage, filename), data)
        fd = os.open(stage, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
        _rename_noreplace(stage, absolute)
        validate_candidate_directory(absolute)
        fd = os.open(parent, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    except Exception:
        if os.path.lexists(stage):
            shutil.rmtree(stage, ignore_errors=True)
        raise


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
    require_root()
    validate_candidate_directory(args.candidate)
    baseline_path = os.path.join(args.candidate, "candidate.json")
    inventory_path = os.path.join(args.candidate, "inventory.json")
    approvals_path = os.path.join(args.candidate, "approval-digests.json")
    baseline = safe_load(baseline_path)
    inventory = safe_load(inventory_path)
    approvals = safe_load(approvals_path)
    recomputed = approval_metadata(baseline, inventory, args.system_root)
    if approvals != recomputed:
        raise RuntimeError("Candidate approval metadata was modified or is invalid")
    # Rebuild from live state immediately before publishing, then bind approval
    # to every byte represented by candidate and inventory.
    fresh, fresh_inventory, fresh_approvals = candidate(args.system_root)
    fresh["created_utc"] = baseline["created_utc"]
    fresh_approvals["candidate_digest"] = bundle_digest(fresh, fresh_inventory)
    if (bundle_digest(fresh, fresh_inventory) != recomputed["candidate_digest"] or
            fresh_approvals != recomputed):
        raise RuntimeError("Live state changed after approval")
    provided = {
        "candidate_digest": args.approve_candidate,
        "firmware_identity_digest": args.approve_identity,
        "configuration_hashes_digest": args.approve_configs,
        "backup_hashes_digest": args.approve_backups,
    }
    for key, value in provided.items():
        if value != recomputed[key]:
            raise RuntimeError("Explicit approval does not match " + key)

    def revalidate_live_state():
        final, final_inventory, final_approvals = candidate(args.system_root)
        final["created_utc"] = baseline["created_utc"]
        final_approvals["candidate_digest"] = bundle_digest(final, final_inventory)
        if (bundle_digest(final, final_inventory) != recomputed["candidate_digest"] or
                final_approvals != recomputed):
            raise RuntimeError("Live state changed immediately before publication")

    atomic_publish(args.output, baseline, inventory, recomputed,
                   before_publish=revalidate_live_state,
                   validate_bundle=validate_staged_bundle)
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
    f.add_argument("--approve-backups", required=True)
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
