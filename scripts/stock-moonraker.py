#!/usr/bin/env python3
"""Read-only classifier for the native Creality Moonraker installation."""

import hashlib
import importlib.util
import json
import os
import stat
import sys
import urllib.request

sys.dont_write_bytecode = True


STOCK = "ORIGINAL STOCK AND VERIFIED"
DAMAGED = "ORIGINAL STOCK BUT DAMAGED"
MODIFIED = "MODIFIED STOCK"
THIRD_PARTY = "THIRD-PARTY REPLACEMENT"
MISSING = "MISSING"
UNKNOWN = "UNKNOWN OR UNVERIFIABLE"
UPSTREAM_VERSION = "0.11.0"
UPSTREAM_COMMIT = "985c1d0bbeb90bc057d34a232c9dc3b05e0c6c8d"
UPSTREAM_ARCHIVE_SHA256 = "5b3dc7b2957fde037334bd50e04220219b35808b5d63e8d7e978364e46ac0593"
UPSTREAM_MANIFEST_SHA256 = "58e7d075e2f36109d01dca0d7d4938e219ea653f45cbff1480eb91ff701b402d"
REQUIRED_COMPONENTS = frozenset((
    "application", "klippy_connection", "klippy_apis", "file_manager",
    "authorization", "database", "history", "websockets"))


def _entry(root, path):
    full = os.path.join(root, path)
    info = os.lstat(full)
    mode = stat.S_IMODE(info.st_mode)
    if stat.S_ISLNK(info.st_mode):
        return ("link", mode, os.readlink(full))
    if stat.S_ISDIR(info.st_mode):
        return ("directory", mode)
    if stat.S_ISREG(info.st_mode):
        digest = hashlib.sha256()
        with open(full, "rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
        return ("file", mode, digest.hexdigest())
    return ("special", stat.S_IFMT(info.st_mode), mode)


def inventory(root):
    """Return a relative-path inventory without following directory symlinks."""
    if not os.path.isdir(root) or os.path.islink(root):
        raise OSError("Moonraker tree is unavailable or unsafe")
    result = {}
    def raise_walk_error(error):
        raise error
    for base, directories, files in os.walk(
            root, topdown=True, onerror=raise_walk_error, followlinks=False):
        directories.sort()
        files.sort()
        symlink_directories = []
        for name in list(directories):
            path = os.path.join(base, name)
            if os.path.islink(path):
                symlink_directories.append(name)
        for name in symlink_directories:
            directories.remove(name)
        for name in symlink_directories + directories + files:
            path = os.path.join(base, name)
            relative = os.path.relpath(path, root).replace(os.sep, "/")
            result[relative] = _entry(root, relative)
    return result


def compare_tree(reference_root, active_root):
    """Compare a source tree with its approved original-ROM counterpart.

    Extra active files are reported for preservation and inspection; they are
    never removed or adopted as stock. Missing and byte/mode-changed expected
    entries make the source differ from the original.
    """
    expected = inventory(reference_root)
    actual = inventory(active_root)
    missing = sorted(expected.keys() - actual.keys())
    extra = sorted(actual.keys() - expected.keys())
    changed = sorted(path for path in expected.keys() & actual.keys()
                     if expected[path] != actual[path])
    return {"match": not missing and not changed,
            "expected_entries": len(expected), "active_entries": len(actual),
            "missing": missing, "extra": extra, "changed": changed}


def assess(reference_root, active_root, *, reference_verified,
           service_matches=None, config_matches=None, process_count=None,
           native_process=None, api_info=None, third_party_verified=False):
    """Classify stock without modifying files, databases, processes, or services.

    `third_party_verified` is reserved for a separately authenticated exact
    package/source identity. A version string, API number, or path name alone
    is not sufficient evidence for that classification.
    """
    result = {"classification": UNKNOWN, "moonraker_version": "UNKNOWN",
              "api_version": "UNKNOWN", "extra_paths": [], "reasons": []}
    if not reference_verified or not reference_root or not os.path.isdir(reference_root):
        result["reasons"].append("The approved original-ROM reference is unavailable or unverified.")
        return result
    if not active_root or not os.path.lexists(active_root):
        result["classification"] = MISSING
        result["reasons"].append("The native Moonraker source directory is absent.")
        return result
    if not os.path.isdir(active_root) or os.path.islink(active_root):
        result["classification"] = UNKNOWN
        result["reasons"].append("The active Moonraker source path is not a verified directory.")
        return result
    if third_party_verified:
        result["classification"] = THIRD_PARTY
        result["reasons"].append("An independently verified third-party source identity matched.")
        return result

    try:
        comparison = compare_tree(reference_root, active_root)
    except (OSError, ValueError) as error:
        result["reasons"].append("Moonraker source comparison failed: " + str(error))
        return result
    result["extra_paths"] = comparison["extra"]
    result["missing_count"] = len(comparison["missing"])
    result["changed_count"] = len(comparison["changed"])
    if comparison["missing"]:
        result["classification"] = DAMAGED
        result["reasons"].append("Expected original Moonraker files are missing.")
        return result
    if comparison["changed"]:
        result["classification"] = MODIFIED
        result["reasons"].append("Original Moonraker source files differ from the approved ROM.")
        return result

    if api_info is not None:
        version = api_info.get("moonraker_version")
        if isinstance(version, str) and version not in ("", "?"):
            result["moonraker_version"] = version
        api_version = api_info.get("api_version_string")
        if isinstance(api_version, str) and api_version:
            result["api_version"] = api_version

    if service_matches is False or config_matches is False:
        result["classification"] = MODIFIED
        result["reasons"].append("The native service or Moonraker configuration differs from the approved ROM.")
        return result
    if process_count == 0:
        result["classification"] = DAMAGED
        result["reasons"].append("The original Moonraker source is present but no process is running.")
        return result
    if process_count not in (None, 1):
        result["classification"] = MODIFIED
        result["reasons"].append("The Moonraker process count is not the single native instance.")
        return result
    if native_process is False:
        result["classification"] = MODIFIED
        result["reasons"].append("The running Moonraker process does not use the verified native entrypoint.")
        return result
    if (service_matches is None or config_matches is None or process_count is None or
            native_process is None or not isinstance(api_info, dict) or
            type(api_info.get("klippy_connected")) is not bool or
            not isinstance(api_info.get("klippy_state"), str) or
            not isinstance(api_info.get("failed_components"), list) or
            not isinstance(api_info.get("components"), list) or
            any(not isinstance(item, str) for item in api_info.get("components", []))):
        result["reasons"].append("Required live service, process, or API facts are unavailable.")
        return result
    if (api_info.get("klippy_connected") is not True or
            api_info.get("klippy_state") != "ready" or
            api_info.get("failed_components") != [] or
            not REQUIRED_COMPONENTS.issubset(set(api_info.get("components")))):
        result["classification"] = DAMAGED
        result["reasons"].append("The original native runtime is not fully healthy.")
        return result
    result["classification"] = STOCK
    result["reasons"].append(
        "Original source and service files match the approved ROM and native API is healthy.")
    if result["extra_paths"]:
        result["reasons"].append(
            "Additional files are present and were left untouched; they are not adopted as stock.")
    return result


def _load_reference_module(path):
    spec = importlib.util.spec_from_file_location("stock_moonraker_reference", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("The Stock Reference Library verifier is unavailable.")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _file_matches(reference_path, active_path):
    try:
        return _entry(os.path.dirname(reference_path),
                      os.path.basename(reference_path)) == _entry(
                          os.path.dirname(active_path), os.path.basename(active_path))
    except OSError:
        return False


def _native_process_facts(proc_root="/proc"):
    count = 0
    native = False
    try:
        entries = os.listdir(proc_root)
    except OSError:
        return None, None
    for entry in entries:
        if not entry.isdigit():
            continue
        try:
            with open(os.path.join(proc_root, entry, "cmdline"), "rb") as stream:
                command = stream.read(8192)
        except OSError:
            continue
        if b"moonraker" not in command.lower():
            continue
        count += 1
        if b"/usr/share/moonraker/moonraker.py" in command:
            native = True
    return count, native


def _native_api_info(url="http://127.0.0.1:7125/server/info", timeout=3):
    request = urllib.request.Request(url, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            if response.status != 200:
                return None
            data = json.loads(response.read(65537).decode("utf-8"))
        result = data.get("result")
        return result if isinstance(result, dict) else None
    except (OSError, ValueError, UnicodeError):
        return None


def probe_native_runtime(*, timeout=1.0, api_info_reader=None):
    """Check only live native Moonraker readiness; do not audit its source tree."""
    if (isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or
            not 0 < timeout <= 1.0):
        return False
    try:
        info = (api_info_reader or
                (lambda: _native_api_info(timeout=timeout)))()
    except Exception:
        return False
    components = info.get("components") if isinstance(info, dict) else None
    return (isinstance(info, dict) and
            info.get("klippy_connected") is True and
            info.get("klippy_state") == "ready" and
            info.get("failed_components") == [] and
            isinstance(components, list) and
            all(isinstance(item, str) for item in components) and
            REQUIRED_COMPONENTS.issubset(set(components)))


def _verified_upstream_manifest(path):
    try:
        with open(path, "rb") as binary_stream:
            manifest_digest = hashlib.sha256(binary_stream.read()).hexdigest()
        if manifest_digest != UPSTREAM_MANIFEST_SHA256:
            return None
        def unique_pairs(pairs):
            value = {}
            for key, item in pairs:
                if key in value:
                    raise ValueError("duplicate key")
                value[key] = item
            return value
        with open(path, "r", encoding="utf-8") as stream:
            payload = json.load(stream, object_pairs_hook=unique_pairs)
    except (OSError, ValueError, UnicodeError):
        return None
    if (not isinstance(payload, dict) or payload.get("schema") != 1 or
            payload.get("distribution") != "Moonraker" or
            payload.get("version") != UPSTREAM_VERSION or
            payload.get("official_commit") != UPSTREAM_COMMIT or
            payload.get("source_archive_sha256") != UPSTREAM_ARCHIVE_SHA256 or
            not isinstance(payload.get("files"), dict)):
        return None
    files = payload["files"]
    if len(files) < 50:
        return None
    for relative, digest in files.items():
        if (not isinstance(relative, str) or relative.startswith("/") or
                "\\" in relative or any(part in ("", ".", "..")
                                         for part in relative.split("/")) or
                not (relative.startswith("moonraker/") or relative == "pyproject.toml") or
                not isinstance(digest, str) or len(digest) != 64 or
                any(ch not in "0123456789abcdef" for ch in digest)):
            return None
    return payload


def _matches_verified_upstream(active_root, manifest_path):
    payload = _verified_upstream_manifest(manifest_path)
    if payload is None:
        return False
    try:
        actual = inventory(active_root)
        expected_files = set(payload["files"])
        expected_directories = set()
        for relative in expected_files:
            parent = relative.rpartition("/")[0]
            while parent:
                expected_directories.add(parent)
                parent = parent.rpartition("/")[0]
        actual_files = {path for path, entry in actual.items()
                        if entry[0] == "file"}
        actual_directories = {path for path, entry in actual.items()
                              if entry[0] == "directory"}
        if (actual_files != expected_files or
                actual_directories != expected_directories):
            return False
        for relative, expected in payload["files"].items():
            actual = _entry(active_root, relative)
            if actual[0] != "file" or actual[2] != expected:
                return False
    except (OSError, ValueError):
        return False
    return True


def inspect_installed(app_root, *, system_root="/", proc_root="/proc",
                      api_info_reader=None, reference_module=None, upstream_manifest=None):
    """Assess the installed native service against the approved ROM reference.

    All operations are read-only. The active database and native configuration
    are not parsed or rewritten; only the main Moonraker config bytes are
    compared with its original-ROM counterpart.
    """
    result = {"classification": UNKNOWN, "moonraker_version": "UNKNOWN",
              "api_version": "UNKNOWN", "extra_paths": [], "reasons": []}
    library = os.path.join(os.path.dirname(os.path.abspath(app_root)), "stock-reference")
    reference_file = os.path.join(app_root, "scripts", "stock-first-reference.py")
    try:
        reference_module = reference_module or _load_reference_module(reference_file)
        history = reference_module.validate_history(library)
        if not history:
            raise RuntimeError("The private history has no verified reference identity.")
        identity = history[-1].get("firmware_identity_sha256")
        if (not isinstance(identity, str) or len(identity) != 64 or
                any(ch not in "0123456789abcdef" for ch in identity)):
            raise RuntimeError("The private history reference identity is invalid.")
        reference_path = os.path.join(library, identity)
        reference_module.validate_reference(reference_path)
        original_rom = os.path.join(reference_path, "original-rom")
        if not os.path.isdir(original_rom) or os.path.islink(original_rom):
            raise RuntimeError("The approved reference has no safe original-ROM tree.")
    except (OSError, ValueError, RuntimeError, KeyError) as error:
        result["reasons"].append("Approved original-ROM reference verification failed: " + str(error))
        return result

    root = os.path.abspath(system_root)
    active = os.path.join(root, "usr", "share", "moonraker")
    reference = os.path.join(original_rom, "usr", "share", "moonraker")
    upstream_manifest = upstream_manifest or os.path.join(
        app_root, "references", "moonraker-v0.11.0-source-manifest.json")
    if os.path.isdir(active) and _matches_verified_upstream(active, upstream_manifest):
        result["classification"] = THIRD_PARTY
        result["moonraker_version"] = UPSTREAM_VERSION
        result["reasons"].append(
            "The installed source matches the pinned official upstream Moonraker release.")
        return result
    try:
        source = compare_tree(reference, active)
    except (OSError, ValueError) as error:
        result["classification"] = MISSING if not os.path.lexists(active) else UNKNOWN
        result["reasons"].append("Moonraker source comparison failed: " + str(error))
        return result

    process_count, native_process = _native_process_facts(proc_root)
    api_info = (api_info_reader or _native_api_info)()
    service_matches = _file_matches(
        os.path.join(original_rom, "etc", "init.d", "moonraker"),
        os.path.join(root, "etc", "init.d", "moonraker"))
    config_matches = _file_matches(
        os.path.join(reference, "moonraker.conf"),
        os.path.join(active, "moonraker.conf"))

    result = assess(reference, active, reference_verified=True,
                    service_matches=service_matches, config_matches=config_matches,
                    process_count=process_count, native_process=native_process,
                    api_info=api_info)
    result["extra_paths"] = source["extra"]
    result["expected_entries"] = source["expected_entries"]
    result["active_entries"] = source["active_entries"]
    return result
