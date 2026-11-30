#!/usr/bin/env python3
"""Private Stock First bootstrap and exact-path add-on ownership registry."""

import argparse
import hashlib
import importlib.util
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time

APP_NAME = "stock-first-helper"
APP_VERSION = "0.1.0-dev"
REGISTRY_NAME = "ownership-registry.json"
APPROVED_DIR = "references/approved-v3"
CANDIDATE_DIR = "review-candidate"
SOURCE_COMPONENTS = {
    "scripts/stock-first-bootstrap.py": "bin/stock-first-bootstrap.py",
    "scripts/stock-first-menu.sh": "bin/stock-first-menu.sh",
    "scripts/stock-first-start.sh": "bin/stock-first-start.sh",
    "scripts/integrity/stock-baseline.py": "scripts/integrity/stock-baseline.py",
    "scripts/integrity/stock-integrity-check.py": "scripts/integrity/stock-integrity-check.py",
}
REFERENCE_FILES = (
    "stock-baseline-v3.json", "stock-baseline-v3.json.sha256",
    "stock-config-inventory-v3.json",
    "stock-config-inventory-v3.json.sha256",
)
CANDIDATE_FILES = ("candidate.json", "inventory.json", "approval-digests.json")
FEATURE_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
SHA_RE = re.compile(r"^[0-9a-f]{64}$")


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True).encode("utf-8")


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_json_unique(path):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise RuntimeError("Duplicate JSON key")
            result[key] = value
        return result

    with open(path, encoding="utf-8") as stream:
        return json.load(stream, object_pairs_hook=pairs)


def secure_directory(path, exact_mode=None):
    info = os.lstat(path)
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_gid != 0:
        raise RuntimeError("Install directory must be a real root-owned directory")
    mode = stat.S_IMODE(info.st_mode)
    if (exact_mode is not None and mode != exact_mode) or mode & 0o022:
        raise RuntimeError("Install directory permissions are insecure")


def secure_file(path, exact_mode=0o600):
    info = os.lstat(path)
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or
            info.st_gid != 0 or info.st_nlink != 1 or
            stat.S_IMODE(info.st_mode) != exact_mode):
        raise RuntimeError("Owned file permissions or type are invalid")


def reject_symlink_components(path):
    absolute = os.path.abspath(path)
    current = os.path.splitdrive(absolute)[0] + os.sep
    for component in absolute[len(current):].split(os.sep):
        if not component:
            continue
        current = os.path.join(current, component)
        if stat.S_ISLNK(os.lstat(current).st_mode):
            raise RuntimeError("Symlinked UDISK path is not allowed")


def write_exclusive(path, data, mode=0o600):
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    fd = os.open(path, flags, mode)
    try:
        os.fchown(fd, 0, 0)
        os.fchmod(fd, mode)
        with os.fdopen(fd, "wb", closefd=False) as stream:
            stream.write(data)
            stream.flush()
            os.fsync(fd)
    finally:
        os.close(fd)


def registry_digest(registry):
    return hashlib.sha256(canonical(registry)).hexdigest()


def validate_registry_data(registry, app_root):
    if (not isinstance(registry, dict) or set(registry) != {
            "schema", "transaction_state", "features"} or
            type(registry["schema"]) is not int or registry["schema"] != 1 or
            registry["transaction_state"] != "committed" or
            not isinstance(registry["features"], dict)):
        raise RuntimeError("Ownership registry structure is invalid")
    app_root = os.path.abspath(app_root)
    all_paths = set()
    for feature_id, feature in registry["features"].items():
        if (not isinstance(feature_id, str) or not FEATURE_ID_RE.fullmatch(feature_id) or
                not isinstance(feature, dict) or set(feature) != {
                    "version", "transaction_state", "owned_paths"} or
                not isinstance(feature["version"], str) or
                feature["transaction_state"] != "committed" or
                not isinstance(feature["owned_paths"], list)):
            raise RuntimeError("Ownership registry feature is invalid")
        if not feature["owned_paths"]:
            raise RuntimeError("Ownership registry feature has no owned paths")
        for item in feature["owned_paths"]:
            if (not isinstance(item, dict) or set(item) != {
                    "path", "sha256", "mode", "uid", "gid"}):
                raise RuntimeError("Ownership registry path metadata is invalid")
            relative = item["path"]
            if (not isinstance(relative, str) or not relative or
                    os.path.isabs(relative) or os.path.normpath(relative) != relative or
                    relative in (".", "..") or relative.startswith(".." + os.sep) or
                    "\\" in relative):
                raise RuntimeError("Ownership registry path is outside the dedicated install")
            absolute = os.path.abspath(os.path.join(app_root, relative))
            if os.path.commonpath((app_root, absolute)) != app_root:
                raise RuntimeError("Ownership registry path is outside the dedicated install")
            reject_symlink_components(absolute)
            if relative in all_paths:
                raise RuntimeError("An owned path is assigned more than once")
            all_paths.add(relative)
            if (not isinstance(item["sha256"], str) or
                    not SHA_RE.fullmatch(item["sha256"]) or
                    type(item["mode"]) is not int or item["mode"] & 0o022 or
                    type(item["uid"]) is not int or item["uid"] != 0 or
                    type(item["gid"]) is not int or item["gid"] != 0):
                raise RuntimeError("Ownership registry path metadata is invalid")
            secure_file(absolute, item["mode"])
            if sha256_file(absolute) != item["sha256"]:
                raise RuntimeError("Owned file hash differs from registry")
    return True


def validate_registry(path, app_root):
    reject_symlink_components(path)
    secure_file(path)
    registry = load_json_unique(path)
    validate_registry_data(registry, app_root)
    return registry


def _registry_entry(app_root, relative):
    path = os.path.join(app_root, relative)
    info = os.lstat(path)
    if not stat.S_ISREG(info.st_mode):
        raise RuntimeError("Only regular files can be registered as owned")
    mode = stat.S_IMODE(info.st_mode)
    if info.st_uid != 0 or info.st_gid != 0 or mode & 0o022:
        raise RuntimeError("Owned file has insecure metadata")
    return {"path": relative.replace(os.sep, "/"),
            "sha256": sha256_file(path), "mode": mode,
            "uid": info.st_uid, "gid": info.st_gid}


def _registry_for_core(app_root):
    relatives = [*SOURCE_COMPONENTS.values()]
    relatives += [os.path.join(APPROVED_DIR, name) for name in REFERENCE_FILES]
    relatives += [os.path.join(CANDIDATE_DIR, name) for name in CANDIDATE_FILES]
    return {
        "schema": 1,
        "transaction_state": "committed",
        "features": {
            "stock-first-core": {
                "version": APP_VERSION,
                "transaction_state": "committed",
                "owned_paths": [
                    _registry_entry(app_root, path) for path in relatives
                ],
            }
        },
    }


def _import_baseline(app_root):
    path = os.path.join(app_root, "scripts", "integrity", "stock-baseline.py")
    spec = importlib.util.spec_from_file_location("stock_first_baseline", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _copy_components(source_root, stage):
    for source_rel, target_rel in SOURCE_COMPONENTS.items():
        source = os.path.join(source_root, *source_rel.split("/"))
        if not os.path.isfile(source) or os.path.islink(source):
            raise RuntimeError("Required development component is missing or unsafe")
        target = os.path.join(stage, *target_rel.split("/"))
        os.makedirs(os.path.dirname(target), mode=0o700, exist_ok=True)
        shutil.copyfile(source, target, follow_symlinks=False)
        os.chown(target, 0, 0)
        os.chmod(target, 0o700)
    for relative in ("bin", "scripts", "scripts/integrity"):
        os.chmod(os.path.join(stage, *relative.split("/")), 0o700)


def _review_text(baseline, inventory, approvals, candidate_path):
    identity = baseline["identity"]
    config_root = os.path.dirname(next(iter(baseline["configuration"])))
    backup_paths = sorted(set(inventory) - set(baseline["configuration"]) -
                          {config_root})
    return "\n".join((
        "Private Stock First baseline review",
        "Firmware architecture: " + identity["architecture"],
        "Firmware kernel: " + identity["kernel"],
        "ROM template: " + identity["rom_template"],
        "Protected configuration files: " + str(len(baseline["configuration"])),
        "Native printer backups requiring review: " + str(approvals["backup_count"]),
        "Calibration field names: " + json.dumps(approvals["calibration_fields"], sort_keys=True),
        "Review candidate locally: " + os.path.join(candidate_path, "candidate.json"),
        "Review inventoried backup contents locally before approving:",
        *(backup_paths or ["  none"]),
        "Candidate digest: " + approvals["candidate_digest"],
        "Identity digest: " + approvals["firmware_identity_digest"],
        "Configuration digest: " + approvals["configuration_hashes_digest"],
        "Backup digest: " + approvals["backup_hashes_digest"],
        "Enter exactly: APPROVE <candidate> <identity> <configuration> <backups>",
    ))


def _approval_line(approvals):
    return "APPROVE {candidate_digest} {firmware_identity_digest} " \
        "{configuration_hashes_digest} {backup_hashes_digest}".format(**approvals)


def _check_fresh_state(generator, baseline, inventory, approvals, system_root):
    fresh, fresh_inventory, fresh_approvals = generator.candidate(system_root)
    fresh["created_utc"] = baseline["created_utc"]
    fresh_approvals["candidate_digest"] = generator.bundle_digest(fresh, fresh_inventory)
    if (generator.bundle_digest(fresh, fresh_inventory) != approvals["candidate_digest"] or
            fresh_inventory != inventory or fresh_approvals != approvals):
        raise RuntimeError("Live state changed after baseline approval")


def bootstrap(source_root, udisk_root, approval_provider=None, system_root="/",
              staged_checker=None, startup_checker=None):
    """Install once; subsequent calls verify the registry and baseline only."""
    if not hasattr(os, "geteuid") or os.geteuid() != 0:
        raise RuntimeError("Stock First bootstrap must run as root")
    source_root = os.path.abspath(source_root)
    udisk_root = os.path.abspath(udisk_root)
    reject_symlink_components(udisk_root)
    secure_directory(udisk_root)
    install = os.path.join(udisk_root, APP_NAME)
    started = time.perf_counter()
    if os.path.lexists(install):
        secure_directory(install, exact_mode=0o700)
        validate_registry(os.path.join(install, REGISTRY_NAME), install)
        checker_started = time.perf_counter()
        if startup_checker is None:
            checker_result = run_checker(install, print_output=True)
        else:
            checker_result = startup_checker(install)
        checker_elapsed = time.perf_counter() - checker_started
        elapsed = time.perf_counter() - started
        print("Bootstrap: {:.3f}s; integrity check: {:.3f}s".format(
            elapsed, checker_elapsed))
        if checker_result != 0:
            raise RuntimeError("Integrity guard failed; no feature operations are allowed")
        return install

    stage = tempfile.mkdtemp(prefix=".stock-first-install-", dir=udisk_root)
    try:
        os.chown(stage, 0, 0)
        os.chmod(stage, 0o700)
        _copy_components(source_root, stage)
        for relative in ("references",):
            os.makedirs(os.path.join(stage, *relative.split("/")),
                        mode=0o700, exist_ok=True)
            os.chown(os.path.join(stage, *relative.split("/")), 0, 0)
            os.chmod(os.path.join(stage, *relative.split("/")), 0o700)

        generator = _import_baseline(stage)
        baseline, inventory, approvals = generator.candidate(system_root)
        candidate_path = os.path.join(stage, CANDIDATE_DIR)
        generator.write_candidate(candidate_path, baseline, inventory, approvals)
        review = _review_text(baseline, inventory, approvals, candidate_path)
        print(review)
        supplied = (approval_provider(review) if approval_provider is not None
                    else input("Approval: "))
        if supplied != _approval_line(approvals):
            raise RuntimeError("Baseline approval did not match the reviewed digests")

        def revalidate():
            _check_fresh_state(generator, baseline, inventory, approvals, system_root)

        reference_path = os.path.join(stage, *APPROVED_DIR.split("/"))
        checker_elapsed = []
        checker_function = staged_checker or generator.validate_staged_bundle

        def timed_checker(directory):
            check_started = time.perf_counter()
            try:
                return checker_function(directory)
            finally:
                checker_elapsed.append(time.perf_counter() - check_started)

        generator.atomic_publish(
            reference_path, baseline, inventory, approvals,
            before_publish=revalidate,
            validate_bundle=timed_checker,
        )

        registry = _registry_for_core(stage)
        validate_registry_data(registry, stage)
        registry_path = os.path.join(stage, REGISTRY_NAME)
        encoded = json.dumps(registry, sort_keys=True, indent=2,
                             ensure_ascii=True).encode("utf-8") + b"\n"
        write_exclusive(registry_path, encoded, 0o600)
        validate_registry(registry_path, stage)

        generator._rename_noreplace(stage, install)
        secure_directory(install, exact_mode=0o700)
        validate_registry(os.path.join(install, REGISTRY_NAME), install)
        parent_fd = os.open(udisk_root, os.O_RDONLY)
        try:
            os.fsync(parent_fd)
        finally:
            os.close(parent_fd)
        elapsed = time.perf_counter() - started
        print("Bootstrap: {:.3f}s; staged integrity check: {:.3f}s".format(
            elapsed, sum(checker_elapsed)))
        return install
    except Exception:
        if os.path.lexists(stage):
            shutil.rmtree(stage, ignore_errors=True)
        raise


def run_checker(app_root, print_output=True):
    checker = os.path.join(app_root, "scripts", "integrity",
                           "stock-integrity-check.py")
    reference = os.path.join(app_root, *APPROVED_DIR.split("/"))
    args = [sys.executable, checker,
            os.path.join(reference, REFERENCE_FILES[0]),
            os.path.join(reference, REFERENCE_FILES[1]),
            os.path.join(reference, REFERENCE_FILES[2]),
            os.path.join(reference, REFERENCE_FILES[3])]
    result = subprocess.run(args, check=False,
                            stdout=None if print_output else subprocess.PIPE,
                            stderr=None if print_output else subprocess.PIPE,
                            text=True)
    return result.returncode


def guarded_operation(integrity_check, operation):
    """Common fail-closed pre/post guard for any future mutating feature."""
    if integrity_check() != 0:
        raise RuntimeError("Pre-operation integrity guard failed")
    result = operation()
    if integrity_check() != 0:
        raise RuntimeError("Post-operation integrity guard failed; inspect manually")
    return result


def atomic_registry_update(path, app_root, replacement, approval_digest):
    """Authorize and atomically replace registry metadata after independent validation."""
    current = validate_registry(path, app_root)
    expected = registry_digest(replacement)
    if approval_digest != expected:
        raise RuntimeError("Registry update approval digest does not match")
    validate_registry_data(replacement, app_root)
    old_digest = sha256_file(path)
    parent = os.path.dirname(path)
    secure_directory(parent, exact_mode=0o700)
    fd, temporary = tempfile.mkstemp(prefix=".registry-", dir=parent)
    try:
        data = json.dumps(replacement, sort_keys=True, indent=2,
                          ensure_ascii=True).encode("utf-8") + b"\n"
        os.fchown(fd, 0, 0)
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(fd)
        secure_file(temporary)
        validate_registry_data(load_json_unique(temporary), app_root)
        secure_file(path)
        if sha256_file(path) != old_digest:
            raise RuntimeError("Ownership registry changed during update")
        os.replace(temporary, path)
        validate_registry(path, app_root)
        dir_fd = os.open(parent, os.O_RDONLY)
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)
    except Exception:
        if os.path.exists(temporary):
            os.unlink(temporary)
        raise
    return current


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", default=os.path.dirname(os.path.dirname(
        os.path.abspath(__file__))))
    parser.add_argument("--udisk-root", default="/mnt/UDISK")
    parser.add_argument("--menu", action="store_true",
                        help="open the separate development diagnostic menu")
    args = parser.parse_args(argv)
    install = bootstrap(args.source_root, args.udisk_root)
    if args.menu:
        menu = os.path.join(install, "bin", "stock-first-menu.sh")
        return subprocess.call(["/bin/sh", menu])
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:
        print("Stock First bootstrap blocked:", error, file=sys.stderr)
        sys.exit(1)
