#!/usr/bin/env python3
"""Private Stock First bootstrap and exact-path add-on ownership registry."""

import sys

# Set this before importing any non-built-in modules. The launchers also pass
# -B and this environment variable so child Python processes inherit the rule.
sys.dont_write_bytecode = True
import time

BOOTSTRAP_IMPORT_STARTED = time.perf_counter()
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import re
import socket
import stat
import subprocess

os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

APP_NAME = "stock-first-helper"
APP_VERSION = "0.3.108-dev"
DIRECT_RECOVERY_PROTOCOL = 1
CORE_VERSION_RE = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+(?:-[A-Za-z0-9.-]+)?$")
REGISTRY_NAME = "ownership-registry.json"
APPROVED_DIR = "references/approved-v3"
CANDIDATE_DIR = "review-candidate"
SOURCE_COMPONENTS = {
    "scripts/stock-first-bootstrap.py": "bin/stock-first-bootstrap.py",
    "scripts/stock-first-direct-launch.py": "bin/stock-first-direct-launch.py",
    "scripts/stock-first-direct.py": "scripts/stock-first-direct.py",
    "scripts/stock-first-direct-uninstall.py": "scripts/stock-first-direct-uninstall.py",
    "scripts/stock-first-git-updates.py": "scripts/stock-first-git-updates.py",
    "scripts/stock-first-git-runtime.py": "scripts/stock-first-git-runtime.py",
    "scripts/stock-first-modular.py": "scripts/stock-first-modular.py",
    "scripts/stock-first-core-components.py": "scripts/stock-first-core-components.py",
    "scripts/stock-first-menu.sh": "bin/stock-first-menu.sh",
    "scripts/stock-first-start.sh": "bin/stock-first-start.sh",
    "scripts/stock-first-menu.py": "scripts/stock-first-menu.py",
    "scripts/stock-first-ui.py": "scripts/stock-first-ui.py",
    "scripts/stock-moonraker.py": "scripts/stock-moonraker.py",
    "scripts/stock-first-native-moonraker-restore.py": "scripts/stock-first-native-moonraker-restore.py",
    "scripts/stock-first-moonraker-audit.py":
        "scripts/stock-first-moonraker-audit.py",
    "scripts/stock-first-dependencies.py": "scripts/stock-first-dependencies.py",
    "scripts/stock-first-recovery.py": "scripts/stock-first-recovery.py",
    "scripts/stock-first-recovery.sh": "bin/stock-first-recovery.sh",
    "scripts/stock-first-reference.py": "scripts/stock-first-reference.py",
    "scripts/stock-first-config-backup.py": "scripts/stock-first-config-backup.py",
    "scripts/stock-first-config-restore.py": "scripts/stock-first-config-restore.py",
    "scripts/stock-first-git-backup.py": "scripts/stock-first-git-backup.py",
    "scripts/stock-first-entware.py": "scripts/stock-first-entware.py",
    "scripts/stock-first-github-backup.py": "scripts/stock-first-github-backup.py",
    "scripts/stock-first-backup-formats.py": "scripts/stock-first-backup-formats.py",
    "scripts/stock-first-shaper-analysis.py": "scripts/stock-first-shaper-analysis.py",
    "scripts/stock-first-input-calibration.py": "scripts/stock-first-input-calibration.py",
    "scripts/stock-first-companions.py": "scripts/stock-first-companions.py",
    "scripts/stock-first-companion-package.py": "scripts/stock-first-companion-package.py",
    "scripts/stock-first-companion-runner.py": "scripts/stock-first-companion-runner.py",
    "tools/companion-build/octoeverywhere-lock.json": "scripts/companion-octoeverywhere-lock.json",
    "tools/companion-build/mobileraker-lock.json": "scripts/companion-mobileraker-lock.json",
    "tools/helixscreen_remote_plan.py": "scripts/stock-first-helixscreen-plan.py",
    "scripts/stock-first-timelapse.py": "scripts/stock-first-timelapse.py",
    "scripts/stock-first-feature-service.py": "scripts/stock-first-feature-service.py",
    "scripts/stock-first-mounts.py": "scripts/stock-first-feature-payload/fluidd-mounts.py",
    "features/fluidd/server.py": "scripts/stock-first-feature-payload/fluidd-server.py",
    "features/mainsail/server.py": "scripts/stock-first-feature-payload/mainsail-server.py",
    "features/camera/server.py": "scripts/stock-first-feature-payload/camera-server.py",
    "features/camera/gateway.py": "scripts/stock-first-feature-payload/camera-gateway.py",
    "features/camera/viewer.html": "scripts/stock-first-feature-payload/camera-viewer.html",
    "features/camera/viewer.css": "scripts/stock-first-feature-payload/camera-viewer.css",
    "features/camera/viewer.js": "scripts/stock-first-feature-payload/camera-viewer.js",
    "features/camera/webcam_registry.py": "scripts/stock-first-feature-payload/camera-webcam-registry.py",
    "features/camera/nginx_routes.py": "scripts/stock-first-feature-payload/camera-nginx-routes.py",
    "features/camera/go2rtc.yaml.template": "scripts/stock-first-feature-payload/camera-go2rtc.yaml.template",
    "features/timelapse/component.py": "scripts/stock-first-feature-payload/timelapse-component.py",
    "features/timelapse/lifecycle.py": "scripts/stock-first-feature-payload/timelapse-lifecycle.py",
    "features/timelapse/standalone.py": "scripts/stock-first-feature-payload/timelapse-standalone-server.py",
    "features/timelapse/standalone-manifest.json": "scripts/stock-first-feature-payload/timelapse-standalone-manifest.json",
    "scripts/integrity/stock-baseline.py": "scripts/integrity/stock-baseline.py",
    "scripts/integrity/stock-integrity-check.py": "scripts/integrity/stock-integrity-check.py",
    "moonraker-candidate/moonraker-v0.11.0-source-manifest.json":
        "references/moonraker-v0.11.0-source-manifest.json",
}
REFERENCE_FILES = (
    "stock-baseline-v3.json", "stock-baseline-v3.json.sha256",
    "stock-config-inventory-v3.json",
    "stock-config-inventory-v3.json.sha256",
)
CANDIDATE_FILES = ("candidate.json", "inventory.json", "approval-digests.json")
FEATURE_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
CORE_FEATURE_ID = "stock-first-core"
FEATURES_DIR = "features"
FLUIDD_PRESENTATION_KEYS = frozenset((
    "schema", "native_root", "native_view", "target", "public_source",
    "native_tree_sha256", "public_tree_sha256", "package_sha256",
    "reference_identity_sha256", "reference_manifest_sha256"))
CAMERA_WEBCAM_KEYS = frozenset((
    "name", "location", "service", "target_fps", "stream_url",
    "snapshot_url", "flip_horizontal", "flip_vertical", "rotation"))
CAMERA_OWNER_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
CAMERA_HOST_RE = re.compile(r"^[A-Za-z0-9.-]{1,253}$")
CAMERA_LEGACY_STREAM_RE = re.compile(r"^http://([A-Za-z0-9.-]{1,253}):4410/$")
CAMERA_STREAM_URL = "/go2rtc/api/webrtc?src=k2plus"
CAMERA_PREVIOUS_MISSING_API_URL = "/go2rtc/webrtc?src=k2plus"
CAMERA_SNAPSHOT_URL = "/go2rtc/api/frame.jpeg?src=k2plus"
FLUIDD_NATIVE_ROOT = "/usr/share/fluidd"
FLUIDD_NATIVE_VIEW = "/mnt/UDISK/.stock-first-fluidd-native-view"
FLUIDD_PUBLIC_PREFIX = "/tmp/stock-first-fluidd-"
PROCD_FEATURE_RESOURCES = {
    "octoeverywhere": {
        "/etc/init.d/stock-first-octoeverywhere": ("file", 0o755, None),
        "/etc/rc.d/S100stock-first-octoeverywhere": ("symlink", 0o777, "../init.d/stock-first-octoeverywhere"),
        "/etc/rc.d/K16stock-first-octoeverywhere": ("symlink", 0o777, "../init.d/stock-first-octoeverywhere"),
    },
    "mobileraker": {
        "/etc/init.d/stock-first-mobileraker": ("file", 0o755, None),
        "/etc/rc.d/S101stock-first-mobileraker": ("symlink", 0o777, "../init.d/stock-first-mobileraker"),
        "/etc/rc.d/K17stock-first-mobileraker": ("symlink", 0o777, "../init.d/stock-first-mobileraker"),
    },
    "github-backup": {
        "/etc/init.d/stock-first-github-backup": ("file", 0o755, None),
        "/etc/rc.d/S99stock-first-github-backup": ("symlink", 0o777,
            "../init.d/stock-first-github-backup"),
        "/etc/rc.d/K15stock-first-github-backup": ("symlink", 0o777,
            "../init.d/stock-first-github-backup"),
    },
    "timelapse-standalone": {
        "/etc/init.d/stock-first-timelapse-standalone": ("file", 0o755, None),
        "/etc/rc.d/S98stock-first-timelapse-standalone": ("symlink", 0o777,
            "../init.d/stock-first-timelapse-standalone"),
        "/etc/rc.d/K13stock-first-timelapse-standalone": ("symlink", 0o777,
            "../init.d/stock-first-timelapse-standalone"),
    },
    "fluidd": {
        "/etc/init.d/stock-first-fluidd": ("file", 0o755, None),
        "/etc/rc.d/S95stock-first-fluidd": ("symlink", 0o777,
                                              "../init.d/stock-first-fluidd"),
        "/etc/rc.d/K10stock-first-fluidd": ("symlink", 0o777,
                                              "../init.d/stock-first-fluidd"),
    },
    "mainsail": {
        "/etc/init.d/stock-first-mainsail": ("file", 0o755, None),
        "/etc/rc.d/S96stock-first-mainsail": ("symlink", 0o777,
                                                "../init.d/stock-first-mainsail"),
        "/etc/rc.d/K11stock-first-mainsail": ("symlink", 0o777,
                                                "../init.d/stock-first-mainsail"),
    },
    "camera": {
        "/etc/init.d/stock-first-camera": ("file", 0o755, None),
        "/etc/rc.d/S97stock-first-camera": ("symlink", 0o777,
                                              "../init.d/stock-first-camera"),
        "/etc/rc.d/K12stock-first-camera": ("symlink", 0o777,
                                              "../init.d/stock-first-camera"),
    },
}
CORE_UPDATE_JOURNAL = ".stock-first-core-update-transaction.json"
FEATURE_UPDATE_JOURNAL = ".stock-first-feature-transaction.json"
PROCD_STATE_JOURNAL = ".stock-first-procd-transaction.json"
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
DEVICE_MODEL_CODES = {
    # These are the native configuration families in Creality's official
    # K2_Series_Klipper/config tree. F008 is the verified K2 Plus mapping.
    # Other family codes are reported as codes until their commercial names
    # and Helper Script compatibility are independently verified.
    "F008": "Creality K2 Plus",
    "F012": "Creality K2 series (F012)",
    "F021": "Creality K2 series (F021)",
}
VERIFIED_FIRMWARE_BUILDS = {
    "394cf7409cbacbd84c15bd148d28c4bcf4946c6f82551070637c659f539a6407": {
        "firmware": "1.1.8.0",
        "validation": "PHYSICALLY VERIFIED",
    },
}
COMPATIBILITY_REGISTRY = {
    "core": {
        "model_codes": frozenset(("F008",)),
        "os_family": "OpenWrt",
        "required_platform": "linux",
        "required_capabilities": frozenset((
            "read-only-rom", "root", "linux-flock", "linux-atomic-rename",
            "native-stock-checker", "native-python-runtime")),
    },
    "features": {},
}
DEVICE_TREE_MODEL_PATHS = (
    "/proc/device-tree/model",
    "/sys/firmware/devicetree/base/model",
    "/tmp/sysinfo/model",
)
NETWORK_TOOL_PATH = "/sbin:/usr/sbin:/bin:/usr/bin"
FIRMWARE_ENV_TOOL_PATHS = (
    "/usr/sbin/fw_printenv", "/sbin/fw_printenv",
    "/usr/bin/fw_printenv", "/bin/fw_printenv",
)
SYSTEM_FIRMWARE_VERSION_PATH = (
    "/mnt/UDISK/creality/userdata/config/system_version.json")
FIRMWARE_VERSION_RE = re.compile(
    r"^[0-9]+(?:\.[0-9]+){1,3}(?:[-+][A-Za-z0-9.-]+)?$")
CFS_UNIT_KEY_RE = re.compile(r"^T[1-9][0-9]*$")
LEGACY_BYTECODE_SOURCES = (
    "scripts/integrity/stock-baseline.py",
    "scripts/integrity/stock-integrity-check.py",
)
LEGACY_BYTECODE_PATHS = frozenset(path + "c" for path in LEGACY_BYTECODE_SOURCES)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True).encode("utf-8")


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_bytes(path):
    with open(path, "rb") as stream:
        return stream.read()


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
    mode = stat.S_IMODE(info.st_mode)
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or
            info.st_gid != 0 or info.st_nlink != 1 or mode & 0o022 or
            (exact_mode is not None and mode != exact_mode)):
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


def write_exclusive(path, data, mode=0o600, *, capture_identity=False):
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    fd = os.open(path, flags, mode)
    try:
        os.fchown(fd, 0, 0)
        os.fchmod(fd, mode)
        with os.fdopen(fd, "wb", closefd=False) as stream:
            if stream.write(data) != len(data):
                raise RuntimeError("An owned file write was incomplete.")
            stream.flush()
            os.fsync(fd)
        if capture_identity:
            return _registry_file_stamp(os.fstat(fd))
    finally:
        os.close(fd)


def registry_digest(registry):
    return hashlib.sha256(canonical(registry)).hexdigest()


def validate_registry_data(registry, app_root, verify_files=True):
    if (not isinstance(registry, dict) or set(registry) != {
            "schema", "transaction_state", "features"} or
            type(registry["schema"]) is not int or registry["schema"] != 1 or
            registry["transaction_state"] != "committed" or
            not isinstance(registry["features"], dict)):
        raise RuntimeError("Ownership registry structure is invalid")
    app_root = os.path.abspath(app_root)
    all_paths = set()
    for feature_id, feature in registry["features"].items():
        feature_keys = (set(feature) if isinstance(feature, dict) else set())
        base_feature_keys = {"version", "transaction_state", "owned_paths"}
        accepted_feature_keys = {
            frozenset(base_feature_keys),
            frozenset(base_feature_keys | {"runtime"}),
            frozenset(base_feature_keys | {"service_resources"}),
            frozenset(base_feature_keys | {"runtime", "service_resources"}),
            frozenset(base_feature_keys | {"presentation"}),
            frozenset(base_feature_keys | {"runtime", "presentation"}),
            frozenset(base_feature_keys | {"service_resources", "presentation"}),
            frozenset(base_feature_keys | {"runtime", "service_resources", "presentation"}),
            frozenset(base_feature_keys | {"webcam"}),
            frozenset(base_feature_keys | {"runtime", "webcam"}),
            frozenset(base_feature_keys | {"webcam", "nginx_route"}),
            frozenset(base_feature_keys | {"runtime", "webcam", "nginx_route"}),
            frozenset(base_feature_keys | {"service_resources", "webcam", "nginx_route"}),
            frozenset(base_feature_keys | {"runtime", "service_resources", "webcam", "nginx_route"}),
            frozenset(base_feature_keys | {"service_resources", "webcam"}),
            frozenset(base_feature_keys | {"runtime", "service_resources", "webcam"}),
        }
        if (not isinstance(feature_id, str) or not FEATURE_ID_RE.fullmatch(feature_id) or
                not isinstance(feature, dict) or frozenset(feature_keys) not in accepted_feature_keys or
                not isinstance(feature["version"], str) or
                feature["transaction_state"] not in ("committed", "disabled", "active") or
                not isinstance(feature["owned_paths"], list)):
            raise RuntimeError("Ownership registry feature is invalid")
        if "presentation" in feature:
            presentation = feature["presentation"]
            if (feature_id != "fluidd" or feature["version"] != "1.38.1" or
                    not isinstance(presentation, dict) or
                    set(presentation) != FLUIDD_PRESENTATION_KEYS or
                    type(presentation["schema"]) is not int or presentation["schema"] != 1 or
                    presentation["native_root"] != FLUIDD_NATIVE_ROOT or
                    presentation["target"] != FLUIDD_NATIVE_ROOT or
                    presentation["native_view"] != FLUIDD_NATIVE_VIEW or
                    not isinstance(presentation["public_source"], str) or
                    not presentation["public_source"].startswith(FLUIDD_PUBLIC_PREFIX) or
                    len(presentation["public_source"]) != len(FLUIDD_PUBLIC_PREFIX) + 64 or
                    not SHA_RE.fullmatch(presentation["public_source"][len(FLUIDD_PUBLIC_PREFIX):]) or
                    not all(SHA_RE.fullmatch(str(presentation[name])) for name in (
                        "native_tree_sha256", "public_tree_sha256", "package_sha256",
                        "reference_identity_sha256", "reference_manifest_sha256")) or
                    presentation["public_source"] !=
                    FLUIDD_PUBLIC_PREFIX + presentation["package_sha256"]):
                raise RuntimeError("Fluidd presentation ownership is invalid")
            if verify_files:
                manifest_path = os.path.join(
                    app_root, FEATURES_DIR, "fluidd", "manifest.json")
                manifest = load_json_unique(manifest_path)
                if (not isinstance(manifest, dict) or
                        manifest.get("schema") != 1 or
                        manifest.get("version") != "1.38.1" or
                        manifest.get("package_sha256") != presentation["package_sha256"]):
                    raise RuntimeError("Fluidd presentation does not match the owned official package")
        if "webcam" in feature:
            webcam = feature["webcam"]
            entry = webcam.get("entry") if isinstance(webcam, dict) else None
            legacy_match = CAMERA_LEGACY_STREAM_RE.fullmatch(
                entry.get("stream_url", "") if isinstance(entry, dict) else "")
            legacy_host = legacy_match.group(1) if legacy_match else ""
            current_entry = (
                isinstance(entry, dict) and
                entry.get("service") == "webrtc-go2rtc" and
                entry.get("stream_url") == CAMERA_STREAM_URL and
                entry.get("snapshot_url") == CAMERA_SNAPSHOT_URL)
            previous_missing_api_entry = (
                isinstance(entry, dict) and
                entry.get("service") == "webrtc-go2rtc" and
                entry.get("stream_url") == CAMERA_PREVIOUS_MISSING_API_URL and
                entry.get("snapshot_url") == CAMERA_SNAPSHOT_URL)
            legacy_entry = (
                isinstance(entry, dict) and entry.get("service") == "iframe" and
                bool(legacy_host) and entry.get("snapshot_url") in (
                    "", "http://{}:4410/snapshot.jpg".format(legacy_host)))
            host = legacy_host
            if webcam is not None:
                owner_id = webcam.get("owner_id") if isinstance(webcam, dict) else None
                if (feature_id != "camera" or feature["version"] != "1.9.15" or
                        not isinstance(webcam, dict) or set(webcam) != {"owner_id", "name", "entry"} or
                        not isinstance(owner_id, str) or not CAMERA_OWNER_RE.fullmatch(owner_id) or
                        webcam.get("name") != "Stock First Camera" or
                        not isinstance(entry, dict) or set(entry) != CAMERA_WEBCAM_KEYS or
                        entry.get("name") != webcam["name"] or
                        entry.get("location") != "printer" or
                        not (current_entry or previous_missing_api_entry or legacy_entry) or
                        type(entry.get("target_fps")) is not int or entry["target_fps"] != 15 or
                        type(entry.get("flip_horizontal")) is not bool or entry["flip_horizontal"] or
                        type(entry.get("flip_vertical")) is not bool or entry["flip_vertical"] or
                        type(entry.get("rotation")) is not int or entry["rotation"] != 0):
                    raise RuntimeError("Camera webcam ownership record is invalid")
                if verify_files:
                    camera_path = os.path.join(app_root, FEATURES_DIR, "camera", "camera.json")
                    camera = load_json_unique(camera_path)
                    if (not isinstance(camera, dict) or set(camera) != {"schema", "owner_id", "printer_host"} or
                            type(camera.get("schema")) is not int or camera["schema"] != 1 or
                            camera.get("owner_id") != owner_id or
                            not isinstance(camera.get("printer_host"), str) or
                            not CAMERA_HOST_RE.fullmatch(camera["printer_host"]) or
                            (legacy_host and camera.get("printer_host") != legacy_host)):
                        raise RuntimeError("Camera webcam ownership does not match its installed identity")
            elif (feature_id != "camera" or feature["version"] != "1.9.15" or
                  feature.get("transaction_state") != "disabled"):
                raise RuntimeError("Only disabled Camera Support may have no native webcam record")
        if "nginx_route" in feature:
            route = feature["nginx_route"]
            if (feature_id != "camera" or feature["version"] != "1.9.15" or
                    "webcam" not in feature or not isinstance(route, dict) or
                    set(route) != {"schema", "path", "original_b64", "original_sha256",
                                   "routed_sha256", "mode", "uid", "gid", "atime_ns", "mtime_ns",
                                   "xattrs"}):
                raise RuntimeError("Camera nginx route ownership is invalid")
            helper_rel = "scripts/stock-first-feature-payload/camera-nginx-routes.py"
            core = registry["features"].get(CORE_FEATURE_ID, {})
            helper_entry = next((entry for entry in core.get("owned_paths", [])
                                 if entry.get("path") == helper_rel), None)
            route_path = os.path.join(app_root, helper_rel)
            if (not isinstance(helper_entry, dict) or
                    helper_entry.get("uid") != 0 or helper_entry.get("gid") != 0 or
                    helper_entry.get("mode") not in (0o600, 0o700) or
                    not os.path.isfile(route_path) or
                    os.path.islink(route_path) or
                    (verify_files and (sha256_file(route_path) != helper_entry.get("sha256") or
                                       stat.S_IMODE(os.stat(route_path).st_mode) != helper_entry["mode"]))):
                raise RuntimeError("Camera nginx recovery helper is not core-owned")
            _validate_camera_route_metadata(route)
            if verify_files:
                verify_camera_route_receipt(
                    route, route_path, helper_entry, content_verified=True)
        if feature_id == "timelapse":
            if (feature["version"] != "1.0.0" or
                    feature["transaction_state"] not in ("active", "disabled") or
                    feature_keys != base_feature_keys or len(feature["owned_paths"]) != 1 or
                    not isinstance(feature["owned_paths"][0], dict) or
                    feature["owned_paths"][0].get("path") != "features/timelapse/component.py" or
                    feature["owned_paths"][0].get("mode") != 0o600):
                raise RuntimeError("Timelapse ownership is invalid")
        if feature_id == "timelapse-standalone":
            expected = {"features/timelapse-standalone/" + name for name in
                        ("server.py", "component.py", "manifest.json")}
            if (feature["version"] != "2.1.0" or
                    feature_keys not in (base_feature_keys, base_feature_keys | {"service_resources"}) or
                    {item.get("path") for item in feature["owned_paths"]} != expected or
                    any(item.get("mode") != 0o600 for item in feature["owned_paths"])):
                raise RuntimeError("Standalone timelapse ownership is invalid")
        if feature["transaction_state"] == "active":
            runtime = feature.get("runtime")
            service_active = (feature_id in PROCD_FEATURE_RESOURCES and
                              isinstance(feature.get("service_resources"), list) and
                              bool(feature.get("service_resources")) and
                              "runtime" not in feature)
            if feature_id == "timelapse":
                if runtime is not None:
                    raise RuntimeError("Timelapse cannot own a separate process")
            elif service_active:
                pass
            elif (feature_id not in PROCD_FEATURE_RESOURCES or not isinstance(runtime, dict) or
                    set(runtime) != {
                        "pid", "start_ticks", "boot_id", "executable",
                        "executable_sha256", "argv_sha256", "server_sha256",
                        "package_sha256", "port"} or
                    type(runtime["pid"]) is not int or runtime["pid"] <= 1 or
                    type(runtime["start_ticks"]) is not int or runtime["start_ticks"] <= 0 or
                    not isinstance(runtime["boot_id"], str) or
                    not re.fullmatch(r"[0-9a-f-]{36}", runtime["boot_id"]) or
                    not isinstance(runtime["executable"], str) or
                    not runtime["executable"].startswith("/") or
                    any(not SHA_RE.fullmatch(str(runtime[name])) for name in (
                        "executable_sha256", "argv_sha256", "server_sha256",
                        "package_sha256")) or
                    type(runtime["port"]) is not int or
                    not 1 <= runtime["port"] <= 65535):
                raise RuntimeError("Active feature process identity is invalid")
            if feature_id == "camera" and "webcam" not in feature:
                raise RuntimeError("Active Camera Support has no native webcam ownership record")
        elif "runtime" in feature:
            raise RuntimeError("Disabled feature contains stale process identity")
        if (feature_id == CORE_FEATURE_ID and
                feature["transaction_state"] != "committed"):
            raise RuntimeError("The Stock First core cannot be disabled")
        if (feature_id == CORE_FEATURE_ID and
                not CORE_VERSION_RE.fullmatch(feature["version"])):
            raise RuntimeError("Ownership registry core version is invalid")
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
            if verify_files:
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
            if feature_id != CORE_FEATURE_ID and (
                    not relative.startswith(f"{FEATURES_DIR}/{feature_id}/") or
                    item["mode"] not in (0o600, 0o700)):
                raise RuntimeError("Optional feature files must use their private owned directory.")
            if feature_id == CORE_FEATURE_ID and relative.startswith(FEATURES_DIR + "/"):
                raise RuntimeError("The core cannot own optional feature files.")
            if verify_files:
                secure_file(absolute, item["mode"])
                if sha256_file(absolute) != item["sha256"]:
                    raise RuntimeError("Owned file hash differs from registry")
        resources = feature.get("service_resources", [])
        if not isinstance(resources, list):
            raise RuntimeError("Owned service resource registry is invalid")
        allowed_resources = PROCD_FEATURE_RESOURCES.get(feature_id, {})
        resource_paths = set()
        for item in resources:
            if not isinstance(item, dict) or set(item) not in (
                    {"path", "type", "sha256", "mode", "uid", "gid"},
                    {"path", "type", "sha256", "mode", "uid", "gid", "target"}):
                raise RuntimeError("Owned service resource metadata is invalid")
            path = item["path"]
            expected = allowed_resources.get(path)
            if (not isinstance(path, str) or expected is None or path in resource_paths or
                    item["type"] != expected[0] or item["mode"] != expected[1] or
                    type(item["uid"]) is not int or item["uid"] != 0 or
                    type(item["gid"]) is not int or item["gid"] != 0 or
                    not isinstance(item["sha256"], str) or
                    not SHA_RE.fullmatch(item["sha256"])):
                raise RuntimeError("Service resource is outside its exact allowlist")
            resource_paths.add(path)
            if expected[0] == "symlink":
                if set(item) != {"path", "type", "sha256", "mode", "uid", "gid", "target"} or item["target"] != expected[2]:
                    raise RuntimeError("Service boot link target is invalid")
            elif set(item) != {"path", "type", "sha256", "mode", "uid", "gid"}:
                raise RuntimeError("Service definition metadata is invalid")
            if verify_files:
                current = "/"
                components = path.strip("/").split("/")
                for component in components[:-1]:
                    current = os.path.join(current, component)
                    info = os.lstat(current)
                    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or
                            info.st_gid != 0 or stat.S_IMODE(info.st_mode) & 0o022):
                        raise RuntimeError("Service resource parent is not secure")
                info = os.lstat(path)
                if (info.st_uid != item["uid"] or info.st_gid != item["gid"] or
                        stat.S_IMODE(info.st_mode) != item["mode"]):
                    raise RuntimeError("Service resource metadata differs from registry")
                if item["type"] == "file":
                    if not stat.S_ISREG(info.st_mode) or sha256_file(path) != item["sha256"]:
                        raise RuntimeError("Service definition differs from registry")
                elif (not stat.S_ISLNK(info.st_mode) or os.readlink(path) != item["target"] or
                      hashlib.sha256(item["target"].encode("utf-8")).hexdigest() != item["sha256"]):
                    raise RuntimeError("Service boot link differs from registry")
        if resources:
            expected_paths = {"/etc/init.d/stock-first-" + feature_id}
            if feature["transaction_state"] == "active":
                expected_paths = set(allowed_resources)
            if resource_paths != expected_paths:
                raise RuntimeError("Service resources do not match enabled state")
    return True


def _stop_fluidd_supervisor_preserving_route(service, install_root, init_path,
                                              feature, runner, timeout):
    """Stop only the verified procd instance without the legacy route hook.

    The installed init script's service_stopped hook restores native Fluidd.
    During a journaled core exchange the verified presentation must stay mounted.
    Use the same procd deletion as rc.common, after checking the exact registered
    definition and live instance. Normal feature stops still run the hook.
    """
    import shlex

    entries = [item for item in feature.get("service_resources", [])
               if isinstance(item, dict) and item.get("path") == init_path]
    if len(entries) != 1:
        raise RuntimeError("The Fluidd init definition is not uniquely registered")
    service._verify_procd_entry(entries[0])
    definition = read_bytes(init_path)
    if definition != service.procd_init_bytes(install_root):
        raise RuntimeError("The registered Fluidd init definition is not supported")
    commands = [shlex.split(line.strip())[2:] for line in
                definition.decode("ascii").splitlines()
                if line.strip().startswith("procd_set_param command ")]
    if len(commands) != 1:
        raise RuntimeError("The Fluidd procd command is ambiguous")

    def ubus(method, payload):
        result = runner(["ubus", "call", "service", method, json.dumps(payload)],
                        check=False, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                        text=True, timeout=min(timeout, 5))
        if result.returncode != 0:
            raise RuntimeError("The registered Fluidd procd {} failed".format(method))
        return result.stdout

    name = "stock-first-fluidd"
    try:
        live = json.loads(ubus("list", {"name": name, "verbose": True}),
                          object_pairs_hook=_unique_json_object)
        supervisors = service._find_fluidd_route_supervisors(
            install_root, verify_executable_content=False)
        # Recovery may resume after procd has already stopped this exact
        # service. The route is checked by the caller before this helper.
        if live == {} and not supervisors:
            return
        instances = live[name]["instances"]
        if not isinstance(instances, dict) or len(instances) != 1:
            raise ValueError("ambiguous instances")
        instance = next(iter(instances.values()))
        if (instance.get("command") != commands[0] or
                instance.get("running") is not True or
                type(instance.get("pid")) is not int or len(supervisors) != 1 or
                supervisors[0]["pid"] != instance["pid"]):
            raise ValueError("unexpected instance identity")
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        raise RuntimeError("The live Fluidd procd identity is not verified") from error
    ubus("delete", {"name": name})
    deadline = time.monotonic() + 10.0  # matches the registered procd term_timeout
    while service._find_fluidd_route_supervisors(
            install_root, verify_executable_content=False):
        if time.monotonic() >= deadline:
            raise RuntimeError("The registered Fluidd supervisor did not stop")
        time.sleep(0.1)
    try:
        remaining = json.loads(ubus("list", {"name": name, "verbose": True}),
                               object_pairs_hook=_unique_json_object)
    except ValueError as error:
        raise RuntimeError("The Fluidd procd stop could not be verified") from error
    if remaining:
        raise RuntimeError("The Fluidd procd service remains registered after stop")


def manage_registered_addon_services(registry, action, *, install_root=None,
                                     runner=subprocess.run, timeout=20,
                                     fluidd_route_restorer=None, progress=None,
                                     feature_ids=None,
                                     allow_pending_core_update=False,
                                     preserve_fluidd_route=False,
                                     verified_registry=None,
                                     verified_mount_identity=None):
    """Manage exact registered add-on services concurrently and verify each."""
    import urllib.request
    if action not in ("start", "stop", "verify"):
        raise RuntimeError("Invalid managed service action")
    selected = None if feature_ids is None else set(feature_ids)
    if (selected is not None and
            (not selected or not selected.issubset(PROCD_FEATURE_RESOURCES))):
        raise RuntimeError("The selected managed service set is invalid")
    install_root = os.path.abspath(install_root or
                                  "/mnt/UDISK/stock-first-helper")
    if (allow_pending_core_update and
            action != "start"):
        raise RuntimeError("Transaction route preparation is valid only when starting services")
    if (type(preserve_fluidd_route) is not bool or
            (preserve_fluidd_route and
             (action != "stop" or selected is None or "fluidd" not in selected or
              verified_registry is None or verified_mount_identity is None))):
        raise RuntimeError("Fluidd route preservation requires verified stop context")

    def validate_core_update_exchange():
        udisk_root = os.path.dirname(install_root)
        journal_path = os.path.join(udisk_root, CORE_UPDATE_JOURNAL)
        if not os.path.lexists(journal_path):
            return False
        secure_file(journal_path, exact_mode=0o600)
        journal = load_json_unique(journal_path)
        if isinstance(journal, dict) and journal.get("schema") == 4:
            _load_core_components()._load(_core_api(), udisk_root, install_root)
            return True
        if (not isinstance(journal, dict) or set(journal) != {
                "schema", "stage", "previous", "incoming", "feature_tree"} or
                type(journal.get("schema")) is not int or journal["schema"] != 2 or
                not isinstance(journal.get("stage"), str) or
                not re.fullmatch(r"\.stock-first-update-[A-Za-z0-9_-]+",
                                 journal["stage"]) or
                any(type(journal.get(key)) is not int or journal[key] <= 0
                    for key in ("previous", "incoming")) or
                journal["previous"] == journal["incoming"]):
            raise RuntimeError("The pending core-update journal is invalid")
        stage = os.path.join(udisk_root, journal["stage"])
        current_inode = _update_tree_inode(install_root)
        stage_inode = _update_tree_inode(stage)
        if ((current_inode, stage_inode) not in (
                (journal["incoming"], journal["previous"]),
                (journal["previous"], journal["incoming"]))):
            raise RuntimeError("Core-update roots do not match the durable journal")
        return True

    transaction_route_authorized = (
        validate_core_update_exchange()
        if allow_pending_core_update or preserve_fluidd_route else False)
    if preserve_fluidd_route and not transaction_route_authorized:
        raise RuntimeError("Fluidd route preservation requires a verified core-update journal")
    active = []
    for feature_id, feature in registry.get("features", {}).items():
        if selected is not None and feature_id not in selected:
            continue
        if feature.get("transaction_state") != "active":
            continue
        resources = feature.get("service_resources", [])
        allowed = PROCD_FEATURE_RESOURCES.get(feature_id, {})
        init_path = "/etc/init.d/stock-first-{}".format(feature_id)
        entry = next((item for item in resources
                      if isinstance(item, dict) and item.get("path") == init_path), None)
        if allowed.get(init_path, (None,))[0] != "file" or entry is None:
            raise RuntimeError("An active add-on service lacks exact registered procd ownership")
        active.append((feature_id, init_path))

    if (preserve_fluidd_route and
            not any(feature_id == "fluidd" for feature_id, _path in active)):
        raise RuntimeError("The verified Fluidd service is not active for route preservation")

    verified_health_registry = None
    verified_health_mount = None
    if verified_registry is not None or verified_mount_identity is not None:
        if (not isinstance(verified_registry, dict) or
                not isinstance(verified_mount_identity, dict)):
            raise RuntimeError("The scoped service health context is incomplete")
        registry_path = os.path.join(install_root, REGISTRY_NAME)
        secure_file(registry_path, 0o600)
        live_registry = load_json_unique(registry_path)
        validate_registry_data(live_registry, install_root, verify_files=False)
        if live_registry != verified_registry:
            raise RuntimeError("The ownership registry changed after transaction verification")
        for feature_id, _init_path in active:
            if live_registry.get("features", {}).get(feature_id) != \
                    registry.get("features", {}).get(feature_id):
                raise RuntimeError("The selected service state differs from the verified registry")
        if _update_mount_identity(install_root) != verified_mount_identity:
            raise RuntimeError("The installation mount changed after transaction verification")
        verified_health_registry = live_registry
        verified_health_mount = verified_mount_identity
    def run_service_action(feature_id, init_path):
        started = time.monotonic()
        preserve = action == "stop" and feature_id == "fluidd" and preserve_fluidd_route
        if preserve:
            service_path = os.path.join(
                install_root, "scripts", "stock-first-feature-service.py")
            spec = importlib.util.spec_from_file_location(
                "stock_first_verified_fluidd_route_preservation", service_path)
            if spec is None or spec.loader is None:
                raise RuntimeError("Fluidd route verification support is unavailable")
            service = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(service)
            configure = getattr(service, "configure_feature", None)
            load_mounts = getattr(service, "_load_fluidd_mounts", None)
            if configure is None or load_mounts is None:
                raise RuntimeError("Fluidd route cannot be verified for preservation")
            configure("fluidd")
            feature = registry.get("features", {}).get("fluidd", {})
            presentation = feature.get("presentation")
            if not isinstance(presentation, dict):
                raise RuntimeError("The verified Fluidd presentation is unavailable")
            mounts = load_mounts(install_root, registry, verify_content=False)
            if not mounts.fluidd_mount_active(
                    presentation["native_view"], presentation["public_source"],
                    presentation["target"], expected_native_digest=None,
                    expected_full_digest=None):
                raise RuntimeError("The registered Fluidd route is not active before service stop")
            _stop_fluidd_supervisor_preserving_route(
                service, install_root, init_path, feature, runner, timeout)
        else:
            result = runner([init_path, action], check=False,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True, timeout=timeout)
            if result.returncode != 0:
                raise RuntimeError("Registered add-on service {} failed to {}".format(
                    feature_id, action))
        if (action == "stop" and feature_id == "fluidd" and
                not preserve_fluidd_route):
            if fluidd_route_restorer is not None:
                fluidd_route_restorer(install_root, registry)
            else:
                service_path = os.path.join(
                    install_root, "scripts", "stock-first-feature-service.py")
                spec = importlib.util.spec_from_file_location(
                    "stock_first_bootstrap_fluidd_route_restore", service_path)
                if spec is None or spec.loader is None:
                    raise RuntimeError("Fluidd route recovery support is unavailable")
                service = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(service)
                configure = getattr(service, "configure_feature", None)
                if configure is not None:
                    configure("fluidd")
                restore = getattr(service, "restore_registered_fluidd_route", None)
                if restore is not None:
                    restore(install_root)
        return feature_id, time.monotonic() - started

    if active:
        # Keep the executor import lazy for startup/menu, but share it between
        # lifecycle actions and read-only scoped verification.
        from concurrent.futures import ThreadPoolExecutor
    if active and action != "verify":
        # These independently owned services use distinct processes and ports.
        # Fluidd's route restoration remains bound to its own completed stop
        # action; Moonraker, Klipper, and Creality services are not managed here.
        with ThreadPoolExecutor(max_workers=len(active)) as pool:
            action_timings = list(pool.map(
                lambda item: run_service_action(*item), active))
        if progress is not None:
            for feature_id, elapsed in action_timings:
                progress.progress("[TIME] Registered {} {}: {:.3f} s".format(
                    feature_id.capitalize(), action, elapsed))
        if transaction_route_authorized and any(
                feature_id == "fluidd" for feature_id, _init_path in active):
            service_path = os.path.join(
                install_root, "scripts", "stock-first-feature-service.py")
            spec = importlib.util.spec_from_file_location(
                "stock_first_transaction_fluidd_route", service_path)
            if spec is None or spec.loader is None:
                raise RuntimeError("Fluidd transaction route support is unavailable")
            service = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(service)
            configure = getattr(service, "configure_feature", None)
            prepare_route = getattr(
                service, "ensure_registered_fluidd_route", None)
            if configure is None:
                raise RuntimeError("Fluidd cannot safely prepare its registered transaction route")
            configure("fluidd")
            prepare_started = time.monotonic()
            if preserve_fluidd_route:
                # The verified mount must survive the supervisor stop. Never
                # republish the distribution to hide an unexpected change.
                pass
            elif prepare_route is not None:
                prepare_route(install_root, registry)
            else:
                # The currently installed service module may predate this
                # helper. Reuse its original registered route publisher so a
                # candidate recovery can safely repair that exact prior root.
                feature = registry.get("features", {}).get("fluidd", {})
                presentation = feature.get("presentation")
                activate = getattr(service, "_activate_fluidd_route", None)
                load_mounts = getattr(service, "_load_fluidd_mounts", None)
                if not presentation or activate is None or load_mounts is None:
                    raise RuntimeError("Fluidd cannot safely prepare its registered transaction route")
                mounts = load_mounts(install_root, registry, verify_content=False)
                if not mounts.fluidd_mount_active(
                        presentation["native_view"], presentation["public_source"],
                        presentation["target"], expected_native_digest=None,
                        expected_full_digest=None):
                    activate(install_root, registry, presentation)
                if not mounts.fluidd_mount_active(
                        presentation["native_view"], presentation["public_source"],
                        presentation["target"], expected_native_digest=None,
                        expected_full_digest=None):
                    raise RuntimeError("The registered Full Fluidd route did not activate")
            if progress is not None:
                progress.progress("[TIME] Registered Fluidd transaction route: {:.3f} s".format(
                    time.monotonic() - prepare_started))
            load_mounts = getattr(service, "_load_fluidd_mounts", None)
            if load_mounts is None:
                raise RuntimeError("Fluidd transaction route identity support is unavailable")
            feature = registry.get("features", {}).get("fluidd", {})
            presentation = feature.get("presentation")
            if not isinstance(presentation, dict):
                raise RuntimeError("The registered Fluidd presentation is unavailable")
            mounts = load_mounts(install_root, registry, verify_content=False)
            if not mounts.fluidd_mount_active(
                    presentation["native_view"], presentation["public_source"],
                    presentation["target"], expected_native_digest=None,
                    expected_full_digest=None):
                raise RuntimeError("The registered Full Fluidd route did not survive transaction preparation")
            with urllib.request.urlopen(
                    "http://127.0.0.1:4408/", timeout=1.0) as response:
                if response.status != 200:
                    raise RuntimeError("The verified Full Fluidd route is not responding")
    if action in ("start", "verify"):
        # Each feature needs its own configured service module, but all health
        # probes read the same installed bootstrap. Do not compile and import
        # that large module separately in each concurrent worker.
        import threading
        bootstrap_lock = threading.Lock()
        shared_bootstrap = []

        def health_bootstrap(service):
            with bootstrap_lock:
                if not shared_bootstrap:
                    shared_bootstrap.append(service._load_bootstrap_module(install_root))
                return shared_bootstrap[0]

        def verify_service(feature_id, _init_path):
            if feature_id not in PROCD_FEATURE_RESOURCES:
                return feature_id, 0.0, None
            started = time.monotonic()
            try:
                service_path = os.path.join(
                    install_root, "scripts", "stock-first-feature-service.py")
                spec = importlib.util.spec_from_file_location(
                    "stock_first_bootstrap_{}_health".format(feature_id), service_path)
                if spec is None or spec.loader is None:
                    raise RuntimeError("{} service health support is unavailable".format(
                        feature_id.capitalize()))
                service = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(service)
                configure = getattr(service, "configure_feature", None)
                if configure is not None:
                    configure(feature_id)
                health_timeout = getattr(service, "PROCD_HEALTH_TIMEOUT", 15.0)
                if (isinstance(health_timeout, bool) or
                        not isinstance(health_timeout, (int, float)) or
                        not 1.0 <= health_timeout <= 120.0):
                    raise RuntimeError("{} service health timeout is invalid".format(
                        feature_id.capitalize()))
                deadline = time.monotonic() + health_timeout
                while time.monotonic() < deadline:
                    scoped_health = getattr(
                        service, "SCOPED_POST_TRANSACTION_HEALTH", False)
                    if scoped_health:
                        if (verified_health_registry is None or
                                verified_health_mount is None):
                            raise RuntimeError(
                                "{} scoped readiness requires a verified transaction snapshot".format(
                                    feature_id.capitalize()))
                        if (configure is None and
                                getattr(service, "FEATURE_ID", None) != feature_id):
                            raise RuntimeError("The retained {} service profile is incompatible".format(
                                feature_id.capitalize()))
                        service_bootstrap = health_bootstrap(service)
                        # The update/recovery path has just verified the complete
                        # installation tree and ownership registry. All current
                        # service-managed features use the same bounded probe to
                        # recheck exact metadata and live feature state without
                        # rehashing payloads during the readiness poll.
                        healthy = service.procd_health(
                            install_root, service_bootstrap,
                            verified_transaction=True,
                            validated_registry=verified_health_registry,
                            verified_mount_identity=verified_health_mount)
                    elif feature_id == "fluidd":
                        if (configure is None and
                                getattr(service, "FEATURE_ID", None) != feature_id):
                            raise RuntimeError("The retained Fluidd service profile is incompatible")
                        # Older retained Fluidd modules do not expose the scoped
                        # probe; preserve their strict compatibility behavior.
                        service_bootstrap = health_bootstrap(service)
                        healthy = service.procd_health(
                            install_root, service_bootstrap)
                    else:
                        manifest_path = os.path.join(
                            install_root, "features", feature_id, "manifest.json")
                        manifest = load_json_unique(manifest_path)
                        expected = {"status": "ok", "feature": feature_id,
                                    "version": manifest.get("version"),
                                    "package_sha256": manifest.get("package_sha256")}
                        port = getattr(service, "RUNTIME_PORT", None)
                        if type(port) is not int:
                            raise RuntimeError("{} service port is invalid".format(
                                feature_id.capitalize()))
                        import urllib.request
                        with urllib.request.urlopen(
                                "http://127.0.0.1:{}/healthz".format(port),
                                timeout=1.0) as response:
                            value = json.loads(response.read(4096).decode("ascii"))
                        healthy = response.status == 200 and value == expected
                    if healthy:
                        return feature_id, time.monotonic() - started, None
                    time.sleep(0.1)
                raise RuntimeError("{} did not become healthy within {:.1f} seconds".format(
                    feature_id.capitalize(), health_timeout))
            except Exception as error:
                return feature_id, time.monotonic() - started, error

        # All services have been started before readiness checks begin. Probe
        # their independent endpoints together so a slow frontend does not
        # add its complete bounded timeout to every other feature's startup.
        if active:
            with ThreadPoolExecutor(max_workers=len(active)) as pool:
                health_timings = list(pool.map(
                    lambda item: verify_service(*item), active))
            failures = []
            if progress is not None:
                for feature_id, elapsed, error in health_timings:
                    progress.progress("[TIME] Registered {} readiness: {:.3f} s".format(
                        feature_id.capitalize(), elapsed))
                    if error is not None:
                        failures.append((feature_id, error))
            else:
                failures = [(feature_id, error) for feature_id, _elapsed, error
                            in health_timings if error is not None]
            if failures:
                raise RuntimeError("Registered add-on readiness failed: {}".format(
                    "; ".join("{}: {}".format(name.capitalize(), error)
                              for name, error in failures)))


# This exact transition changes only the supervisor's transaction guard.
# Already running supervisors need no restart to adopt it on their next start.
CORE_SERVICE_COMPATIBLE_HASHES = {
    "scripts/stock-first-feature-service.py": {
        ("ee14cbf64f676398397650ab4d87c8ccf61933837b7cf1f60a35759fe98f1fae",
         "71527360c82fdbaab9445a4bc345b20dee0d65c599030f9ea2bab82204678911"),
    },
}


def _affected_core_services(previous_registry, incoming_hashes):
    core = previous_registry.get("features", {}).get(CORE_FEATURE_ID)
    if not isinstance(core, dict) or not isinstance(core.get("owned_paths"), list):
        raise RuntimeError("The prior core registry cannot establish service dependencies")
    installed = {item.get("path"): item.get("sha256") for item in core["owned_paths"]}
    affected = set()
    for source, service_ids in CORE_SERVICE_RUNTIME_IMPACTS.items():
        target = SOURCE_COMPONENTS.get(source)
        before, after = installed.get(target), incoming_hashes.get(source)
        if before == after and before is not None:
            continue
        if (before, after) in CORE_SERVICE_COMPATIBLE_HASHES.get(source, ()):
            continue
        affected.update(service_ids)
    active = {name for name, feature in previous_registry["features"].items()
              if name in PROCD_FEATURE_RESOURCES and feature.get("transaction_state") == "active"}
    return active.intersection(affected)


def _core_update_affected_services(previous_registry, source_root):
    hashes = {source: sha256_file(os.path.join(source_root, *source.split("/")))
              for source in CORE_SERVICE_RUNTIME_IMPACTS}
    return _affected_core_services(previous_registry, hashes)

def _prepare_legacy_fluidd_presentation(source_root, install_root, registry,
                                         system_root="/", *,
                                         verified_mount_identity=None,
                                         verified_existing_presentation=False):
    """Prepare verified route metadata for an active Fluidd presentation."""
    fluidd = registry.get("features", {}).get("fluidd")
    if not fluidd or fluidd.get("transaction_state") != "active":
        return None
    previous_presentation = fluidd.get("presentation")
    if verified_existing_presentation and isinstance(previous_presentation, dict):
        # Core updates preserve the already-owned feature tree byte-for-byte.
        # The incoming operation-scoped stock checker has just validated this
        # exact presentation, while installed ownership and mount identities
        # were verified under the update lock. Re-deriving the public tree by
        # rereading every Fluidd asset would repeat a large digest pass without
        # changing any feature-owned input. Feature updates still use the full
        # derivation path.
        if (set(previous_presentation) != FLUIDD_PRESENTATION_KEYS or
                previous_presentation.get("schema") != 1):
            raise RuntimeError("The pre-verified Fluidd presentation metadata is invalid")
        return None
    service_path = os.path.join(source_root, "scripts",
                                "stock-first-feature-service.py")
    spec = importlib.util.spec_from_file_location(
        "stock_first_update_fluidd_presentation", service_path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Incoming Fluidd presentation migration support is unavailable")
    service = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(service)
    service.configure_feature("fluidd")
    mounts_path = os.path.join(source_root, "scripts", "stock-first-mounts.py")
    mounts_spec = importlib.util.spec_from_file_location(
        "stock_first_update_fluidd_mounts", mounts_path)
    if mounts_spec is None or mounts_spec.loader is None:
        raise RuntimeError("Incoming Fluidd mount support is unavailable")
    mounts_module = importlib.util.module_from_spec(mounts_spec)
    mounts_spec.loader.exec_module(mounts_module)
    files = {}
    for item in fluidd.get("owned_paths", []):
        relative = item.get("path", "")
        if not relative.startswith("features/fluidd/"):
            continue
        path = os.path.join(install_root, *relative.split("/"))
        data = read_bytes(path)
        digest = hashlib.sha256(data).hexdigest()
        if digest != item.get("sha256"):
            raise RuntimeError("An installed Fluidd asset changed before route migration")
        files[relative] = (data, digest, item.get("mode"))
    feature_server = service._feature_owned_source(
        registry, install_root, "fluidd", service.SERVER_REL)
    verified_registry_args = ({
        "validated_registry": registry,
        "verified_mount_identity": verified_mount_identity,
    } if verified_mount_identity is not None else {})
    presentation = service.fluidd_presentation_metadata(
        files, install_root, system_root=system_root,
        mounts_module=mounts_module, server_source=feature_server,
        **verified_registry_args)
    if (not isinstance(presentation, dict) or
            not isinstance(presentation.get("presentation"), dict) or
            set(presentation["presentation"]) != FLUIDD_PRESENTATION_KEYS or
            presentation["presentation"].get("schema") != 1):
        raise RuntimeError("Incoming Fluidd presentation metadata is invalid")
    prepared = presentation["presentation"]
    if isinstance(previous_presentation, dict):
        # A core update may add owned assets to the derived public tree. Refresh
        # its digest only when every other route/reference identity remains
        # byte-for-byte equivalent; unexpected identity changes fail closed.
        immutable = FLUIDD_PRESENTATION_KEYS - {"public_tree_sha256"}
        if any(previous_presentation.get(key) != prepared.get(key)
               for key in immutable):
            raise RuntimeError("Fluidd presentation identity changed unexpectedly")
        if previous_presentation == prepared:
            return None
    return prepared


def _incoming_fluidd_route_restorer(source_root):
    """Use validated incoming recovery code for route cleanup before exchange."""
    service_path = os.path.join(source_root, "scripts",
                                "stock-first-feature-service.py")
    mounts_path = os.path.join(source_root, "scripts", "stock-first-mounts.py")
    service = _import_module(service_path, "stock_first_incoming_fluidd_route_service")
    mounts = _import_module(mounts_path, "stock_first_incoming_fluidd_route_mounts")
    configure = getattr(service, "configure_feature", None)
    restore = getattr(service, "restore_registered_fluidd_route", None)
    if configure is None or restore is None:
        raise RuntimeError("Incoming Fluidd route recovery support is unavailable")
    configure("fluidd")

    def restore_route(install_root, registry):
        return restore(install_root, registry=registry, recovery_helper=mounts)

    return restore_route


def registered_active_addon_services(registry):
    return [feature_id for feature_id, feature in registry.get("features", {}).items()
            if feature_id != CORE_FEATURE_ID and
            feature.get("transaction_state") == "active" and
            feature.get("service_resources")]


def timelapse_pending(app_root, registry=None):
    """Inspect a receipt only when present, using the owned recovery helper."""
    state = os.path.join(os.path.dirname(app_root), ".stock-first-timelapse-state")
    receipt = os.path.join(state, "receipt.json")
    if registry is None:
        registry = load_json_unique(os.path.join(app_root, REGISTRY_NAME))
    feature = registry["features"].get("timelapse")
    if not os.path.lexists(receipt) and not feature:
        return False
    if not os.path.lexists(receipt) and feature and feature.get("transaction_state") == "disabled":
        return False
    relative = "scripts/stock-first-timelapse.py"
    entries = [item for item in registry["features"][CORE_FEATURE_ID]["owned_paths"]
               if item.get("path") == relative]
    if len(entries) != 1 or _registry_entry(app_root, relative) != entries[0]:
        raise RuntimeError("Timelapse recovery support differs from ownership")
    helper = _import_module(os.path.join(app_root, relative), "stock_first_timelapse_guard")
    evidence = helper.inspect_registered(app_root, registry)
    return bool(evidence and evidence["pending"])


def validate_registry(path, app_root):
    reject_symlink_components(path)
    secure_file(path)
    registry = load_json_unique(path)
    validate_registry_data(registry, app_root)
    return registry


def _validate_camera_route_metadata(route):
    """Validate receipt shape without importing or executing feature code."""
    keys = {"schema", "path", "original_b64", "original_sha256", "routed_sha256",
            "mode", "uid", "gid", "atime_ns", "mtime_ns", "xattrs"}
    if (not isinstance(route, dict) or set(route) != keys or
            type(route.get("schema")) is not int or route["schema"] != 1 or
            route.get("path") != "/etc/nginx/nginx.conf" or
            not isinstance(route.get("original_b64"), str) or
            len(route["original_b64"]) > 4 * 1024 * 1024 or
            len(route["original_b64"]) % 4 != 0 or
            not re.fullmatch(r"(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?",
                             route["original_b64"]) or
            any(not SHA_RE.fullmatch(str(route.get(key, ""))) for key in
                ("original_sha256", "routed_sha256")) or
            type(route.get("mode")) is not int or route["mode"] & ~0o777 or
            any(type(route.get(key)) is not int or route[key] < 0 for key in
                ("uid", "gid", "atime_ns", "mtime_ns")) or
            not isinstance(route.get("xattrs"), list)):
        raise RuntimeError("Camera nginx route metadata is invalid")
    seen = set()
    for pair in route["xattrs"]:
        if (not isinstance(pair, list) or len(pair) != 2 or
                not isinstance(pair[0], str) or not pair[0] or pair[0] in seen or
                not isinstance(pair[1], str) or len(pair[1]) % 4 != 0 or
                not re.fullmatch(r"(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?",
                                 pair[1])):
            raise RuntimeError("Camera nginx route metadata is invalid")
        seen.add(pair[0])


def verify_camera_route_receipt(route, helper_path, helper_entry=None, *,
                                content_verified=False):
    """Execute the pinned camera helper's content-bound receipt check."""
    _validate_camera_route_metadata(route)
    info = os.lstat(helper_path)
    if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or
            info.st_uid != 0 or info.st_gid != 0 or
            stat.S_IMODE(info.st_mode) not in (0o600, 0o700) or
            (helper_entry is not None and not content_verified and
             (sha256_file(helper_path) != helper_entry.get("sha256") or
              info.st_uid != helper_entry.get("uid") or
              info.st_gid != helper_entry.get("gid") or
              stat.S_IMODE(info.st_mode) != helper_entry.get("mode")))):
        raise RuntimeError("Camera nginx recovery helper ownership is invalid")
    route_module = _import_module(helper_path, "stock_first_camera_route_receipt")
    try:
        route_module.receipt_original(route)
    except (RuntimeError, ValueError, TypeError) as error:
        raise RuntimeError("Camera nginx original-state receipt is invalid") from error
    return True


def _registry_file_stamp(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,
            info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _verified_staged_bytes(path, digest, evidence):
    """Reuse bytes hashed during this locked update only while the file is unchanged."""
    proof = (evidence or {}).get(os.path.abspath(path))
    if proof is None:
        return None
    expected, stamp, data = proof
    reject_symlink_components(path)
    secure_file(path, None)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        if (expected != digest or _registry_file_stamp(os.fstat(fd)) != stamp or
                _registry_file_stamp(os.lstat(path)) != stamp):
            raise RuntimeError("A verified staged component changed.")
        return data
    finally:
        os.close(fd)


class _OwnedTreeReader:
    """Verify exact root-owned files through anchored, no-follow directories.

    Directory descriptors are shared only for this pass. File evidence is never
    persisted and can be reused only while its full live identity still matches.
    """
    def __init__(self, root):
        self.root = os.path.abspath(root)
        self.dirs = {}
        self.links = []
        self.root_identity = None

    @staticmethod
    def _dir_identity(info):
        return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid)

    @staticmethod
    def _secure_dir(info):
        if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_gid != 0 or
                stat.S_IMODE(info.st_mode) != 0o700):
            raise RuntimeError("An owned directory has unsafe metadata.")

    def __enter__(self):
        reject_symlink_components(self.root)
        fd = os.open(self.root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            info = os.fstat(fd)
            self._secure_dir(info)
            self.root_identity = self._dir_identity(info)
            self.dirs[""] = fd
            return self
        except BaseException:
            os.close(fd)
            raise

    def _directory(self, relative):
        if relative in self.dirs:
            return self.dirs[relative]
        parts = relative.split("/")
        if any(part in ("", ".", "..") for part in parts) or "\\" in relative:
            raise RuntimeError("An owned path is invalid.")
        parent, name = os.path.split(relative)
        parent_fd = self._directory(parent)
        fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                     dir_fd=parent_fd)
        try:
            info = os.fstat(fd)
            self._secure_dir(info)
            identity = self._dir_identity(info)
            if info.st_dev != self.root_identity[0] or identity != self._dir_identity(
                    os.stat(name, dir_fd=parent_fd, follow_symlinks=False)):
                raise RuntimeError("An owned directory changed during verification.")
        except BaseException:
            os.close(fd)
            raise
        self.dirs[relative] = fd
        self.links.append((parent_fd, name, identity))
        return fd

    def _check_links(self):
        reject_symlink_components(self.root)
        if self._dir_identity(os.lstat(self.root)) != self.root_identity:
            raise RuntimeError("The owned tree root changed during verification.")
        for parent_fd, name, identity in self.links:
            if self._dir_identity(os.stat(name, dir_fd=parent_fd,
                                          follow_symlinks=False)) != identity:
                raise RuntimeError("An owned directory changed during verification.")

    def _trim_directories(self):
        # Large dependency trees must not exhaust the printer's descriptor limit.
        if len(self.dirs) < 64:
            return
        self._check_links()
        for relative in reversed(tuple(self.dirs)):
            if relative:
                os.close(self.dirs.pop(relative))
        self.links.clear()

    def read(self, relative, mode, expected=None, *, verified=None, capture=False,
             capture_limit=None, strict=False):
        if (not isinstance(relative, str) or not relative or relative.startswith("/") or
                "\\" in relative or any(p in ("", ".", "..") for p in relative.split("/"))):
            raise RuntimeError("An owned path is invalid.")
        self._trim_directories()
        parent, name = os.path.split(relative)
        parent_fd = self._directory(parent)
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | getattr(os, "O_NONBLOCK", 0),
                     dir_fd=parent_fd)
        try:
            info = os.fstat(fd)
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_gid != 0 or
                    info.st_nlink != 1 or stat.S_IMODE(info.st_mode) != mode or
                    info.st_dev != self.root_identity[0]):
                raise RuntimeError("An owned file has unsafe metadata.")
            stamp = _registry_file_stamp(info)
            known = expected is not None and verified == (expected, stamp)
            if strict and not known:
                raise RuntimeError("A verified owned file changed.")
            if capture_limit is not None and info.st_size > capture_limit:
                capture = False
            data = None
            if capture or not known:
                digest = hashlib.sha256()
                chunks = [] if capture else None
                while True:
                    chunk = os.read(fd, 1024 * 1024)
                    if not chunk:
                        break
                    digest.update(chunk)
                    if chunks is not None:
                        chunks.append(chunk)
                if expected is not None and digest.hexdigest() != expected:
                    raise RuntimeError("An owned file failed digest verification.")
                if chunks is not None:
                    data = b"".join(chunks)
            if (_registry_file_stamp(os.fstat(fd)) != stamp or
                    _registry_file_stamp(os.stat(name, dir_fd=parent_fd,
                                                  follow_symlinks=False)) != stamp):
                raise RuntimeError("An owned file changed during verification.")
            return stamp, data
        finally:
            os.close(fd)

    def layout(self, files):
        children = {"": set()}
        for relative in files:
            parts = relative.split("/")
            if any(part in ("", ".", "..") for part in parts) or "\\" in relative:
                raise RuntimeError("An owned path is invalid.")
            parent = ""
            for part in parts:
                children.setdefault(parent, set()).add(part)
                parent = os.path.join(parent, part)
            # Only directories, never file leaves, are opened below.
        directories = {os.path.dirname(p) for p in files}
        for directory in tuple(directories):
            while directory:
                directory = os.path.dirname(directory)
                directories.add(directory)
        for directory in sorted(directories):
            if set(os.listdir(self._directory(directory))) != children.get(directory, set()):
                raise RuntimeError("Unexpected or missing owned tree entries.")

    def __exit__(self, kind, value, traceback):
        try:
            if kind is None:
                self._check_links()
        finally:
            for fd in reversed(tuple(self.dirs.values())):
                os.close(fd)
            self.dirs.clear()


def _registry_entry(app_root, relative, *, verified_stamps=None):
    path = os.path.join(app_root, relative)
    info = os.lstat(path)
    if not stat.S_ISREG(info.st_mode):
        raise RuntimeError("Only regular files can be registered as owned")
    mode = stat.S_IMODE(info.st_mode)
    if info.st_uid != 0 or info.st_gid != 0 or mode & 0o022:
        raise RuntimeError("Owned file has insecure metadata")
    if verified_stamps is None:
        digest = sha256_file(path)
    else:
        if info.st_nlink != 1:
            raise RuntimeError("Owned file has an unexpected link count")
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
        try:
            stamp = _registry_file_stamp(info)
            if _registry_file_stamp(os.fstat(fd)) != stamp:
                raise RuntimeError("The staged file changed before verification.")
            h = hashlib.sha256()
            with os.fdopen(fd, "rb", closefd=False) as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    h.update(chunk)
            if (_registry_file_stamp(os.fstat(fd)) != stamp or
                    _registry_file_stamp(os.lstat(path)) != stamp):
                raise RuntimeError("The staged file changed during verification.")
            digest = h.hexdigest()
            verified_stamps[relative.replace(os.sep, "/")] = stamp
        finally:
            os.close(fd)
    return {"path": relative.replace(os.sep, "/"), "sha256": digest, "mode": mode,
            "uid": info.st_uid, "gid": info.st_gid}


def _registry_entry_metadata(app_root, relative):
    """Check one owned file's type and ownership metadata without hashing it."""
    path = os.path.join(app_root, relative)
    info = os.lstat(path)
    if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or
            info.st_uid != 0 or info.st_gid != 0):
        raise RuntimeError("Owned file type, link count or owner is invalid")
    mode = stat.S_IMODE(info.st_mode)
    if mode & 0o022:
        raise RuntimeError("Owned file has insecure metadata")
    return {"path": relative.replace(os.sep, "/"), "mode": mode,
            "uid": info.st_uid, "gid": info.st_gid}


def _registry_for_core(app_root, *, verified_stamps=None):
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
                    _registry_entry(app_root, path, verified_stamps=verified_stamps) for path in relatives
                ],
            }
        },
    }


def _import_baseline(app_root):
    path = os.path.join(app_root, "scripts", "integrity", "stock-baseline.py")
    return _import_module(path, "stock_first_baseline")


def _import_module(path, name):
    direct = sys.modules.get("stock_first_direct_loader")
    if direct:
        # Resolve the receipt without calling component_path first: that call
        # reads and hashes the same source that read_selected verifies below.
        logical = os.path.abspath(path)
        source = logical
        if logical.startswith(direct.APP + os.sep):
            target = os.path.relpath(logical, direct.APP).replace(os.sep, "/")
            component = "core"
            match = re.fullmatch(r"features/module-([a-z][a-z-]*)/files/(.+)", target)
            if match:
                component, target = match.groups()
            record = direct.selection()["components"].get(component)
            entry = record and record["files"].get(target)
            source = (os.path.join(direct.STATE, component, *entry["path"].split("/"))
                      if entry else None)
        selected = direct.read_selected(source) if source else None
        if selected is not None:
            import types
            module = types.ModuleType(name)
            module.__file__ = logical if logical.startswith(direct.APP + os.sep) else selected[0]
            exec(compile(selected[1], module.__file__, "exec", dont_inherit=True), module.__dict__)
            return module
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _load_ui(source_root):
    return _import_module(os.path.join(source_root, "scripts", "stock-first-ui.py"),
                          "stock_first_ui")


def _diagnostic_root(udisk_root):
    path = os.path.join(udisk_root, "stock-first-helper-diagnostics")
    if not os.path.exists(path):
        os.mkdir(path, 0o700)
        os.chown(path, 0, 0)
        os.chmod(path, 0o700)
    secure_directory(path, exact_mode=0o700)
    return path


@contextlib.contextmanager
def operation_lock(udisk_root, *, allow_config_restore_recovery=False,
                   allow_input_calibration_recovery=False):
    import fcntl
    path = os.path.join(udisk_root, ".stock-first-helper.lock")
    flags = os.O_RDWR | os.O_CREAT
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    fd = os.open(path, flags, 0o600)
    try:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or
                info.st_uid != 0 or info.st_gid != 0 or
                stat.S_IMODE(info.st_mode) != 0o600):
            raise RuntimeError("The Helper Script operation lock is unsafe.")
        os.fchown(fd, 0, 0)
        os.fchmod(fd, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise RuntimeError("Another Helper Script operation is already running.") from error
        if (not allow_config_restore_recovery and os.path.lexists(os.path.join(
                udisk_root, ".stock-first-config-restore-transaction.json"))):
            raise RuntimeError("Resume the pending configuration restore from independent recovery.")
        if os.path.lexists(os.path.join(udisk_root, ".stock-first-moonraker-restore", "active.json")):
            raise RuntimeError("Resume the pending native Moonraker restore from its independent recovery.")
        if not allow_input_calibration_recovery:
            for kind in ("resonance-graphs", "bed-mesh-comparison"):
                state = os.path.join(udisk_root, ".stock-first-" + kind)
                receipt = os.path.join(state, "registration.json")
                if os.path.lexists(receipt):
                    reject_symlink_components(receipt)
                    secure_file(receipt, 0o600)
                    if load_json_unique(receipt).get("state") != "installed":
                        raise RuntimeError("Resume the pending advanced macro registration from independent recovery.")
                elif os.path.lexists(os.path.join(state, "package")):
                    raise RuntimeError("An unregistered advanced macro package needs independent recovery.")
            state = os.path.join(udisk_root, ".stock-first-input-calibration")
            receipt = os.path.join(state, "registration.json")
            if os.path.lexists(os.path.join(state, "save-transaction.json")):
                raise RuntimeError("Resume the pending input calibration save from independent recovery.")
            if os.path.lexists(receipt):
                reject_symlink_components(receipt)
                secure_file(receipt, 0o600)
                if load_json_unique(receipt).get("state") != "installed":
                    raise RuntimeError("Resume the pending input calibration registration from independent recovery.")
        yield
    finally:
        try:
            fcntl.flock(fd, fcntl.LOCK_UN)
        except OSError:
            pass
        os.close(fd)


def _read_device_tree_models(system_root="/"):
    values = []
    for path in DEVICE_TREE_MODEL_PATHS:
        try:
            with open(os.path.join(system_root, path.lstrip("/")), "rb") as stream:
                value = stream.read(256).replace(b"\x00", b"").decode(
                    "utf-8", "replace").strip()
            if value:
                values.append(value)
        except OSError:
            continue
    return values


def _read_openwrt_version(system_root="/"):
    try:
        with open(os.path.join(system_root, "rom/etc/openwrt_version"),
                  encoding="utf-8") as stream:
            return stream.read(128).strip()
    except OSError:
        return "UNKNOWN"


def _read_operating_system(system_root="/"):
    release_path = os.path.join(system_root, "rom/etc/openwrt_release")
    try:
        with open(release_path, encoding="utf-8") as stream:
            for line in stream:
                match = re.fullmatch(
                    r"\s*DISTRIB_ID=['\"]?([A-Za-z0-9._-]+)['\"]?\s*", line)
                if match:
                    return match.group(1)
    except OSError:
        pass
    return "OpenWrt" if _read_openwrt_version(system_root) != "UNKNOWN" else "UNKNOWN"


def _read_native_firmware_version(system_root="/"):
    """Read Creality's installed version variable without a shell or network.

    The stock ``/etc/ota_bin/get_ota_current_version.sh`` calls
    ``fw_printenv version``. OTA target metadata uses distinct ``swu_*``
    variables, so this reads the current installed version rather than a
    pending target. This read-only source has priority over the secondary
    system_version.json cross-check.
    """
    executable = None
    for relative in FIRMWARE_ENV_TOOL_PATHS:
        candidate = os.path.join(system_root, relative.lstrip("/"))
        try:
            info = os.stat(candidate)
            if (stat.S_ISREG(info.st_mode) and info.st_uid == 0 and
                    not info.st_mode & 0o022 and os.access(candidate, os.X_OK)):
                executable = candidate
                break
        except OSError:
            continue
    if executable is None and system_root == "/":
        import shutil
        candidate = shutil.which("fw_printenv", path=NETWORK_TOOL_PATH)
        if candidate:
            try:
                info = os.stat(candidate)
                if (stat.S_ISREG(info.st_mode) and info.st_uid == 0 and
                        not info.st_mode & 0o022 and os.access(candidate, os.X_OK)):
                    executable = candidate
            except OSError:
                pass
    if executable is None:
        return "UNKNOWN"
    try:
        result = subprocess.run([executable, "version"], stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, check=False,
                                universal_newlines=True, timeout=2)
    except (OSError, UnicodeError, subprocess.SubprocessError):
        return "UNKNOWN"
    if result.returncode != 0:
        return "UNKNOWN"
    versions = []
    for line in result.stdout.splitlines():
        match = re.fullmatch(r"\s*version=([^\s]+)\s*", line)
        if match:
            value = match.group(1)
            if _valid_firmware_version(value):
                versions.append(value)
    return versions[0] if len(versions) == 1 else "UNKNOWN"


def _valid_firmware_version(value):
    """Reject pending OTA labels while preserving valid detected versions."""
    if not isinstance(value, str) or not FIRMWARE_VERSION_RE.fullmatch(value):
        return False
    components = re.split(r"[-+]", value, maxsplit=1)
    return not (len(components) == 2 and any(
        part.casefold() == "pending" for part in re.split(r"[.-]", components[1])))


def _read_system_firmware_version(system_root="/"):
    """Read the documented top-level sys_version field from Creality JSON."""
    path = os.path.join(system_root, SYSTEM_FIRMWARE_VERSION_PATH.lstrip("/"))
    try:
        with open(path, "rb") as stream:
            raw = stream.read(65537)
        if len(raw) > 65536:
            return "UNKNOWN", "MALFORMED"
        payload = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_json_object)
    except OSError:
        return "UNKNOWN", "UNAVAILABLE"
    except (UnicodeError, ValueError, TypeError):
        return "UNKNOWN", "MALFORMED"
    if not isinstance(payload, dict):
        return "UNKNOWN", "MALFORMED"
    value = payload.get("sys_version")
    if not isinstance(value, str):
        return "UNKNOWN", "MALFORMED"
    value = value.strip()
    if not _valid_firmware_version(value):
        return "UNKNOWN", "MALFORMED"
    return value, "AVAILABLE"


def _unique_json_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _validated_identity_bundle(verified_identity):
    if not isinstance(verified_identity, dict):
        return None
    identity = verified_identity.get("identity")
    fingerprint = verified_identity.get("build_fingerprint")
    if not isinstance(fingerprint, str) or not SHA_RE.fullmatch(fingerprint):
        return None
    if (not isinstance(identity, dict) or
            set(identity) != {"architecture", "kernel", "build_files", "rom_template"} or
            not isinstance(identity.get("kernel"), str) or
            not isinstance(identity.get("architecture"), str) or
            not isinstance(identity.get("build_files"), dict) or
            hashlib.sha256(canonical(identity)).hexdigest() != fingerprint or
            not isinstance(identity.get("rom_template"), str)):
        return None
    return {"identity": identity, "build_fingerprint": fingerprint}


def _template_model_code(template):
    match = re.match(r"^(F[0-9]{3})(?:_|$)", template or "")
    return match.group(1) if match else "UNKNOWN"


def detect_device_identity(verified_identity=None, system_root="/", runtime=None):
    """Collect observed device facts without deciding compatibility."""
    bundle = _validated_identity_bundle(verified_identity)
    identity = bundle["identity"] if bundle else {}
    fingerprint = bundle["build_fingerprint"] if bundle else "UNKNOWN"
    models = _read_device_tree_models(system_root)
    platform = models[0] if models and len(set(models)) == 1 else "UNKNOWN"
    template = identity.get("rom_template", "UNKNOWN")
    model_code = _template_model_code(template)
    verified_build = VERIFIED_FIRMWARE_BUILDS.get(fingerprint)
    runtime = runtime or (os.uname() if hasattr(os, "uname") else None)
    architecture = getattr(runtime, "machine", "UNKNOWN") if runtime else "UNKNOWN"
    kernel = getattr(runtime, "release", "UNKNOWN") if runtime else "UNKNOWN"
    openwrt_version = _read_openwrt_version(system_root)
    operating_system = _read_operating_system(system_root)
    native_firmware = _read_native_firmware_version(system_root)
    system_firmware, system_firmware_state = _read_system_firmware_version(system_root)
    firmware_warning = None
    firmware_detection_status = "UNKNOWN"
    firmware = "UNKNOWN"
    firmware_source = "UNKNOWN"
    if (native_firmware != "UNKNOWN" and system_firmware != "UNKNOWN" and
            native_firmware != system_firmware):
        firmware = native_firmware
        firmware_detection_status = "SECONDARY_CONFLICT"
        firmware_source = "Creality fw_printenv version"
        firmware_warning = (
            "system_version.json reports {0}; fw_printenv version reports {1}. "
            "Displaying the native version.".format(system_firmware, native_firmware))
    elif native_firmware != "UNKNOWN":
        firmware = native_firmware
        firmware_source = "Creality fw_printenv version"
        firmware_detection_status = (
            "CROSS_CHECKED" if system_firmware == native_firmware else "NATIVE_ONLY")
        if system_firmware_state == "MALFORMED":
            firmware_detection_status = "NATIVE_ONLY_SECONDARY_MALFORMED"
            firmware_warning = (
                "system_version.json is malformed; displaying the authoritative fw_printenv version.")
    elif system_firmware != "UNKNOWN":
        firmware = system_firmware
        firmware_source = "Creality system_version.json sys_version"
        firmware_detection_status = "SECONDARY_ONLY"
        firmware_warning = (
            "Native fw_printenv version is unavailable; using system_version.json.")
    elif verified_build:
        firmware = verified_build["firmware"]
        firmware_source = "verified build identity"
        firmware_detection_status = "VERIFIED_BUILD_FALLBACK"
        firmware_warning = (
            "Native firmware version sources are unavailable; using verified build identity.")
    build_identity_conflict = bool(
        firmware != "UNKNOWN" and verified_build and
        firmware != verified_build["firmware"])
    if build_identity_conflict and firmware_detection_status != "CONFLICT":
        if firmware_detection_status != "SECONDARY_CONFLICT":
            firmware_detection_status = "BUILD_IDENTITY_CONFLICT"
        warning = ("Firmware {0} differs from the previously verified build {1}; "
                   "this build is untested.".format(firmware,
                                                    verified_build["firmware"]))
        firmware_warning = (firmware_warning + " " + warning
                            if firmware_warning else warning)
    firmware_consistent = firmware_detection_status not in (
        "SECONDARY_CONFLICT", "CONFLICT") and not (
        firmware != "UNKNOWN" and verified_build and
        firmware != verified_build["firmware"])
    firmware_build_validation = (
        verified_build["validation"] if verified_build else "UNTESTED")
    if build_identity_conflict:
        firmware_build_validation = "UNTESTED"
    return {
        "model": DEVICE_MODEL_CODES.get(model_code, "UNKNOWN"),
        "model_code": model_code,
        "architecture": architecture,
        "platform": platform,
        "firmware": firmware,
        "firmware_source": firmware_source,
        "firmware_detection_status": firmware_detection_status,
        "firmware_warning": firmware_warning,
        "firmware_build_validation": firmware_build_validation,
        "firmware_consistent": firmware_consistent,
        "os": operating_system,
        "openwrt_version": openwrt_version,
        "kernel": kernel,
        "rom_template": template,
        "build_fingerprint": fingerprint,
        "device_tree_models": models,
        "device_tree_consistent": bool(models) and len(set(models)) == 1,
    }


def _resolve_supported_identity(verified_identity, system_root="/", *, detected=None):
    import fcntl
    if detected is None:
        detected = detect_device_identity(verified_identity, system_root)
    bundle = _validated_identity_bundle(verified_identity)
    if bundle is None:
        raise RuntimeError("The printer's native ROM identity could not be verified.")
    identity = bundle["identity"]
    core_policy = COMPATIBILITY_REGISTRY["core"]
    if detected["model_code"] not in core_policy["model_codes"]:
        raise RuntimeError("unsupported model family; core installation supports the verified F008 K2 Plus family only.")
    if detected["os"] != core_policy["os_family"]:
        raise RuntimeError("The Creality OpenWrt operating system could not be verified.")
    if not sys.platform.startswith(core_policy["required_platform"]):
        raise RuntimeError("The core transaction requires the native Linux platform.")
    if detected["architecture"] == "UNKNOWN" or not identity["architecture"]:
        raise RuntimeError("The printer CPU architecture could not be verified.")
    if detected["architecture"] != identity["architecture"]:
        raise RuntimeError("Runtime architecture contradicts the verified ROM identity.")
    if detected["device_tree_models"] and not detected["device_tree_consistent"]:
        raise RuntimeError("Device-tree platform sources are contradictory.")
    if not hasattr(os, "geteuid") or os.geteuid() != 0:
        raise RuntimeError("The core transaction requires the native root runtime.")
    if not hasattr(os, "statvfs") or not hasattr(fcntl, "flock"):
        raise RuntimeError("Required native Linux storage or locking support is unavailable.")
    import ctypes
    try:
        transaction_libc = ctypes.CDLL(None, use_errno=True)
    except OSError as error:
        raise RuntimeError("Native Linux transaction support could not be verified.") from error
    if getattr(transaction_libc, "renameat2", None) is None:
        raise RuntimeError("Native atomic directory publication is unavailable.")
    return {
        "model": detected["model"], "model_code": detected["model_code"],
        "firmware": detected["firmware"], "architecture": detected["architecture"],
        "platform": detected["platform"], "openwrt_version": detected["openwrt_version"],
        "build_fingerprint": detected["build_fingerprint"],
        "kernel": identity["kernel"],
        "firmware_validation": detected["firmware_build_validation"],
        "core_compatibility": "TECHNICALLY COMPATIBLE",
    }


def _verified_supported_environment(verified_identity, system_root="/", *, detected=None):
    return _resolve_supported_identity(verified_identity, system_root, detected=detected)


def _live_firmware_identity(source_root, system_root, *, protected_only=False):
    generator = _import_baseline(source_root)
    if protected_only:
        protected = generator.protected_config_snapshot(system_root)
    else:
        _inventory, protected = generator.config_snapshot(system_root)
    identity = generator.identity_snapshot(system_root)
    identity["rom_template"] = generator.template_matches(system_root, protected)
    return {"identity": identity,
            "build_fingerprint": generator.digest_object(identity)}


def verify_config_restore_build(reference_root, expected_build, system_root="/"):
    """Verify the live build before applying or recovering a native restore."""
    approved = load_approved_identity(reference_root)
    if approved["build_fingerprint"] != expected_build:
        raise RuntimeError("The restore does not match the approved build.")
    generator = _import_baseline(reference_root)
    # Inspect the protected template inputs without rejecting unrelated user
    # configuration files that may be the subject of a selective restore.
    protected = {}
    for name in generator.SUPPORT_NAMES:
        logical = os.path.join(generator.CONFIG_ROOT, name)
        real = generator.mapped(system_root, logical)
        entry = generator.checker.metadata(real)
        if not generator.secure_entry(entry, "file") or os.lstat(real).st_nlink != 1:
            raise RuntimeError("The native build template cannot be verified.")
        protected[logical] = entry
    identity = generator.identity_snapshot(system_root)
    identity["rom_template"] = generator.template_matches(system_root, protected)
    live = {"identity": identity, "build_fingerprint": generator.digest_object(identity)}
    if live["build_fingerprint"] != expected_build:
        raise RuntimeError("The live firmware build differs from the approved restore.")
    detected = detect_device_identity(live, system_root)
    if (not detected.get("firmware_consistent") or detected.get("firmware") == "UNKNOWN" or
            detected.get("firmware_detection_status") == "VERIFIED_BUILD_FALLBACK"):
        raise RuntimeError("The current native firmware version cannot be verified.")
    _verified_supported_environment(live, system_root, detected=detected)
    return expected_build


def _append_library_history(source_root, udisk_root, event, details=None,
                            firmware_identity_sha256=None):
    """Best-effort append to the private chain; never include raw device facts."""
    try:
        module = _import_module(os.path.join(source_root, "scripts",
                                             "stock-first-reference.py"),
                                "stock_first_reference_history")
        library = os.path.join(udisk_root, module.LIBRARY_NAME)
        if firmware_identity_sha256 is not None:
            module.append_history(library, event, firmware_identity_sha256,
                                  details or {})
        else:
            module.append_latest_history(library, event, details or {})
        return True
    except Exception:
        return False


def _record_firmware_identity_change(source_root, udisk_root, system_root,
                                    verified_identity):
    if not isinstance(verified_identity, dict):
        return False
    module = _import_module(os.path.join(source_root, "scripts",
                                         "stock-first-reference.py"),
                            "stock_first_reference_firmware_event")
    detected = detect_device_identity(verified_identity, system_root)
    if (detected.get("model") == "UNKNOWN" or detected.get("firmware") == "UNKNOWN" or
            detected.get("build_fingerprint") == "UNKNOWN"):
        return False
    identity = {
        "build_fingerprint": detected["build_fingerprint"],
        "firmware": detected["firmware"],
        "model": detected["model"],
        "platform": detected["platform"],
        "rom_identity": verified_identity.get("identity"),
    }
    key = module.identity_key(identity)
    library = os.path.join(udisk_root, module.LIBRARY_NAME)
    history = module.validate_history(library)
    previous = history[-1]["firmware_identity_sha256"] if history else None
    if previous is not None and previous != key:
        module.append_history(library, "firmware_change", key,
                              {"previous_firmware_identity_sha256": previous})
        return True
    return False


def _reference_context(source_root, udisk_root, system_root, preflight_result, *,
                       verified_identity=None):
    module = _import_module(os.path.join(source_root, "scripts",
                                         "stock-first-reference.py"),
                            "stock_first_reference")
    detected = (verified_identity if verified_identity is not None else
                _live_firmware_identity(source_root, system_root))
    if _validated_identity_bundle(detected) is None:
        raise RuntimeError("The native firmware identity could not be verified.")
    facts = preflight_result if isinstance(preflight_result, dict) else {}
    identity = {
        "build_fingerprint": detected["build_fingerprint"],
        "firmware": facts.get("firmware", "UNKNOWN"),
        "model": facts.get("model", "UNKNOWN"),
        "platform": facts.get("platform", "UNKNOWN"),
        "rom_identity": detected["identity"],
    }
    key = module.identity_key(identity)
    library = os.path.join(udisk_root, module.LIBRARY_NAME)
    return module, library, key, identity


def _ensure_device_reference(source_root, udisk_root, system_root, preflight_result,
                             reference_confirmation, ui):
    """Require a verified ROM/work snapshot before first Helper Script install."""
    module, library, key, identity = _reference_context(
        source_root, udisk_root, system_root, preflight_result)
    history_before = module.validate_history(library)
    previous_identity = (history_before[-1]["firmware_identity_sha256"]
                         if history_before else None)
    target = os.path.join(library, key)
    if os.path.lexists(target):
        manifest = module.validate_reference(target)
        if previous_identity is not None and previous_identity != key:
            module.append_history(library, "firmware_change", key,
                                  {"previous_firmware_identity_sha256": previous_identity})
        module.append_history(library, "reference_reuse", key,
                              {"reference_manifest_sha256": manifest["manifest_sha256"]})
        return {"created": False, "firmware_identity_sha256": key,
                "reference_manifest_sha256": manifest["manifest_sha256"]}

    description = (
        "This will create a private device-specific Stock Reference Library entry.\n"
        "It records the read-only original ROM tree and a scoped active native snapshot.\n"
        "The reference is kept outside the Helper Script installation and is never overwritten."
    )
    approved = (reference_confirmation(description)
                if reference_confirmation is not None else ui.confirm(description))
    if not approved:
        raise RuntimeError("The required Stock Reference Library capture was declined.")

    rom_root = os.path.join(system_root, "rom")
    if os.path.islink(rom_root) or not os.path.isdir(rom_root):
        raise RuntimeError("A verified read-only ROM tree is required for the Stock Reference Library.")
    if (os.path.abspath(system_root) == os.path.abspath(os.sep) and
            not os.statvfs(rom_root).f_flag & getattr(os, "ST_RDONLY", 1)):
        raise RuntimeError("The native ROM mount is not verified read-only; reference capture is blocked.")
    rom_paths = sorted(name for name in os.listdir(rom_root)
                       if name not in ("dev", "proc", "sys", "run", "tmp"))
    working_paths = [
        "bin", "sbin", "lib", "usr/bin", "usr/sbin", "usr/lib", "opt",
        "usr/local/bin", "usr/local/lib", "etc", "usr/share",
        "etc/init.d", "etc/rc.d", "etc/rc.local",
        "mnt/UDISK/printer_data/config",
        "mnt/UDISK/printer_data/database",
        # Native Creality GUI/app state is persistent outside printer_data.
        # Keep it private in the device-specific reference; never restore it.
        "mnt/UDISK/creality/userdata/config",
        "mnt/UDISK/creality/userdata/box",
        "mnt/UDISK/creality/userdata/history",
        "mnt/UDISK/creality/userdata/fault_code",
        "mnt/UDISK/creality/userdata/cloud",
        "mnt/UDISK/creality/gui/config",
        "mnt/UDISK/creality/produceInfo",
        "mnt/UDISK/printer_data/certs",
    ]
    working_paths = tuple(sorted(set(working_paths)))
    database_root = os.path.join(system_root, "mnt", "UDISK", "printer_data", "database")
    if os.path.abspath(system_root) == os.path.abspath(os.sep) and not os.path.isdir(database_root):
        raise RuntimeError("The native Moonraker database is unavailable; a complete working reference cannot be captured.")
    result = module.capture_reference(
        library, rom_root, system_root, rom_paths, working_paths, identity,
        database_paths=("mnt/UDISK/printer_data/database",),
        rom_exclusions=("mnt/UDISK",), progress=ui.progress)
    if previous_identity is not None and previous_identity != key:
        module.append_history(library, "firmware_change", key,
                              {"previous_firmware_identity_sha256": previous_identity})
    return {"created": result["created"], "firmware_identity_sha256": key,
            "reference_manifest_sha256": result["manifest"]["manifest_sha256"]}


RECOVERY_STORE = "approved-recovery-v99"
RECOVERY_STORE_RE = re.compile(r"^approved-recovery-v([0-9]+)$")
RECOVERY_SUPPORT = (
    "scripts/stock-first-direct.py", "scripts/stock-first-git-updates.py",
    "scripts/stock-first-git-runtime.py", "scripts/stock-first-modular.py",
    "scripts/stock-first-core-components.py",
    "scripts/stock-first-companion-package.py",
    "bin/stock-first-bootstrap.py", "scripts/stock-first-recovery.py",
    "scripts/stock-first-reference.py", "scripts/stock-first-ui.py",
    "scripts/integrity/stock-integrity-check.py",
    "scripts/integrity/stock-baseline.py",
    "scripts/stock-first-feature-service.py",
    "scripts/stock-first-config-backup.py",
    "scripts/stock-first-config-restore.py",
    "scripts/stock-first-entware.py",
    "scripts/stock-first-git-backup.py",
    "scripts/stock-first-github-backup.py",
    "scripts/stock-first-backup-formats.py",
    "scripts/stock-first-timelapse.py",
    "scripts/stock-first-feature-payload/timelapse-component.py",
    "scripts/stock-first-feature-payload/timelapse-lifecycle.py",
    "scripts/stock-first-feature-payload/timelapse-standalone-server.py",
    "scripts/stock-first-feature-payload/timelapse-standalone-manifest.json",
    "scripts/stock-first-feature-payload/fluidd-server.py",
    "scripts/stock-first-feature-payload/fluidd-mounts.py",
    "scripts/stock-first-feature-payload/mainsail-server.py",
    "scripts/stock-first-feature-payload/camera-server.py",
    "scripts/stock-first-feature-payload/camera-gateway.py",
    "scripts/stock-first-feature-payload/camera-viewer.html",
    "scripts/stock-first-feature-payload/camera-viewer.css",
    "scripts/stock-first-feature-payload/camera-viewer.js",
    "scripts/stock-first-feature-payload/camera-webcam-registry.py",
    "scripts/stock-first-feature-payload/camera-nginx-routes.py",
    "scripts/stock-first-feature-payload/camera-go2rtc.yaml.template",
)

# Retained v70 and earlier bundles predate the optional timelapse support.
# Their exact file sets remain immutable and are checked with their own schema.
TIMELAPSE_RECOVERY_SUPPORT = frozenset((
    "scripts/stock-first-timelapse.py",
    "scripts/stock-first-feature-payload/timelapse-component.py",
    "scripts/stock-first-feature-payload/timelapse-lifecycle.py",
))
STANDALONE_RECOVERY_SUPPORT = frozenset((
    "scripts/stock-first-feature-payload/timelapse-standalone-server.py",
    "scripts/stock-first-feature-payload/timelapse-standalone-manifest.json",
))
V78_RESTORE_RECOVERY_SUPPORT = frozenset((
    "scripts/integrity/stock-baseline.py",
    "scripts/stock-first-config-backup.py",
    "scripts/stock-first-config-restore.py",
))
V79_RECOVERY_SUPPORT = frozenset((
    "scripts/stock-first-entware.py", "scripts/stock-first-git-backup.py",
    "scripts/stock-first-github-backup.py",
))
V80_RECOVERY_SUPPORT = frozenset(("scripts/stock-first-backup-formats.py",))
V82_RECOVERY_SUPPORT = frozenset(("scripts/stock-first-companion-package.py",))
DIRECT_RECOVERY_SUPPORT = frozenset((
    "scripts/stock-first-direct.py", "scripts/stock-first-git-updates.py",
    "scripts/stock-first-git-runtime.py", "scripts/stock-first-modular.py"))
V95_RETAINED_SUPPORT = frozenset(RECOVERY_SUPPORT) - DIRECT_RECOVERY_SUPPORT
V84_RETAINED_SUPPORT = V95_RETAINED_SUPPORT - frozenset(("scripts/stock-first-core-components.py",))
V81_RETAINED_SUPPORT = V84_RETAINED_SUPPORT - V82_RECOVERY_SUPPORT
V78_RECOVERY_SUPPORT = V81_RETAINED_SUPPORT - V79_RECOVERY_SUPPORT - V80_RECOVERY_SUPPORT
V79_RETAINED_SUPPORT = V81_RETAINED_SUPPORT - V80_RECOVERY_SUPPORT
V77_RECOVERY_SUPPORT = V78_RECOVERY_SUPPORT - V78_RESTORE_RECOVERY_SUPPORT
V71_RECOVERY_SUPPORT = V77_RECOVERY_SUPPORT - STANDALONE_RECOVERY_SUPPORT
LEGACY_RECOVERY_SUPPORT = V71_RECOVERY_SUPPORT - TIMELAPSE_RECOVERY_SUPPORT

# Only these core-owned components are loaded as live add-on service code.
# Updating the operation engine or menu does not by itself require restarting
# frontend/camera daemons. If a core change alters a service-facing helper,
# update this impact map and its focused tests with that change.
CORE_SERVICE_RUNTIME_IMPACTS = {
    "scripts/stock-first-feature-service.py": frozenset(
        ("fluidd", "github-backup", "octoeverywhere", "mobileraker")),
    "scripts/stock-first-companion-package.py": frozenset(("octoeverywhere", "mobileraker")),
    "scripts/stock-first-companions.py": frozenset(("octoeverywhere", "mobileraker")),
    "scripts/stock-first-github-backup.py": frozenset(("github-backup",)),
    "scripts/stock-first-backup-formats.py": frozenset(("github-backup",)),
    "scripts/stock-first-git-backup.py": frozenset(("github-backup",)),
    "scripts/stock-first-entware.py": frozenset(("github-backup",)),
    "scripts/stock-first-mounts.py": frozenset(
        ("fluidd",)),
}


def _retained_paths():
    return tuple(os.path.join(directory, name) for directory, names in (
        (APPROVED_DIR, REFERENCE_FILES), (CANDIDATE_DIR, CANDIDATE_FILES))
        for name in names)


def retained_recovery_path(library, key):
    if not SHA_RE.fullmatch(key):
        raise RuntimeError("Invalid retained recovery firmware identity.")
    return os.path.join(library, RECOVERY_STORE, key)


def _retained_reinstall_source(library, key):
    """Find the approved reference to verify and reuse after a full uninstall."""
    target = retained_recovery_path(library, key)
    if os.path.lexists(target) or not os.path.isdir(library):
        return target
    reject_symlink_components(library)
    secure_directory(library, exact_mode=0o700)
    target_number = int(RECOVERY_STORE_RE.fullmatch(RECOVERY_STORE).group(1))
    candidates = []
    for name in os.listdir(library):
        match = RECOVERY_STORE_RE.fullmatch(name)
        if not match:
            continue
        number = int(match.group(1))
        path = os.path.join(library, name, key)
        if not os.path.lexists(path):
            continue
        if name != "approved-recovery-v{}".format(number) or number >= target_number:
            raise RuntimeError("A newer or ambiguous retained recovery blocks reinstall.")
        candidates.append((number, path))
    return max(candidates)[1] if candidates else target


def verify_retained_recovery(path, key, build_fingerprint, *, _written=None, _captured=None):
    reject_symlink_components(path)
    for directory in (path, os.path.dirname(path), os.path.dirname(os.path.dirname(path))):
        secure_directory(directory, exact_mode=0o700)
    metadata = os.path.join(path, "manifest.json")
    with _OwnedTreeReader(path) as reader:
        manifest_root = reader.root_identity
        manifest_stamp, manifest_bytes = reader.read("manifest.json", 0o600, capture=True)
    manifest_digest = hashlib.sha256(manifest_bytes).hexdigest()
    if _written is not None and _written.get("manifest.json") != (manifest_digest, manifest_stamp):
        raise RuntimeError("The recovery manifest changed after writing.")
    manifest = json.loads(manifest_bytes, object_pairs_hook=_unique_json_object)
    store = os.path.basename(os.path.dirname(path))
    match = RECOVERY_STORE_RE.fullmatch(store)
    if not match or int(match.group(1)) > int(RECOVERY_STORE_RE.fullmatch(RECOVERY_STORE).group(1)):
        raise RuntimeError("Unknown retained recovery version.")
    version = int(match.group(1))
    support = (LEGACY_RECOVERY_SUPPORT if version < 71 else
               V71_RECOVERY_SUPPORT if version == 71 else
               V77_RECOVERY_SUPPORT if version < 78 else
               V78_RECOVERY_SUPPORT if version == 78 else
               V79_RETAINED_SUPPORT if version == 79 else
               V81_RETAINED_SUPPORT if version < 82 else
               V84_RETAINED_SUPPORT if version <= 84 else
               V95_RETAINED_SUPPORT if version <= 95 else frozenset(RECOVERY_SUPPORT))
    paths = set(_retained_paths()) | support
    schema_one = {"schema", "identity", "build_fingerprint", "files"}
    schema_two = schema_one | {"recovery_store", "core_version"}
    schema = manifest.get("schema") if isinstance(manifest, dict) else None
    if (not isinstance(manifest, dict) or type(schema) is not int or
            (schema == 1 and set(manifest) != schema_one) or
            (schema == 2 and set(manifest) != schema_two) or
            schema not in (1, 2) or
            manifest["identity"] != key or
            manifest["build_fingerprint"] != build_fingerprint or
            not isinstance(manifest["files"], dict) or set(manifest["files"]) != paths):
        raise RuntimeError("Retained recovery manifest differs from the verified firmware identity.")
    if schema == 2 and (
            manifest["recovery_store"] != store or
            not RECOVERY_STORE_RE.fullmatch(manifest["recovery_store"]) or
            not isinstance(manifest["core_version"], str) or
            not CORE_VERSION_RE.fullmatch(manifest["core_version"])):
        raise RuntimeError("Retained recovery manifest metadata does not match its versioned store.")
    captured = {}
    capture_paths = {os.path.join(APPROVED_DIR, REFERENCE_FILES[0])}
    capture_paths.update(os.path.join(APPROVED_DIR, name + ".sha256")
                         for name in REFERENCE_FILES[::2])
    if _written is not None and set(_written) != paths | {"manifest.json"}:
        raise RuntimeError("The recovery write evidence is incomplete.")
    with _OwnedTreeReader(path) as reader:
        if reader.root_identity != manifest_root:
            raise RuntimeError("The retained recovery root changed.")
        reader.read("manifest.json", 0o600, manifest_digest,
                    verified=(manifest_digest, manifest_stamp), strict=True)
        for relative in sorted(paths):
            digest = manifest["files"][relative]
            proof = _written.get(relative) if _written is not None else None
            if proof is not None and proof[0] != digest:
                raise RuntimeError("The recovery write evidence differs from its manifest.")
            prior_data = (_captured or {}).get(relative) if proof is not None else None
            _stamp, data = reader.read(relative, 0o700 if relative in support else 0o600,
                                       digest, verified=proof,
                                       capture=relative in capture_paths and prior_data is None,
                                       strict=(_written is not None and
                                               (relative not in capture_paths or prior_data is not None)))
            if prior_data is not None:
                data = prior_data
            if data is not None:
                captured[relative] = data
        reader.layout(paths | {"manifest.json"})
    baseline = json.loads(captured[os.path.join(APPROVED_DIR, REFERENCE_FILES[0])],
                          object_pairs_hook=_unique_json_object)
    approved = _approved_identity_from_data(baseline)
    if approved["build_fingerprint"] != build_fingerprint:
        raise RuntimeError("The retained approved baseline belongs to another firmware build.")
    for name in REFERENCE_FILES[::2]:
        relative = os.path.join(APPROVED_DIR, name)
        checksum = captured[relative + ".sha256"].decode("ascii").strip()
        if checksum != manifest["files"][relative]:
            raise RuntimeError("A retained approved reference digest is invalid.")
    return manifest


def _verify_recovery_writes(path, written, root_identity):
    """Revalidate the exact durable writes after the atomic directory rename."""
    with _OwnedTreeReader(path) as reader:
        if reader.root_identity != root_identity:
            raise RuntimeError("The published recovery root changed.")
        for relative, proof in written.items():
            mode = 0o700 if relative in RECOVERY_SUPPORT else 0o600
            reader.read(relative, mode, proof[0], verified=proof, strict=True)
        reader.layout(set(written))



def _package_literals(tree, names):
    """Validate metadata assignments together in one AST traversal."""
    import ast
    names = set(names)
    matches = {name: [] for name in names}
    stores = {name: [] for name in names}
    for node in tree.body:
        targets = ([node.target] if isinstance(node, ast.AnnAssign) else
                   node.targets if isinstance(node, ast.Assign) else ())
        for target in targets:
            if isinstance(target, ast.Name) and target.id in names:
                matches[target.id].append((node, target))
    for node in ast.walk(tree):
        if (isinstance(node, ast.Name) and node.id in names and
                isinstance(node.ctx, ast.Store)):
            stores[node.id].append(node)
    result = {}
    for name in names:
        if (len(matches[name]) != 1 or len(stores[name]) != 1 or
                stores[name][0] is not matches[name][0][1]):
            raise RuntimeError(
                "Incoming recovery package metadata has duplicate or executable assignments.")
        try:
            result[name] = ast.literal_eval(matches[name][0][0].value)
        except (ValueError, TypeError) as error:
            raise RuntimeError(
                "Incoming recovery package metadata is not a literal.") from error
    return result


def _package_literal(tree, name):
    return _package_literals(tree, (name,))[name]


def _validate_recovery_package(source_root, *, check_syntax=False, source_digests=None,
                               source_metadata_verified=False, staged_evidence=None):
    """Validate candidate metadata and mapped recovery payload before target checks."""
    import ast
    source_path = os.path.join(source_root, "scripts", "stock-first-bootstrap.py")
    expected = (source_digests or {}).get("scripts/stock-first-bootstrap.py")
    source = _verified_staged_bytes(source_path, expected, staged_evidence)
    if source is None:
        reject_symlink_components(source_path)
        with open(source_path, "rb") as stream:
            source = stream.read()
        bootstrap_digest = hashlib.sha256(source).hexdigest()
    else:
        bootstrap_digest = expected
    if source_digests is not None and source_digests.get(
            "scripts/stock-first-bootstrap.py") != bootstrap_digest:
        raise RuntimeError("The incoming bootstrap changed during recovery validation.")
    try:
        validation = globals().get("_BOOTSTRAP_VALIDATION")
        if validation is not None:
            checked_digest, metadata = validation
            if checked_digest != bootstrap_digest:
                raise RuntimeError("The compiled bootstrap identity changed.")
        else:
            tree = ast.parse(source, filename=source_path)
            if check_syntax:
                # Parsing alone does not check all top-level syntax constraints.
                compile(tree, source_path, "exec", dont_inherit=True)
            metadata = _package_literals(tree, (
                "APP_VERSION", "RECOVERY_STORE", "RECOVERY_SUPPORT", "SOURCE_COMPONENTS"))
        version = metadata["APP_VERSION"]
        store = metadata["RECOVERY_STORE"]
        support = metadata["RECOVERY_SUPPORT"]
        components = metadata["SOURCE_COMPONENTS"]
    except (SyntaxError, ValueError, TypeError) as error:
        raise RuntimeError("Incoming recovery package metadata is invalid.") from error
    match = RECOVERY_STORE_RE.fullmatch(store) if isinstance(store, str) else None
    if (not isinstance(version, str) or not CORE_VERSION_RE.fullmatch(version) or
            version != APP_VERSION or store != RECOVERY_STORE or
            match is None or not isinstance(support, (tuple, list)) or
            not all(isinstance(item, str) for item in support) or
            len(support) != len(set(support)) or
            not isinstance(components, dict) or components != SOURCE_COMPONENTS or
            tuple(support) != RECOVERY_SUPPORT):
        raise RuntimeError(
            "Incoming package and recovery metadata are inconsistent.")
    for relative in support:
        if (not isinstance(relative, str) or relative.startswith("/") or
                "\\" in relative or any(part in ("", ".", "..")
                                         for part in relative.split("/"))):
            raise RuntimeError("Incoming recovery package contains an unsafe component path.")
    target_sources = {}
    for source_rel, target_rel in components.items():
        if target_rel in support:
            if target_rel in target_sources:
                raise RuntimeError(
                    "Incoming recovery support has conflicting package mappings.")
            target_sources[target_rel] = source_rel
    if set(target_sources) != set(support):
        raise RuntimeError(
            "Incoming recovery support is not fully represented by the package map.")
    digests = {}
    # Core updates have already checked every mapped file and parent against
    # the source identity on both sides of hashing. The caller must recheck
    # that identity after preflight and before the package is used.
    if source_metadata_verified and source_digests is None:
        raise RuntimeError("Verified package metadata requires component digests.")
    for target_rel in support:
        source_rel = target_sources[target_rel]
        path = os.path.join(source_root, *source_rel.split("/"))
        if not source_metadata_verified:
            reject_symlink_components(path)
            info = os.lstat(path)
            if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or
                    info.st_uid != 0 or info.st_gid != 0 or
                    stat.S_IMODE(info.st_mode) & 0o022):
                raise RuntimeError(
                    "Incoming recovery component ownership or permissions are unsafe.")
        if source_digests is None:
            digests[target_rel] = sha256_file(path)
        else:
            digest = source_digests.get(source_rel)
            if not isinstance(digest, str) or not SHA_RE.fullmatch(digest):
                raise RuntimeError("Incoming recovery component digest is missing.")
            digests[target_rel] = digest
    return {"core_version": version, "recovery_store": store,
            "recovery_number": int(match.group(1)), "support_digests": digests,
            "compiled_bootstrap_sha256": bootstrap_digest if check_syntax else None}


def _installed_recovery_store(install):
    """Read the installed store label without executing the installed bootstrap."""
    import ast
    path = os.path.join(install, "bin", "stock-first-bootstrap.py")
    reject_symlink_components(path)
    try:
        with open(path, "rb") as stream:
            tree = ast.parse(stream.read(), filename=path)
        store = _package_literal(tree, "RECOVERY_STORE")
    except (OSError, SyntaxError, RuntimeError) as error:
        raise RuntimeError(
            "Installed recovery version metadata cannot be verified.") from error
    if not isinstance(store, str) or not RECOVERY_STORE_RE.fullmatch(store):
        raise RuntimeError("Installed recovery version metadata is invalid.")
    return store


def _validate_recovery_package_against_retained(package, current_store,
                                                library, key,
                                                build_fingerprint):
    """Reject recovery-version collisions before the live stock audit or staging."""
    current_match = (RECOVERY_STORE_RE.fullmatch(current_store)
                     if isinstance(current_store, str) else None)
    if current_match is None:
        raise RuntimeError("Installed recovery version metadata is invalid.")
    current_number = int(current_match.group(1))
    current_path = os.path.join(library, current_store, key)
    reject_symlink_components(current_path)
    current_manifest = verify_retained_recovery(
        current_path, key, build_fingerprint)
    changed = any(package["support_digests"][name] !=
                  current_manifest["files"].get(name) for name in RECOVERY_SUPPORT)
    candidate_store = package["recovery_store"]
    candidate_number = package["recovery_number"]
    if candidate_store == current_store:
        if changed:
            raise RuntimeError(
                "Incoming recovery content changes under the retained version "
                "and differs from the retained bundle; advance the recovery "
                "version before updating.")
        return current_manifest
    if candidate_number == current_number + 1:
        pass
    elif candidate_number == current_number + 2:
        # A previously retained, verified intermediate recovery version may
        # already occupy the next slot even though it was never installed as
        # the active core. Validate it as a bridge; never replace or remove it.
        bridge_store = "approved-recovery-v{}".format(current_number + 1)
        bridge_path = os.path.join(library, bridge_store, key)
        reject_symlink_components(library)
        if not os.path.lexists(bridge_path):
            # v64 was published for offline review and the verified physical
            # baseline is v63. Advance directly to this exact v65 candidate
            # only when no v64 bundle exists for this identity. Never replace
            # an existing bridge or relax its validation when present.
            bridge_parent = os.path.dirname(bridge_path)
            if os.path.lexists(bridge_parent):
                reject_symlink_components(bridge_parent)
                secure_directory(bridge_parent, exact_mode=0o700)
            permitted_unpublished_gaps = {
                (63, 65, "0.3.60-dev", "0.3.62-dev"),
                (70, 72, "0.3.67-dev", "0.3.69-dev"),
                # v74 was rejected before installation because its checker did
                # not recognize the already installed standalone timelapse.
                # Preserve a retained v74 if present; never overwrite it.
                (73, 75, "0.3.70-dev", "0.3.72-dev"),
                # v78 was an offline candidate; v77 can also be the active
                # baseline on a separately accepted installation.
                (77, 79, "0.3.74-dev", "0.3.76-dev"),
                (80, 82, "0.3.77-dev", "0.3.79-dev"),
                # v83 was an offline candidate. Preserve and validate it
                # if retained, but permit the installed v82 baseline to
                # advance directly when that intermediate bundle is absent.
                (82, 84, "0.3.79-dev", "0.3.81-dev"),
                # v86 was an offline candidate. The verified v85 installation
                # may advance to v87 without creating or replacing v86.
                (85, 87, "0.3.82-dev", "0.3.84-dev"),
                # v92 was published offline; preserve it if retained. The
                # installed v91 may migrate directly to the Git architecture.
                (91, 93, "0.3.88-dev", "0.3.90-dev"),
            }
            transition = (current_number, candidate_number,
                          current_manifest.get("core_version"), package["core_version"])
            if not (current_manifest.get("schema") == 2 and transition in permitted_unpublished_gaps):
                raise RuntimeError(
                    "A sequential retained recovery version is missing; cannot advance across a version gap.")
        else:
            reject_symlink_components(bridge_path)
            bridge_manifest = verify_retained_recovery(
                bridge_path, key, build_fingerprint)
            if (bridge_manifest.get("schema") != 2 or
                    bridge_manifest.get("recovery_store") != bridge_store):
                raise RuntimeError(
                    "The intermediate retained recovery version is not version-bound.")
            if any(bridge_manifest["files"][name] != current_manifest["files"][name]
                   for name in _retained_paths()):
                raise RuntimeError(
                    "The intermediate recovery version does not preserve the approved stock references.")
    elif (current_number, candidate_number, current_manifest.get("core_version"),
          package["core_version"]) in ((76, 80, "0.3.73-dev", "0.3.77-dev"),
                                     (77, 80, "0.3.74-dev", "0.3.77-dev"),
                                     (76, 81, "0.3.73-dev", "0.3.78-dev"),
                                     (77, 81, "0.3.74-dev", "0.3.78-dev")):
        if current_manifest.get("schema") != 2:
            raise RuntimeError("The installed recovery is not version-bound.")
        for number, version in ((77, "0.3.74-dev"), (78, "0.3.75-dev"),
                                (79, "0.3.76-dev"), (80, "0.3.77-dev")):
            if number <= current_number or number >= candidate_number:
                continue
            store = "approved-recovery-v{}".format(number)
            path = os.path.join(library, store, key)
            reject_symlink_components(library)
            if not os.path.lexists(path):
                parent = os.path.dirname(path)
                if os.path.lexists(parent):
                    reject_symlink_components(parent)
                    secure_directory(parent, exact_mode=0o700)
                continue
            reject_symlink_components(path)
            bridge = verify_retained_recovery(path, key, build_fingerprint)
            if (bridge.get("schema") != 2 or bridge.get("recovery_store") != store or
                    bridge.get("core_version") != version or any(
                        bridge["files"][name] != current_manifest["files"][name]
                        for name in _retained_paths())):
                raise RuntimeError("The intermediate recovery does not preserve the approved identity.")
    elif (current_number, candidate_number, current_manifest.get("core_version"),
          package["core_version"]) in ((70, 73, "0.3.67-dev", "0.3.70-dev"),
                                       (76, 79, "0.3.73-dev", "0.3.76-dev")):
        # v71 and v72 may have been published without being installed. Preserve
        # each retained bridge and verify its reference identity before advancing.
        if current_manifest.get("schema") != 2:
            raise RuntimeError("The installed recovery is not version-bound.")
        bridges = (((71, "0.3.68-dev"), (72, "0.3.69-dev")) if current_number == 70 else
                   ((77, "0.3.74-dev"), (78, "0.3.75-dev")))
        for number, version in bridges:
            bridge_store = "approved-recovery-v{}".format(number)
            bridge_path = os.path.join(library, bridge_store, key)
            reject_symlink_components(library)
            if not os.path.lexists(bridge_path):
                parent = os.path.dirname(bridge_path)
                if os.path.lexists(parent):
                    reject_symlink_components(parent)
                    secure_directory(parent, exact_mode=0o700)
                continue
            reject_symlink_components(bridge_path)
            bridge = verify_retained_recovery(bridge_path, key, build_fingerprint)
            if (bridge.get("schema") != 2 or bridge.get("recovery_store") != bridge_store
                    or bridge.get("core_version") != version
                    or any(bridge["files"][name] != current_manifest["files"][name]
                           for name in _retained_paths())):
                raise RuntimeError("The intermediate recovery does not preserve the approved identity.")
    else:
        raise RuntimeError(
            "Changed recovery support must use the next sequential recovery version or a verified retained bridge.")
    if not changed:
        raise RuntimeError(
            "Recovery version metadata advances without a recovery-support change.")

    candidate_path = os.path.join(library, candidate_store, key)
    if os.path.lexists(candidate_path):
        candidate_manifest = verify_retained_recovery(
            candidate_path, key, build_fingerprint)
        if candidate_manifest.get("schema") != 2:
            raise RuntimeError(
                "Existing next-version recovery lacks version-bound manifest metadata.")
        if candidate_manifest.get("core_version") != package["core_version"]:
            raise RuntimeError(
                "Existing next-version recovery core metadata differs from the incoming package.")
        expected_files = dict(current_manifest["files"])
        expected_files.update(package["support_digests"])
        if candidate_manifest["files"] != expected_files:
            raise RuntimeError(
                "Existing recovery version conflicts with the incoming package digests.")
        return candidate_manifest
    return current_manifest


def _sync_directory(path):
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _publish_retained_recovery(staged_install, library, key, build_fingerprint,
                               rename_noreplace, *, verified_files=None, source_paths=None,
                               verified_sources=None, staged_evidence=None):
    """Publish the complete recovery tree in one rename, leaving the source intact."""
    import shutil
    import tempfile
    path = retained_recovery_path(library, key)
    parent = os.path.dirname(path)
    reject_symlink_components(library)
    secure_directory(library, exact_mode=0o700)
    if not os.path.lexists(parent):
        os.mkdir(parent, 0o700)
        _sync_directory(library)
    reject_symlink_components(parent)
    secure_directory(parent, exact_mode=0o700)
    paths = (*_retained_paths(), *RECOVERY_SUPPORT)
    if verified_files is None:
        files = {relative: sha256_file(os.path.join(staged_install, relative))
                 for relative in paths}
    else:
        files = {relative: verified_files.get(relative) for relative in paths}
        if any(not isinstance(value, str) or not SHA_RE.fullmatch(value)
               for value in files.values()):
            raise RuntimeError("Verified recovery component identities are incomplete.")
    if os.path.lexists(path):
        current = verify_retained_recovery(path, key, build_fingerprint)
        if current.get("schema") != 2:
            raise RuntimeError(
                "The current recovery version lacks version-bound manifest metadata.")
        if any(files[name] != current["files"][name] for name in _retained_paths()):
            raise RuntimeError("The installed approved bundle differs from permanent recovery.")
        if any(files[name] != current["files"][name] for name in RECOVERY_SUPPORT):
            raise RuntimeError(
                "Installed recovery support differs from the retained bundle; "
                "advance the recovery version before updating.")
        return path
    stage = tempfile.mkdtemp(prefix=".unpublished-", dir=parent)
    written = {}
    captured = {}
    capture_paths = {os.path.join(APPROVED_DIR, REFERENCE_FILES[0])}
    capture_paths.update(os.path.join(APPROVED_DIR, name + ".sha256")
                         for name in REFERENCE_FILES[::2])
    directories = {stage}
    mount = _update_mount_identity(parent)
    try:
        if verified_sources is not None and _update_mount_identity(staged_install) != verified_sources["mount"]:
            raise RuntimeError("The recovery source mount changed.")
        reader_context = (_OwnedTreeReader(staged_install) if verified_sources is not None
                          else contextlib.nullcontext())
        with reader_context as reader:
            for relative, digest in files.items():
                source = (source_paths[relative] if source_paths is not None
                          else os.path.join(staged_install, relative))
                dest = os.path.join(stage, relative)
                mode = 0o700 if relative in RECOVERY_SUPPORT else 0o600
                current = stage
                for part in os.path.dirname(relative).split("/"):
                    if not part:
                        continue
                    current = os.path.join(current, part)
                    if current not in directories:
                        os.mkdir(current, 0o700)
                        os.chmod(current, 0o700)
                        directories.add(current)
                proof = (verified_sources or {}).get("recovery_bytes", {}).get(relative)
                content = None
                if proof and os.path.abspath(source) == os.path.join(os.path.abspath(staged_install), relative):
                    prior_digest, stamp, content = proof
                    if prior_digest != digest:
                        raise RuntimeError("The verified recovery source identity changed.")
                    reader.read(relative, mode, digest, verified=(digest, stamp), strict=True)
                else:
                    content = _verified_staged_bytes(source, digest, staged_evidence)
                if content is None:
                    reject_symlink_components(source)
                    secure_file(source, None if source_paths is not None else mode)
                    fd = os.open(source, os.O_RDONLY | os.O_NOFOLLOW)
                    try:
                        stamp = _registry_file_stamp(os.fstat(fd))
                        with os.fdopen(fd, "rb", closefd=False) as stream:
                            content = stream.read()
                        if (_registry_file_stamp(os.fstat(fd)) != stamp or
                                _registry_file_stamp(os.lstat(source)) != stamp or
                                hashlib.sha256(content).hexdigest() != digest):
                            raise RuntimeError("Approved recovery source changed during staging.")
                    finally:
                        os.close(fd)
                stamp = write_exclusive(dest, content, mode, capture_identity=True)
                written[relative] = (digest, stamp)
                if relative in capture_paths:
                    # The verified source bytes were just written exclusively and
                    # synchronized. The next pass checks the exact live write identity.
                    captured[relative] = content
        if verified_sources is not None and _update_mount_identity(staged_install) != verified_sources["mount"]:
            raise RuntimeError("The recovery source mount changed.")
        manifest = canonical({
            "schema": 2, "identity": key, "build_fingerprint": build_fingerprint,
            "recovery_store": RECOVERY_STORE, "core_version": APP_VERSION, "files": files,
        })
        stamp = write_exclusive(os.path.join(stage, "manifest.json"), manifest,
                                capture_identity=True)
        written["manifest.json"] = (hashlib.sha256(manifest).hexdigest(), stamp)
        # Each file was hashed before its exclusive, fsynced write. Revalidate
        # those exact file identities and the complete layout instead of reading
        # all bodies again and walking the same tree three additional times.
        with _OwnedTreeReader(stage) as reader:
            root_identity = reader.root_identity
        verify_retained_recovery(stage, key, build_fingerprint, _written=written, _captured=captured)
        for directory in sorted(directories, key=lambda p: p.count(os.sep), reverse=True):
            _sync_directory(directory)
        if _update_mount_identity(parent) != mount:
            raise RuntimeError("The recovery publication mount changed.")
        rename_noreplace(stage, path)
        _sync_directory(parent)
        if _update_mount_identity(parent) != mount:
            raise RuntimeError("The recovery publication mount changed.")
        _verify_recovery_writes(path, written, root_identity)
        return path

    finally:
        if os.path.isdir(stage):
            shutil.rmtree(stage)


def load_approved_identity(app_root):
    path = os.path.join(app_root, APPROVED_DIR, REFERENCE_FILES[0])
    return _approved_identity_from_data(load_json_unique(path))


def _approved_identity_from_data(baseline):
    if (not isinstance(baseline, dict) or baseline.get("schema") != 3 or
            not isinstance(baseline.get("identity"), dict)):
        raise RuntimeError("The approved firmware identity is malformed.")
    verified = {"identity": baseline["identity"],
                "build_fingerprint": baseline.get("build_fingerprint")}
    if _validated_identity_bundle(verified) is None:
        raise RuntimeError("The approved firmware identity is invalid.")
    return verified


def detect_printer_model(verified_identity=None, system_root="/"):
    try:
        return detect_device_identity(verified_identity, system_root)["model"]
    except (OSError, RuntimeError):
        return "UNKNOWN"


def detect_firmware_version(verified_identity=None, system_root="/"):
    try:
        return detect_device_identity(verified_identity, system_root)["firmware"]
    except (OSError, RuntimeError):
        return "UNKNOWN"


def detect_printer_state(timeout=2.0):
    import urllib.error
    import urllib.request
    request = urllib.request.Request(
        "http://localhost:7125/printer/objects/query?print_stats=state",
        headers={"Accept": "application/json"}, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read(65536).decode("utf-8"))
        state = payload["result"]["status"]["print_stats"]["state"]
        if isinstance(state, str) and re.fullmatch(r"[A-Za-z _-]{1,32}", state):
            return state.upper().replace(" ", "_")
    except (OSError, ValueError, KeyError, TypeError, urllib.error.URLError):
        pass
    return "UNKNOWN"


def _unknown_cfs_status(api="UNAVAILABLE"):
    return {"status": "UNKNOWN", "units": "UNKNOWN",
            "filament_slots": "UNKNOWN", "api": api,
            "disconnected_units": 0, "unused_entries": 0,
            "unknown_entries": 0, "contradictory_entries": 0}


def _summarize_cfs_status(status):
    """Return bounded, non-identifying CFS facts from a native status object."""
    unknown = _unknown_cfs_status("AVAILABLE")
    if not isinstance(status, dict):
        return dict(unknown, detail="native box object unavailable")
    unit_entries = [(key, value) for key, value in status.items()
                    if CFS_UNIT_KEY_RE.fullmatch(key)]
    if not unit_entries:
        if _native_false(status.get("enable")):
            return dict(unknown, status="DISABLED",
                        detail="native CFS object disabled; no unit entries")
        return dict(unknown, detail="native unit entries unavailable")

    connected = 0
    disconnected = 0
    unused = 0
    unknown_units = 0
    contradictory = 0
    connected_capacities = []
    for _name, unit in unit_entries:
        classification, capacity = _classify_cfs_unit(unit)
        if classification == "CONNECTED":
            connected += 1
            connected_capacities.append(capacity)
        elif classification == "DISCONNECTED":
            disconnected += 1
        elif classification == "UNUSED":
            unused += 1
        elif classification == "CONTRADICTORY":
            contradictory += 1
        else:
            unknown_units += 1

    global_state = _native_text(status.get("state"))
    enabled = _native_true(status.get("enable"))
    disabled = _native_false(status.get("enable"))
    if contradictory or (connected and disabled) or (connected and global_state in
                                                       ("disconnect", "disconnected")):
        summary_status = "CONTRADICTORY"
    elif connected:
        summary_status = "CONNECTED"
        if disconnected or unknown_units or enabled is None or global_state != "connect":
            summary_status = "CONNECTED_WITH_UNKNOWN_STATE"
    elif unknown_units:
        summary_status = "UNKNOWN"
    elif disabled:
        summary_status = "DISABLED"
    elif disconnected:
        summary_status = "DISCONNECTED"
    elif unused == len(unit_entries):
        if global_state == "connect":
            summary_status = "CONTRADICTORY"
        else:
            summary_status = "NO_CFS_CONNECTED"
    else:
        summary_status = "UNKNOWN"

    if connected:
        units = connected
        if unknown_units or contradictory or any(capacity is None
                                                  for capacity in connected_capacities):
            capacity = "UNKNOWN"
        else:
            capacity = sum(connected_capacities)
    elif summary_status in ("NO_CFS_CONNECTED", "DISABLED", "DISCONNECTED"):
        units = 0
        capacity = 0
    else:
        units = "UNKNOWN"
        capacity = "UNKNOWN"
    return {"status": summary_status, "units": units,
            "filament_slots": capacity, "api": "AVAILABLE",
            "disconnected_units": disconnected, "unused_entries": unused,
            "unknown_entries": unknown_units,
            "contradictory_entries": contradictory}


def detect_menu_runtime(timeout=0.8):
    """Read live printer and CFS status in one bounded, read-only API query."""
    import urllib.error
    import urllib.request
    unknown = {"state": "UNKNOWN", "cfs": _unknown_cfs_status(),
               "source": "UNAVAILABLE"}
    request = urllib.request.Request(
        "http://127.0.0.1:7125/printer/objects/query?print_stats=state&box",
        headers={"Accept": "application/json"}, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read(65537)
        if len(raw) > 65536:
            return unknown
        payload = json.loads(raw.decode("utf-8"))
        object_status = payload["result"]["status"]
        if not isinstance(object_status, dict):
            return unknown
    except (OSError, ValueError, KeyError, TypeError, urllib.error.URLError):
        return unknown

    state = "UNKNOWN"
    print_stats = object_status.get("print_stats")
    if isinstance(print_stats, dict):
        candidate = print_stats.get("state")
        if isinstance(candidate, str) and re.fullmatch(r"[A-Za-z _-]{1,32}", candidate):
            state = candidate.upper().replace(" ", "_")
    return {"state": state,
            "cfs": _summarize_cfs_status(object_status.get("box")),
            "source": "LIVE_MOONRAKER"}


def detect_cfs_hardware(timeout=2.0):
    """Read and summarize the native Creality ``box`` status without actions.

    Only the verified connection/sentinel fields and per-unit slot-array
    lengths are interpreted. The raw payload, including serial, UUID, and RFID
    properties, is never returned, logged, or persisted.
    """
    unknown = _unknown_cfs_status()
    import urllib.error
    import urllib.request
    request = urllib.request.Request(
        "http://127.0.0.1:7125/printer/objects/query?box",
        headers={"Accept": "application/json"}, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read(65537)
        if len(raw) > 65536:
            return dict(unknown, api="AVAILABLE", detail="native response too large")
        payload = json.loads(raw.decode("utf-8"))
        object_status = payload["result"]["status"]
        if not isinstance(object_status, dict):
            return dict(unknown, api="AVAILABLE", detail="invalid native status object")
        status = object_status.get("box")
        if not isinstance(status, dict):
            return dict(unknown, api="AVAILABLE", detail="native box object unavailable")
    except (OSError, ValueError, KeyError, TypeError, urllib.error.URLError):
        return unknown

    return _summarize_cfs_status(status)


def _native_text(value):
    return value.strip().lower() if isinstance(value, str) else ""


def _native_true(value):
    return True if value is True or (type(value) is int and value == 1) or value == "1" else None


def _native_false(value):
    return True if value is False or (type(value) is int and value == 0) or value == "0" else None


def _cfs_sentinel(value):
    return value is None or value == "None"


def _cfs_unused(unit):
    if not isinstance(unit, dict):
        return False
    if not (_cfs_sentinel(unit.get("state")) and
            _cfs_sentinel(unit.get("filament")) and
            _cfs_sentinel(unit.get("filament_detected")) and
            unit.get("version") == "-1" and _cfs_sentinel(unit.get("type")) and
            unit.get("mode") == "-1" and
            _cfs_sentinel(unit.get("temperature"))):
        return False
    for field in ("material_type", "color_value"):
        values = unit.get(field)
        if (not isinstance(values, list) or len(values) != 4 or
                any(value != "-1" for value in values)):
            return False
    return True


def _classify_cfs_unit(unit):
    if not isinstance(unit, dict):
        return "UNKNOWN", None
    if _cfs_unused(unit):
        return "UNUSED", 0
    state = _native_text(unit.get("state"))
    unit_type = _native_text(unit.get("type"))
    version = unit.get("version")
    valid_version = (isinstance(version, str) and
                     FIRMWARE_VERSION_RE.fullmatch(version) is not None)
    if state == "connect":
        if unit_type != "cfs" or not valid_version:
            return "CONTRADICTORY", None
        material = unit.get("material_type")
        colors = unit.get("color_value")
        if (not isinstance(material, list) or not isinstance(colors, list) or
                len(material) != len(colors) or not 1 <= len(material) <= 16 or
                any(not isinstance(value, str) for value in material + colors)):
            return "CONNECTED", None
        return "CONNECTED", len(material)
    if state in ("disconnect", "disconnected"):
        if unit_type == "cfs" and valid_version:
            return "DISCONNECTED", None
        return "CONTRADICTORY", None
    return "UNKNOWN", None


def detect_ip_address():
    import fcntl
    import struct
    probe = None
    try:
        probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        for _index, name in socket.if_nameindex():
            if name == "lo":
                continue
            try:
                request = struct.pack("256s", name.encode("ascii")[:15])
                response = fcntl.ioctl(probe.fileno(), 0x8915, request)
                address = _valid_ipv4(socket.inet_ntoa(response[20:24]))
                if address:
                    return address
            except (OSError, UnicodeError, struct.error, ValueError):
                continue
    except (AttributeError, OSError):
        pass
    finally:
        if probe is not None:
            try:
                probe.close()
            except OSError:
                pass
    for output, interface_aware in _network_tool_outputs():
        address = _parse_network_tool_output(output, interface_aware)
        if address:
            return address
    return "UNKNOWN"


def _valid_ipv4(value):
    import ipaddress
    try:
        address = ipaddress.IPv4Address(value)
    except (ipaddress.AddressValueError, ValueError):
        return None
    if address.is_loopback or address.is_unspecified or address.is_multicast:
        return None
    return str(address)


def _network_tool_outputs():
    import shutil
    commands = []
    for name in ("ip", "ifconfig", "busybox"):
        executable = shutil.which(name, path=NETWORK_TOOL_PATH)
        if executable:
            if name == "ip":
                commands.append(([executable, "addr", "show"], True))
            elif name == "ifconfig":
                commands.append(([executable, "-a"], False))
            else:
                commands.extend((([executable, "ip", "addr", "show"], True),
                                 ([executable, "ifconfig", "-a"], False)))
    for args, interface_aware in commands:
        try:
            result = subprocess.run(args, stdout=subprocess.PIPE,
                                    stderr=subprocess.PIPE, check=False,
                                    universal_newlines=True, timeout=2)
        except (OSError, UnicodeError, subprocess.SubprocessError):
            continue
        if result.returncode == 0:
            yield result.stdout, interface_aware


def _parse_network_tool_output(output, interface_aware):
    current_is_loopback = False
    for line in output.splitlines():
        if interface_aware:
            match = re.match(r"^\s*\d+:\s*([^:@]+)(?:@[^:]+)?:", line)
            if match:
                current_is_loopback = match.group(1) == "lo"
                continue
            if current_is_loopback:
                continue
            match = re.search(r"\binet\s+([0-9.]+)(?:/[0-9]+)?\b", line)
        else:
            match = re.match(
                r"^\s*([A-Za-z0-9_.-]+)(?::\s+flags=|\s+Link encap:)", line)
            if match:
                current_is_loopback = match.group(1) == "lo"
            if current_is_loopback:
                continue
            match = re.search(r"\binet(?: addr:)?\s*([0-9.]+)\b", line)
        if match:
            address = _valid_ipv4(match.group(1))
            if address:
                return address
    return None


def display_information(stock_integrity="UNKNOWN", verified_identity=None):
    try:
        detected = detect_device_identity(verified_identity)
    except (OSError, RuntimeError):
        detected = {}
    try:
        ip_address = detect_ip_address()
    except Exception:
        ip_address = "UNKNOWN"
    try:
        cfs = detect_cfs_hardware()
    except Exception:
        cfs = {"status": "UNKNOWN", "units": "UNKNOWN",
               "filament_slots": "UNKNOWN", "api": "UNAVAILABLE"}
    return {
        "version": APP_VERSION,
        "model": detected.get("model", "UNKNOWN"),
        "model_code": detected.get("model_code", "UNKNOWN"),
        "firmware": detected.get("firmware", "UNKNOWN"),
        "firmware_validation": detected.get("firmware_build_validation", "UNKNOWN"),
        "firmware_detection_status": detected.get(
            "firmware_detection_status", "UNKNOWN"),
        "firmware_warning": detected.get("firmware_warning"),
        "architecture": detected.get("architecture", "UNKNOWN"),
        "platform": detected.get("platform", "UNKNOWN"),
        "os": detected.get("os", "UNKNOWN"),
        "openwrt_version": detected.get("openwrt_version", "UNKNOWN"),
        "ip": ip_address,
        "state": detect_printer_state(),
        "cfs": cfs,
        "stock_integrity": stock_integrity,
    }


def automatic_preflight(udisk_root, source_root, system_root="/",
                        verified_identity=None, verified_package=None, operation_scoped=False):
    import shutil
    verified_identity = verified_identity or _live_firmware_identity(
        source_root, system_root)
    detected = detect_device_identity(verified_identity, system_root)
    resolved = _verified_supported_environment(
        verified_identity, system_root, detected=detected)
    model = detected["model"]
    firmware = detected["firmware"]
    architecture = detected["architecture"]
    state = detect_printer_state()
    if state not in ("STANDBY", "IDLE", "COMPLETE", "CANCELLED"):
        raise RuntimeError("The printer operating state could not be verified as safe.")
    ip_address = "UNKNOWN"
    cfs = {"status": "UNKNOWN", "units": "UNKNOWN",
           "filament_slots": "UNKNOWN", "api": "UNAVAILABLE"}
    if not operation_scoped:
        # These display-only facts do not authorize a core update. Keep the
        # live printer-state and firmware gates above for every operation.
        try:
            ip_address = detect_ip_address()
        except Exception:
            pass
        try:
            cfs = detect_cfs_hardware()
        except Exception:
            pass
    # Only the mapped components are staged or retained. Do not traverse an
    # arbitrary checkout, extracted documentation or unrelated user files.
    if verified_package is not None:
        # The locked update checks the same tree and mount again after this
        # preflight. Reuse its size here instead of traversing it a third time.
        package_size = verified_package[1]
    else:
        package_size = 0
        for relative in SOURCE_COMPONENTS:
            path = os.path.join(source_root, *relative.split("/"))
            reject_symlink_components(path)
            info = os.lstat(path)
            if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or
                    info.st_uid != 0 or info.st_gid != 0 or info.st_mode & 0o022):
                raise RuntimeError("Incoming update component metadata is unsafe.")
            package_size += info.st_size
    free = shutil.disk_usage(udisk_root).free
    required = package_size * 3 + 16 * 1024 * 1024
    if free < required:
        raise RuntimeError("There is not enough free UDISK storage to install safely.")
    return {"model": model, "model_code": detected["model_code"],
            "firmware": firmware, "architecture": architecture,
            "platform": detected["platform"], "os": detected["os"],
            "openwrt_version": detected["openwrt_version"],
            "build_fingerprint": detected["build_fingerprint"],
            "ip": ip_address, "state": state, "cfs": cfs,
            "firmware_validation": resolved["firmware_validation"],
            "firmware_detection_status": detected["firmware_detection_status"],
            "firmware_warning": detected["firmware_warning"],
            "core_compatibility": resolved["core_compatibility"],
            "free_bytes": free}


def feature_directories(registry):
    directories = set()
    for feature_id, feature in registry["features"].items():
        if feature_id == CORE_FEATURE_ID:
            continue
        for item in feature["owned_paths"]:
            directory = os.path.dirname(item["path"])
            while directory:
                directories.add(directory)
                directory = os.path.dirname(directory)
    return directories


def validate_install_layout(app_root, registry, *, tree_records=None):
    owned = set()
    for feature in registry["features"].values():
        owned.update(item["path"] for item in feature["owned_paths"])
    expected = owned | {REGISTRY_NAME}
    actual = set()
    # Derive directories from registered file paths so a newer checker can
    # validate the previous core layout before migrating it. Newly introduced
    # recovery directories become required only after the incoming core owns a
    # file beneath them; unknown directories still fail closed.
    expected_dirs = set()
    for relative in expected:
        directory = os.path.dirname(relative)
        while directory:
            expected_dirs.add(directory)
            directory = os.path.dirname(directory)
    actual_dirs = set()

    def file_record(relative):
        if relative in LEGACY_BYTECODE_PATHS:
            if relative[:-1] not in owned:
                raise RuntimeError("Legacy bytecode has no registered source file.")
            _validate_legacy_bytecode(os.path.join(app_root, *relative.split("/")))
        actual.add(relative)

    if tree_records is None:
        for root, dirs, files in os.walk(app_root, followlinks=False):
            for name in list(dirs):
                path = os.path.join(root, name)
                if os.path.islink(path):
                    raise RuntimeError("Unknown symbolic link in Helper Script installation.")
                actual_dirs.add(os.path.relpath(path, app_root).replace(os.sep, "/"))
            for name in files:
                relative = os.path.relpath(os.path.join(root, name), app_root).replace(os.sep, "/")
                file_record(relative)
    else:
        # The core-update snapshot already enumerated and lstat'ed every path.
        # Validate that same inventory instead of walking the tree again.
        for record in tree_records:
            relative = record["path"]
            if not relative:
                continue
            if record["type"] == "directory":
                actual_dirs.add(relative)
            else:
                if record["type"] == "symlink" and relative in expected_dirs:
                    raise RuntimeError("Unknown symbolic link in Helper Script installation.")
                file_record(relative)
    if actual - LEGACY_BYTECODE_PATHS != expected:
        raise RuntimeError("Helper Script installation contains missing or unowned files.")
    if actual_dirs != expected_dirs:
        raise RuntimeError("Helper Script installation contains missing or unowned directories.")
    for relative in sorted(expected_dirs | {""}):
        path = os.path.join(app_root, relative)
        secure_directory(path, exact_mode=0o700)


def _validate_legacy_bytecode(path):
    reject_symlink_components(path)
    info = os.lstat(path)
    mode = stat.S_IMODE(info.st_mode)
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or
            info.st_gid != 0 or info.st_nlink != 1 or
            mode not in (0o600, 0o644)):
        raise RuntimeError("Legacy bytecode permissions, ownership, or link safety are invalid.")


def _copy_stage_progress(ui, operation, component, stage, started, *,
                        completed=None, total=None, bytes_done=None,
                        bytes_total=None, finished=False):
    if ui is None:
        return
    now = time.monotonic()
    elapsed = now - started
    reporter = getattr(ui, "operation_progress", None)
    if callable(reporter):
        reporter(operation, component, stage, elapsed=elapsed,
                 completed=completed, total=total,
                 bytes_done=bytes_done, bytes_total=bytes_total,
                 speed=(bytes_done / elapsed if bytes_done is not None and elapsed > 0 else None),
                 finished=finished)
    else:
        ui.progress("{} — {}: {} of {} files, {} bytes, {:.2f}s".format(
            operation, component, completed or 0, total or 0,
            bytes_done or 0, elapsed))


def _clone_unchanged_core_file(source, target, entry):
    """Clone a verified regular file without sharing a writable inode.

    Unsupported filesystems return False so the normal package copy is used.
    The staged file is still content-verified by the ownership guard.
    """
    import errno
    import fcntl
    source_fd = os.open(source, os.O_RDONLY | os.O_NOFOLLOW)
    target_fd = None
    try:
        info = os.fstat(source_fd)
        expected = (entry["device"], entry["inode"], stat.S_IFREG | entry["mode"],
                    entry["uid"], entry["gid"], entry["links"], entry["size"],
                    entry["mtime_ns"], entry["ctime_ns"])
        if _registry_file_stamp(info) != expected or entry["type"] != "file":
            raise RuntimeError("The verified core source changed before cloning.")
        target_fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o700)
        try:
            fcntl.ioctl(target_fd, 0x40049409, source_fd)  # Linux FICLONE
        except OSError as error:
            if error.errno not in (errno.EOPNOTSUPP, errno.ENOTTY, errno.EXDEV,
                                   errno.EINVAL, errno.ENOSYS):
                raise
            os.close(target_fd)
            target_fd = None
            os.unlink(target)
            return False
        if (_registry_file_stamp(os.fstat(source_fd)) != expected or
                _registry_file_stamp(os.lstat(source)) != expected):
            raise RuntimeError("The verified core source changed during cloning.")
        return True
    finally:
        if target_fd is not None:
            os.close(target_fd)
        os.close(source_fd)


def _copy_components(source_root, stage, *, ui=None, operation="Staging",
                     previous_install=None, previous_registry=None,
                     previous_snapshot=None, source_digests=None):
    import shutil
    components = tuple(SOURCE_COMPONENTS.items())
    bytes_total = sum(os.path.getsize(os.path.join(source_root, *source_rel.split("/")))
                      for source_rel, _target_rel in components)
    bytes_done = 0
    started = time.monotonic()
    last_progress = started
    previous_hashes = {}
    previous_entries = {}
    clone_supported = bool(previous_install and previous_registry and
                           previous_snapshot and source_digests)
    if clone_supported:
        previous_hashes = {item["path"]: item["sha256"] for item in
                           previous_registry["features"][CORE_FEATURE_ID]["owned_paths"]}
        previous_entries = {item["path"]: item for item in previous_snapshot["records"]
                            if item["type"] == "file"}
    for index, (source_rel, target_rel) in enumerate(components, 1):
        source = os.path.join(source_root, *source_rel.split("/"))
        if not os.path.isfile(source) or os.path.islink(source):
            raise RuntimeError("Required development component is missing or unsafe")
        target = os.path.join(stage, *target_rel.split("/"))
        os.makedirs(os.path.dirname(target), mode=0o700, exist_ok=True)
        cloned = False
        if (clone_supported and target_rel in previous_entries and
                previous_hashes.get(target_rel) == source_digests.get(source_rel) and
                source_rel in source_digests):
            cloned = _clone_unchanged_core_file(
                os.path.join(previous_install, *target_rel.split("/")), target,
                previous_entries[target_rel])
            if not cloned:
                # All core paths share the staging filesystem. Once cloning
                # is unsupported, avoid repeating the same failed ioctl.
                clone_supported = False
        if not cloned:
            shutil.copyfile(source, target, follow_symlinks=False)
        os.chown(target, 0, 0)
        os.chmod(target, 0o700)
        bytes_done += os.path.getsize(target)
        now = time.monotonic()
        if now - last_progress >= 0.5 or index == len(components):
            _copy_stage_progress(ui, operation, "Core components",
                                 "Copying verified source files", started,
                                 completed=index, total=len(components),
                                 bytes_done=bytes_done, bytes_total=bytes_total,
                                 finished=index == len(components))
            last_progress = now
    for relative in ("bin", "scripts", "scripts/integrity"):
        os.chmod(os.path.join(stage, *relative.split("/")), 0o700)


def _copy_reference_state(install, stage, *, ui=None, operation="Staging",
                          verified_references=None):
    import shutil
    references = []
    for relative in (APPROVED_DIR, CANDIDATE_DIR):
        names = REFERENCE_FILES if relative == APPROVED_DIR else CANDIDATE_FILES
        references.extend((relative, name) for name in names)
    if verified_references is not None and set(verified_references) != {
            os.path.join(relative, name) for relative, name in references}:
        raise RuntimeError("The verified reference snapshot is incomplete.")
    bytes_total = sum(os.path.getsize(os.path.join(install, relative, name))
                      for relative, name in references)
    bytes_done = 0
    started = time.monotonic()
    last_progress = started
    total = len(references)
    completed = 0
    for relative in (APPROVED_DIR, CANDIDATE_DIR):
        source_dir = os.path.join(install, *relative.split("/"))
        target_dir = os.path.join(stage, *relative.split("/"))
        os.makedirs(target_dir, mode=0o700, exist_ok=True)
        os.chown(target_dir, 0, 0)
        os.chmod(target_dir, 0o700)
        names = REFERENCE_FILES if relative == APPROVED_DIR else CANDIDATE_FILES
        for name in names:
            source = os.path.join(source_dir, name)
            info = os.lstat(source)
            if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_gid != 0:
                raise RuntimeError("Existing approved reference state is not secure.")
            target = os.path.join(target_dir, name)
            if verified_references is not None:
                # The caller binds these bytes to the previous ownership
                # registry and rechecks the installed tree before publication.
                # write_exclusive synchronizes the file; staged ownership
                # verification checks the copied bytes against the snapshot.
                write_exclusive(target, verified_references[os.path.join(relative, name)])
            else:
                shutil.copyfile(source, target, follow_symlinks=False)
                os.chown(target, 0, 0)
                os.chmod(target, 0o600)
                if sha256_file(source) != sha256_file(target):
                    raise RuntimeError("Approved references changed while staging update.")
            completed += 1
            bytes_done += os.path.getsize(target)
            now = time.monotonic()
            if now - last_progress >= 0.5 or completed == total:
                _copy_stage_progress(ui, operation, "Approved references",
                                     "Copying and validating references", started,
                                     completed=completed, total=total,
                                     bytes_done=bytes_done, bytes_total=bytes_total,
                                     finished=completed == total)
                last_progress = now


def _installed_feature_records(registry):
    return {key: value for key, value in registry["features"].items()
            if key != CORE_FEATURE_ID}


def _relocate_installed_features(install, stage, registry, expected_digest=None,
                                 expected_metadata_identity=None):
    """Move the verified feature tree once; never copy large installed payloads."""
    features = _installed_feature_records(registry)
    source = os.path.join(install, "features")
    target = os.path.join(stage, "features")
    expected = feature_directories(registry)
    if expected:
        reject_symlink_components(source)
        secure_directory(source, exact_mode=0o700)
        if os.path.lexists(target):
            raise RuntimeError("Incoming core unexpectedly contains installed features.")
        if expected_digest is None:
            raise RuntimeError("Registered installed features are missing.")
        os.rename(source, target)
        _sync_directory(install)
        _sync_directory(stage)
        if expected_metadata_identity is not None:
            # The ownership guard already hashed these exact files. A rename
            # preserves their inode identities; verify the complete live
            # shape and file metadata rather than reading the payload again.
            if _update_tree_metadata_identity(target) != expected_metadata_identity:
                raise RuntimeError("Installed feature data changed during core staging.")
            tree_digest = expected_digest
        else:
            tree_digest = _feature_tree_digest(target)
            if tree_digest != expected_digest:
                raise RuntimeError("Installed feature data changed during core staging.")
    else:
        if os.path.lexists(source) or os.path.lexists(target):
            raise RuntimeError("Unregistered feature data blocks the core update.")
        tree_digest = None
    return features, tree_digest


def _rename_exchange(left, right):
    """Atomically exchange two same-filesystem directories or fail closed."""
    import ctypes
    if not sys.platform.startswith("linux"):
        raise RuntimeError("Safe atomic update is unavailable on this platform.")
    libc = ctypes.CDLL(None, use_errno=True)
    function = getattr(libc, "renameat2", None)
    if function is None:
        raise RuntimeError("Linux renameat2 is unavailable; update was not published.")
    function.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int,
                         ctypes.c_char_p, ctypes.c_uint]
    function.restype = ctypes.c_int
    result = function(-100, os.fsencode(left), -100, os.fsencode(right), 2)
    if result != 0:
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error))


def _verify_install_tree(path, checker=None, expected_registry=None):
    registry = _verify_install_ownership(path)
    if expected_registry is not None and registry != expected_registry:
        return False
    result = checker(path) if checker else run_checker(path, print_output=False)
    return result == 0


def _verify_install_ownership(path):
    secure_directory(path, exact_mode=0o700)
    registry = validate_registry(os.path.join(path, REGISTRY_NAME), path)
    validate_install_layout(path, registry)
    return registry


def _verify_install_snapshot(path, *, feature_snapshot=None):
    """Verify ownership and capture the transaction identity in one layout walk."""
    secure_directory(path, exact_mode=0o700)
    registry = validate_registry(os.path.join(path, REGISTRY_NAME), path)
    identity = _update_tree_metadata_identity(path, layout_registry=registry,
                                              snapshot=feature_snapshot)
    return registry, identity


def _verify_staged_update_tree(path, checker=None, *, verified_registry=None,
                               verified_stamps=None):
    """Verify staged ownership without rescanning unchanged native stock.

    Registered staged files remain fully hashed by _verify_install_ownership.
    Live stock is checked by the scoped checker both before and after
    publication; this function avoids a redundant native scan of the staged
    copy. Explicit test/caller checkers still run after staged ownership.
    """
    if verified_registry is None:
        _verify_install_ownership(path)
    else:
        registry_path = os.path.join(path, REGISTRY_NAME)
        secure_file(registry_path, 0o600)
        if load_json_unique(registry_path) != verified_registry:
            raise RuntimeError("The staged ownership registry changed.")
        validate_registry_data(verified_registry, path, verify_files=False)
        validate_install_layout(path, verified_registry)
        if verified_stamps is None:
            raise RuntimeError("Staged content verification evidence is missing.")
        for feature in verified_registry["features"].values():
            for item in feature["owned_paths"]:
                if verified_stamps.get(item["path"]) != _registry_file_stamp(
                        os.lstat(os.path.join(path, *item["path"].split("/")))):
                    raise RuntimeError("The staged file changed after verification.")
                if _registry_entry_metadata(path, item["path"]) != {
                        key: item[key] for key in ("path", "mode", "uid", "gid")}:
                    raise RuntimeError("The staged ownership metadata changed.")
    return checker(path) == 0 if checker is not None else True


def _update_mount_identity(path):
    """Return the mount identity used to bind a core transaction to UDISK."""
    path = os.path.realpath(path)
    info = os.stat(path)
    statvfs = os.statvfs(path)
    mount = None
    if sys.platform.startswith("linux"):
        def decode_mount_field(value):
            raw = value.encode(sys.getfilesystemencoding(), "surrogateescape")
            raw = re.sub(rb"\\([0-7]{3})",
                         lambda match: bytes((int(match.group(1), 8),)), raw)
            return os.fsdecode(raw)

        matches = []
        try:
            with open("/proc/self/mountinfo", "r", encoding="utf-8",
                      errors="surrogateescape") as stream:
                for line in stream:
                    before, separator, after = line.rstrip("\n").partition(" - ")
                    fields = before.split()
                    filesystem = after.split()
                    if not separator or len(fields) < 5 or len(filesystem) < 2:
                        raise RuntimeError("The active mount table is malformed.")
                    mountpoint = decode_mount_field(fields[4])
                    if (path == mountpoint or
                            path.startswith(mountpoint.rstrip(os.sep) + os.sep)):
                        matches.append((len(mountpoint), {
                            "mount_id": fields[0], "device": fields[2],
                            "root": decode_mount_field(fields[3]),
                            "mountpoint": mountpoint,
                            "filesystem": filesystem[0],
                            "source": decode_mount_field(filesystem[1]),
                        }))
        except OSError as error:
            raise RuntimeError("The UDISK mount identity cannot be verified.") from error
        if not matches:
            raise RuntimeError("The installation path has no identifiable Linux mount.")
        mount = max(matches, key=lambda item: item[0])[1]
    return {
        "device": info.st_dev,
        "filesystem_id": getattr(statvfs, "f_fsid", None),
        "block_size": statvfs.f_bsize,
        "mount": mount,
    }


def _update_tree_metadata_identity(path, *, layout_registry=None, snapshot=None):
    """Fingerprint tree shape and inode metadata without rereading file bodies.

    Call only after content ownership verification. The operation lock and this
    snapshot let a core update reuse those verified hashes while detecting
    replacement, metadata changes, new paths, mount changes, and registry edits
    before publication and after the atomic root exchange.
    """
    path = os.path.abspath(path)
    reject_symlink_components(path)
    root = os.lstat(path)
    if not stat.S_ISDIR(root.st_mode):
        raise RuntimeError("The update tree is not a real directory.")
    records = []
    directory_stamps = {}

    def record(item, relative):
        info = os.lstat(item)
        if stat.S_ISDIR(info.st_mode):
            kind = "directory"
            target = None
            if snapshot is not None:
                directory_stamps[relative.replace(os.sep, "/")] = _registry_file_stamp(info)
        elif stat.S_ISREG(info.st_mode):
            kind = "file"
            target = None
        elif stat.S_ISLNK(info.st_mode):
            kind = "symlink"
            target = os.readlink(item)
        else:
            raise RuntimeError("An unsupported file type exists in the update tree.")
        records.append({
            "path": relative.replace(os.sep, "/"), "type": kind,
            "device": info.st_dev, "inode": info.st_ino,
            "mode": stat.S_IMODE(info.st_mode), "uid": info.st_uid,
            "gid": info.st_gid, "links": info.st_nlink,
            "size": info.st_size if kind != "directory" else None,
            "mtime_ns": info.st_mtime_ns if kind != "directory" else None,
            "ctime_ns": info.st_ctime_ns if kind != "directory" else None,
            "target": target,
        })

    record(path, "")

    def walk_error(error):
        raise RuntimeError("The update tree could not be enumerated.") from error

    for current, directories, files in os.walk(
            path, topdown=True, followlinks=False, onerror=walk_error):
        directories.sort()
        files.sort()
        for name in directories + files:
            item = os.path.join(current, name)
            record(item, os.path.relpath(item, path))
    if layout_registry is not None:
        validate_install_layout(path, layout_registry, tree_records=records)
    registry = os.path.join(path, REGISTRY_NAME)
    if os.path.lexists(registry):
        secure_file(registry, 0o600)
        registry_digest = sha256_file(registry)
    else:
        registry_digest = None
    identity = {"mount": _update_mount_identity(path),
                "records": records, "registry_sha256": registry_digest}
    if snapshot is not None:
        snapshot.update(mount=identity["mount"], records=records,
                        directory_stamps=directory_stamps)
    return hashlib.sha256(canonical(identity)).hexdigest()


def _revalidate_update_snapshot(path, snapshot):
    """Recheck a transaction's verified tree without another directory walk.

    Directory stamps detect added/removed entries. Individual file stamps
    detect in-place edits and replacements. This evidence is never persisted
    or used outside the locked update, and the mount must still match.
    """
    path = os.path.abspath(path)
    if not snapshot or _update_mount_identity(path) != snapshot.get("mount"):
        return False
    stamps = snapshot.get("directory_stamps", {})
    records = snapshot.get("records", ())
    if not records or "" not in stamps:
        return False
    try:
        for entry in records:
            relative = entry["path"]
            item = os.path.join(path, *relative.split("/")) if relative else path
            info = os.lstat(item)
            kind = entry["type"]
            if kind == "directory":
                # Check parents first, before looking up their children.
                if (not stat.S_ISDIR(info.st_mode) or
                        _registry_file_stamp(info) != stamps.get(relative)):
                    return False
            else:
                expected_type = stat.S_ISREG if kind == "file" else stat.S_ISLNK
                if (not expected_type(info.st_mode) or
                        (info.st_dev, info.st_ino, stat.S_IMODE(info.st_mode),
                         info.st_uid, info.st_gid, info.st_nlink, info.st_size,
                         info.st_mtime_ns, info.st_ctime_ns) !=
                        (entry["device"], entry["inode"], entry["mode"],
                         entry["uid"], entry["gid"], entry["links"], entry["size"],
                         entry["mtime_ns"], entry["ctime_ns"]) or
                        (kind == "symlink" and os.readlink(item) != entry["target"])):
                    return False
    except OSError:
        return False
    return _update_mount_identity(path) == snapshot["mount"]


def _verify_published_update(path, expected_inode, expected_registry,
                             expected_metadata_identity):
    """Verify the exact staged tree after atomic publication without a stock rescan."""
    if _update_tree_inode(path) != expected_inode:
        return False
    if _update_tree_metadata_identity(path) != expected_metadata_identity:
        return False
    registry_path = os.path.join(path, REGISTRY_NAME)
    secure_file(registry_path, 0o600)
    registry = load_json_unique(registry_path)
    validate_registry_data(registry, path, verify_files=False)
    validate_install_layout(path, registry)
    return registry == expected_registry


def _feature_owned_file_digests(registry):
    """Return feature-file hashes already verified by the ownership guard."""
    result = {}
    for feature in registry.get("features", {}).values():
        if not isinstance(feature, dict):
            continue
        for item in feature.get("owned_paths", ()):
            relative = item.get("path") if isinstance(item, dict) else None
            if isinstance(relative, str) and relative.startswith("features/"):
                result[relative[len("features/"):]] = item["sha256"]
    return result


def _update_tree_inode(path):
    reject_symlink_components(path)
    secure_directory(path, exact_mode=0o700)
    return os.stat(path).st_ino


def _feature_snapshot_from_install(install, registry, snapshot):
    """Derive the relocation identities from the already verified install walk."""
    expected = _feature_owned_file_digests(registry)
    if not expected:
        return None, None
    root = os.path.join(install, "features")
    mount = snapshot["mount"]
    if _update_mount_identity(root) != mount:
        raise RuntimeError("The installed feature tree is on a different mount.")
    records = []
    digest_records = []
    seen = set()
    for item in snapshot["records"]:
        path = item["path"]
        if path != "features" and not path.startswith("features/"):
            continue
        relative = path[len("features/"):] if path != "features" else ""
        records.append(dict(item, path=relative))
        if not relative:
            if item["type"] != "directory":
                raise RuntimeError("The installed feature root is invalid.")
            continue
        if item["device"] != mount["device"] or item["uid"] != 0 or item["gid"] != 0:
            raise RuntimeError("An installed feature has an unexpected owner or mount.")
        if item["type"] == "directory":
            if item["mode"] != 0o700:
                raise RuntimeError("An installed feature directory is unsafe.")
            digest_records.append({"path": relative, "type": "directory", "mode": item["mode"]})
        elif (item["type"] == "file" and relative in expected and item["links"] == 1):
            seen.add(relative)
            digest_records.append({"path": relative, "type": "file", "mode": item["mode"],
                                   "sha256": expected[relative]})
        else:
            raise RuntimeError("An installed feature contains an unexpected entry.")
    if seen != set(expected) or not records or records[0]["path"] != "":
        raise RuntimeError("The installed feature inventory is incomplete.")
    digest_records.sort(key=lambda item: (item["path"], item["type"]))
    tree = hashlib.sha256(canonical(digest_records)).hexdigest()
    metadata = hashlib.sha256(canonical({
        "mount": mount, "records": records, "registry_sha256": None})).hexdigest()
    return tree, metadata


def _feature_tree_digest(path, *, verified_file_digests=None):
    """Identify one feature tree; reuse hashes just verified by its ownership guard."""
    if not os.path.lexists(path):
        return None
    reject_symlink_components(path)
    secure_directory(path, exact_mode=0o700)
    records = []
    seen_files = set()
    for root, dirs, files in os.walk(path, topdown=True, followlinks=False):
        dirs.sort()
        files.sort()
        for name in list(dirs):
            item = os.path.join(root, name)
            info = os.lstat(item)
            if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_gid != 0:
                raise RuntimeError("An affected feature directory is unsafe.")
            relative = os.path.relpath(item, path).replace(os.sep, "/")
            records.append({"path": relative, "type": "directory",
                            "mode": stat.S_IMODE(info.st_mode)})
        for name in files:
            item = os.path.join(root, name)
            info = os.lstat(item)
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or
                    info.st_gid != 0 or info.st_nlink != 1):
                raise RuntimeError("An affected feature file is unsafe.")
            relative = os.path.relpath(item, path).replace(os.sep, "/")
            if verified_file_digests is not None and relative not in verified_file_digests:
                raise RuntimeError("An unregistered file appeared in the affected feature tree.")
            seen_files.add(relative)
            records.append({"path": relative, "type": "file",
                            "mode": stat.S_IMODE(info.st_mode),
                            "sha256": (verified_file_digests[relative]
                                       if verified_file_digests is not None
                                       else sha256_file(item))})
    if (verified_file_digests is not None and
            seen_files != set(verified_file_digests)):
        raise RuntimeError("An owned feature file is missing from its tree.")
    records.sort(key=lambda item: (item["path"], item["type"]))
    return hashlib.sha256(canonical(records)).hexdigest()


def _component_registry_plan(prior, incoming, feature_id, install):
    """Validate a same-layout, disabled-feature update and return changed paths."""
    for registry in (prior, incoming):
        validate_registry_data(registry, install, verify_files=False)
    if (not isinstance(feature_id, str) or not FEATURE_ID_RE.fullmatch(feature_id)
            or feature_id == CORE_FEATURE_ID):
        raise RuntimeError("Invalid component update feature.")
    before = prior["features"].get(feature_id)
    after = incoming["features"].get(feature_id)
    if (not isinstance(before, dict) or not isinstance(after, dict)
            or before["transaction_state"] != "disabled"
            or after["transaction_state"] != "disabled"):
        raise RuntimeError("Component updates require a disabled owned feature.")
    other_before = dict(prior["features"])
    other_after = dict(incoming["features"])
    del other_before[feature_id], other_after[feature_id]
    if other_before != other_after:
        raise RuntimeError("A component update changed another feature.")
    fixed = {"version", "owned_paths", "presentation"}
    if ({k: v for k, v in before.items() if k not in fixed} !=
            {k: v for k, v in after.items() if k not in fixed} or
            ("presentation" in before) != ("presentation" in after)):
        raise RuntimeError("A component update changed feature lifecycle metadata.")
    old = {entry["path"]: entry for entry in before["owned_paths"]}
    new = {entry["path"]: entry for entry in after["owned_paths"]}
    prefix = "features/" + feature_id + "/"
    if (not old or set(old) != set(new) or
            len(old) != len(before["owned_paths"]) or len(new) != len(after["owned_paths"]) or
            any(not path.startswith(prefix) for path in old)):
        raise RuntimeError("Component updates cannot change the owned file layout.")
    changed = []
    for path in sorted(old):
        if ({k: v for k, v in old[path].items() if k != "sha256"} !=
                {k: v for k, v in new[path].items() if k != "sha256"}):
            raise RuntimeError("Component updates cannot change file metadata.")
        if old[path]["sha256"] != new[path]["sha256"]:
            changed.append(path)
    return old, new, changed


def _verify_component_stage(transaction, old, new, changed, journal):
    """Reject unknown transaction contents before recovery or cleanup."""
    expected = {"registry.previous": (0o600, journal["prior_registry"]),
                "registry.incoming": (0o600, journal["incoming_registry"]),
                "registry.publish": (0o600, journal["incoming_registry"])}
    for index, relative in enumerate(changed):
        expected["old-{:04d}".format(index)] = (old[relative]["mode"], old[relative]["sha256"])
        expected["new-{:04d}".format(index)] = (new[relative]["mode"], new[relative]["sha256"])
    names = set(os.listdir(transaction))
    if not names.issubset(expected):
        raise RuntimeError("The component transaction contains unknown files.")
    for name in names:
        mode, digest = expected[name]
        path = os.path.join(transaction, name)
        secure_file(path, mode)
        if sha256_file(path) != digest:
            raise RuntimeError("A component transaction snapshot changed.")


def _restore_component_feature_transaction(udisk_root, install, journal_path, *,
                                           recovery_hook=None):
    """Restore changed files from immutable snapshots; safe to interrupt again."""
    import shutil
    secure_file(journal_path)
    journal = load_json_unique(journal_path)
    required = {"schema", "kind", "transaction_dir", "feature_id", "paths",
                "prior_registry", "incoming_registry"}
    if (not isinstance(journal, dict) or set(journal) != required or
            type(journal["schema"]) is not int or journal["schema"] != 3 or
            journal["kind"] != "scoped-components" or
            not isinstance(journal["transaction_dir"], str) or
            not re.fullmatch(r"\.stock-first-feature-[a-z0-9_]+", journal["transaction_dir"]) or
            any(not isinstance(journal[k], str) or not re.fullmatch(r"[0-9a-f]{64}", journal[k])
                for k in ("prior_registry", "incoming_registry"))):
        raise RuntimeError("The component transaction journal is invalid.")
    transaction = os.path.join(udisk_root, journal["transaction_dir"])
    reject_symlink_components(transaction)
    secure_directory(transaction, exact_mode=0o700)
    reject_symlink_components(install)
    secure_directory(install, exact_mode=0o700)
    registry_path = os.path.join(install, REGISTRY_NAME)
    secure_file(registry_path, 0o600)
    registry_digest = sha256_file(registry_path)
    if registry_digest not in (journal["prior_registry"], journal["incoming_registry"]):
        raise RuntimeError("The current registry is outside the component transaction.")
    snapshots = []
    for name, key in (("registry.previous", "prior_registry"),
                      ("registry.incoming", "incoming_registry")):
        path = os.path.join(transaction, name)
        if (name == "registry.previous" and not os.path.lexists(path)
                and registry_digest == journal["prior_registry"]):
            path = registry_path
        secure_file(path, 0o600)
        if sha256_file(path) != journal[key]:
            raise RuntimeError("A component registry snapshot changed.")
        snapshots.append(load_json_unique(path))
    old, new, changed = _component_registry_plan(*snapshots, journal["feature_id"], install)
    if not changed or journal["paths"] != changed:
        raise RuntimeError("The component journal does not match its registry snapshots.")
    _verify_component_stage(transaction, old, new, changed, journal)
    observed_digests = {}
    # Verify the complete affected ownership boundary before restoring anything.
    for path, entry in old.items():
        target = os.path.join(install, *path.split("/"))
        reject_symlink_components(target)
        metadata = _registry_entry_metadata(install, path)
        if metadata != {k: entry[k] for k in ("path", "mode", "uid", "gid")}:
            raise RuntimeError("A component file has unexpected metadata.")
        observed = sha256_file(target)
        if observed not in (entry["sha256"], new[path]["sha256"]):
            raise RuntimeError("A component file is outside the transaction.")
        observed_digests[path] = observed
    feature_root = os.path.join(install, "features", journal["feature_id"])
    _feature_tree_digest(feature_root, verified_file_digests={
        p.split("/", 2)[2]: e["sha256"] for p, e in old.items()})
    for index, relative in enumerate(changed):
        backup = os.path.join(transaction, "old-{:04d}".format(index))
        if observed_digests[relative] != old[relative]["sha256"] and not os.path.isfile(backup):
            raise RuntimeError("A required component rollback snapshot is missing.")
    for index, relative in enumerate(changed):
        target = os.path.join(install, *relative.split("/"))
        if observed_digests[relative] == old[relative]["sha256"]:
            continue
        backup = os.path.join(transaction, "old-{:04d}".format(index))
        os.replace(backup, target)
        _sync_directory(os.path.dirname(target))
        _sync_directory(transaction)
        if recovery_hook:
            recovery_hook("component-restored")
    if registry_digest != journal["prior_registry"]:
        os.replace(os.path.join(transaction, "registry.previous"), registry_path)
        _sync_directory(install)
        _sync_directory(transaction)
        if recovery_hook:
            recovery_hook("component-registry-restored")
    if sha256_file(registry_path) != journal["prior_registry"]:
        raise RuntimeError("The component registry did not restore exactly.")
    for relative, entry in old.items():
        if _registry_entry(install, relative) != entry:
            raise RuntimeError("The component rollback did not verify.")
    _clear_core_update_journal(journal_path)
    _sync_directory(udisk_root)
    shutil.rmtree(transaction)
    _sync_directory(udisk_root)
    return True


def _restore_scoped_feature_transaction(udisk_root, install, journal_path, *,
                                        recovery_hook=None):
    """Roll back one feature-only journal without replacing the installation."""
    import shutil
    secure_file(journal_path)
    journal = load_json_unique(journal_path)
    required = {"schema", "kind", "transaction_dir", "feature_id", "action",
                "target", "prior_tree", "incoming_tree", "prior_registry",
                "incoming_registry"}
    if (not isinstance(journal, dict) or set(journal) != required or
            journal.get("schema") != 2 or journal.get("kind") != "scoped-feature" or
            journal.get("action") not in ("install", "update", "remove") or
            not isinstance(journal.get("feature_id"), str) or
            not FEATURE_ID_RE.fullmatch(journal["feature_id"]) or
            journal["target"] != "features/" + journal["feature_id"] or
            not isinstance(journal["transaction_dir"], str) or
            not re.fullmatch(r"\.stock-first-feature-[a-z0-9_]+", journal["transaction_dir"])):
        raise RuntimeError("The scoped feature journal is invalid.")
    for key in ("prior_registry", "incoming_registry"):
        if not isinstance(journal[key], str) or not re.fullmatch(r"[0-9a-f]{64}", journal[key]):
            raise RuntimeError("The scoped feature registry identity is invalid.")
    for key in ("prior_tree", "incoming_tree"):
        if journal[key] is not None and (not isinstance(journal[key], str) or
                                         not re.fullmatch(r"[0-9a-f]{64}", journal[key])):
            raise RuntimeError("The scoped feature tree identity is invalid.")
    if ((journal["action"] == "install") != (journal["prior_tree"] is None) or
            (journal["action"] == "remove") != (journal["incoming_tree"] is None)):
        raise RuntimeError("The scoped feature journal does not match its operation.")
    transaction = os.path.join(udisk_root, journal["transaction_dir"])
    reject_symlink_components(transaction)
    secure_directory(transaction, exact_mode=0o700)
    reject_symlink_components(install)
    secure_directory(install, exact_mode=0o700)
    target = os.path.join(install, *journal["target"].split("/"))
    feature_parent = os.path.dirname(target)
    if os.path.lexists(feature_parent):
        reject_symlink_components(feature_parent)
        secure_directory(feature_parent, exact_mode=0o700)
    previous = os.path.join(transaction, "previous")
    incoming = os.path.join(transaction, "incoming", *journal["target"].split("/"))
    prior_registry = os.path.join(transaction, "registry.previous")
    incoming_registry = os.path.join(transaction, "registry.incoming")
    for path in (prior_registry, incoming_registry):
        secure_file(path, 0o600)
    if sha256_file(prior_registry) != journal["prior_registry"] or \
            sha256_file(incoming_registry) != journal["incoming_registry"]:
        raise RuntimeError("The scoped feature registry snapshots do not match the journal.")
    current_registry_path = os.path.join(install, REGISTRY_NAME)
    current_registry_digest = sha256_file(current_registry_path)
    if current_registry_digest not in (journal["prior_registry"], journal["incoming_registry"]):
        raise RuntimeError("The current ownership registry is outside the feature transaction.")

    current_tree = _feature_tree_digest(target) if os.path.lexists(target) else None
    previous_tree = _feature_tree_digest(previous) if os.path.lexists(previous) else None
    if current_tree not in (journal["prior_tree"], journal["incoming_tree"], None):
        raise RuntimeError("The installed feature tree is outside the transaction.")
    if previous_tree not in (journal["prior_tree"], None):
        raise RuntimeError("The saved feature tree is outside the transaction.")

    # Keep a staged candidate for review instead of deleting it during recovery.
    rejected = os.path.join(transaction, "rejected")
    def recovery_checkpoint(stage_name):
        if recovery_hook is not None:
            recovery_hook(stage_name)

    if current_tree == journal["incoming_tree"] and current_tree is not None:
        if os.path.lexists(rejected):
            raise RuntimeError("A prior failed feature candidate already exists.")
        os.rename(target, rejected)
        _sync_directory(os.path.dirname(target))
        _sync_directory(transaction)
        recovery_checkpoint("incoming-feature-quarantined")
    elif current_tree == journal["prior_tree"] and previous_tree is not None:
        raise RuntimeError("Both original feature copies exist; recovery is ambiguous.")
    if journal["prior_tree"] is not None:
        if not os.path.lexists(target):
            if previous_tree != journal["prior_tree"]:
                raise RuntimeError("The prior feature snapshot is unavailable.")
            os.makedirs(os.path.dirname(target), mode=0o700, exist_ok=True)
            os.rename(previous, target)
            _sync_directory(os.path.dirname(target))
            _sync_directory(transaction)
            recovery_checkpoint("prior-feature-restored")
        elif _feature_tree_digest(target) != journal["prior_tree"]:
            raise RuntimeError("The prior feature could not be restored exactly.")
    elif os.path.lexists(target):
        raise RuntimeError("An unexpected feature appeared during installation recovery.")
    if current_registry_digest == journal["incoming_registry"]:
        temporary = os.path.join(transaction, "registry.restore")
        if os.path.lexists(temporary):
            secure_file(temporary, 0o600)
            if sha256_file(temporary) != journal["prior_registry"]:
                raise RuntimeError("An interrupted registry restore differs from the prior state.")
        else:
            with open(prior_registry, "rb") as source, open(temporary, "xb") as output:
                os.fchown(output.fileno(), 0, 0)
                os.fchmod(output.fileno(), 0o600)
                shutil.copyfileobj(source, output)
                output.flush()
                os.fsync(output.fileno())
        os.replace(temporary, current_registry_path)
        _sync_directory(install)
        recovery_checkpoint("prior-registry-restored")
    elif current_registry_digest != journal["prior_registry"]:
        raise RuntimeError("The prior ownership registry could not be identified.")
    if journal["prior_tree"] is None and os.path.isdir(feature_parent):
        with contextlib.suppress(OSError):
            os.rmdir(feature_parent)
    if os.path.isdir(feature_parent):
        _sync_directory(feature_parent)
    _sync_directory(install)
    restored = validate_registry(current_registry_path, install)
    validate_install_layout(install, restored)
    if sha256_file(current_registry_path) != journal["prior_registry"]:
        raise RuntimeError("The ownership registry rollback did not verify.")
    if journal["prior_tree"] is not None and \
            _feature_tree_digest(target) != journal["prior_tree"]:
        raise RuntimeError("The prior feature tree rollback did not verify.")
    if journal["prior_tree"] is None and os.path.lexists(target):
        raise RuntimeError("The newly installed feature was not removed during rollback.")
    _clear_core_update_journal(journal_path)
    _sync_directory(udisk_root)
    shutil.rmtree(transaction)
    _sync_directory(udisk_root)
    return True


def _clear_core_update_journal(path):
    os.unlink(path)
    _sync_directory(os.path.dirname(path))


def _recover_core_update_journal(udisk_root, install, checker, *, feature=False,
                                 recovery_hook=None, service_feature_ids=None,
                                 restart_services=True):
    name = FEATURE_UPDATE_JOURNAL if feature else CORE_UPDATE_JOURNAL
    prefix = ".stock-first-feature-" if feature else ".stock-first-update-"
    path = os.path.join(udisk_root, name)
    if not os.path.lexists(path):
        return False
    secure_file(path)
    journal = load_json_unique(path)
    if not feature and isinstance(journal, dict) and journal.get("schema") == 4:
        return _load_core_components().recover(_core_api(), udisk_root, install,
                                               checker=checker, hook=recovery_hook)
    if feature and isinstance(journal, dict) and journal.get("schema") == 3:
        return _restore_component_feature_transaction(
            udisk_root, install, path, recovery_hook=recovery_hook)
    if feature and isinstance(journal, dict) and journal.get("schema") == 2:
        return _restore_scoped_feature_transaction(
            udisk_root, install, path, recovery_hook=recovery_hook)
    core_v2 = isinstance(journal, dict) and journal.get("schema") == 2
    expected_keys = ({"schema", "stage", "previous", "incoming", "feature_tree"}
                     if core_v2 else {"stage", "previous", "incoming"})
    if (not isinstance(journal, dict) or set(journal) != expected_keys or
            (core_v2 and (type(journal.get("schema")) is not int or
                          (journal.get("feature_tree") is not None and
                           (not isinstance(journal.get("feature_tree"), str) or
                            not re.fullmatch(r"[0-9a-f]{64}",
                                             journal.get("feature_tree")))))) or
            not isinstance(journal["stage"], str) or
            not re.fullmatch(re.escape(prefix) + r"[a-z0-9_]+", journal["stage"]) or
            any(type(journal[key]) is not int or journal[key] <= 0
                for key in ("previous", "incoming")) or
            journal["previous"] == journal["incoming"]):
        raise RuntimeError("The interrupted core update journal is invalid.")
    stage = os.path.join(udisk_root, journal["stage"])
    current_inode = _update_tree_inode(install)
    staged_inode = _update_tree_inode(stage)
    current_features = os.path.join(install, "features")
    staged_features = os.path.join(stage, "features")
    def recovery_checkpoint(stage_name):
        if recovery_hook is not None:
            recovery_hook(stage_name)

    if core_v2:
        tree = journal["feature_tree"]
        if current_inode not in (journal["previous"], journal["incoming"]):
            raise RuntimeError("Core recovery directory identities do not match the journal.")
        locations = (os.path.lexists(current_features), os.path.lexists(staged_features))
        if tree is None:
            if any(locations):
                raise RuntimeError("Unregistered feature data appeared during core recovery.")
        else:
            # The exact feature tree may be at either root while recovery is
            # in progress. Its destination is determined by the root inode:
            # previous root => install/features; incoming root => stage/features.
            if locations not in ((True, False), (False, True)):
                raise RuntimeError("Interrupted core feature-tree location is ambiguous.")
            source = current_features if locations[0] else staged_features
            if _feature_tree_digest(source) != tree:
                raise RuntimeError("Relocated feature data failed recovery identity checks.")
            destination = (current_features if current_inode == journal["previous"]
                           else staged_features)
            if source != destination:
                os.rename(source, destination)
                _sync_directory(install)
                _sync_directory(stage)
                recovery_checkpoint("features-relocated")
    if (current_inode, staged_inode) == (journal["incoming"], journal["previous"]):
        if not _verify_install_tree(stage, checker):
            raise RuntimeError("The previous installed tree cannot be verified for rollback.")
        _rename_exchange(install, stage)
        _sync_directory(udisk_root)
        recovery_checkpoint("roots-restored")
    elif (current_inode, staged_inode) != (journal["previous"], journal["incoming"]):
        raise RuntimeError("Interrupted core update paths differ from the journal.")
    if not _verify_install_tree(install, checker):
        raise RuntimeError("Previous installation recovery could not be verified.")
    recovered_registry = None
    if not feature:
        recovered_registry = validate_registry(
            os.path.join(install, REGISTRY_NAME), install)
    # The exact prior root, relocated feature tree, ownership registry, and
    # registered files are now verified. Retire the core exchange journal
    # before asking procd to start restored services: older installed
    # supervisors intentionally wait while this journal exists, so waiting
    # for their readiness before clearing it deadlocks recovery. If interrupted
    # after this durable boundary, the complete prior installation is restored
    # and its registered boot services will start normally; recovery still
    # reports failure unless service checks pass.
    _clear_core_update_journal(path)
    recovery_checkpoint("journal-cleared")
    if recovered_registry is not None:
        if any(feature.get("transaction_state") == "active" and
               feature.get("service_resources")
               for feature_id, feature in recovered_registry.get("features", {}).items()
               if feature_id != CORE_FEATURE_ID):
            manage_registered_addon_services(
                recovered_registry, "start" if restart_services else "verify",
                install_root=install,
                feature_ids=(service_feature_ids if service_feature_ids else None),
                allow_pending_core_update=restart_services,
                verified_registry=recovered_registry,
                verified_mount_identity=_update_mount_identity(install))
    # Keep interrupted objects as evidence rather than deleting an unverified tree.
    return True


def _recover_interrupted_updates(udisk_root, install, checker=None,
                                 current_registry=None):
    if _recover_core_update_journal(udisk_root, install, checker):
        return True
    backups = sorted(_glob_update_stages(udisk_root))
    if not backups:
        return
    # A healthy, ownership-verified installation needs no journal-less
    # recovery. Historical update directories are deliberately retained for
    # review, so do not run a comprehensive stock audit over every such
    # directory during an ordinary update. If the current ownership guard
    # fails, keep the conservative legacy path: fully validate every possible
    # current/backup tree before any exchange, and fail closed on ambiguity.
    try:
        if current_registry is None:
            _verify_install_ownership(install)
        return
    except Exception:
        pass
    current_valid = _tree_valid_safely(install, checker)
    valid_backups = [path for path in backups if _tree_valid_safely(path, checker)]
    if not current_valid:
        if len(valid_backups) != 1:
            raise RuntimeError("Interrupted update recovery is ambiguous; manual attention is required.")
        _rename_exchange(install, valid_backups[0])
        if not _verify_install_tree(install, checker):
            raise RuntimeError("Previous installation recovery could not be verified.")
    # Keep transaction artifacts. An unvalidated directory may be unrelated or
    # user-created; cleanup must not destroy it automatically.


def _tree_valid_safely(path, checker=None):
    try:
        return (os.path.isdir(path) and not os.path.islink(path) and
                _verify_install_tree(path, checker))
    except Exception:
        return False


def _glob_update_stages(udisk_root):
    prefix = ".stock-first-update-"
    with os.scandir(udisk_root) as entries:
        return [entry.path for entry in entries
                if entry.name.startswith(prefix) and
                entry.is_dir(follow_symlinks=False)]


def _resume_pending_camera_webcam_transaction(install, library, key,
                                             build_fingerprint, ui):
    """Use the just-published independent recovery to finish one exact camera intent."""
    udisk_root = os.path.dirname(os.path.abspath(install))
    camera_journal = os.path.join(udisk_root, ".stock-first-camera-webcam-transaction.json")
    if not os.path.lexists(camera_journal):
        return False
    pending = [name for name in (
        CORE_UPDATE_JOURNAL, FEATURE_UPDATE_JOURNAL,
        ".stock-first-feature-lifecycle.json", ".stock-first-procd-transaction.json",
        ".stock-first-camera-nginx-transaction.json",
        ".stock-first-camera-webcam-transaction.json", ".stock-first-recovery.json")
        if os.path.lexists(os.path.join(udisk_root, name))]
    if pending != [".stock-first-camera-webcam-transaction.json"]:
        raise RuntimeError("Only the exact camera-webcam transaction may be resumed after update.")
    retained = retained_recovery_path(library, key)
    verify_retained_recovery(retained, key, build_fingerprint)
    bootstrap_module = _import_module(
        os.path.join(install, "bin", "stock-first-bootstrap.py"),
        "stock_first_post_update_camera_bootstrap")
    recovery_module = _import_module(
        os.path.join(install, "scripts", "stock-first-recovery.py"),
        "stock_first_post_update_camera_recovery")
    manager = recovery_module.RecoveryManager(
        install, ui, bootstrap_module=bootstrap_module)
    manager._load_reference_module(os.path.join(
        retained, "scripts", "stock-first-reference.py"))
    manager._resume_camera_webcam_journal(retained, _lock_held=True)
    return True


def _core_api():
    import types
    return sys.modules.get(__name__) or types.SimpleNamespace(**globals())


def _load_core_components(root=None, expected_digest=None, staged_evidence=None):
    """Load the core transaction code from a verified package or recovery root."""
    import types
    root = root or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    path = os.path.join(root, "scripts", "stock-first-core-components.py")
    data = _verified_staged_bytes(path, expected_digest, staged_evidence)
    if data is None:
        reject_symlink_components(path)
        secure_file(path, None)
        data = read_bytes(path)
        if expected_digest is not None and hashlib.sha256(data).hexdigest() != expected_digest:
            raise RuntimeError("The core transaction implementation changed.")
    module = types.ModuleType("stock_first_core_components")
    module.__file__ = path
    exec(compile(data, path, "exec", dont_inherit=True), module.__dict__)
    return module


def _update_core_scoped(source_root, udisk_root, install, system_root, ui, logger,
                        confirmation, verified_identity, preflight_result,
                        recovery_package, source_digests, stock_session, *,
                        component_sources=None, validate_sources=None):
    """Update core-owned paths without traversing or moving installed add-ons."""
    if stock_session is None:
        raise RuntimeError("The scoped core integrity session is unavailable.")
    stock_session.core_update = True
    control_root = getattr(validate_sources, "control_root", source_root)
    components = _load_core_components(
        control_root, source_digests["scripts/stock-first-core-components.py"],
        getattr(validate_sources, "verified_bytes", None))
    pending = (FEATURE_UPDATE_JOURNAL, ".stock-first-feature-lifecycle.json",
               PROCD_STATE_JOURNAL, ".stock-first-camera-nginx-transaction.json",
               ".stock-first-camera-webcam-transaction.json", ".stock-first-recovery.json",
               ".stock-first-config-restore-transaction.json")
    if any(os.path.lexists(os.path.join(udisk_root, name)) for name in pending):
        raise RuntimeError("Resolve the pending ownership transaction before updating the core.")
    if os.path.lexists(os.path.join(udisk_root, CORE_UPDATE_JOURNAL)):
        if not _recover_core_update_journal(udisk_root, install, None):
            raise RuntimeError("The pending core transaction was not recovered.")
    registry_path = os.path.join(install, REGISTRY_NAME)
    reject_symlink_components(registry_path)
    secure_file(registry_path, 0o600)
    prior = load_json_unique(registry_path)
    validate_registry_data(prior, install, verify_files=False)
    if timelapse_pending(install, prior) or os.path.lexists(os.path.join(
            udisk_root, ".stock-first-camera-webcam-transaction.json")):
        raise RuntimeError("Resume pending feature recovery before updating the core.")
    checker = os.path.join(control_root, "scripts", "integrity", "stock-integrity-check.py")
    reference = os.path.join(install, *APPROVED_DIR.split("/"))
    def stock_check(event):
        return run_checker_file(checker, reference, print_output=False, logger=logger,
                                event=event, operation_scoped=True, session=stock_session) == 0
    def prepare_read_only():
        started = time.monotonic()
        evidence = getattr(validate_sources, "installed_evidence", None) or {}
        plan = components.prepare(
            _core_api(), install, source_root, prior, source_digests, evidence=evidence)
        services = _affected_core_services(prior, source_digests)
        _ref, library, key, identity = _reference_context(
            control_root, udisk_root, system_root, preflight_result,
            verified_identity=verified_identity)
        if identity.get("build_fingerprint") != load_approved_identity(install).get("build_fingerprint"):
            raise RuntimeError("The firmware identity changed after preflight.")
        _validate_recovery_package_against_retained(
            recovery_package, _installed_recovery_store(install), library, key,
            identity["build_fingerprint"])
        return evidence, plan, services, library, key, identity, time.monotonic() - started

    # Verify the installed core helpers before the native checker can load
    # them. These operations share storage, so keep the reads sequential.
    (core_evidence, plan, services, library, key, identity,
     preparation_elapsed) = prepare_read_only()
    ui.progress("[TIME] Core/recovery preparation: {:.3f} s".format(preparation_elapsed))
    if not _timed_step(ui, "Live stock integrity (operation-scoped)", stock_check,
                       "core_pre_update_integrity"):
        raise RuntimeError("Live stock integrity failed; update is blocked.")
    replacement, old, new, changed = plan
    if not (confirmation() if confirmation else ui.confirm(
            "This will update the Creality K2 Plus Helper Script.\n"
            "Your existing approved stock reference will be preserved.")):
        ui.final_result("Operation cancelled", "The current installation remains unchanged.")
        return install
    if validate_sources is not None:
        validate_sources()
    # Publish independent recovery directly from the verified package and the
    # unchanged approved reference. No feature payload is copied or inspected.
    source_paths = {target: (component_sources[source] if component_sources is not None
                             else os.path.join(source_root, *source.split("/")))
                    for source, target in SOURCE_COMPONENTS.items()}
    staged_evidence = getattr(validate_sources, "verified_bytes", None)
    for path in components._references(_core_api()):
        source_paths[path] = os.path.join(install, *path.split("/"))
    verified_files = {target: source_digests[source]
                      for source, target in SOURCE_COMPONENTS.items()}
    verified_files.update({path: old[path]["sha256"]
                           for path in components._references(_core_api())})
    _timed_step(ui, "Independent recovery publication", _publish_retained_recovery,
                install, library, key, identity["build_fingerprint"],
                _import_baseline(control_root)._rename_noreplace,
                verified_files=verified_files, source_paths=source_paths,
                verified_sources=core_evidence, staged_evidence=staged_evidence)
    def post_verify(registry, mount):
        return (_update_mount_identity(install) == mount and
                stock_check("core_post_update_integrity"))
    def commit():
        return _append_library_history(control_root, udisk_root, "core_update", {
            "result": "verified", "version": APP_VERSION})
    _timed_step(ui, "Scoped core publication and verification", components.publish,
                _core_api(), udisk_root, install, source_root, prior, replacement,
                old, new, changed, services, post_verify, commit=commit,
                recovery_key=key, build_fingerprint=identity["build_fingerprint"],
                core_evidence=core_evidence,
                staged_evidence=staged_evidence,
                compiled_bootstrap_sha256=recovery_package.get("compiled_bootstrap_sha256"))
    ui.final_result("Update successful", "The approved stock reference was preserved.",
                    success=True)
    return install


def _timed_step(progress_ui, timing_label, callable_obj, *args, **kwargs):
    """Report elapsed operation time without changing its result or exception."""
    started = time.monotonic()
    try:
        return callable_obj(*args, **kwargs)
    finally:
        progress_ui.progress("[TIME] {}: {:.3f} s".format(
            timing_label, time.monotonic() - started))


def _modular_core_sources(source_root, install, source_digests, expected_digest):
    """Bind sparse incoming files and retained core paths to one release."""
    discover = source_digests is None
    if (not isinstance(expected_digest, str) or not SHA_RE.fullmatch(expected_digest) or
            (not discover and (not isinstance(source_digests, dict) or
             set(source_digests) != set(SOURCE_COMPONENTS) or
             not all(isinstance(d, str) and SHA_RE.fullmatch(d) for d in source_digests.values()) or
             hashlib.sha256(canonical(sorted(source_digests.items()))).hexdigest() != expected_digest))):
        raise RuntimeError("The modular core inventory differs from the approved release.")
    if discover:
        # Older launchers supply the complete component tree and its aggregate
        # digest. Bind its individual identities before using any component.
        source_digests = {}
    reject_symlink_components(source_root)
    secure_directory(source_root, exact_mode=0o700)
    registry_path = os.path.join(install, REGISTRY_NAME)
    reject_symlink_components(registry_path)
    secure_file(registry_path, 0o600)
    registry = load_json_unique(registry_path)
    validate_registry_data(registry, install, verify_files=False)
    entries = {e["path"]: e for e in registry["features"][CORE_FEATURE_ID]["owned_paths"]}
    controls = {
        "scripts/stock-first-bootstrap.py", "scripts/stock-first-core-components.py",
        "scripts/stock-first-ui.py", "scripts/stock-first-reference.py",
        "scripts/integrity/stock-baseline.py", "scripts/integrity/stock-integrity-check.py",
    }
    reusable_controls = (controls - {"scripts/stock-first-bootstrap.py"}) & set(SOURCE_COMPONENTS)
    present_controls = {source for source in reusable_controls
                        if os.path.lexists(os.path.join(source_root, *source.split("/")))}
    if present_controls and present_controls != reusable_controls:
        raise RuntimeError("The modular execution environment is incomplete.")
    reuse_controls = bool(reusable_controls) and not discover and not present_controls
    paths, stamps, verified_bytes, size, captured_size = {}, {}, {}, 0, 0
    for source, target in SOURCE_COMPONENTS.items():
        staged = os.path.join(source_root, *source.split("/"))
        prior = entries.get(target)
        if os.path.lexists(staged):
            reject_symlink_components(staged)
            parent = os.path.dirname(staged)
            while parent != source_root:
                secure_directory(parent)
                parent = os.path.dirname(parent)
            secure_file(staged, None)
            fd = os.open(staged, os.O_RDONLY | os.O_NOFOLLOW)
            try:
                info = os.fstat(fd)
                stamp = _registry_file_stamp(info)
                capture = (info.st_size <= 2 * 1024 * 1024 and
                           captured_size + info.st_size <= 16 * 1024 * 1024 and
                           (source in controls or prior is None or
                            prior["sha256"] != source_digests.get(source)))
                chunks = [] if capture else None
                with os.fdopen(fd, "rb", closefd=False) as stream:
                    digest = hashlib.sha256()
                    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                        digest.update(chunk)
                        if chunks is not None:
                            chunks.append(chunk)
                actual = digest.hexdigest()
                if (not discover and actual != source_digests[source] or
                        _registry_file_stamp(os.fstat(fd)) != stamp or
                        _registry_file_stamp(os.lstat(staged)) != stamp):
                    raise RuntimeError("A staged modular core component changed.")
                if discover:
                    source_digests[source] = actual
                if chunks is not None:
                    data = b"".join(chunks)
                    verified_bytes[staged] = (actual, stamp, data)
                    captured_size += len(data)
                stamps[staged] = stamp
                size += os.fstat(fd).st_size
            finally:
                os.close(fd)
            paths[source] = staged
        else:
            if (discover or (source in controls and not reuse_controls) or
                    not prior or prior["sha256"] != source_digests[source]):
                raise RuntimeError("A required modular core component is missing.")
            path = os.path.join(install, *target.split("/"))
            reject_symlink_components(path)
            secure_file(path, prior["mode"])
            paths[source] = path
            size += os.lstat(path).st_size
    if discover and hashlib.sha256(canonical(sorted(source_digests.items()))).hexdigest() != expected_digest:
        raise RuntimeError("The modular core inventory differs from the approved release.")
    installed_evidence = None
    control_root = source_root
    if reuse_controls:
        # Verify the exact installed execution environment before importing it.
        # Its identities can also be reused by the locked core transaction.
        control_root = install
        mount = _update_mount_identity(install)
        installed_evidence = {"mount": mount, "files": {}, "recovery_bytes": {},
                              "recovery_bytes_size": 0}
        with _OwnedTreeReader(install) as reader:
            for source in sorted(reusable_controls):
                target = SOURCE_COMPONENTS[source]
                entry = entries[target]
                if entry["mode"] != 0o700:
                    raise RuntimeError("An installed execution component has an unsafe mode.")
                limit = min(2 * 1024 * 1024, 16 * 1024 * 1024 - captured_size)
                stamp, data = reader.read(target, entry["mode"], source_digests[source],
                                          capture=True, capture_limit=limit)
                installed_evidence["files"][target] = (entry["sha256"], stamp)
                if data is not None:
                    captured_size += len(data)
                    path = paths[source]
                    verified_bytes[path] = (entry["sha256"], stamp, data)
                    if target in RECOVERY_SUPPORT:
                        installed_evidence["recovery_bytes"][target] = (entry["sha256"], stamp, data)
                        installed_evidence["recovery_bytes_size"] += len(data)
                stamps[paths[source]] = stamp
        if _update_mount_identity(install) != mount:
            raise RuntimeError("The installed execution environment mount changed.")
    def validate_sources():
        if installed_evidence and _update_mount_identity(install) != installed_evidence["mount"]:
            raise RuntimeError("The installed execution environment mount changed.")
        for path, stamp in stamps.items():
            reject_symlink_components(path)
            if _registry_file_stamp(os.lstat(path)) != stamp:
                raise RuntimeError("A staged modular core component changed during preflight.")
    validate_sources.verified_bytes = verified_bytes
    validate_sources.control_root = control_root
    validate_sources.installed_evidence = installed_evidence
    return paths, size, validate_sources, source_digests


def update_modular_core(source_root, udisk_root, source_digests, expected_component_digest,
                        *, ui=None, system_root="/"):
    """Run the existing core transaction using only changed staged components.

    The release is resolved and confirmed by the menu before this entry point.
    All live checks and publication remain serialized by the normal lock.
    """
    if not hasattr(os, "geteuid") or os.geteuid() != 0:
        raise RuntimeError("Stock First updates must run as root.")
    source_root = os.path.abspath(source_root)
    udisk_root = os.path.abspath(udisk_root)
    reject_symlink_components(udisk_root)
    secure_directory(udisk_root)
    install = os.path.join(udisk_root, APP_NAME)
    with operation_lock(udisk_root):
        return _update_modular_core_locked(source_root, udisk_root, install, system_root,
                                           source_digests, expected_component_digest, ui=ui,
                                           confirmation=lambda: True)


def _update_modular_core_locked(source_root, udisk_root, install, system_root,
                               source_digests, expected_component_digest, *, ui=None, logger=None,
                               confirmation=None):
    if any(os.path.lexists(os.path.join(udisk_root, name)) for name in (
            CORE_UPDATE_JOURNAL, FEATURE_UPDATE_JOURNAL,
            ".stock-first-feature-lifecycle.json", PROCD_STATE_JOURNAL,
            ".stock-first-camera-nginx-transaction.json",
            ".stock-first-camera-webcam-transaction.json", ".stock-first-recovery.json")):
        raise RuntimeError("Resume the pending transaction from independent recovery first.")
    paths, size, validate_sources, source_digests = _modular_core_sources(
        source_root, install, source_digests, expected_component_digest)
    control_root = validate_sources.control_root
    validate_sources()
    recovery = _validate_recovery_package(
        source_root, check_syntax=True, source_digests=source_digests,
        source_metadata_verified=True, staged_evidence=validate_sources.verified_bytes)
    identity = _live_firmware_identity(control_root, system_root, protected_only=True)
    preflight = automatic_preflight(udisk_root, source_root, system_root=system_root,
                                    verified_identity=identity, verified_package=(None, size))
    own_logger = logger is None
    if own_logger:
        ui_module = _load_ui(control_root)
        ui = ui or ui_module.TerminalUI()
        logger = ui_module.DiagnosticLogger(_diagnostic_root(udisk_root))
    try:
        session = ScopedStockCheckSession(
            control_root, source_digests["scripts/integrity/stock-integrity-check.py"],
            validate_sources.verified_bytes)
        validate_sources()
        return _update_core_scoped(
            source_root, udisk_root, install, system_root, ui, logger, confirmation,
            identity, preflight, recovery, source_digests, session,
            component_sources=paths, validate_sources=validate_sources)
    finally:
        if own_logger:
            logger.close()


def update_installation(source_root, udisk_root, install, system_root, ui,
                        logger=None, confirmation=None, staged_checker=None,
                        preflight=None, verified_identity=None,
                        incoming_checker=None, post_install_checker=None,
                        expected_component_digest=None):
    """Stage and exchange the core while preserving reference bytes exactly."""
    import shutil
    import tempfile
    operation_started = time.monotonic()
    ui.progress("Verifying the incoming Helper Script package...")
    source_identity, source_size = _timed_step(
        ui, "Incoming component identity", _source_component_identity,
        source_root, include_size=True)
    package_before, source_digests = _timed_step(
        ui, "Incoming component hashes", _source_package_digest, source_root,
        return_records=True, verify_syntax=False, source_metadata_verified=True)
    if expected_component_digest is not None and package_before != expected_component_digest:
        raise RuntimeError("The incoming component digest differs from the authorized candidate.")
    if _source_component_identity(source_root) != source_identity:
        raise RuntimeError("Incoming update package changed while hashing.")
    # Native identity inspection is independent of package syntax and metadata
    # validation. Both must finish before the existing preflight and recovery
    # gates; overlap the read-only work without sharing mutable state.
    def identify_native():
        started = time.monotonic()
        # The scoped stock checks still verify the complete configuration
        # inventory before publication and after it. Identity detection needs
        # only the protected configuration and ROM template.
        scoped = (incoming_checker is None and staged_checker is None and
                  post_install_checker is None)
        value = _live_firmware_identity(source_root, system_root, protected_only=scoped)
        return value, time.monotonic() - started

    with contextlib.ExitStack() as stack:
        identity = None
        if preflight is None and verified_identity is None:
            from concurrent.futures import ThreadPoolExecutor
            pool = stack.enter_context(ThreadPoolExecutor(max_workers=1))
            identity = pool.submit(identify_native)
        recovery_package = _timed_step(
            ui, "Incoming recovery-package consistency",
            _validate_recovery_package, source_root, check_syntax=True,
            source_digests=source_digests, source_metadata_verified=True)
        # The bootstrap is compiled with its metadata. Changed core files are
        # syntax-checked while staging; the legacy path checks the full source.
        if identity is not None:
            verified_identity, elapsed = identity.result()
            ui.progress("[TIME] Concurrent native firmware identity: {:.3f} s".format(elapsed))
    if preflight:
        preflight_result = preflight(udisk_root, source_root)
    else:
        # Reuse the identity collected for this locked update. The existing
        # pre/post stock checks and approved-reference comparison remain in force.
        if verified_identity is None:
            verified_identity = _timed_step(
                ui, "Native firmware identity", _live_firmware_identity,
                source_root, system_root)
        preflight_result = _timed_step(ui, "Automatic preflight", automatic_preflight,
            udisk_root, source_root, system_root=system_root,
            verified_identity=verified_identity,
            verified_package=(source_identity, source_size))
    if _timed_step(ui, "Incoming identity after preflight",
                   _source_component_identity, source_root) != source_identity:
        raise RuntimeError("Incoming update package changed during preflight.")

    stock_session = None
    if incoming_checker is None and post_install_checker is None and staged_checker is None:
        checker_rel = "scripts/integrity/stock-integrity-check.py"
        stock_session = ScopedStockCheckSession(source_root, source_digests[checker_rel])

    # Explicit checker overrides are retained for legacy recovery fixtures.
    # A pending camera-removal intent uses the existing cross-store migration.
    camera_pending = os.path.lexists(os.path.join(
        udisk_root, ".stock-first-camera-webcam-transaction.json"))
    if (not camera_pending and incoming_checker is None and staged_checker is None and
            post_install_checker is None):
        return _update_core_scoped(
            source_root, udisk_root, install, system_root, ui, logger, confirmation,
            verified_identity, preflight_result, recovery_package, source_digests, stock_session)

    _verify_source_syntax(source_root, bootstrap_checked=True)

    def check_with_incoming(path, event="incoming_integrity_check", *,
                            operation_scoped=False):
        if (os.path.abspath(path) == os.path.abspath(install) and
                previous_registry is not None):
            if event == "incoming_integrity_check":
                unchanged = _timed_step(ui, "Verified install transaction identity",
                                        _revalidate_update_snapshot, path,
                                        previous_feature_snapshot)
            else:
                # Recovery can move directory roots, invalidating their
                # timestamps. Re-establish the complete identity there.
                unchanged = (_timed_step(ui, "Recovered install transaction identity",
                                          _update_tree_metadata_identity, path)
                             == previous_tree_identity)
            if not unchanged:
                raise RuntimeError("The installed tree or mount changed after ownership verification.")
        else:
            _timed_step(ui, "Affected installation ownership",
                        _verify_install_ownership, path)
        reference = os.path.join(path, *APPROVED_DIR.split("/"))
        checker_path = os.path.join(source_root, "scripts", "integrity",
                                    "stock-integrity-check.py")
        if incoming_checker is not None:
            result = incoming_checker(checker_path, reference)
        else:
            result = run_checker_file(checker_path, reference,
                                      print_output=False, logger=logger,
                                      event=event,
                                      operation_scoped=operation_scoped,
                                      session=stock_session if operation_scoped else None)
        if incoming_checker is not None and logger:
            logger.record(event, {"returncode": result,
                                  "checker_role": "incoming-package"})
        return result

    def recovery_checker(path):
        try:
            return check_with_incoming(path, "incoming_recovery_integrity_check")
        except Exception:
            return 2

    # Verify a healthy root once, then carry that evidence through journal-less
    # artifact inspection. If a durable journal exists, recover it first and
    # verify the restored root afterwards.
    pending_core_update = os.path.lexists(os.path.join(udisk_root, CORE_UPDATE_JOURNAL))
    previous_registry = None
    previous_tree_identity = None
    previous_mount_identity = None
    previous_feature_snapshot = {}
    if not pending_core_update:
        previous_registry, previous_tree_identity = _timed_step(
            ui, "Installed ownership and tree identity", _verify_install_snapshot, install,
            feature_snapshot=previous_feature_snapshot)
        previous_mount_identity = previous_feature_snapshot["mount"]
    recovery_started = time.monotonic()
    recovered_update = _recover_interrupted_updates(
        udisk_root, install, recovery_checker,
        current_registry=previous_registry if not pending_core_update else None)
    ui.progress("[TIME] Pending transaction recovery: {:.3f} s".format(
        time.monotonic() - recovery_started))
    if recovered_update:
        if not _append_library_history(source_root, udisk_root, "operation_failure", {
                "operation": "interrupted_core_update", "recovery_verified": True}):
            raise RuntimeError("The interrupted core update recovery could not be recorded.")
    if previous_registry is None or recovered_update:
        previous_registry, previous_tree_identity = _timed_step(
            ui, "Installed ownership and tree identity after recovery",
            _verify_install_snapshot, install, feature_snapshot=previous_feature_snapshot)
        previous_mount_identity = previous_feature_snapshot["mount"]
    if timelapse_pending(install, previous_registry):
        raise RuntimeError("Resume the pending timelapse recovery before updating the core.")
    affected_service_ids = _timed_step(
        ui, "Affected add-on service comparison",
        _core_update_affected_services, previous_registry, source_root)
    approved_identity = load_approved_identity(install)
    ref, library, key, identity = _reference_context(
        source_root, udisk_root, system_root, preflight_result,
        verified_identity=verified_identity)
    if identity.get("build_fingerprint") != approved_identity.get("build_fingerprint"):
        raise RuntimeError("The firmware identity changed after core-update preflight.")
    installed_recovery_store = _installed_recovery_store(install)
    _timed_step(
        ui, "Retained recovery/package compatibility",
        _validate_recovery_package_against_retained,
        recovery_package, installed_recovery_store, library, key,
        identity["build_fingerprint"])
    camera_webcam_journal = os.path.join(
        udisk_root, ".stock-first-camera-webcam-transaction.json")
    pending_camera_removal = False
    if os.path.lexists(camera_webcam_journal):
        if not isinstance(previous_registry.get("features", {}).get("camera"), dict):
            raise RuntimeError("The pending camera transaction has no installed camera owner.")
        secure_file(camera_webcam_journal)
        camera_intent = load_json_unique(camera_webcam_journal)
        required_camera_intent = {
            "schema", "transaction", "operation", "owner_id", "printer_host",
            "enabled", "create_if_missing"}
        camera_feature = previous_registry["features"]["camera"]
        identity_path = os.path.join(install, "features", "camera", "camera.json")
        secure_file(identity_path)
        camera_identity = load_json_unique(identity_path)
        if (not isinstance(camera_intent, dict) or
                set(camera_intent) != required_camera_intent or
                type(camera_intent.get("schema")) is not int or
                camera_intent["schema"] != 1 or
                not isinstance(camera_intent.get("transaction"), str) or
                not re.fullmatch(r"[0-9a-f]{32}", camera_intent["transaction"]) or
                camera_intent.get("operation") != "remove" or
                camera_intent.get("enabled") is not False or
                camera_intent.get("create_if_missing") is not False or
                not isinstance(camera_identity, dict) or
                camera_intent.get("owner_id") != camera_identity.get("owner_id") or
                camera_intent.get("printer_host") != camera_identity.get("printer_host") or
                camera_feature.get("transaction_state") not in ("active", "disabled") or
                (camera_feature.get("webcam") is not None and
                 (not isinstance(camera_feature["webcam"], dict) or
                  camera_feature["webcam"].get("owner_id") != camera_intent.get("owner_id")))):
            raise RuntimeError(
                "Only the exact owned camera-removal intent may accompany a core update.")
        pending_camera_removal = True
        if identity.get("build_fingerprint") != approved_identity.get("build_fingerprint"):
            raise RuntimeError("The pending camera intent belongs to another approved firmware identity.")
        prior_bootstrap = _import_module(
            os.path.join(install, "bin", "stock-first-bootstrap.py"),
            "stock_first_prior_camera_recovery_check")
        prior_store = getattr(prior_bootstrap, "RECOVERY_STORE", None)
        if (not isinstance(prior_store, str) or
                not re.fullmatch(r"approved-recovery-v[0-9]+", prior_store)):
            raise RuntimeError("The installed independent recovery bundle identity is invalid.")
        prior_bundle = os.path.join(library, prior_store, key)
        prior_bootstrap.verify_retained_recovery(
            prior_bundle, key, identity["build_fingerprint"])
    ui.progress("Validating live stock with the incoming integrity checker...")
    stock_result = _timed_step(ui, "Live stock integrity (operation-scoped)",
                               check_with_incoming, install, operation_scoped=True)
    if stock_result != 0:
        raise RuntimeError("The incoming integrity checker rejected live stock; update is blocked.")
    fluidd_presentation = _timed_step(
        ui, "Fluidd presentation preparation", _prepare_legacy_fluidd_presentation,
        source_root, install, previous_registry, system_root=system_root,
        verified_mount_identity=previous_mount_identity,
        verified_existing_presentation=True)
    fluidd_record = previous_registry.get("features", {}).get("fluidd", {})
    needs_fluidd_route_migration = (
        fluidd_record.get("transaction_state") == "active" and
        not isinstance(fluidd_record.get("presentation"), dict))
    if fluidd_presentation is not None and needs_fluidd_route_migration:
        if not ui.confirm(
                "This will migrate Full Fluidd to the reversible port-4408 "
                "presentation. Native Fluidd files and nginx configuration "
                "will remain unchanged."):
            ui.final_result("Operation cancelled", "The current installation remains unchanged.")
            if logger:
                logger.record("fluidd_route_migration_cancelled", {
                    "transaction_state": "not-started"})
            return install

    if logger:
        logger.record("update_preflight_passed", {
            "compatibility": preflight_result,
            "package_digest": package_before,
            "transaction_state": "validated-before-consent",
        })
    firmware_warning = (preflight_result.get("firmware_warning")
                        if isinstance(preflight_result, dict) else None)
    if firmware_warning:
        ui.status("WARN", firmware_warning)
    if (isinstance(preflight_result, dict) and
            preflight_result.get("firmware_validation") == "UNTESTED"):
        ui.status("WARN", "This firmware build has not been physically tested; core checks passed.")
    before_refs_started = time.monotonic()
    before_refs = {relative: read_bytes(os.path.join(install, *relative.split("/")))
                   for relative in [os.path.join(APPROVED_DIR, name) for name in REFERENCE_FILES]
                   + [os.path.join(CANDIDATE_DIR, name) for name in CANDIDATE_FILES]}
    previous_core = previous_registry["features"][CORE_FEATURE_ID]
    previous_hashes = {entry["path"]: entry.get("sha256")
                       for entry in previous_core["owned_paths"]}
    if any(hashlib.sha256(content).hexdigest() != previous_hashes.get(relative)
           for relative, content in before_refs.items()):
        raise RuntimeError("The installed reference snapshot differs from verified ownership.")
    ui.progress("[TIME] Protected reference snapshot: {:.3f} s".format(
        time.monotonic() - before_refs_started))
    previous_inode = _update_tree_inode(install)
    if not (confirmation() if confirmation else ui.confirm(
            "This will update the Creality K2 Plus Helper Script.\n"
            "Your existing approved stock reference will be preserved.")):
        ui.final_result("Operation cancelled", "The current installation remains unchanged.")
        if logger:
            logger.record("update_cancelled", {"transaction_state": "not-started"})
        return install

    stage = tempfile.mkdtemp(prefix=".stock-first-update-", dir=udisk_root)
    journal_path = os.path.join(udisk_root, CORE_UPDATE_JOURNAL)
    exchanged = False
    journal_written = False
    committed = False
    addon_services_stopped = False
    try:
        os.chown(stage, 0, 0)
        os.chmod(stage, 0o700)
        ui.progress("Staging the Helper Script update...")
        _timed_step(ui, "Core component staging", _copy_components,
                    source_root, stage, ui=ui, operation="Core update",
                    previous_install=install, previous_registry=previous_registry,
                    previous_snapshot=previous_feature_snapshot,
                    source_digests=source_digests)
        for relative in ("references",):
            directory = os.path.join(stage, relative)
            os.makedirs(directory, mode=0o700, exist_ok=True)
            os.chown(directory, 0, 0)
            os.chmod(directory, 0o700)
        _timed_step(ui, "Approved reference staging", _copy_reference_state,
                    install, stage, ui=ui, operation="Core update",
                    verified_references=before_refs)
        if _timed_step(ui, "Incoming identity after staging",
                       _source_component_identity, source_root) != source_identity:
            raise RuntimeError("Incoming update package changed while staging.")
        staged_stamps = {}
        registry = _registry_for_core(stage, verified_stamps=staged_stamps)
        staged_hashes = {entry["path"]: entry.get("sha256")
                         for entry in registry["features"][CORE_FEATURE_ID]["owned_paths"]}
        if any(staged_hashes.get(target) != source_digests[source]
               for source, target in SOURCE_COMPONENTS.items()):
            raise RuntimeError("Staged core components differ from the verified incoming package.")
        if any(staged_hashes.get(relative) != hashlib.sha256(content).hexdigest()
               for relative, content in before_refs.items()):
            raise RuntimeError("Approved baseline or inventory changed during update staging.")
        retained_features = _installed_feature_records(previous_registry)
        if fluidd_presentation is not None:
            retained_features["fluidd"] = dict(retained_features["fluidd"])
            retained_features["fluidd"]["presentation"] = fluidd_presentation
        registry_path = os.path.join(stage, REGISTRY_NAME)
        write_exclusive(registry_path, json.dumps(
            registry, sort_keys=True, indent=2, ensure_ascii=True).encode("utf-8") + b"\n")
        if not _timed_step(ui, "Staged installation verification",
                           _verify_staged_update_tree, stage, staged_checker,
                           verified_registry=registry, verified_stamps=staged_stamps):
            raise RuntimeError("The staged update failed ownership or package verification.")
        staged_core_identity = _timed_step(
            ui, "Verified staged core identity", _update_tree_metadata_identity, stage)
        if os.path.isdir(os.path.join(udisk_root, "stock-reference")):
            ui.progress("Verifying the device reference and retaining independent recovery...")
            reference = _timed_step(
                ui, "Stock reference identity verification",
                ref.validate_reference_manifest, os.path.join(library, key),
                **({"cache": stock_session.manifest_cache} if stock_session else {}))
            if reference["firmware_identity"] != identity:
                raise RuntimeError("The existing stock reference belongs to another identity.")
            incoming_bootstrap = _import_module(
                os.path.join(stage, "bin", "stock-first-bootstrap.py"),
                "stock_first_incoming_bootstrap")
            _timed_step(ui, "Independent recovery publication",
                incoming_bootstrap._publish_retained_recovery,
                stage, library, key, identity["build_fingerprint"],
                incoming_bootstrap._import_baseline(stage)._rename_noreplace,
                verified_files=staged_hashes)
        if logger:
            logger.record("update_staged", {"version": APP_VERSION,
                                            "baseline_preserved": True,
                                            "package_digest": package_before,
                                            "transaction_state": "staged"})
        ui.progress("Publishing the verified update atomically...")
        if logger:
            logger.record("update_publication_started", {
                "package_digest": package_before,
                "transaction_state": "publishing",
            })
        if _timed_step(ui, "Pre-publication installation identity",
                       _update_tree_inode, install) != previous_inode:
            raise RuntimeError("The installed directory changed while staging the core update.")
        incoming_inode = _timed_step(ui, "Incoming stage identity", _update_tree_inode, stage)
        feature_tree, feature_metadata_identity = _timed_step(
            ui, "Reuse verified feature inventory", _feature_snapshot_from_install,
            install, previous_registry, previous_feature_snapshot)
        # Check the whole verified tree after taking the feature snapshot, so
        # no changed file can be adopted between ownership verification and
        # the snapshot used for the rename.
        if not _timed_step(ui, "Pre-publication tree identity",
                           _revalidate_update_snapshot, install, previous_feature_snapshot):
            raise RuntimeError("Installed files or mount identity changed while staging the core update.")
        previous_feature_snapshot.clear()
        durability_started = time.monotonic()
        already_synced = set(before_refs) | {REGISTRY_NAME}
        for root, _dirs, files in os.walk(stage, topdown=False):
            for name in files:
                path = os.path.join(root, name)
                if os.path.relpath(path, stage) in already_synced:
                    continue
                with open(path, "rb") as stream:
                    os.fsync(stream.fileno())
            _sync_directory(root)
        ui.progress("[TIME] Core stage file and directory durability: {:.3f} s".format(
            time.monotonic() - durability_started))
        write_exclusive(journal_path, canonical({
            "schema": 2, "stage": os.path.basename(stage),
            "previous": previous_inode, "incoming": incoming_inode,
            "feature_tree": feature_tree,
        }))
        journal_written = True
        _sync_directory(udisk_root)
        addon_services_stopped = bool(affected_service_ids)
        if addon_services_stopped:
            _timed_step(ui, "Stopping registered add-on services",
                manage_registered_addon_services,
                previous_registry, "stop", install_root=install,
                progress=ui, feature_ids=affected_service_ids,
                preserve_fluidd_route=(
                    "fluidd" in affected_service_ids and
                    previous_registry.get("features", {}).get(
                        "fluidd", {}).get("transaction_state") == "active" and
                    isinstance(previous_registry.get("features", {}).get(
                        "fluidd", {}).get("presentation"), dict)),
                verified_registry=previous_registry,
                verified_mount_identity=previous_mount_identity)
        if _timed_step(ui, "Staged core identity recheck",
                       _update_tree_metadata_identity, stage) != staged_core_identity:
            raise RuntimeError("The verified staged core changed before publication.")
        features_to_publish, moved_tree = _timed_step(
            ui, "Relocating and verifying installed features",
            _relocate_installed_features, install, stage, previous_registry, feature_tree,
            feature_metadata_identity)
        if moved_tree != feature_tree or features_to_publish != _installed_feature_records(
                previous_registry):
            raise RuntimeError("Installed feature state changed during core staging.")
        # The staged core was hashed and its identity rechecked above. Keep
        # those exact records rather than rehashing and potentially adopting a
        # changed staged component after the feature-tree relocation.
        merged_registry = dict(registry, features=dict(registry["features"]))
        merged_registry["features"].update(retained_features)
        staged_registry_path = os.path.join(stage, REGISTRY_NAME)
        os.unlink(staged_registry_path)
        write_exclusive(staged_registry_path, json.dumps(
            merged_registry, sort_keys=True, indent=2,
            ensure_ascii=True).encode("utf-8") + b"\n")
        _sync_directory(stage)
        secure_file(staged_registry_path, 0o600)
        staged_registry_started = time.monotonic()
        staged_registry = load_json_unique(staged_registry_path)
        validate_registry_data(staged_registry, stage, verify_files=False)
        validate_install_layout(stage, staged_registry)
        if staged_registry != merged_registry:
            raise RuntimeError("The relocated features failed staged ownership verification.")
        ui.progress("[TIME] Relocated ownership metadata validation: {:.3f} s".format(
            time.monotonic() - staged_registry_started))
        registry = staged_registry
        staged_metadata_identity = _timed_step(
            ui, "Verified incoming tree transaction identity",
            _update_tree_metadata_identity, stage)
        exchange_started = time.monotonic()
        _rename_exchange(install, stage)
        exchanged = True
        _sync_directory(udisk_root)
        ui.progress("[TIME] Atomic root exchange and parent sync: {:.3f} s".format(
            time.monotonic() - exchange_started))
        unaffected_checked = False
        if post_install_checker is not None or staged_checker is not None:
            installed_check = (post_install_checker if post_install_checker is not None
                               else staged_checker)
            if not _timed_step(ui, "Post-publication verification", _verify_install_tree,
                               install, installed_check, registry):
                raise RuntimeError("The updated installation failed post-publication verification.")
        else:
            if not _timed_step(ui, "Post-publication transaction verification",
                               _verify_published_update, install, incoming_inode,
                               registry, staged_metadata_identity):
                raise RuntimeError("The published core tree differs from its verified staged identity.")
            check_args = dict(print_output=False, logger=logger,
                              event="installed_post_update_integrity_check",
                              operation_scoped=True, session=stock_session)
            unchanged = {
                name for name, feature in registry.get("features", {}).items()
                if name in PROCD_FEATURE_RESOURCES and
                feature.get("transaction_state") == "active" and feature.get("service_resources")}
            if not addon_services_stopped and unchanged:
                # Both checks are read-only and use independent resources. Keep
                # the live stock check on the calling thread (it captures stdout)
                # while checking the still-running, unchanged add-ons once.
                from concurrent.futures import ThreadPoolExecutor
                mount = _update_mount_identity(install)
                verified_service_mount = mount
                with ThreadPoolExecutor(max_workers=1) as pool:
                    started = time.monotonic()
                    health = pool.submit(manage_registered_addon_services,
                        registry, "verify", install_root=install, feature_ids=unchanged,
                        verified_registry=registry, verified_mount_identity=mount)
                    stock_result = _timed_step(ui, "Post-publication live stock integrity",
                                               run_checker, install, **check_args)
                    health.result()
                    ui.progress("[TIME] Parallel stock/service verification: {:.3f} s".format(
                        time.monotonic() - started))
                unaffected_checked = True
            else:
                stock_result = _timed_step(ui, "Post-publication live stock integrity",
                                           run_checker, install, **check_args)
            if stock_result != 0:
                raise RuntimeError("The updated installation failed post-publication stock integrity.")
        if unaffected_checked:
            registry_path = os.path.join(install, REGISTRY_NAME)
            secure_file(registry_path, 0o600)
            if (load_json_unique(registry_path) != registry or
                    _update_mount_identity(install) != verified_service_mount):
                raise RuntimeError("The verified add-on service context changed during stock verification.")
        if logger and (post_install_checker is None and staged_checker is None):
            logger.record("installed_post_update_transaction_verification", {
                "result": "verified",
                "stock_check": "operation-scoped check passed after atomic publication",
            })
        references_check_started = time.monotonic()
        after_refs = {relative: read_bytes(os.path.join(install, *relative.split("/")))
                      for relative in before_refs}
        if after_refs != before_refs:
            raise RuntimeError("Approved baseline or inventory changed during update.")
        ui.progress("[TIME] Approved reference preservation comparison: {:.3f} s".format(
            time.monotonic() - references_check_started))
        if addon_services_stopped:
            start_registry = registry
            if pending_camera_removal:
                # The exact removal journal makes Camera Support an intended
                # disabled result. Frontends do not depend on webcam metadata;
                # keep their listeners available while independent recovery
                # reconciles the cross-store camera transaction immediately
                # after this core update.
                start_registry = json.loads(json.dumps(registry))
                start_registry["features"].pop("camera", None)
            verified_service_mount = _timed_step(
                ui, "Post-publication service mount identity",
                _update_mount_identity, install)
            _timed_step(ui, "Starting and checking registered add-on services",
                manage_registered_addon_services,
                start_registry, "start", install_root=install, progress=ui,
                feature_ids=affected_service_ids,
                allow_pending_core_update=True,
                verified_registry=registry,
                verified_mount_identity=verified_service_mount)
        active_service_ids = {
            feature_id for feature_id, feature in registry.get("features", {}).items()
            if feature_id in PROCD_FEATURE_RESOURCES and
            feature.get("transaction_state") == "active" and
            feature.get("service_resources")
        }
        unaffected_service_ids = active_service_ids - set(affected_service_ids)
        if unaffected_service_ids and not unaffected_checked:
            if not addon_services_stopped:
                verified_service_mount = _timed_step(
                    ui, "Verified service mount identity",
                    _update_mount_identity, install)
            _timed_step(ui, "Verifying unaffected add-on services",
                manage_registered_addon_services, registry, "verify",
                install_root=install, progress=ui,
                feature_ids=unaffected_service_ids,
                verified_registry=registry,
                verified_mount_identity=verified_service_mount)
        elif not addon_services_stopped and not unaffected_checked:
            verified_service_mount = _timed_step(
                ui, "Verified service mount identity",
                _update_mount_identity, install)
            _timed_step(ui, "Verifying registered add-on services",
                manage_registered_addon_services, registry, "verify",
                install_root=install, progress=ui,
                verified_registry=registry,
                verified_mount_identity=verified_service_mount)
        if not _timed_step(ui, "Permanent history append", _append_library_history,
                source_root, udisk_root, "core_update", {
                "result": "verified", "version": APP_VERSION}):
            raise RuntimeError("The verified core update could not be recorded in the private history.")
        journal_clear_started = time.monotonic()
        _clear_core_update_journal(journal_path)
        journal_written = False
        ui.progress("[TIME] Core transaction journal completion: {:.3f} s".format(
            time.monotonic() - journal_clear_started))
        committed = True
        _timed_step(ui, "Previous core cleanup", shutil.rmtree, stage)
        operation_elapsed = time.monotonic() - operation_started
        ui.progress("[TIME] Core update total: {:.3f}s".format(operation_elapsed))
        if pending_camera_removal:
            ui.progress("Resuming the exact camera removal with independent recovery...")
            if not _resume_pending_camera_webcam_transaction(
                    install, pending_library, pending_key,
                    pending_identity["build_fingerprint"], ui):
                raise RuntimeError("The pending camera removal was not completed.")
        ui.final_result("Update successful", "The approved stock reference was preserved.",
                        success=True)
        if logger:
            logger.record("update_succeeded", {"version": APP_VERSION,
                                                "baseline_preserved": True,
                                                "elapsed_seconds": operation_elapsed})
        return install
    except BaseException as error:
        if committed:
            raise
        recovery_ok = False
        recovery_method = "unverified"
        publication_known = True
        if journal_written:
            try:
                recovery_ok = _recover_core_update_journal(
                    udisk_root, install, recovery_checker,
                    service_feature_ids=affected_service_ids,
                    restart_services=addon_services_stopped)
                journal_written = False
                addon_services_stopped = False
                recovery_method = "journaled_recovery"
            except Exception as recovery_error:
                publication_known = False
                if logger:
                    logger.record("update_recovery_failed", {"error": repr(recovery_error)})
        elif publication_known:
            unchanged_started = time.monotonic()
            unchanged = False
            if (not exchanged and previous_registry is not None and
                    previous_tree_identity is not None):
                try:
                    unchanged = (_update_tree_metadata_identity(install) ==
                                 previous_tree_identity)
                except Exception as verification_error:
                    if logger:
                        logger.record("update_prepublication_identity_failed", {
                            "error": repr(verification_error)})
            if unchanged:
                # The exact prior ownership tree and live stock state were
                # verified under the operation lock before staging. No install
                # publication occurred, and its mount/tree identity is still
                # unchanged, so re-running a full stock checker here is both
                # redundant and potentially minutes of work.
                recovery_ok = True
                recovery_method = "previous_install_unchanged"
            else:
                # A changed or unavailable identity invalidates the transaction
                # evidence; escalate to full exact-tree and stock verification.
                recovery_ok = _tree_valid_safely(install, recovery_checker)
                recovery_method = "full_tree_recovery_check"
            ui.progress("[TIME] Pre-publication failure verification: {:.3f} s".format(
                time.monotonic() - unchanged_started))
            if logger:
                logger.record("update_prepublication_verification", {
                    "result": "unchanged" if unchanged else "escalated",
                    "recovery_method": recovery_method,
                })
        # _recover_core_update_journal already verifies/starts the exact prior
        # service set before clearing its durable journal. Repeating the start
        # here duplicated service checks and could reintroduce a post-recovery
        # failure after the recovery routine had completed successfully.
        if recovery_ok and os.path.lexists(stage):
            shutil.rmtree(stage)
        elif not journal_written and not exchanged and os.path.lexists(stage):
            shutil.rmtree(stage, ignore_errors=True)
        if logger:
            logger.record("update_failed", {"error": repr(error),
                                             "recovery_verified": recovery_ok,
                                             "recovery_method": recovery_method,
                                             "elapsed_seconds": time.monotonic() -
                                                                operation_started})
        _append_library_history(source_root, udisk_root, "operation_failure", {
            "operation": "core_update", "recovery_verified": recovery_ok})
        if recovery_method == "previous_install_unchanged" and recovery_ok:
            recovery_message = (
                "The previous installation was unchanged and its preflight verification remains valid.")
        else:
            recovery_message = "Previous installation recovery was {}.".format(
                "verified" if recovery_ok else "not verified; attention is required.")
        ui.final_result("Update failed", recovery_message)
        raise


def _source_component_identity(source_root, *, include_size=False):
    """Check exact incoming paths and bind verified hashes to this mount/tree.

    File bodies are hashed separately before use and again in the staged tree.
    Directory timestamps are excluded because they do not identify file content.
    """
    root = os.path.abspath(source_root)
    reject_symlink_components(root)
    directories = {root}
    for relative in SOURCE_COMPONENTS:
        if (os.path.isabs(relative) or
                any(part in ("", ".", "..") for part in relative.split("/"))):
            raise RuntimeError("Incoming component path is unsafe.")
        parent = os.path.dirname(os.path.join(root, *relative.split("/")))
        while parent != root:
            directories.add(parent)
            parent = os.path.dirname(parent)
    records = []
    for path in sorted(directories, key=lambda value: (value.count(os.sep), value)):
        info = os.lstat(path)
        if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_gid != 0 or
                stat.S_IMODE(info.st_mode) & 0o022):
            raise RuntimeError("Incoming package directory metadata is unsafe.")
        records.append((os.path.relpath(path, root), info.st_dev, info.st_ino,
                        info.st_mode, info.st_uid, info.st_gid))
    total_size = 0
    for relative in sorted(SOURCE_COMPONENTS):
        info = os.lstat(os.path.join(root, *relative.split("/")))
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != 0 or
                info.st_gid != 0 or stat.S_IMODE(info.st_mode) & 0o022):
            raise RuntimeError("Incoming update component metadata is unsafe.")
        records.append((relative, info.st_dev, info.st_ino, info.st_mode, info.st_uid,
                        info.st_gid, info.st_nlink, info.st_size, info.st_mtime_ns,
                        info.st_ctime_ns))
        total_size += info.st_size
    identity = hashlib.sha256(canonical({"mount": _update_mount_identity(root),
                                        "entries": records})).hexdigest()
    return (identity, total_size) if include_size else identity


def _source_package_digest(source_root, *, return_records=False, verify_syntax=False,
                           source_metadata_verified=False):
    source_root = os.path.abspath(source_root)
    reject_symlink_components(source_root)
    root_info = os.lstat(source_root)
    if (not stat.S_ISDIR(root_info.st_mode) or root_info.st_uid != 0 or
            root_info.st_gid != 0 or stat.S_IMODE(root_info.st_mode) & 0o022):
        raise RuntimeError("Incoming package directory ownership or permissions are unsafe.")
    records = []
    for source_rel in sorted(SOURCE_COMPONENTS):
        path = os.path.join(source_root, *source_rel.split("/"))
        if not source_metadata_verified:
            reject_symlink_components(path)
            parent = os.path.dirname(path)
            while parent != source_root:
                parent_info = os.lstat(parent)
                if (not stat.S_ISDIR(parent_info.st_mode) or
                        parent_info.st_uid != 0 or parent_info.st_gid != 0 or
                        stat.S_IMODE(parent_info.st_mode) & 0o022):
                    raise RuntimeError("Incoming package directory metadata is unsafe.")
                parent = os.path.dirname(parent)
        info = os.lstat(path)
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or
                info.st_uid != 0 or info.st_gid != 0 or
                stat.S_IMODE(info.st_mode) & 0o022):
            raise RuntimeError("Incoming update component metadata is unsafe.")
        if verify_syntax and source_rel.endswith((".py", ".sh")) and (
                source_rel != "scripts/stock-first-bootstrap.py"):
            # Hash and validate the same bytes. The bootstrap is compiled
            # separately while parsing its required recovery metadata.
            fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
            try:
                stamp = _registry_file_stamp(info)
                if _registry_file_stamp(os.fstat(fd)) != stamp:
                    raise RuntimeError("Incoming component changed before validation.")
                with os.fdopen(fd, "rb", closefd=False) as stream:
                    content = stream.read()
                if (_registry_file_stamp(os.fstat(fd)) != stamp or
                        _registry_file_stamp(os.lstat(path)) != stamp):
                    raise RuntimeError("Incoming component changed during validation.")
            finally:
                os.close(fd)
            if source_rel.endswith(".py"):
                compile(content, source_rel, "exec", dont_inherit=True)
            else:
                result = subprocess.run(["/bin/sh", "-n"], input=content,
                                        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                        check=False)
                if result.returncode:
                    raise RuntimeError("Incoming shell component failed syntax validation.")
            digest = hashlib.sha256(content).hexdigest()
        else:
            digest = sha256_file(path)
        records.append((source_rel, digest))
    digest = hashlib.sha256(canonical(records)).hexdigest()
    return (digest, dict(records)) if return_records else digest


def _verify_source_syntax(source_root, *, bootstrap_checked=False):
    for source_rel in SOURCE_COMPONENTS:
        if bootstrap_checked and source_rel == "scripts/stock-first-bootstrap.py":
            continue
        if not source_rel.endswith((".py", ".sh")):
            continue
        path = os.path.join(source_root, *source_rel.split("/"))
        if source_rel.endswith(".py"):
            with open(path, "rb") as stream:
                source = stream.read()
            compile(source, source_rel, "exec")
        elif source_rel.endswith(".sh"):
            result = subprocess.run(["/bin/sh", "-n", path],
                                    stdout=subprocess.PIPE,
                                    stderr=subprocess.PIPE, check=False)
            if result.returncode:
                raise RuntimeError("Incoming shell component failed syntax validation.")


def _review_text(baseline, inventory, approvals, candidate_path, preflight=None):
    identity = baseline["identity"]
    config_root = os.path.dirname(next(iter(baseline["configuration"])))
    backup_paths = sorted(set(inventory) - set(baseline["configuration"]) -
                          {config_root})
    return "\n".join((
        "Private Stock First baseline review",
        "Printer model: " + str((preflight or {}).get("model", "UNKNOWN")),
        "Firmware version: " + str((preflight or {}).get("firmware", "UNKNOWN")),
        "Firmware build validation: " + str((preflight or {}).get(
            "firmware_validation", "UNKNOWN")),
        "Core compatibility: " + str((preflight or {}).get(
            "core_compatibility", "UNKNOWN")),
        "Printer state: " + str((preflight or {}).get("state", "UNKNOWN")),
        "Firmware architecture: " + identity["architecture"],
        "Firmware kernel: " + identity["kernel"],
        "ROM template: " + identity["rom_template"],
        "Protected configuration files: " + str(len(baseline["configuration"])),
        "Native printer backups requiring review: " + str(approvals["backup_count"]),
        "Calibration field names: " + json.dumps(approvals["calibration_fields"], sort_keys=True),
        "Native configuration backups found: " + str(len(backup_paths)),
        *("  " + os.path.basename(path) for path in backup_paths),
        "Backups are inventoried only; installation does not load or restore them.",
        "The exact candidate and all protected configuration hashes will be",
        "validated automatically. Private identifiers and digests are not shown.",
    ))


def _check_fresh_state(generator, baseline, inventory, approvals, system_root):
    fresh, fresh_inventory, fresh_approvals = generator.candidate(system_root)
    fresh["created_utc"] = baseline["created_utc"]
    fresh_approvals["candidate_digest"] = generator.bundle_digest(fresh, fresh_inventory)
    if (generator.bundle_digest(fresh, fresh_inventory) != approvals["candidate_digest"] or
            fresh_inventory != inventory or fresh_approvals != approvals):
        raise RuntimeError("Live state changed after baseline approval")


def _check_candidate_files(generator, candidate_path, baseline, inventory,
                           approvals, system_root):
    generator.validate_candidate_directory(candidate_path)
    disk_baseline = generator.safe_load(os.path.join(candidate_path, "candidate.json"))
    disk_inventory = generator.safe_load(os.path.join(candidate_path, "inventory.json"))
    disk_metadata = generator.safe_load(os.path.join(candidate_path,
                                                     "approval-digests.json"))
    try:
        recomputed = generator.approval_metadata(disk_baseline, disk_inventory, system_root)
    except BaseException as error:
        raise RuntimeError("The private baseline candidate changed after confirmation.") from error
    if (disk_baseline != baseline or disk_inventory != inventory or
            disk_metadata != approvals or recomputed != approvals):
        raise RuntimeError("The private baseline candidate changed after confirmation.")


def bootstrap(source_root, udisk_root, consent_provider=None, system_root="/",
              staged_checker=None, startup_checker=None, preflight=None,
              ui=None, update=False, update_confirmation=None,
              post_install_checker=None, incoming_checker=None,
              reference_confirmation=None, expected_component_digest=None):
    """Install once; subsequent calls verify the registry and baseline only.

    consent_provider is a boolean-only test seam. No digest/token interface is
    available to users.
    """
    if not hasattr(os, "geteuid") or os.geteuid() != 0:
        raise RuntimeError("Stock First bootstrap must run as root")
    if expected_component_digest is not None and (
            not update or not isinstance(expected_component_digest, str) or
            not SHA_RE.fullmatch(expected_component_digest)):
        raise RuntimeError("An authorized component digest requires a core update and a SHA-256 value.")
    source_root = os.path.abspath(source_root)
    udisk_root = os.path.abspath(udisk_root)
    reject_symlink_components(udisk_root)
    secure_directory(udisk_root)
    ui_module = _load_ui(source_root)
    ui = ui or ui_module.TerminalUI()
    logger = ui_module.DiagnosticLogger(_diagnostic_root(udisk_root))
    try:
        with operation_lock(udisk_root):
            args = (source_root, udisk_root, consent_provider,
                    system_root, staged_checker, startup_checker,
                    preflight, ui, logger, update, update_confirmation,
                    post_install_checker, incoming_checker, reference_confirmation,
                    expected_component_digest)
            perform = getattr(ui, "perform", None)
            if callable(perform):
                return perform("Update Helper Script" if update else "Install Helper Script",
                               _bootstrap_locked, *args)
            return _bootstrap_locked(*args)
    finally:
        logger.close()


def _bootstrap_locked(source_root, udisk_root, consent_provider, system_root,
                      staged_checker, startup_checker, preflight, ui, logger,
                      update, update_confirmation, post_install_checker,
                      incoming_checker, reference_confirmation, expected_component_digest=None):
    import shutil
    import tempfile
    install = os.path.join(udisk_root, APP_NAME)
    if expected_component_digest is not None and not os.path.lexists(install):
        raise RuntimeError("The authorized update requires an existing installation.")
    if os.path.lexists(os.path.join(udisk_root, FEATURE_UPDATE_JOURNAL)):
        raise RuntimeError("Resume the pending optional feature transaction from independent recovery first.")
    pending_camera_webcam = os.path.lexists(os.path.join(
        udisk_root, ".stock-first-camera-webcam-transaction.json"))
    if pending_camera_webcam and not update:
        raise RuntimeError(
            "Update independently retained recovery support before resuming the pending camera registry transaction.")
    if os.path.lexists(os.path.join(udisk_root, ".stock-first-recovery.json")):
        raise RuntimeError("Resume the pending Complete Uninstall from independent recovery first.")
    started = time.perf_counter()
    ui.line("Starting Creality K2 Plus Helper Script...", "\033[96m")
    if os.path.lexists(install):
        if update:
            ui.progress("Verifying existing installation ownership and references...")
            if logger:
                logger.record("installed_integrity_check_skipped_for_migration", {
                    "reason": "the update path validates ownership and approved identity once",
                })
            verified_identity = None
            # startup_checker is retained as a legacy injection seam for the
            # regression suite. Production update entry points do not supply it.
            checker_override = incoming_checker
            if checker_override is None and startup_checker is not None:
                checker_override = lambda _checker_path, _reference: startup_checker(install)
            if (expected_component_digest is not None and preflight is None and
                    staged_checker is None and checker_override is None and
                    post_install_checker is None):
                # The previous modular launcher supplies a complete verified
                # tree. Use the same scoped transaction as newer launchers.
                return _update_modular_core_locked(
                    source_root, udisk_root, install, system_root, None,
                    expected_component_digest, ui=ui, logger=logger,
                    confirmation=update_confirmation)
            return update_installation(
                source_root, udisk_root, install, system_root, ui, logger,
                update_confirmation, staged_checker=staged_checker,
                preflight=preflight, verified_identity=verified_identity,
                incoming_checker=checker_override,
                post_install_checker=post_install_checker,
                expected_component_digest=expected_component_digest)

        # A durable core journal is the signal for an interrupted transaction.
        # Historical stage directories without a journal are retained evidence,
        # not a reason to hash the complete installation during ordinary menu
        # startup. The guarded update/recovery paths still inspect legacy stages
        # when current ownership verification fails.
        if os.path.lexists(os.path.join(udisk_root, CORE_UPDATE_JOURNAL)):
            if _recover_interrupted_updates(udisk_root, install):
                if not _append_library_history(source_root, udisk_root, "operation_failure", {
                        "operation": "interrupted_core_update", "recovery_verified": True}):
                    raise RuntimeError("The interrupted core update recovery could not be recorded.")
        secure_directory(install, exact_mode=0o700)
        registry_path = os.path.join(install, REGISTRY_NAME)
        secure_file(registry_path)
        registry = load_json_unique(registry_path)
        validate_registry_data(registry, install, verify_files=False)
        checker_elapsed = 0.0
        checker_result = None
        if startup_checker is not None:
            checker_started = time.perf_counter()
            ui.progress("Running the explicitly requested comprehensive integrity check...")
            checker_result = startup_checker(install)
            checker_elapsed = time.perf_counter() - checker_started
        if checker_result is not None and checker_result != 0:
            if logger:
                logger.record("startup_integrity_failed", {"returncode": checker_result})
            raise RuntimeError("Integrity guard failed; no feature operations are allowed")
        if checker_result is None:
            ui.status("INFO", "Installation metadata loaded; stock integrity was not audited during menu startup.")
        else:
            ui.status("OK", "Stock firmware, configuration and Helper Script integrity verified.")
        try:
            load_approved_identity(install)
            verified_identity = _live_firmware_identity(source_root, system_root)
        except (OSError, RuntimeError):
            verified_identity = None
        if verified_identity is not None:
            try:
                _record_firmware_identity_change(source_root, udisk_root, system_root,
                                                 verified_identity)
            except Exception as error:
                if logger:
                    logger.record("firmware_history_write_failed", {
                        "error": repr(error)})
                raise RuntimeError("The detected firmware identity change could not be recorded.") from error
        elapsed = time.perf_counter() - started
        ui.progress("[TIME] Bootstrap startup to menu-ready: {:.3f}s".format(elapsed))
        if logger:
            logger.record("detected_environment", display_information(
                verified_identity=verified_identity))
            logger.record("startup_ready", {
                "elapsed_seconds": elapsed,
                "integrity_seconds": checker_elapsed,
                "integrity_scope": "comprehensive" if checker_result is not None else "metadata-only",
            })
        return install

    if update:
        raise RuntimeError("There is no existing Helper Script installation to update.")

    ui.progress("Checking printer compatibility and available storage...")
    try:
        if preflight:
            preflight_result = preflight(udisk_root, source_root)
        else:
            preflight_result = automatic_preflight(
                udisk_root, source_root, system_root=system_root)
        if logger:
            logger.record("preflight_passed", preflight_result)
    except Exception as error:
        if logger:
            logger.record("preflight_failed", {"error": repr(error)})
        ui.error(str(error))
        raise
    ui.status("OK", "Printer compatibility and storage verified.")
    ref, library, key, identity = _reference_context(
        source_root, udisk_root, system_root, preflight_result)
    # A fresh install after uninstall may retain an older recovery version.
    # Verify and reuse its approved reference without replacing that bundle.
    retained = _retained_reinstall_source(library, key)
    reuse_approved = os.path.lexists(retained)
    prior = ref.validate_history(library)
    if reuse_approved:
        verify_retained_recovery(retained, key, identity["build_fingerprint"])
        if not os.path.isdir(os.path.join(library, key)):
            raise RuntimeError("The committed snapshot for retained recovery is missing.")
    elif any(event["firmware_identity_sha256"] == key and event["event"] in (
            "core_install", "core_update", "complete_uninstall") for event in prior):
        raise RuntimeError("The original approved integrity bundle is missing; reinstall is blocked.")
    reference_result = _ensure_device_reference(
        source_root, udisk_root, system_root, preflight_result,
        reference_confirmation, ui)
    if logger:
        logger.record("device_reference_ready", reference_result)
    ui.status("OK", "Device-specific ROM and scoped active snapshot reference verified.")
    firmware_warning = (preflight_result.get("firmware_warning")
                        if isinstance(preflight_result, dict) else None)
    if firmware_warning:
        ui.status("WARN", firmware_warning)
    if (isinstance(preflight_result, dict) and
            preflight_result.get("firmware_validation") == "UNTESTED"):
        ui.status("WARN", "This firmware build has not been physically tested; core checks passed.")
    stage = tempfile.mkdtemp(prefix=".stock-first-install-", dir=udisk_root)
    published = False
    try:
        os.chown(stage, 0, 0)
        os.chmod(stage, 0o700)
        _copy_components(source_root, stage, ui=ui, operation="First installation")
        for relative in ("references",):
            os.makedirs(os.path.join(stage, *relative.split("/")),
                        mode=0o700, exist_ok=True)
            os.chown(os.path.join(stage, *relative.split("/")), 0, 0)
            os.chmod(os.path.join(stage, *relative.split("/")), 0o700)

        generator = _import_baseline(stage)
        if reuse_approved:
            _copy_reference_state(retained, stage, ui=ui,
                                  operation="First installation")
            ui.progress("Checking the retained original approved integrity bundle...")
            reference_dir = os.path.join(stage, APPROVED_DIR)
            baseline = load_json_unique(os.path.join(reference_dir, REFERENCE_FILES[0]))
            inventory = load_json_unique(os.path.join(reference_dir, REFERENCE_FILES[2]))
            candidate_path = os.path.join(stage, CANDIDATE_DIR)
            approvals = load_json_unique(os.path.join(candidate_path, CANDIDATE_FILES[2]))
        else:
            baseline, inventory, approvals = generator.candidate(system_root)
        expected_build = (preflight_result.get("build_fingerprint")
                          if isinstance(preflight_result, dict) else None)
        if expected_build and baseline.get("build_fingerprint") != expected_build:
            raise RuntimeError("The firmware build changed after preflight.")
        candidate_path = os.path.join(stage, CANDIDATE_DIR)
        if not reuse_approved:
            generator.write_candidate(candidate_path, baseline, inventory, approvals)
        review = _review_text(baseline, inventory, approvals, candidate_path,
                              preflight_result)
        ui.progress("Validating the private stock reference candidate...")
        ui.line(review)
        ui.status("INFO", "Protected firmware entries: {}.".format(
            len(baseline.get("firmware", {}))))
        if logger:
            logger.record("candidate_prepared", {
                "candidate_digest": approvals["candidate_digest"],
                "firmware_identity_digest": approvals["firmware_identity_digest"],
                "configuration_hashes_digest": approvals["configuration_hashes_digest"],
                "backup_hashes_digest": approvals["backup_hashes_digest"],
                "backup_count": approvals["backup_count"],
                "review": review,
            })

        approved = (consent_provider(review) if consent_provider is not None else
                    ui.confirm("INSTALL HELPER SCRIPT\n\nCreate or verify the device-specific stock "
                               "reference, install the owned Helper Script files and prepare "
                               "independent recovery. Native printer settings remain protected."))
        if not approved:
            ui.final_result("Operation cancelled", "No baseline or Helper Script was published.")
            shutil.rmtree(stage)
            return None

        def revalidate():
            _check_candidate_files(generator, candidate_path, baseline,
                                   inventory, approvals, system_root)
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

        if reuse_approved:
            verified = verify_retained_recovery(retained, key, identity["build_fingerprint"])
            if any(sha256_file(os.path.join(stage, name)) != verified["files"][name]
                   for name in _retained_paths()):
                raise RuntimeError("Retained approved bundle changed during reinstall.")
            if timed_checker(reference_path) not in (0, None):
                raise RuntimeError("The retained integrity bundle failed staged validation.")
            ui.status("OK", "Original approved integrity bundle reused byte for byte.")
        else:
            with contextlib.redirect_stdout(io.StringIO()):
                generator.atomic_publish(
                    reference_path, baseline, inventory, approvals,
                    before_publish=revalidate,
                    validate_bundle=timed_checker,
                )
            ui.status("OK", "Stock reference candidate validated and published in staging.")

        checkpoint = getattr(ui, "operation_checkpoint", lambda *_args: None)
        checkpoint(1, "Stock reference prepared and validated")
        registry = _registry_for_core(stage)
        validate_registry_data(registry, stage)
        registry_path = os.path.join(stage, REGISTRY_NAME)
        encoded = json.dumps(registry, sort_keys=True, indent=2,
                             ensure_ascii=True).encode("utf-8") + b"\n"
        write_exclusive(registry_path, encoded, 0o600)
        validate_registry(registry_path, stage)

        generator._rename_noreplace(stage, install)
        published = True
        checkpoint(2, "Owned installation published")
        secure_directory(install, exact_mode=0o700)
        validate_registry(os.path.join(install, REGISTRY_NAME), install)
        post_check = post_install_checker or (lambda path: run_checker(path, print_output=False))
        if post_check(install) != 0:
            raise RuntimeError("The completed installation failed stock integrity verification.")
        _publish_retained_recovery(install, library, key, identity["build_fingerprint"],
                                   generator._rename_noreplace)
        parent_fd = os.open(udisk_root, os.O_RDONLY)
        try:
            os.fsync(parent_fd)
        finally:
            os.close(parent_fd)
        elapsed = time.perf_counter() - started
        ui.status("OK", "Ownership registry verified.")
        ui.status("OK", "Installation verified.")
        ui.line("Bootstrap time: {:.2f}s; integrity validation: {:.2f}s".format(
            elapsed, sum(checker_elapsed)))
        if not _append_library_history(
                source_root, udisk_root, "core_install",
                {"result": "verified", "version": APP_VERSION},
                reference_result.get("firmware_identity_sha256")):
            raise RuntimeError("The verified core installation could not be recorded in the private history.")
        checkpoint(3, "Native protection and independent recovery verified")
        if logger:
            logger.record("installation_succeeded", {
                "elapsed_seconds": elapsed,
                "staged_integrity_seconds": sum(checker_elapsed),
                "candidate_digest": approvals["candidate_digest"],
            })
        return install
    except Exception as error:
        if logger:
            logger.record("installation_failed", {"error": repr(error)})
        _append_library_history(
            source_root, udisk_root, "operation_failure",
            {"operation": "core_install"},
            reference_result.get("firmware_identity_sha256"))
        if os.path.lexists(stage):
            shutil.rmtree(stage, ignore_errors=True)
        if published and os.path.lexists(install):
            try:
                validate_registry(os.path.join(install, REGISTRY_NAME), install)
                shutil.rmtree(install)
            except Exception:
                pass
        raise


# Keep diagnostic fields independent of checker stdout, which is deliberately
# truncated by the private logger. Names are fixed and values are bounded.
STOCK_TIMING_PHASES = (
    "reference and firmware identity",
    "ROM reference scope",
    "live native filesystem inventory",
    "registered native routes and presentation",
    "native configuration reference and calibration",
    "live configuration inventory",
    "approved inventory validation",
    "comparison and final identity checks",
)


def _stock_timing_evidence(timings):
    """Return bounded numeric evidence only; partial checks remain identifiable."""
    seconds = {}
    if isinstance(timings, dict):
        for phase in STOCK_TIMING_PHASES:
            value = timings.get(phase)
            if type(value) in (int, float) and 0 <= value <= 86400:
                seconds[phase] = round(value, 6)
    return {"seconds_by_phase": seconds,
            "complete": isinstance(timings, dict) and
            set(timings) == set(STOCK_TIMING_PHASES) and
            len(seconds) == len(STOCK_TIMING_PHASES)}


class ScopedStockCheckSession:
    """Share bounded, live-identity-checked evidence within a locked update."""
    def __init__(self, source_root, expected_digest, staged_evidence=None):
        self.path = os.path.join(source_root, "scripts", "integrity", "stock-integrity-check.py")
        self.expected_digest = expected_digest
        self.staged_evidence = staged_evidence
        self.module = None
        self.rom_cache = {}
        self.active_cache = {}
        self.reference_cache = {}
        self.presentation_cache = {}
        self.manifest_cache = {}
        self.core_update = False

    def check(self, checker, args):
        data = _verified_staged_bytes(checker, self.expected_digest, self.staged_evidence)
        if data is None and sha256_file(checker) != self.expected_digest:
            raise RuntimeError("The scoped integrity checker changed during update.")
        if self.module is None:
            if os.path.abspath(checker) != os.path.abspath(self.path):
                raise RuntimeError("The incoming integrity checker was not verified first.")
            if data is None:
                self.module = _import_module(checker, "stock_first_scoped_update_checker")
            else:
                import types
                module = types.ModuleType("stock_first_scoped_update_checker")
                module.__file__ = checker
                exec(compile(data, checker, "exec", dont_inherit=True), module.__dict__)
                self.module = module
        # Resolve the reference helper beside the checker actually being verified.
        self.module.__file__ = checker
        output = io.StringIO()
        timings = {}
        with contextlib.redirect_stdout(output):
            try:
                code = self.module.main(args, rom_cache=self.rom_cache,
                                        active_cache=self.active_cache,
                                        reference_cache=self.reference_cache,
                                        presentation_cache=self.presentation_cache,
                                        manifest_cache=self.manifest_cache,
                                        timings=timings, core_update=self.core_update)
            except Exception as error:
                print("ERROR:", error)
                code = 1
            for name, elapsed in timings.items():
                print("[TIME] Stock {}: {:.3f} s".format(name, elapsed))
        if code:
            self.rom_cache.clear()
            self.active_cache.clear()
            self.reference_cache.clear()
            self.presentation_cache.clear()
            self.manifest_cache.clear()
        result = subprocess.CompletedProcess(args, code, output.getvalue(), "")
        result.stock_verification = _stock_timing_evidence(timings)
        return result


def run_checker_file(checker, reference, print_output=True, logger=None,
                     event="integrity_check", *, operation_scoped=False, session=None):
    args = [sys.executable, checker,
            os.path.join(reference, REFERENCE_FILES[0]),
            os.path.join(reference, REFERENCE_FILES[1]),
            os.path.join(reference, REFERENCE_FILES[2]),
            os.path.join(reference, REFERENCE_FILES[3])]
    if operation_scoped:
        args.append("--operation-scoped")
    if session is not None and operation_scoped:
        result = session.check(checker, args[1:])
        if print_output:
            print(result.stdout, end="")
    else:
        direct = sys.modules.get("stock_first_direct_loader")
        if direct and os.path.abspath(checker) == os.path.join(
                direct.APP, "scripts", "integrity", "stock-integrity-check.py"):
            args = [sys.executable, "-B", os.path.join(direct.APP, "bin",
                    "stock-first-direct-launch.py"), "--verify-stock"] + args[2:]
        else:
            args.insert(1, "-B")
        result = subprocess.run(args, check=False,
                                stdout=None if print_output else subprocess.PIPE,
                                stderr=None if print_output else subprocess.PIPE,
                                text=True,
                                env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    if logger and not print_output:
        details = {
            "returncode": result.returncode,
            "stdout": (result.stdout or "")[-12000:],
            "stderr": (result.stderr or "")[-12000:],
        }
        if hasattr(result, "stock_verification"):
            details["stock_verification"] = result.stock_verification
        logger.record(event, details)
    return result.returncode


def run_checker(app_root, print_output=True, logger=None,
                event="installed_integrity_check", *, operation_scoped=False, session=None):
    checker = os.path.join(app_root, "scripts", "integrity",
                           "stock-integrity-check.py")
    reference = os.path.join(app_root, *APPROVED_DIR.split("/"))
    result = run_checker_file(checker, reference, print_output, logger, event,
                              operation_scoped=operation_scoped, session=session)
    reference_module = os.path.join(app_root, "scripts", "stock-first-reference.py")
    library = os.path.join(os.path.dirname(app_root), "stock-reference")
    try:
        if os.path.isfile(reference_module) and os.path.isdir(library):
            module = _import_module(reference_module, "stock_first_reference_runtime")
            module.append_latest_history(
                library, "integrity_verification", {
                    "returncode": result,
                    "result": "PASS" if result == 0 else "FAIL",
                    "scope": ("operation-scoped" if operation_scoped
                              else "comprehensive"),
                })
    except Exception as error:
        if logger:
            logger.record("reference_history_write_failed", {
                "event": "integrity_verification", "error": repr(error)})
        if os.path.isdir(library):
            return 2
    return result


def guarded_operation(integrity_check, operation):
    """Common fail-closed pre/post guard for any future mutating feature."""
    if integrity_check() != 0:
        raise RuntimeError("Pre-operation integrity guard failed")
    result = operation()
    if integrity_check() != 0:
        raise RuntimeError("Post-operation integrity guard failed; inspect manually")
    return result


def _procd_state_transition(current, replacement):
    """Identify a single-feature procd enable/disable metadata transition."""
    if (not isinstance(current, dict) or not isinstance(replacement, dict) or
            set(current) != {"schema", "transaction_state", "features"} or
            set(replacement) != set(current) or
            current.get("schema") != replacement.get("schema") or
            current.get("transaction_state") != replacement.get("transaction_state") or
            not isinstance(current.get("features"), dict) or
            set(current["features"]) != set(replacement.get("features", {}))):
        return None
    changed = [feature_id for feature_id in current["features"]
               if current["features"][feature_id] != replacement["features"][feature_id]]
    if len(changed) != 1:
        return None
    feature_id = changed[0]
    if feature_id not in PROCD_FEATURE_RESOURCES:
        return None
    prior = current["features"][feature_id]
    incoming = replacement["features"][feature_id]
    if not isinstance(prior, dict) or not isinstance(incoming, dict):
        return None
    if "runtime" in prior or "runtime" in incoming:
        return None
    mutable = {"transaction_state", "service_resources"}
    if ({key: value for key, value in prior.items() if key not in mutable} !=
            {key: value for key, value in incoming.items() if key not in mutable}):
        return None
    states = (prior.get("transaction_state"), incoming.get("transaction_state"))
    if states not in (("active", "disabled"), ("disabled", "active")):
        return None
    allowed = PROCD_FEATURE_RESOURCES[feature_id]
    for state, feature in zip(states, (prior, incoming)):
        resources = feature.get("service_resources")
        if not isinstance(resources, list):
            return None
        paths = {item.get("path") for item in resources if isinstance(item, dict)}
        if len(paths) != len(resources):
            return None
        if state == "active" and paths != set(allowed):
            return None
        if state == "disabled" and paths:
            return None
    return feature_id


def _camera_webcam_transition(current, replacement):
    """Recognize only an isolated disabled-camera webcam ownership change."""
    if (not isinstance(current, dict) or not isinstance(replacement, dict) or
            set(current) != set(replacement) or
            set(current) != {"schema", "transaction_state", "features"} or
            any(current[key] != replacement[key] for key in ("schema", "transaction_state")) or
            not isinstance(current["features"], dict) or
            not isinstance(replacement["features"], dict) or
            set(current["features"]) != set(replacement["features"])):
        return None
    changed = [key for key in current["features"]
               if current["features"][key] != replacement["features"][key]]
    if changed != ["camera"]:
        return None
    old, new = (registry["features"]["camera"] for registry in (current, replacement))
    if (not isinstance(old, dict) or not isinstance(new, dict) or
            old.get("transaction_state") != "disabled" or
            new.get("transaction_state") != "disabled" or
            "webcam" not in old or "webcam" not in new or
            {k: v for k, v in old.items() if k != "webcam"} !=
            {k: v for k, v in new.items() if k != "webcam"}):
        return None
    return "camera"


def _camera_webcam_journal_matches(app_root, current, replacement):
    """Bind the narrow metadata change to its durable intent and owned identity."""
    path = os.path.join(os.path.dirname(os.path.abspath(app_root)),
                        ".stock-first-camera-webcam-transaction.json")
    if not os.path.lexists(path):
        return False
    secure_file(path, exact_mode=0o600)
    journal = load_json_unique(path)
    keys = {"schema", "transaction", "operation", "owner_id", "printer_host",
            "enabled", "create_if_missing", "prior_registry_digest"}
    if (not isinstance(journal, dict) or set(journal) != keys or
            type(journal.get("schema")) is not int or journal["schema"] != 2 or
            not re.fullmatch(r"[0-9a-f]{32}", str(journal.get("transaction", ""))) or
            journal.get("operation") not in ("ensure", "remove") or
            type(journal.get("enabled")) is not bool or
            type(journal.get("create_if_missing")) is not bool or
            not isinstance(journal.get("owner_id"), str) or
            not CAMERA_OWNER_RE.fullmatch(journal["owner_id"]) or
            not isinstance(journal.get("printer_host"), str) or
            not CAMERA_HOST_RE.fullmatch(journal["printer_host"]) or
            journal.get("prior_registry_digest") != registry_digest(current)):
        return False
    old = current["features"]["camera"]["webcam"]
    new = replacement["features"]["camera"]["webcam"]
    if old is not None and (not isinstance(old, dict) or
                            old.get("owner_id") != journal["owner_id"]):
        return False
    if isinstance(old, dict):
        entry = old.get("entry", {})
        legacy = CAMERA_LEGACY_STREAM_RE.fullmatch(
            entry.get("stream_url", "") if isinstance(entry, dict) else "")
        if legacy and legacy.group(1) != journal["printer_host"]:
            return False
    identity_rel = "features/camera/camera.json"
    entries = current["features"]["camera"]["owned_paths"]
    matches = [item for item in entries if item.get("path") == identity_rel]
    if len(matches) != 1:
        return False
    reject_symlink_components(os.path.join(app_root, identity_rel))
    if _registry_entry(app_root, identity_rel) != matches[0]:
        raise RuntimeError("The camera identity differs from its ownership record")
    identity = load_json_unique(os.path.join(app_root, identity_rel))
    if identity != {"schema": 1, "owner_id": journal["owner_id"],
                    "printer_host": journal["printer_host"]}:
        return False
    if journal["operation"] == "remove":
        return new is None and not journal["enabled"] and not journal["create_if_missing"]
    expected = {"owner_id": journal["owner_id"], "name": "Stock First Camera",
                "entry": {"name": "Stock First Camera", "location": "printer",
                          "service": "webrtc-go2rtc", "target_fps": 15,
                          "stream_url": CAMERA_STREAM_URL,
                          "snapshot_url": CAMERA_SNAPSHOT_URL,
                          "flip_horizontal": False, "flip_vertical": False,
                          "rotation": 0}}
    return new == expected


def _verify_scoped_registry_feature(registry, app_root, feature_id, *,
                                   verify_owned=True):
    """Hash only the feature covered by a journal-bound procd state change."""
    feature = registry["features"][feature_id]
    prefix = FEATURES_DIR + "/" + feature_id + "/"
    paths = feature["owned_paths"]
    if not paths or any(not item["path"].startswith(prefix) for item in paths):
        raise RuntimeError("The affected feature ownership scope is invalid")
    if verify_owned:
        for item in paths:
            absolute = os.path.join(app_root, *item["path"].split("/"))
            reject_symlink_components(absolute)
            secure_file(absolute, item["mode"])
            if sha256_file(absolute) != item["sha256"]:
                raise RuntimeError("An affected feature file differs from its ownership record")
    for resource in feature.get("service_resources", []):
        current = "/"
        components = resource["path"].strip("/").split("/")
        for component in components[:-1]:
            current = os.path.join(current, component)
            info = os.lstat(current)
            if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or
                    info.st_gid != 0 or stat.S_IMODE(info.st_mode) & 0o022):
                raise RuntimeError("Service resource parent is not secure")
        info = os.lstat(resource["path"])
        if (info.st_uid != resource["uid"] or info.st_gid != resource["gid"] or
                stat.S_IMODE(info.st_mode) != resource["mode"]):
            raise RuntimeError("Service resource metadata differs from registry")
        if resource["type"] == "file":
            if (not stat.S_ISREG(info.st_mode) or
                    sha256_file(resource["path"]) != resource["sha256"]):
                raise RuntimeError("Service definition differs from registry")
        elif (not stat.S_ISLNK(info.st_mode) or
              os.readlink(resource["path"]) != resource["target"] or
              hashlib.sha256(resource["target"].encode("utf-8")).hexdigest() !=
              resource["sha256"]):
            raise RuntimeError("Service boot link differs from registry")


def _procd_journal_matches(app_root, current, feature_id):
    """Require the durable service journal to bind the exact old registry."""
    udisk_root = os.path.dirname(os.path.abspath(app_root))
    journal_path = os.path.join(udisk_root, PROCD_STATE_JOURNAL)
    if not os.path.lexists(journal_path):
        return False
    try:
        secure_file(journal_path, exact_mode=0o600)
        journal = load_json_unique(journal_path)
    except (OSError, RuntimeError, ValueError):
        return False
    keys = {"schema", "feature", "transaction", "operation", "phase",
            "prior_registry_digest", "prior_feature"}
    if (not isinstance(journal, dict) or set(journal) != keys or
            type(journal.get("schema")) is not int or journal["schema"] != 1 or
            journal.get("feature") != feature_id or
            journal.get("operation") not in ("enable", "disable") or
            journal.get("phase") != "prepared" or
            not re.fullmatch(r"[0-9a-f]{32}", str(journal.get("transaction", ""))) or
            journal.get("prior_registry_digest") != registry_digest(current) or
            journal.get("prior_feature") != current["features"].get(feature_id)):
        return False
    return True


def atomic_registry_update(path, app_root, replacement, approval_digest, *,
                           force_full_verification=False):
    """Publish a registry, scoping only journal-bound changes.

    Independent recovery requests full verification for interrupted transitions.
    """
    import tempfile
    expected = registry_digest(replacement)
    if approval_digest != expected:
        raise RuntimeError("Registry update approval digest does not match")
    reject_symlink_components(path)
    secure_file(path)
    current = load_json_unique(path)
    scope = None if force_full_verification else _procd_state_transition(current, replacement)
    webcam_scope = None if force_full_verification else _camera_webcam_transition(current, replacement)
    journal_path = os.path.join(
        os.path.dirname(os.path.abspath(app_root)), PROCD_STATE_JOURNAL)
    journal_present = os.path.lexists(journal_path)
    journal_matches = bool(scope and _procd_journal_matches(
        app_root, current, scope))
    if scope and journal_present and not journal_matches:
        raise RuntimeError("The procd journal does not bind this registry transition")
    webcam_matches = bool(webcam_scope and _camera_webcam_journal_matches(
        app_root, current, replacement))
    webcam_journal = os.path.join(os.path.dirname(os.path.abspath(app_root)),
                                  ".stock-first-camera-webcam-transaction.json")
    if webcam_scope and os.path.lexists(webcam_journal) and not webcam_matches:
        raise RuntimeError("The webcam journal does not bind this registry transition")
    scoped = bool((scope and journal_matches) or webcam_matches)
    if webcam_matches:
        scope = webcam_scope
    scope_mount_identity = (_update_mount_identity(app_root) if scoped else None)
    if scoped:
        validate_registry_data(current, app_root, verify_files=False)
        validate_registry_data(replacement, app_root, verify_files=False)
        _verify_scoped_registry_feature(current, app_root, scope,
                                        verify_owned=not webcam_matches)
        _verify_scoped_registry_feature(replacement, app_root, scope,
                                        verify_owned=False)
    else:
        current = validate_registry(path, app_root)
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
        staged = load_json_unique(temporary)
        validate_registry_data(staged, app_root, verify_files=False)
        if scoped:
            transition_valid = (
                _camera_webcam_transition(current, staged) == scope and
                _camera_webcam_journal_matches(app_root, current, staged)
                if webcam_matches else
                _procd_state_transition(current, staged) == scope and
                _procd_journal_matches(app_root, current, scope))
            if not transition_valid or registry_digest(staged) != expected:
                raise RuntimeError("Staged scoped registry transition changed")
        else:
            validate_registry_data(staged, app_root)
        secure_file(path)
        if sha256_file(path) != old_digest:
            raise RuntimeError("Ownership registry changed during update")
        if (scoped and _update_mount_identity(app_root) !=
                scope_mount_identity):
            raise RuntimeError("The affected feature mount changed during registry update")
        os.replace(temporary, path)
        if scoped:
            published = load_json_unique(path)
            validate_registry_data(published, app_root, verify_files=False)
            if registry_digest(published) != expected:
                raise RuntimeError("Published procd registry does not match authorization")
        else:
            validate_registry(path, app_root)
        dir_fd = os.open(parent, os.O_RDONLY)
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)
    except BaseException:
        if os.path.exists(temporary):
            os.unlink(temporary)
        raise
    return current


def _run_installed_menu(existing, startup_started, bootstrap_import_elapsed, main_started):
    reject_symlink_components(existing)
    secure_directory(existing, exact_mode=0o700)
    menu_path = os.path.join(existing, "scripts", "stock-first-menu.py")
    reject_symlink_components(menu_path)
    secure_file(menu_path, exact_mode=0o700)
    bootstrap_dispatch_elapsed = time.perf_counter() - main_started
    menu_import_started = time.perf_counter()
    menu_module = _import_module(menu_path, "stock_first_menu")
    menu_import_elapsed = time.perf_counter() - menu_import_started
    return menu_module.run_fast(existing, bootstrap_module=sys.modules[__name__],
                                startup_started=startup_started)


def main(argv=None):
    startup_started = BOOTSTRAP_IMPORT_STARTED
    bootstrap_import_elapsed = time.perf_counter() - startup_started
    main_started = time.perf_counter()
    # The normal installed launcher needs no argument parser. Keep the same
    # secure dispatch for all other valid menu invocations.
    arguments = sys.argv[1:] if argv is None else argv
    existing = os.path.join("/mnt/UDISK", APP_NAME)
    if arguments == ["--menu"] and os.path.lexists(existing):
        return _run_installed_menu(
            existing, startup_started, bootstrap_import_elapsed, main_started)
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", default=os.path.dirname(os.path.dirname(
        os.path.abspath(__file__))))
    parser.add_argument("--udisk-root", default="/mnt/UDISK")
    parser.add_argument("--menu", action="store_true",
                        help="open the separate development diagnostic menu")
    parser.add_argument("--update", action="store_true",
                        help="safely update an existing development installation")
    parser.add_argument("--expected-component-digest", metavar="SHA256",
                        help="bind a guarded update to an independently verified candidate")
    args = parser.parse_args(argv)
    if args.expected_component_digest is not None and (
            not args.update or not SHA_RE.fullmatch(args.expected_component_digest)):
        parser.error("--expected-component-digest requires --update and a lowercase SHA-256")
    # Existing installation: menu presentation is read-only. The menu
    # retains operation guards and blocks ordinary actions on pending journals.
    existing = os.path.join(args.udisk_root, APP_NAME)
    if args.menu and not args.update and os.path.lexists(existing):
        return _run_installed_menu(
            existing, startup_started, bootstrap_import_elapsed, main_started)
    install = bootstrap(args.source_root, args.udisk_root, update=args.update,
                        expected_component_digest=args.expected_component_digest)
    if install is None:
        return 0
    if args.menu:
        menu_path = os.path.join(install, "scripts", "stock-first-menu.py")
        if os.path.isfile(menu_path):
            menu_module = _import_module(menu_path, "stock_first_menu")
            return menu_module.run_fast(install, bootstrap_module=sys.modules[__name__],
                                        startup_started=startup_started)
        # A recovered pre-UI installation retains its original read-only menu.
        legacy_menu = os.path.join(install, "bin", "stock-first-menu.sh")
        return subprocess.call(["/bin/sh", legacy_menu])
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("Operation cancelled. The Helper Script stopped safely.", file=sys.stderr)
        print("Check the private Stock First diagnostic log before retrying.",
              file=sys.stderr)
        sys.exit(130)
    except Exception as error:
        print("The Helper Script operation could not be completed.", file=sys.stderr)
        print(str(error), file=sys.stderr)
        print("No stock files are automatically restored. Technical details are in "
              "/mnt/UDISK/stock-first-helper-diagnostics/diagnostics/operations.log.",
              file=sys.stderr)
        sys.exit(1)
