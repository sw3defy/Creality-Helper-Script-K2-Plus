#!/usr/bin/env python3
"""Transactional management for independently owned procd-managed features."""

import contextlib
import hashlib
import http.client
import importlib.util
import json
import os
import pathlib
import re
import secrets
import signal
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
import threading
import time
import types
import urllib.request
import uuid
import zipfile

sys.dont_write_bytecode = True

# Existing procd definitions retain this stable, registered entry path. Once
# direct Git is selected, execute the corresponding verified checkout source.
if (__name__ == "__main__" and "stock_first_direct_loader" not in sys.modules and
        os.path.abspath(__file__) == "/mnt/UDISK/stock-first-helper/scripts/stock-first-feature-service.py" and
        os.path.isfile("/mnt/UDISK/.stock-first-direct/active.json")):
    # Keep the original process argv: procd and the lifecycle manager identify
    # this exact registered supervisor command through /proc.
    launcher_path = "/mnt/UDISK/stock-first-helper/bin/stock-first-direct-launch.py"
    spec = importlib.util.spec_from_file_location("stock_first_direct_loader", launcher_path)
    launcher = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = launcher
    spec.loader.exec_module(launcher)
    sys.exit(launcher.main(["--service"] + sys.argv[1:]))

FEATURE_ID = "fluidd"
FEATURE_LABEL = "Fluidd"
FEATURE_VERSION = "1.38.1"
FEATURE_REL = "features/fluidd"
SERVER_REL = FEATURE_REL + "/server.py"
MANIFEST_REL = FEATURE_REL + "/manifest.json"
RECOVERY_SERVER_REL = "scripts/stock-first-feature-payload/fluidd-server.py"
RECOVERY_MOUNTS_REL = "scripts/stock-first-feature-payload/fluidd-mounts.py"
RUNTIME_PORT = 4408
EXPECTED_PACKAGE_SHA256 = (
    "eea2b7e95dbe4b1ddec4fc97547a36fd8aeac411070ad86f6cd77d67ddb57bc6")
LIFECYCLE_JOURNAL = ".stock-first-feature-lifecycle.json"
PROCD_JOURNAL = ".stock-first-procd-transaction.json"
CAMERA_WEBCAM_JOURNAL = ".stock-first-camera-webcam-transaction.json"
CORE_UPDATE_JOURNAL = ".stock-first-core-update-transaction.json"
INSTALL_ROOT = "/mnt/UDISK/stock-first-helper"
PROCD_INIT = "/etc/init.d/stock-first-fluidd"
PROCD_START_LINK = "/etc/rc.d/S95stock-first-fluidd"
PROCD_STOP_LINK = "/etc/rc.d/K10stock-first-fluidd"
PROCD_LINK_TARGET = "../init.d/stock-first-fluidd"
PROCD_RESOURCES = (PROCD_INIT, PROCD_START_LINK, PROCD_STOP_LINK)
FEATURE_PROFILES = {
    "octoeverywhere": {
        "label": "OctoEverywhere", "version": "1.0.0", "port": 0, "start": 100, "stop": 16,
        "package_sha256": "855ea6ff500f1b8092718e9fb566aa6c51732c499c8f124003c8c06f0753b608",
    },
    "mobileraker": {
        "label": "Mobileraker Companion", "version": "1.0.0", "port": 0, "start": 101, "stop": 17,
        "package_sha256": "fe5f9a7d4da2be37dca057f63aa4d07d4f5a96c7c9804d2f4bcbb034e6bd4383",
    },
    "github-backup": {
        "label": "GitHub Backup", "version": "1.0.0", "port": 0, "start": 99, "stop": 15,
        "package_sha256": hashlib.sha256(b"stock-first-github-backup-v1").hexdigest(),
    },
    "timelapse-standalone": {
        "label": "Timelapse", "version": "2.1.0", "port": 4411,
        "start": 98, "stop": 13,
        "package_sha256": "3894649b88998398fa66c9da1f1a522ef47435ac6a83851885fe0589d7cf6850",
    },
    "fluidd": {
        "label": "Fluidd", "version": "1.38.1", "port": 4408,
        "package_sha256": "eea2b7e95dbe4b1ddec4fc97547a36fd8aeac411070ad86f6cd77d67ddb57bc6",
    },
    "mainsail": {
        "label": "Mainsail", "version": "2.19.0", "port": 4409,
        "package_sha256": "c4d9d96f89851c6ae0709c2f20725447f3fe8c57cf193869b0083441bd93378a",
    },
    "camera": {
        "label": "Camera Support", "version": "1.9.15", "port": 4410,
        "package_sha256": "cbffe4075a004e2015fd9d7e324800ab7968b52f49e9ce803361879d5e246028",
    },
}
MOONRAKER_INFO_URL = "http://127.0.0.1:7125/server/info"
MAX_ARCHIVE_FILES = 400
MAX_UNCOMPRESSED_BYTES = 64 * 1024 * 1024
MAX_FILE_BYTES = 32 * 1024 * 1024
PROCESS_STOP_TIMEOUT = 5.0
PROCD_TERM_TIMEOUT = 10.0
HEALTH_TIMEOUT = 12.0
PROCD_HEALTH_TIMEOUT = 45.0
# Capability used only after core-update/recovery has completed its full tree
# and ownership verification, never for a user-requested health check.
SCOPED_POST_TRANSACTION_HEALTH = True
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
EXPECTED_RUNTIME_KEYS = frozenset((
    "pid", "start_ticks", "boot_id", "executable", "executable_sha256",
    "argv_sha256", "server_sha256", "package_sha256", "port"))


class FeatureError(RuntimeError):
    pass


def configure_feature(feature_id):
    """Select one exact, independently owned frontend service profile."""
    global FEATURE_ID, FEATURE_LABEL, FEATURE_VERSION, FEATURE_REL
    global SERVER_REL, MANIFEST_REL, RECOVERY_SERVER_REL, RUNTIME_PORT
    global EXPECTED_PACKAGE_SHA256, PROCD_INIT, PROCD_START_LINK
    global PROCD_STOP_LINK, PROCD_LINK_TARGET, PROCD_RESOURCES
    profile = FEATURE_PROFILES.get(feature_id)
    if profile is None:
        raise FeatureError("The requested feature service profile is not allowlisted")
    FEATURE_ID = feature_id
    FEATURE_LABEL = profile["label"]
    FEATURE_VERSION = profile["version"]
    FEATURE_REL = "features/" + feature_id
    SERVER_REL = FEATURE_REL + "/server.py"
    MANIFEST_REL = FEATURE_REL + "/manifest.json"
    RECOVERY_SERVER_REL = "scripts/stock-first-feature-payload/{}-server.py".format(feature_id)
    if feature_id == "github-backup":
        RECOVERY_SERVER_REL = "scripts/stock-first-github-backup.py"
    RUNTIME_PORT = profile["port"]
    EXPECTED_PACKAGE_SHA256 = profile["package_sha256"]
    PROCD_INIT = "/etc/init.d/stock-first-" + feature_id
    if feature_id == "fluidd":
        PROCD_START_LINK = "/etc/rc.d/S95stock-first-fluidd"
        PROCD_STOP_LINK = "/etc/rc.d/K10stock-first-fluidd"
    elif feature_id == "mainsail":
        PROCD_START_LINK = "/etc/rc.d/S96stock-first-mainsail"
        PROCD_STOP_LINK = "/etc/rc.d/K11stock-first-mainsail"
    elif feature_id in ("octoeverywhere", "mobileraker"):
        start, stop = (100, 16) if feature_id == "octoeverywhere" else (101, 17)
        PROCD_START_LINK = "/etc/rc.d/S{}stock-first-{}".format(start, feature_id)
        PROCD_STOP_LINK = "/etc/rc.d/K{}stock-first-{}".format(stop, feature_id)
    elif feature_id == "github-backup":
        PROCD_START_LINK = "/etc/rc.d/S99stock-first-github-backup"
        PROCD_STOP_LINK = "/etc/rc.d/K15stock-first-github-backup"
    elif feature_id == "timelapse-standalone":
        PROCD_START_LINK = "/etc/rc.d/S98stock-first-timelapse-standalone"
        PROCD_STOP_LINK = "/etc/rc.d/K13stock-first-timelapse-standalone"
    else:
        PROCD_START_LINK = "/etc/rc.d/S97stock-first-camera"
        PROCD_STOP_LINK = "/etc/rc.d/K12stock-first-camera"
    PROCD_LINK_TARGET = "../init.d/stock-first-" + feature_id
    PROCD_RESOURCES = (PROCD_INIT, PROCD_START_LINK, PROCD_STOP_LINK)


@contextlib.contextmanager
def feature_profile(feature_id):
    names = ("FEATURE_ID", "FEATURE_LABEL", "FEATURE_VERSION", "FEATURE_REL",
             "SERVER_REL", "MANIFEST_REL", "RECOVERY_SERVER_REL", "RUNTIME_PORT",
             "EXPECTED_PACKAGE_SHA256", "PROCD_INIT", "PROCD_START_LINK",
             "PROCD_STOP_LINK", "PROCD_LINK_TARGET", "PROCD_RESOURCES")
    previous = {name: globals()[name] for name in names}
    configure_feature(feature_id)
    try:
        yield
    finally:
        globals().update(previous)


def configure_from_service_resources(resources, bootstrap):
    paths = {item.get("path") for item in resources if isinstance(item, dict)}
    if not paths:
        # Older transaction journals predate feature IDs; only Fluidd could
        # own a procd service at that schema version.
        configure_feature("fluidd")
        return
    matches = []
    allowed_resources = getattr(bootstrap, "PROCD_FEATURE_RESOURCES", {
        "fluidd": {
            "/etc/init.d/stock-first-fluidd": ("file", 0o755, None),
            "/etc/rc.d/S95stock-first-fluidd": ("symlink", 0o777,
                                                  "../init.d/stock-first-fluidd"),
            "/etc/rc.d/K10stock-first-fluidd": ("symlink", 0o777,
                                                  "../init.d/stock-first-fluidd"),
        },
    })
    for feature_id, allowed in allowed_resources.items():
        expected = {"/etc/init.d/stock-first-" + feature_id}
        if paths == expected or paths == set(allowed):
            matches.append(feature_id)
    if len(matches) != 1:
        raise FeatureError("The registered service resources do not identify one exact feature")
    configure_feature(matches[0])


def procd_init_bytes(app_root=INSTALL_ROOT):
    """Return the exact native procd init definition for the pinned install."""
    if os.path.normpath(app_root) != INSTALL_ROOT:
        raise FeatureError("The procd definition is bound to the verified UDISK install path")
    order = FEATURE_PROFILES[FEATURE_ID].get("start", 95 if FEATURE_ID == "fluidd" else
                                             96 if FEATURE_ID == "mainsail" else 97)
    stop_order = FEATURE_PROFILES[FEATURE_ID].get("stop", 10 if FEATURE_ID == "fluidd" else
                                                  11 if FEATURE_ID == "mainsail" else 12)
    camera_route_start_guard = (
        "    [ ! -e /mnt/UDISK/.stock-first-camera-nginx-transaction.json ] || return 0\n"
        if FEATURE_ID != "camera" else "")
    camera_route_wait = (
        "while [ -e /mnt/UDISK/.stock-first-camera-nginx-transaction.json ]; do sleep 2; done; "
        if FEATURE_ID == "camera" else "")
    definition = ("#!/bin/sh /etc/rc.common\n"
            "# shellcheck disable=SC2034\n"
            "# /etc/rc.common reads these declarations dynamically.\n"
            "START={start}\nSTOP={stop}\nUSE_PROCD=1\n\n"
            "start_service() {\n"
            "    [ ! -e /mnt/UDISK/.stock-first-procd-transaction.json ] || return 0\n"
            "    [ ! -e /mnt/UDISK/.stock-first-feature-lifecycle.json ] || return 0\n"
            "{route_guard}"
            "    procd_open_instance\n"
            "    procd_set_param command /bin/sh -c '{route_wait}while [ ! -r {root}/scripts/stock-first-feature-service.py ]; do sleep 2; done; exec /usr/bin/python3 -B {root}/scripts/stock-first-feature-service.py --supervise-{feature}'\n"
            "    procd_set_param respawn 3600 5 5\n"
            "    procd_set_param term_timeout 10\n"
            "    procd_set_param stdout 1\n"
            "    procd_set_param stderr 1\n"
            "    procd_close_instance\n"
            "}\n").replace("{root}", INSTALL_ROOT).replace(
                "{feature}", FEATURE_ID).replace("{start}", str(order)).replace(
                "{stop}", str(stop_order)).replace(
                "{route_guard}", camera_route_start_guard).replace(
                "{route_wait}", camera_route_wait)
    if FEATURE_ID == "fluidd":
        definition += ("\nservice_stopped() {\n"
                       "    /usr/bin/python3 -B {root}/scripts/stock-first-feature-service.py --restore-fluidd-route\n"
                       "}\n").replace("{root}", INSTALL_ROOT)
    return definition.encode("ascii")


def procd_resource_paths(enabled):
    paths = [PROCD_INIT]
    if enabled:
        paths.extend((PROCD_START_LINK, PROCD_STOP_LINK))
    return tuple(paths)


def _wait_for_fluidd_dependencies(app_root, *, sleep_fn=time.sleep,
                                  stop_requested=None):
    """Wait for native Moonraker/nginx and the verified feature tree.

    The web server has no Moonraker process dependency: browser clients connect
    directly to native Moonraker. Its actual startup dependency is the mounted,
    integrity-checked feature tree. A missing or temporarily unavailable tree
    is retried with bounded exponential delay rather than reported as healthy.
    """
    if os.path.normpath(app_root) != INSTALL_ROOT:
        raise FeatureError("Unexpected Fluidd installation path")
    delay = 1.0
    while True:
        if stop_requested and stop_requested():
            return False
        try:
            udisk_root = os.path.dirname(app_root)
            pending = (".stock-first-feature-transaction.json",
                       ".stock-first-recovery.json",
                       LIFECYCLE_JOURNAL, PROCD_JOURNAL)
            if FEATURE_ID == "camera":
                # The exact webcam-removal journal affects only the camera
                # service. Fluidd/Mainsail serve assets independently and must
                # remain available so core recovery can complete safely.
                pending += (CAMERA_WEBCAM_JOURNAL,)
            if any(os.path.lexists(os.path.join(udisk_root, name)) for name in pending):
                raise FeatureError("A core transaction is in progress")
            bootstrap = _load_bootstrap_module(app_root)
            if (os.path.lexists(os.path.join(udisk_root, CORE_UPDATE_JOURNAL)) and
                    not _core_update_runtime_root_is_verified(bootstrap, app_root)):
                raise FeatureError("The core-update installation tree is not ready")
            registry = _read_verified_startup_registry(bootstrap, app_root)
            if FEATURE_ID == "timelapse-standalone" and registry["features"].get(
                    "camera", {}).get("transaction_state") != "active":
                raise FeatureError("Camera Support is not enabled")
            if FEATURE_ID in ("fluidd", "camera", "timelapse-standalone"):
                with urllib.request.urlopen(MOONRAKER_INFO_URL, timeout=1.0) as response:
                    payload = json.loads(response.read(1024 * 1024).decode("utf-8"))
                if response.status != 200 or not isinstance(payload.get("result"), dict):
                    raise FeatureError("Native Moonraker is not ready")
            if FEATURE_ID in ("octoeverywhere", "mobileraker") and not _companion_native_ready(
                    app_root, registry):
                raise FeatureError("Authenticated native Moonraker is not ready")
            if FEATURE_ID == "fluidd":
                with urllib.request.urlopen("http://127.0.0.1:4408/", timeout=1.0) as response:
                    if response.status != 200:
                        raise FeatureError("Native nginx listener is not ready")
            # The server or route publisher validates its distribution when it
            # actually consumes it. Do not hash it again in the wait loop.
            return registry
        except (OSError, ValueError, FeatureError, RuntimeError, KeyError):
            sleep_fn(delay)
            delay = min(delay * 2.0, 30.0)


def _core_update_runtime_root_is_verified(bootstrap, app_root):
    """Permit service startup only from an exact, intact core-update root.

    Core updates keep their durable journal through post-publication service
    checks. Blocking every supervised service on that journal creates a cycle:
    the updater waits for readiness while the supervisor waits for the updater
    to clear the journal. The journal's exact root identities and relocated
    feature-tree digest, followed by the normal scoped registry/distribution
    verification below, let services start from either verified atomic root.
    During the feature-tree relocation gap this returns False and supervision
    remains fail-closed.
    """
    udisk_root = os.path.dirname(os.path.abspath(app_root))
    path = os.path.join(udisk_root, CORE_UPDATE_JOURNAL)
    if not os.path.lexists(path):
        return True
    bootstrap.secure_file(path, exact_mode=0o600)
    journal = bootstrap.load_json_unique(path)
    if isinstance(journal, dict) and journal.get("schema") == 4:
        # A scoped update leaves feature trees in place. Permit a supervisor
        # only after the complete core and incoming registry are published.
        components = bootstrap._load_core_components()
        _path, journal, _stage, _blobs, _before, after, _old, _new, _changed = (
            components._load(bootstrap, udisk_root, app_root))
        registry_path = os.path.join(app_root, bootstrap.REGISTRY_NAME)
        bootstrap.secure_file(registry_path, 0o600)
        if bootstrap.sha256_file(registry_path) != journal["incoming_registry"]:
            return False
        components.verify_core(bootstrap, app_root, after)
        return True
    if (not isinstance(journal, dict) or set(journal) != {
            "schema", "stage", "previous", "incoming", "feature_tree"} or
            type(journal.get("schema")) is not int or journal["schema"] != 2 or
            not isinstance(journal.get("stage"), str) or
            not re.fullmatch(r"\.stock-first-update-[A-Za-z0-9_-]+",
                             journal["stage"]) or
            any(type(journal.get(key)) is not int or journal[key] <= 0
                for key in ("previous", "incoming")) or
            journal["previous"] == journal["incoming"] or
            (journal["feature_tree"] is not None and
             (not isinstance(journal["feature_tree"], str) or
              not SHA_RE.fullmatch(journal["feature_tree"])))):
        raise FeatureError("The core-update journal is invalid")
    stage = os.path.join(udisk_root, journal["stage"])
    current_inode = bootstrap._update_tree_inode(app_root)
    stage_inode = bootstrap._update_tree_inode(stage)
    if ((current_inode, stage_inode) not in (
            (journal["incoming"], journal["previous"]),
            (journal["previous"], journal["incoming"]))):
        raise FeatureError("Core-update roots do not match the durable journal")
    current_features = os.path.join(app_root, "features")
    staged_features = os.path.join(stage, "features")
    locations = (os.path.lexists(current_features), os.path.lexists(staged_features))
    if journal["feature_tree"] is None:
        return locations == (False, False)
    if locations != (True, False):
        return False
    return bootstrap._feature_tree_digest(current_features) == journal["feature_tree"]


def _load_bootstrap_module(app_root):
    return _import(os.path.join(app_root, "bin", "stock-first-bootstrap.py"),
                   "stock_first_procd_bootstrap")


def _fluidd_service_enabled(app_root=INSTALL_ROOT):
    bootstrap = _load_bootstrap_module(app_root)
    # This is an enablement decision, not a health check. The supervisor
    # verifies the affected feature before using its files.
    _path, registry = _read_registry_metadata(bootstrap, app_root)
    feature = registry["features"].get(FEATURE_ID)
    if not feature or feature.get("transaction_state") != "active":
        return False
    expected = set(procd_resource_paths(True))
    return {entry.get("path") for entry in feature.get("service_resources", [])} == expected


def run_procd_fluidd(app_root=INSTALL_ROOT, *, python="/usr/bin/python3"):
    """Entry point supervised by procd; maintain Fluidd's reversible route."""
    if not _fluidd_service_enabled(app_root):
        return 0
    registry = _wait_for_fluidd_dependencies(app_root)
    if not registry:
        return 0
    if FEATURE_ID in ("octoeverywhere", "mobileraker"):
        package = _companion_package(app_root, registry)
        state = os.path.join(os.path.dirname(app_root), "stock-first-companion-data", FEATURE_ID)
        package.private_state(state, FEATURE_ID, None)
        # _wait_for_fluidd_dependencies already verified the full affected
        # feature scope. Never inherit Python search paths.
        root = os.path.join(app_root, FEATURE_REL)
        executable = os.path.join(root, "runtime", "bin", "python3.11")
        environment = {"HOME": state, "PATH": "/usr/bin:/bin",
                       "LD_LIBRARY_PATH": os.path.join(root, "runtime", "lib"),
                       "PYTHONDONTWRITEBYTECODE": "1", "PYTHONNOUSERSITE": "1"}
        os.umask(0o077)
        # Upstream startup can print configuration. Keep it out of procd logs.
        with open(os.devnull, "wb") as null:
            os.dup2(null.fileno(), 1)
            os.dup2(null.fileno(), 2)
        os.execve(executable, [executable, "-B", "-I", os.path.join(root, "server.py"),
                              "--serve", "--feature-root", root], environment)
    if FEATURE_ID == "github-backup":
        for name in ("server.py", "settings.json", "credentials.json", "manifest.json"):
            _feature_owned_source(registry, app_root, FEATURE_ID, FEATURE_REL + "/" + name)
        executable = os.path.realpath(python)
        os.execv(executable, [executable, "-B", os.path.join(app_root, SERVER_REL),
                             "--serve", "--feature-root", os.path.join(app_root, FEATURE_REL)])
    if FEATURE_ID == "fluidd":
        bootstrap = _load_bootstrap_module(app_root)
        feature = registry["features"].get("fluidd", {})
        if "presentation" not in feature:
            raise FeatureError("Full Fluidd requires a verified native-nginx presentation record")
        # A core transaction may have already verified and prepared the exact
        # registered route before starting this supervisor. Avoid re-reading
        # and re-publishing the full Fluidd distribution when that route is
        # already healthy; normal boot still activates it when the mount is
        # absent or invalid.
        if not _fluidd_route_is_healthy(
                app_root, bootstrap, registry, verify_content=False):
            _activate_fluidd_route(app_root, registry, feature["presentation"])
        while True:
            time.sleep(2.0)
            if not _fluidd_route_is_healthy(
                    app_root, bootstrap, registry, verify_content=False):
                _activate_fluidd_route(app_root, registry, feature["presentation"])
        return 0
    if FEATURE_ID == "timelapse-standalone":
        for name in ("server.py", "component.py", "manifest.json"):
            _feature_owned_source(registry, app_root, FEATURE_ID, FEATURE_REL + "/" + name)
    server = os.path.join(app_root, SERVER_REL)
    executable = os.path.realpath(python)
    argv = [executable, "-B", server, "--feature-root",
            os.path.join(app_root, FEATURE_REL), "--host", "0.0.0.0",
            "--port", str(RUNTIME_PORT)]
    os.execv(executable, argv)
    return 127


def _load_fluidd_mounts(app_root, registry=None, *, verify_content=True):
    bootstrap = _load_bootstrap_module(app_root)
    if registry is None:
        reader = _read_registry if verify_content else _read_registry_metadata
        _path, registry = reader(bootstrap, app_root)
    path = _core_owned_source(
        registry, app_root, RECOVERY_MOUNTS_REL, verify_content=verify_content)
    return _import(path, "stock_first_{}_mounts".format(FEATURE_ID))


def _fluidd_route_is_healthy(app_root, bootstrap, registry, *,
                             verify_content=True):
    feature = registry.get("features", {}).get("fluidd", {})
    presentation = feature.get("presentation")
    if feature.get("transaction_state") != "active" or not presentation:
        return False
    try:
        mounts = _load_fluidd_mounts(
            app_root, registry, verify_content=verify_content)
        if not mounts.fluidd_mount_active(
                presentation["native_view"], presentation["public_source"],
                presentation["target"],
                expected_native_digest=(presentation["native_tree_sha256"]
                                        if verify_content else None),
                expected_full_digest=(presentation["public_tree_sha256"]
                                      if verify_content else None)):
            return False
        matches = _find_fluidd_route_supervisors(
            app_root, verify_executable_content=False)
        if len(matches) != 1:
            return False
        with urllib.request.urlopen("http://127.0.0.1:4408/", timeout=1.0) as response:
            return response.status == 200 and "text/html" in response.headers.get(
                "Content-Type", "").lower()
    except (OSError, ValueError, RuntimeError, KeyError, FeatureError):
        return False


def ensure_registered_fluidd_route(app_root, registry):
    """Publish the registered Fluidd route during a verified core transaction.

    The procd supervisor deliberately waits while a core-update journal exists.
    The transaction owner can still prepare the exact registered route after
    verifying the published tree, then check the supervisor and route together.
    This avoids making the supervisor bypass the journal safety gate.
    """
    feature = registry.get("features", {}).get("fluidd", {})
    presentation = feature.get("presentation")
    if feature.get("transaction_state") != "active" or not presentation:
        raise FeatureError("Full Fluidd has no active, registered presentation")
    mounts = _load_fluidd_mounts(app_root, registry, verify_content=False)
    if not mounts.fluidd_mount_active(
            presentation["native_view"], presentation["public_source"],
            presentation["target"], expected_native_digest=None,
            expected_full_digest=None):
        _activate_fluidd_route(app_root, registry, presentation)
    if not mounts.fluidd_mount_active(
            presentation["native_view"], presentation["public_source"],
            presentation["target"], expected_native_digest=None,
            expected_full_digest=None):
        raise FeatureError("The registered Full Fluidd route did not activate")
    return True


def _find_fluidd_route_supervisors(app_root, proc_root="/proc", *,
                                   verify_executable_content=True):
    expected = ["/usr/bin/python3", "-B",
                os.path.join(app_root, "scripts", "stock-first-feature-service.py"),
                "--supervise-fluidd"]
    results = []
    for pid_text in os.listdir(proc_root):
        if not pid_text.isdigit():
            continue
        try:
            pid = int(pid_text, 10)
            argv = _proc_argv(pid, proc_root)
            if argv != expected:
                continue
            record = _proc_record(
                pid, proc_root, verify_executable_content=verify_executable_content,
                argv=argv)
        except FeatureError:
            continue
        if (record["uid"] != 0 or
                record["executable"] != os.path.realpath("/usr/bin/python3")):
            raise FeatureError("A Fluidd route supervisor has an unexpected identity")
        results.append(record)
    return results


def _activate_fluidd_route(app_root, registry, presentation):
    feature = registry.get("features", {}).get("fluidd", {})
    if (feature.get("transaction_state") != "active" or
            feature.get("presentation") != presentation):
        raise FeatureError("Fluidd route ownership is not active in the verified registry")
    server_source = _feature_owned_source(registry, app_root, "fluidd", SERVER_REL)
    server = _import(server_source, "stock_first_fluidd_route_server")
    root, manifest, indexed_files = server.load_distribution(
        os.path.join(app_root, FEATURE_REL))
    assets = {}
    for relative, path in indexed_files.items():
        with open(path, "rb") as stream:
            assets[relative] = stream.read(MAX_FILE_BYTES + 1)
        if len(assets[relative]) > MAX_FILE_BYTES:
            raise FeatureError("A Fluidd asset exceeds its verified size limit")
    mounts = _load_fluidd_mounts(app_root, registry)
    bridge_path = server.AUTH_BRIDGE_PATH.lstrip("/")
    additional_files = {
        server.DASHBOARD_CAMERA_PATH.lstrip("/"):
            server.DASHBOARD_CAMERA_JS.encode("utf-8"),
    }
    digest = mounts.publish_public_tree(
        assets, presentation["public_source"], bridge_path,
        server.AUTH_BRIDGE_JS.encode("utf-8"),
        expected_digest=presentation["public_tree_sha256"], uid=0, gid=0,
        additional_files=additional_files)
    if digest != presentation["public_tree_sha256"]:
        raise FeatureError("The staged public Fluidd tree differs from its manifest")
    mounts.activate_fluidd(
        presentation["native_root"], presentation["native_view"],
        presentation["public_source"], presentation["target"],
        presentation["native_tree_sha256"], presentation["public_tree_sha256"])


def _feature_owned_source(registry, app_root, feature_id, relative):
    """Return one exact, registry-verified source owned by an installed feature."""
    feature = registry.get("features", {}).get(feature_id)
    entries = ([item for item in feature.get("owned_paths", ())
                if isinstance(item, dict) and item.get("path") == relative]
               if isinstance(feature, dict) else [])
    if len(entries) != 1:
        raise FeatureError("The registered {} source is unavailable".format(feature_id))
    entry = entries[0]
    path = os.path.join(app_root, *relative.split("/"))
    try:
        info = os.lstat(path)
    except OSError as error:
        raise FeatureError("The registered {} source is unavailable".format(feature_id)) from error
    if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or
            info.st_uid != entry.get("uid") or info.st_gid != entry.get("gid") or
            stat.S_IMODE(info.st_mode) != entry.get("mode") or
            sha256_file(path) != entry.get("sha256")):
        raise FeatureError("The registered {} source failed ownership verification".format(
            feature_id))
    return path


def restore_registered_fluidd_route(app_root=INSTALL_ROOT, *, registry=None,
                                    recovery_helper=None):
    """Restore native Fluidd, unmounting only the registry-pinned route."""
    bootstrap = _load_bootstrap_module(app_root)
    if registry is None:
        _path, registry = _read_registry(bootstrap, app_root)
    feature = registry.get("features", {}).get("fluidd", {})
    presentation = feature.get("presentation")
    if not presentation:
        return False
    mounts = recovery_helper or _load_fluidd_mounts(app_root, registry)
    restored = mounts.restore_fluidd(
        presentation["native_root"], presentation["native_view"],
        presentation["public_source"], presentation["target"],
        presentation["native_tree_sha256"], presentation["public_tree_sha256"])
    mounts.remove_public_tree(presentation["public_source"],
                              presentation["public_tree_sha256"])
    if (mounts.mount_targets(mounts._read_mountinfo(), presentation["native_view"]) or
            mounts.mount_targets(mounts._read_mountinfo(), presentation["target"]) or
            mounts.tree_digest(presentation["native_root"]) !=
            presentation["native_tree_sha256"] or
            os.path.lexists(presentation["public_source"])):
        raise FeatureError("Native Fluidd was not fully restored and verified")
    return restored


def restore_camera_route(app_root=INSTALL_ROOT, feature=None):
    """Restore only the exact camera-owned native nginx route receipt."""
    app_root = os.path.abspath(app_root)
    bootstrap = _load_bootstrap_module(app_root)
    _path, registry = _read_registry(bootstrap, app_root)
    camera = registry["features"].get("camera")
    if feature is not None and camera != feature:
        raise FeatureError("Camera route recovery feature differs from the verified registry")
    route = camera.get("nginx_route") if isinstance(camera, dict) else None
    if not isinstance(route, dict):
        raise FeatureError("Camera route recovery receipt is unavailable")
    source = _core_owned_source(
        registry, app_root,
        "scripts/stock-first-feature-payload/camera-nginx-routes.py")
    module = _import(source, "stock_first_camera_route_recovery")
    return module.disable_route(route)


def registered_camera_route_state(app_root=INSTALL_ROOT, registry=None):
    """Return the verified route state without changing the native config."""
    bootstrap = _load_bootstrap_module(app_root)
    if registry is None:
        _path, registry = _read_registry(bootstrap, app_root)
    camera = registry["features"].get("camera")
    route = camera.get("nginx_route") if isinstance(camera, dict) else None
    if route is None:
        return "unregistered"
    source = _core_owned_source(
        registry, app_root,
        "scripts/stock-first-feature-payload/camera-nginx-routes.py")
    module = _import(source, "stock_first_camera_route_state")
    _current, state = module._validate_live(module.NGINX_CONFIG_PATH, route)
    return state


def restore_camera_route_timestamps(app_root=INSTALL_ROOT, feature=None):
    """Restore captured timestamps after stock verification read the native file."""
    app_root = os.path.abspath(app_root)
    bootstrap = _load_bootstrap_module(app_root)
    _path, registry = _read_registry(bootstrap, app_root)
    camera = registry["features"].get("camera")
    if feature is not None and camera != feature:
        raise FeatureError("Camera route timestamp receipt differs from the verified registry")
    route = camera.get("nginx_route") if isinstance(camera, dict) else None
    if not isinstance(route, dict):
        raise FeatureError("Camera route timestamp receipt is unavailable")
    source = _core_owned_source(
        registry, app_root,
        "scripts/stock-first-feature-payload/camera-nginx-routes.py")
    module = _import(source, "stock_first_camera_route_timestamps")
    return module.restore_original_timestamps(route)


def sha256_bytes(value):
    return hashlib.sha256(value).hexdigest()


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        while True:
            data = stream.read(1024 * 1024)
            if not data:
                break
            digest.update(data)
    return digest.hexdigest()


def read_file(path):
    with open(path, "rb") as stream:
        return stream.read()


def _import(path, name):
    direct = sys.modules.get("stock_first_direct_loader")
    if direct:
        module = direct.load(path, name)
        if module is not None:
            return module
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise FeatureError("The feature lifecycle support is unavailable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _safe_zip_name(name):
    if (not isinstance(name, str) or not name or name.startswith("/") or
            "\\" in name or "\x00" in name):
        return False
    parts = name.rstrip("/").split("/")
    return (bool(parts) and all(part not in ("", ".", "..") for part in parts) and
            not (len(parts[0]) >= 2 and parts[0][1] == ":"))


def prepare_fluidd_files(archive_path, expected_sha256=None,
                         server_source=None):
    """Return exact frontend package bytes without altering the release ZIP."""
    expected_sha256 = expected_sha256 or EXPECTED_PACKAGE_SHA256
    if not SHA_RE.fullmatch(expected_sha256):
        raise FeatureError("The expected Fluidd package digest is invalid")
    if sha256_file(archive_path) != expected_sha256:
        raise FeatureError("The Fluidd package digest does not match the official release")
    server_source = server_source or os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        *FEATURE_REL.split("/"), "server.py")
    with open(server_source, "rb") as stream:
        server_bytes = stream.read(MAX_FILE_BYTES + 1)
    if len(server_bytes) > MAX_FILE_BYTES:
        raise FeatureError("The Fluidd server component exceeds its size limit")

    package_files = {}
    names = set()
    total = 0
    try:
        with zipfile.ZipFile(archive_path, "r") as bundle:
            entries = bundle.infolist()
            if not 0 < len(entries) <= MAX_ARCHIVE_FILES:
                raise FeatureError("The Fluidd archive entry count is invalid")
            for entry in entries:
                name = entry.filename.rstrip("/")
                if not _safe_zip_name(name):
                    raise FeatureError("The Fluidd archive contains an unsafe path")
                if name in names:
                    raise FeatureError("The Fluidd archive contains duplicate paths")
                names.add(name)
                file_type = (entry.external_attr >> 16) & 0o170000
                if entry.is_dir():
                    if file_type not in (0, stat.S_IFDIR):
                        raise FeatureError("The Fluidd archive contains an unsafe directory")
                    continue
                if file_type not in (0, stat.S_IFREG):
                    raise FeatureError("The Fluidd archive contains a non-regular file")
                if entry.file_size > MAX_FILE_BYTES:
                    raise FeatureError("A Fluidd archive file exceeds its size limit")
                total += entry.file_size
                if total > MAX_UNCOMPRESSED_BYTES:
                    raise FeatureError("The Fluidd archive exceeds its total size limit")
                data = bundle.read(entry)
                if len(data) != entry.file_size:
                    raise FeatureError("A Fluidd archive file failed its size check")
                relative = "www/" + name
                package_files[relative] = data
    except (OSError, zipfile.BadZipFile, RuntimeError) as error:
        if isinstance(error, FeatureError):
            raise
        raise FeatureError("The Fluidd archive could not be verified") from error

    if "www/index.html" not in package_files:
        raise FeatureError("The Fluidd archive does not contain index.html")
    manifest = {
        "schema": 1,
        "version": FEATURE_VERSION,
        "package_sha256": expected_sha256,
        "files": {name[4:]: sha256_bytes(data)
                  for name, data in sorted(package_files.items())},
    }
    manifest_bytes = (json.dumps(manifest, sort_keys=True, separators=(",", ":")) + "\n").encode("ascii")
    all_files = {
        SERVER_REL: server_bytes,
        MANIFEST_REL: manifest_bytes,
    }
    all_files.update({FEATURE_REL + "/" + name: data
                      for name, data in package_files.items()})
    return {
        path: (data, sha256_bytes(data), 0o600)
        for path, data in all_files.items()
    }


def prepare_camera_files(binary_path, printer_host, *, expected_sha256=None,
                         source_root=None, source_files=None, owner_id=None):
    """Prepare the pinned camera gateway and fixed-source ARM relay package."""
    expected_sha256 = expected_sha256 or FEATURE_PROFILES["camera"]["package_sha256"]
    if expected_sha256 != FEATURE_PROFILES["camera"]["package_sha256"]:
        raise FeatureError("Only the pinned official go2rtc ARM release is accepted")
    if not os.path.isfile(binary_path) or os.path.islink(binary_path):
        raise FeatureError("The staged official go2rtc ARM binary is unavailable")
    binary_size = os.stat(binary_path, follow_symlinks=False).st_size
    if not 1024 <= binary_size <= MAX_FILE_BYTES:
        raise FeatureError("The official go2rtc binary size is outside its safe limit")
    if sha256_file(binary_path) != expected_sha256:
        raise FeatureError("The staged go2rtc binary digest does not match the official pin")
    binary = read_file(binary_path)
    if (len(binary) < 20 or binary[:4] != b"\x7fELF" or binary[4] != 1 or
            binary[5] != 1 or int.from_bytes(binary[18:20], "little") != 40):
        raise FeatureError("The staged go2rtc release is not a little-endian ELF32 ARM binary")
    if (not isinstance(printer_host, str) or not re.fullmatch(
            r"[A-Za-z0-9.-]{1,253}", printer_host) or printer_host.startswith(".") or
            printer_host.endswith(".") or ".." in printer_host):
        raise FeatureError("The camera host is invalid")
    owner_id = owner_id or str(uuid.uuid4())
    if not re.fullmatch(
            r"[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}",
            owner_id):
        raise FeatureError("Camera ownership identity is invalid")
    source_root = source_root or os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "features", "camera")
    source_files = source_files or {}
    files = {}
    for name in ("gateway.py", "server.py", "viewer.html", "viewer.css", "viewer.js"):
        if name in source_files:
            data = source_files[name]
            if not isinstance(data, bytes):
                raise FeatureError("A retained camera component is not a byte string")
        else:
            path = os.path.join(source_root, name)
            if not os.path.isfile(path) or os.path.islink(path):
                raise FeatureError("A required camera source component is unavailable")
            data = read_file(path)
        if len(data) > MAX_FILE_BYTES:
            raise FeatureError("A camera source component exceeds its size limit")
        files[name] = data
    files["camera.json"] = (json.dumps(
        {"schema": 1, "owner_id": owner_id,
         "printer_host": printer_host.lower()},
        sort_keys=True, separators=(",", ":")) + "\n").encode("ascii")
    files["go2rtc.yaml"] = ("api:\n"
        "  listen: 127.0.0.1:1984\n"
        "  allow_paths:\n"
        "    - /api/ws\n"
        "    - /api/webrtc\n"
        "    - /api/frame.jpeg\n"
        "app:\n"
        "  modules:\n"
        "    - api\n"
        "    - mjpeg\n"
        "    - ws\n"
        "    - webrtc\n"
        "webrtc:\n"
        "  listen: :8555\n"
        "streams:\n"
        "  k2plus: \"webrtc:http://127.0.0.1:8000/call/webrtc_local#format=creality\"\n"
        ).encode("ascii")
    files["go2rtc_linux_arm"] = binary
    manifest = {
        "schema": 1, "version": FEATURE_PROFILES["camera"]["version"],
        "package_sha256": expected_sha256, "binary_sha256": expected_sha256,
        "files": {name: sha256_bytes(data) for name, data in sorted(files.items())},
    }
    files["manifest.json"] = (json.dumps(
        manifest, sort_keys=True, separators=(",", ":")) + "\n").encode("ascii")
    return {
        FEATURE_REL + "/" + name: (data, sha256_bytes(data),
                                    0o700 if name == "go2rtc_linux_arm" else 0o600)
        for name, data in files.items()
    }


def fluidd_presentation_metadata(files, app_root, *, system_root="/",
                                 mounts_module=None, server_source=None,
                                 validated_registry=None,
                                 verified_mount_identity=None):
    """Bind a Fluidd package to the verified native ROM/reference and route."""
    if FEATURE_ID != "fluidd":
        raise FeatureError("Only the Full Fluidd profile owns the native route")
    bootstrap = _load_bootstrap_module(app_root)
    if validated_registry is None:
        if verified_mount_identity is not None:
            raise FeatureError("A mount identity requires a verified ownership snapshot")
        _registry_path, registry = _read_registry(bootstrap, app_root)
    else:
        # Core update may pass the registry it fully verified under its
        # operation lock, after checking the unchanged installation-tree and
        # mount identities. Revalidate its structure here, while avoiding a
        # second content hash of every unrelated core and feature file.
        if (not isinstance(verified_mount_identity, dict) or
                bootstrap._update_mount_identity(os.path.dirname(
                    os.path.abspath(app_root))) != verified_mount_identity):
            raise FeatureError("The verified Fluidd presentation mount changed")
        bootstrap.validate_registry_data(
            validated_registry, app_root, verify_files=False)
        registry = validated_registry
    core_entry = registry["features"].get("stock-first-core", {})
    if core_entry.get("transaction_state") != "committed":
        raise FeatureError("The installed core and approved reference are unavailable")

    reference_source = _core_owned_source(
        registry, app_root, "scripts/stock-first-reference.py")
    reference = _import(reference_source, "stock_first_fluidd_presentation_reference")
    udisk_root = os.path.dirname(os.path.abspath(app_root))
    library = os.path.join(udisk_root, "stock-reference")
    history = reference.validate_history(library)
    if not history:
        raise FeatureError("The device-specific stock reference history is unavailable")
    identity = history[-1].get("firmware_identity_sha256")
    if not SHA_RE.fullmatch(str(identity)):
        raise FeatureError("The latest stock reference identity is invalid")
    reference_root = os.path.join(library, identity)
    # This is an ordinary component-presentation operation. The transaction's
    # incoming stock check and retained recovery verification establish the
    # approved content; bind the route to the immutable manifest identity here
    # without rehashing the complete device reference tree.
    validate_manifest = getattr(reference, "validate_reference_manifest", None)
    if not callable(validate_manifest):
        raise FeatureError("Lightweight approved-reference validation is unavailable")
    manifest = validate_manifest(reference_root)
    if manifest.get("firmware_identity_sha256") != identity:
        raise FeatureError("The approved native reference identity does not match history")
    approved = bootstrap.load_approved_identity(app_root)
    recorded_firmware_identity = manifest.get("firmware_identity", {})
    if (not isinstance(recorded_firmware_identity, dict) or
            recorded_firmware_identity.get("build_fingerprint") !=
            approved.get("build_fingerprint")):
        raise FeatureError("The device reference differs from the installed approved baseline")

    mounts = mounts_module or _load_fluidd_mounts(app_root, registry)
    native_root = os.path.join(system_root, "usr", "share", "fluidd")
    rom_root = os.path.join(system_root, "rom", "usr", "share", "fluidd")
    reference_native = os.path.join(reference_root, "original-rom", "usr", "share", "fluidd")
    native_digest = mounts.tree_digest(reference_native)
    _verify_fluidd_native_reference(
        mounts, registry, native_root, rom_root, native_digest)

    prefix = "features/fluidd/www/"
    assets = {}
    for path, (data, digest, _mode) in files.items():
        if path.startswith(prefix):
            relative = path[len(prefix):]
            if sha256_bytes(data) != digest or not relative:
                raise FeatureError("A staged official Fluidd asset failed its digest check")
            assets[relative] = data
    if not assets or "index.html" not in assets:
        raise FeatureError("The staged official Fluidd assets are incomplete")
    # A migrated/installed Fluidd presentation must be derived from the exact
    # server bridge owned by that Fluidd package. The core recovery bridge may
    # be newer and therefore produce a different public-tree digest.
    server_path = (server_source or
                   _core_owned_source(registry, app_root, RECOVERY_SERVER_REL))
    server = _import(server_path, "stock_first_fluidd_presentation_server")
    package_manifest = json.loads(files[MANIFEST_REL][0].decode("ascii"))
    package_sha = package_manifest.get("package_sha256")
    if not SHA_RE.fullmatch(str(package_sha)):
        raise FeatureError("The official Fluidd package identity is invalid")
    public_source = mounts.public_tree_path(package_sha)
    additional_files = {
        server.DASHBOARD_CAMERA_PATH.lstrip("/"):
            server.DASHBOARD_CAMERA_JS.encode("utf-8"),
    }
    public_digest = mounts.public_tree_digest(
        assets, server.AUTH_BRIDGE_PATH.lstrip("/"),
        server.AUTH_BRIDGE_JS.encode("utf-8"), uid=0, gid=0,
        additional_files=additional_files)
    return {"presentation": {
        "schema": 1,
        "native_root": "/usr/share/fluidd",
        "native_view": "/mnt/UDISK/.stock-first-fluidd-native-view",
        "target": "/usr/share/fluidd",
        "public_source": public_source,
        "native_tree_sha256": native_digest,
        "public_tree_sha256": public_digest,
        "package_sha256": package_sha,
        "reference_identity_sha256": identity,
        "reference_manifest_sha256": manifest["manifest_sha256"],
    }}


def _verify_fluidd_native_reference(mounts, registry, native_root, rom_root,
                                    reference_digest):
    """Verify native Fluidd without hashing the active Full Fluidd overlay."""
    if mounts.tree_digest(rom_root) != reference_digest:
        raise FeatureError("ROM native Fluidd differs from the approved reference")

    presentation = registry.get("features", {}).get("fluidd", {}).get("presentation")
    if not isinstance(presentation, dict):
        if mounts.tree_digest(native_root) != reference_digest:
            raise FeatureError("Active native Fluidd differs from the approved reference")
        return

    native_view = "/mnt/UDISK/.stock-first-fluidd-native-view"
    target = "/usr/share/fluidd"
    if (presentation.get("native_root") != target or
            presentation.get("native_view") != native_view or
            presentation.get("target") != target or
            presentation.get("native_tree_sha256") != reference_digest):
        raise FeatureError("The registered Fluidd native view does not match the approved reference")

    mountinfo = mounts._read_mountinfo()
    view_records = mounts.mount_targets(mountinfo, native_view)
    target_records = mounts.mount_targets(mountinfo, target)
    if bool(view_records) != bool(target_records):
        raise FeatureError("The registered Fluidd presentation has an incomplete mount pair")
    if not view_records:
        if mounts.tree_digest(native_root) != reference_digest:
            raise FeatureError("Active native Fluidd differs from the approved reference")
        return
    if not mounts.fluidd_mount_active(
            native_view, presentation.get("public_source"), target,
            expected_native_digest=reference_digest,
            expected_full_digest=presentation.get("public_tree_sha256")):
        raise FeatureError("The registered Full Fluidd presentation is not verified")


def _read_registry(bootstrap, app_root):
    path = os.path.join(app_root, bootstrap.REGISTRY_NAME)
    registry = bootstrap.validate_registry(path, app_root)
    bootstrap.validate_install_layout(app_root, registry)
    return path, registry


def _read_registry_metadata(bootstrap, app_root):
    """Read menu/lifecycle metadata without hashing unrelated feature files."""
    if not isinstance(bootstrap, types.ModuleType):
        return _read_registry(bootstrap, app_root)
    path = os.path.join(app_root, bootstrap.REGISTRY_NAME)
    bootstrap.secure_directory(app_root, exact_mode=0o700)
    bootstrap.secure_file(path)
    registry = bootstrap.load_json_unique(path)
    bootstrap.validate_registry_data(registry, app_root, verify_files=False)
    return path, registry


def _startup_evidence_path(feature_id):
    return "/tmp/.stock-first-{}-startup-evidence.json".format(feature_id)


def _startup_owner_identity(pid):
    with open("/proc/{}/stat".format(pid), encoding="ascii") as stream:
        ticks = _proc_start_ticks(stream.read(8192))
    with open("/proc/sys/kernel/random/boot_id", encoding="ascii") as stream:
        boot = stream.read(128).strip()
    return {"pid": pid, "start_ticks": ticks, "boot_id": boot}


def _publish_startup_evidence(core, feature_id, registry, evidence):
    """Offer verified file identities only while the activation lock is held."""
    if feature_id not in ("octoeverywhere", "mobileraker") or not evidence:
        return None
    path = _startup_evidence_path(feature_id)
    data = {"schema": 1, "feature": feature_id, "owner": _startup_owner_identity(os.getpid()),
            "registry_sha256": core.registry_digest(registry),
            "mount": evidence["mount"], "stamps": evidence["stamps"]}
    encoded = core.canonical(data)
    if len(encoded) > 16 * 1024 * 1024 or os.path.lexists(path):
        return None  # An existing artifact is never overwritten; startup fully verifies.
    try:
        core.write_exclusive(path, encoded, 0o600)
    except FileExistsError:
        return None
    info = os.lstat(path)
    return path, info.st_dev, info.st_ino


def _remove_startup_evidence(ticket):
    if ticket is None:
        return
    path, device, inode = ticket
    try:
        info = os.lstat(path)
        if (stat.S_ISREG(info.st_mode) and info.st_uid == 0 and info.st_gid == 0 and
                info.st_nlink == 1 and (info.st_dev, info.st_ino) == (device, inode)):
            os.unlink(path)
    except FileNotFoundError:
        pass


def _startup_evidence(core, app_root, registry):
    """Validate a live activation's handoff, or require the normal full check."""
    import fcntl
    if FEATURE_ID not in ("octoeverywhere", "mobileraker"):
        return None
    path = _startup_evidence_path(FEATURE_ID)
    try:
        core.secure_file(path, 0o600)
        with open(path, "rb") as stream:
            raw = stream.read(16 * 1024 * 1024 + 1)
        if len(raw) > 16 * 1024 * 1024:
            return None
        ticket = json.loads(raw)
        if (not isinstance(ticket, dict) or set(ticket) != {
                "schema", "feature", "owner", "registry_sha256", "mount", "stamps"} or
                ticket["schema"] != 1 or ticket["feature"] != FEATURE_ID or
                not isinstance(ticket["owner"], dict) or
                type(ticket["owner"].get("pid")) is not int or ticket["owner"]["pid"] <= 1 or
                _startup_owner_identity(ticket["owner"]["pid"]) != ticket["owner"] or
                ticket["registry_sha256"] != core.registry_digest(registry) or
                ticket["mount"] != core._update_mount_identity(os.path.dirname(app_root)) or
                not isinstance(ticket["stamps"], dict)):
            return None
        lock = os.path.join(os.path.dirname(app_root), ".stock-first-helper.lock")
        core.secure_file(lock, 0o600)
        fd = os.open(lock, os.O_RDONLY | os.O_NOFOLLOW)
        try:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                pass  # The activation still holds the operation lock.
            else:
                fcntl.flock(fd, fcntl.LOCK_UN)
                return None
        finally:
            os.close(fd)
        stamps = {}
        for name, value in ticket["stamps"].items():
            if (not isinstance(name, str) or not name.startswith("features/" + FEATURE_ID + "/") or
                    not isinstance(value, list) or len(value) != 9 or
                    any(type(part) is not int for part in value)):
                return None
            stamps[name] = tuple(value)
        return stamps, ticket["owner"]
    except (OSError, ValueError, TypeError, RuntimeError, KeyError):
        return None


def _read_verified_startup_registry(bootstrap, app_root):
    """Verify only this feature and its recovery support before service use."""
    _path, registry = _read_registry_metadata(bootstrap, app_root)
    feature = registry["features"].get(FEATURE_ID)
    if not isinstance(feature, dict) or feature.get("transaction_state") != "active":
        raise FeatureError("The requested feature is not enabled")
    recovery_path = _core_owned_source(
        registry, app_root, "scripts/stock-first-recovery.py")
    recovery = _import(recovery_path, "stock_first_{}_startup_recovery".format(FEATURE_ID))
    manager = recovery.RecoveryManager(app_root, None, bootstrap_module=bootstrap)
    evidence = _startup_evidence(bootstrap, app_root, registry)
    if evidence is not None:
        stamps, owner = evidence
        manager._verify_feature_scope(FEATURE_ID, verify_content=False,
                                      validated_registry=registry, verified_file_stamps=stamps)
        if _startup_owner_identity(owner["pid"]) != owner:
            raise FeatureError("The activation ended during startup verification.")
    else:
        _verify_feature_scope(manager, FEATURE_ID, validated_registry=registry)
    return registry


def _verify_feature_scope(recovery_manager, feature_id, *,
                          verify_content=True, verify_recovery_support=True,
                          validated_registry=None):
    core = recovery_manager.bootstrap
    if not isinstance(core, types.ModuleType):
        return
    verifier = getattr(recovery_manager, "_verify_feature_scope", None)
    if not callable(verifier):
        raise FeatureError("Operation-specific ownership verification is unavailable")
    return verifier(feature_id, verify_recovery_support=verify_recovery_support,
                    verify_content=verify_content,
                    validated_registry=validated_registry)


def _core_owned_source(registry, app_root, relative, *, verify_content=True):
    parts = relative.split("/") if isinstance(relative, str) else []
    if (not parts or relative.startswith("/") or "\\" in relative or
            any(part in ("", ".", "..") for part in parts)):
        raise FeatureError("The retained core component path is unsafe")
    direct = sys.modules.get("stock_first_direct_loader")
    if direct and app_root == direct.APP:
        path = direct.core_path(relative)
        if path:
            return path
    core = registry.get("features", {}).get("stock-first-core")
    record = (next((item for item in core.get("owned_paths", ())
                   if item.get("path") == relative), None)
              if isinstance(core, dict) else None)
    if record is None:
        raise FeatureError("The retained component source is not core-owned")
    root = os.path.abspath(app_root)
    path = root
    try:
        for index, part in enumerate(parts):
            path = os.path.join(path, part)
            component = os.lstat(path)
            if stat.S_ISLNK(component.st_mode):
                raise FeatureError("The retained core component path contains a symlink")
            if index < len(parts) - 1 and not stat.S_ISDIR(component.st_mode):
                raise FeatureError("The retained core component parent is not a directory")
        if not stat.S_ISREG(component.st_mode):
            raise FeatureError("The retained core component is not a regular file")
    except OSError as error:
        raise FeatureError("The retained core component is unavailable") from error
    # Verify the exact core component being consumed; unrelated core and
    # add-on payloads are outside this operation's integrity scope.
    try:
        info = os.lstat(path)
        metadata_matches = (
            stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and
            info.st_uid == record.get("uid") and info.st_gid == record.get("gid") and
            stat.S_IMODE(info.st_mode) == record.get("mode"))
        content_matches = (not verify_content or
                           sha256_file(path) == record.get("sha256"))
        if not metadata_matches or not content_matches:
            raise FeatureError("The retained core component differs from its ownership record")
    except OSError as error:
        raise FeatureError("The retained core component could not be verified") from error
    return path


def _feature_release_source(registry, app_root, component, relative):
    """Use independently installed release code only for feature publication.

    Recovery and native route helpers continue using _core_owned_source.
    """
    direct = sys.modules.get("stock_first_direct_loader")
    if direct and app_root == direct.APP:
        path = direct.component_path("timelapse" if component == "timelapse-standalone" else component,
                                     relative)
        if path:
            return path
    if "module-" + component not in registry.get("features", {}):
        return _core_owned_source(registry, app_root, relative)
    core = _load_bootstrap_module(app_root)
    library = _import(_core_owned_source(registry, app_root, "scripts/stock-first-modular.py"),
                      "stock_first_modular")
    return (library.resolve(app_root, core, registry, component, relative) or
            _core_owned_source(registry, app_root, relative))


def _write_lifecycle_journal(bootstrap, udisk_root, data):
    path = os.path.join(udisk_root, LIFECYCLE_JOURNAL)
    if os.path.lexists(path):
        raise FeatureError("A feature lifecycle recovery is already pending")
    bootstrap.write_exclusive(path, bootstrap.canonical(data), 0o600)
    bootstrap._sync_directory(udisk_root)
    return path


def _replace_registry(bootstrap, registry_path, app_root, registry):
    digest = bootstrap.registry_digest(registry)
    bootstrap.atomic_registry_update(registry_path, app_root, registry, digest)


def update_camera_record_enabled(app_root, enabled):
    """Map feature visibility to supported native webcam API operations.

    Creality Moonraker has no webcam ``enabled`` field. A disabled camera
    feature therefore removes its exact owned row; enabling it creates the row.
    """
    if type(enabled) is not bool:
        raise FeatureError("Camera enabled state is invalid")
    return _camera_webcam_transaction(
        app_root, "ensure" if enabled else "remove",
        enabled=enabled, create_if_missing=enabled)


def _camera_webcam_transaction(app_root, operation, *, enabled=False,
                               create_if_missing=True,
                               fault_hook=None):
    with feature_profile("camera"):
        return _camera_webcam_transaction_profile(
            app_root, operation, enabled=enabled,
            create_if_missing=create_if_missing, fault_hook=fault_hook)


def _read_camera_identity(bootstrap, app_root, registry):
    """Read the exact registered camera identity without scanning other features."""
    relative = FEATURE_REL + "/camera.json"
    feature = registry.get("features", {}).get("camera", {})
    entry = next((item for item in feature.get("owned_paths", [])
                  if item.get("path") == relative), None)
    if not isinstance(entry, dict):
        raise FeatureError("The camera identity is not registered")
    bootstrap.reject_symlink_components(os.path.join(app_root, relative))
    bootstrap._registry_entry_metadata(app_root, relative)
    if bootstrap._registry_entry(app_root, relative) != entry:
        raise FeatureError("The camera identity differs from its ownership record")
    try:
        value = json.loads(read_file(os.path.join(app_root, relative)).decode("ascii"))
    except (OSError, UnicodeError, ValueError) as error:
        raise FeatureError("The installed camera identity is unavailable") from error
    if (not isinstance(value, dict) or set(value) != {"schema", "owner_id", "printer_host"} or
            type(value.get("schema")) is not int or value["schema"] != 1 or
            not isinstance(value.get("owner_id"), str) or not re.fullmatch(
                r"[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}",
                value["owner_id"]) or
            not isinstance(value.get("printer_host"), str) or not re.fullmatch(
                r"[A-Za-z0-9.-]{1,253}", value["printer_host"])):
        raise FeatureError("The installed camera identity is malformed")
    return value


def _camera_webcam_transaction_profile(app_root, operation, *, enabled=False,
                                       create_if_missing=True,
                                       fault_hook=None):
    """Journal one exact Moonraker webcam mutation and its registry publication."""
    if operation not in ("ensure", "remove") or type(enabled) is not bool:
        raise FeatureError("Camera webcam transaction parameters are invalid")
    if os.path.normpath(app_root) != INSTALL_ROOT:
        raise FeatureError("Camera webcam transactions are restricted to the verified install path")
    bootstrap = _load_bootstrap_module(app_root)
    udisk_root = os.path.dirname(os.path.abspath(app_root))

    def perform():
        registry_path, registry = _read_registry_metadata(bootstrap, app_root)
        feature = registry["features"].get("camera")
        if not isinstance(feature, dict):
            raise FeatureError("Camera Support is not installed")
        identity = _read_camera_identity(bootstrap, app_root, registry)
        # The independent recovery entry points must remain verified before a
        # native webcam record is changed.
        for relative in ("bin/stock-first-bootstrap.py", "scripts/stock-first-recovery.py",
                         "scripts/stock-first-reference.py", "scripts/stock-first-feature-service.py"):
            _core_owned_source(registry, app_root, relative)
        source = _core_owned_source(
            registry, app_root,
            "scripts/stock-first-feature-payload/camera-webcam-registry.py")
        module = _import(source, "stock_first_camera_record_state")
        client = module.MoonrakerWebcamRegistry()
        saved = feature.get("webcam")
        journal_path = os.path.join(udisk_root, CAMERA_WEBCAM_JOURNAL)
        pending = (".stock-first-core-update-transaction.json",
                   ".stock-first-feature-transaction.json",
                   ".stock-first-recovery.json", LIFECYCLE_JOURNAL,
                   PROCD_JOURNAL, CAMERA_WEBCAM_JOURNAL)
        if any(os.path.lexists(os.path.join(udisk_root, name))
               for name in pending):
            raise FeatureError("Another transaction is pending; camera registry was not changed")
        data = {
            "schema": 2, "transaction": secrets.token_hex(16),
            "operation": operation,
            "prior_registry_digest": bootstrap.registry_digest(registry),
            "owner_id": identity["owner_id"],
            "printer_host": identity["printer_host"],
            "enabled": enabled if operation == "ensure" else False,
            "create_if_missing": create_if_missing if operation == "ensure" else False,
        }
        bootstrap.write_exclusive(journal_path, bootstrap.canonical(data), 0o600)
        bootstrap._sync_directory(udisk_root)
        if fault_hook:
            fault_hook("prepared")

        if operation == "ensure":
            if saved is None and not create_if_missing:
                client.remove_by_owner(identity["owner_id"], identity["printer_host"])
                saved = None
            else:
                saved = client.ensure_present(
                    identity["owner_id"], identity["printer_host"],
                    enabled=enabled, expected_prior=saved)
        else:
            if saved is not None:
                client.remove_owned(identity["owner_id"], saved)
            else:
                client.remove_by_owner(identity["owner_id"], identity["printer_host"])
            saved = None
        if fault_hook:
            fault_hook("native-updated")
        replacement = json.loads(json.dumps(registry))
        replacement["features"]["camera"]["webcam"] = saved
        if replacement != registry:
            _replace_registry(bootstrap, registry_path, app_root, replacement)
        if fault_hook:
            fault_hook("registry-published")
        bootstrap.secure_file(journal_path)
        os.unlink(journal_path)
        bootstrap._sync_directory(udisk_root)
        return saved if saved is not None else True

    with bootstrap.operation_lock(udisk_root):
        return perform()


def recover_camera_webcam_journal(independent_root, app_root):
    """Fail-safe replay of an interrupted native webcam/ownership transaction."""
    if os.path.normpath(app_root) != INSTALL_ROOT:
        raise FeatureError("Camera webcam recovery is restricted to the verified install path")
    core = _import(os.path.join(independent_root, "bin",
                                "stock-first-bootstrap.py"),
                   "stock_first_camera_journal_recovery_bootstrap")
    udisk_root = os.path.dirname(os.path.abspath(app_root))
    journal_path = os.path.join(udisk_root, CAMERA_WEBCAM_JOURNAL)
    if not os.path.lexists(journal_path):
        return False
    core.secure_file(journal_path)
    journal = core.load_json_unique(journal_path)
    required = {"schema", "transaction", "operation", "owner_id",
                "printer_host", "enabled", "create_if_missing"}
    if (not isinstance(journal, dict) or
            type(journal.get("schema")) is not int or journal["schema"] not in (1, 2) or
            set(journal) != (required | ({"prior_registry_digest"} if journal["schema"] == 2 else set())) or
            (journal["schema"] == 2 and not SHA_RE.fullmatch(
                str(journal.get("prior_registry_digest", "")))) or
            not re.fullmatch(r"[0-9a-f]{32}", str(journal.get("transaction"))) or
            journal.get("operation") not in ("ensure", "remove") or
            not re.fullmatch(
                r"[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}",
                str(journal.get("owner_id"))) or
            not isinstance(journal.get("printer_host"), str) or
            not re.fullmatch(r"[A-Za-z0-9.-]{1,253}", journal["printer_host"]) or
            type(journal.get("enabled")) is not bool or
            type(journal.get("create_if_missing")) is not bool):
        raise FeatureError("The camera webcam transaction journal is invalid")
    registry_path = os.path.join(app_root, core.REGISTRY_NAME)
    registry = None
    if os.path.exists(registry_path):
        core.secure_file(registry_path)
        registry = core.validate_registry(registry_path, app_root)
    module_path = os.path.join(
        independent_root, "scripts", "stock-first-feature-payload",
        "camera-webcam-registry.py")
    module = _import(module_path, "stock_first_independent_camera_webcam_recovery")
    client = module.MoonrakerWebcamRegistry()
    camera = registry.get("features", {}).get("camera") if registry else None
    # Recovery always leaves the optional camera disabled. The native API has
    # no enabled bit, so reconcile by removing only the exact owned record.
    if isinstance(camera, dict) and isinstance(camera.get("webcam"), dict):
        client.remove_owned(journal["owner_id"], camera["webcam"])
    else:
        client.remove_legacy_pending(journal["owner_id"], journal["printer_host"])
    saved = None
    if isinstance(camera, dict) and (saved is None):
        replacement = json.loads(json.dumps(registry))
        replacement["features"]["camera"]["webcam"] = None
        core.atomic_registry_update(
            registry_path, app_root, replacement,
            core.registry_digest(replacement), force_full_verification=True)
    core.secure_file(journal_path)
    os.unlink(journal_path)
    core._sync_directory(udisk_root)
    return True


def _procd_entry(path):
    info = os.lstat(path)
    entry = {"path": path, "mode": stat.S_IMODE(info.st_mode),
             "uid": info.st_uid, "gid": info.st_gid}
    if stat.S_ISREG(info.st_mode):
        entry.update({"type": "file", "sha256": sha256_file(path)})
    elif stat.S_ISLNK(info.st_mode):
        target = os.readlink(path)
        entry.update({"type": "symlink", "target": target,
                      "sha256": sha256_bytes(target.encode("utf-8"))})
    else:
        raise FeatureError("A Helper Script service resource has an unsupported type")
    return entry


def _verify_procd_entry(entry):
    current = _procd_entry(entry["path"])
    if current != entry:
        raise FeatureError("A registered procd resource changed; it was not modified")


def _verify_procd_entry_metadata(entry):
    """Verify exact startup-resource metadata without hashing regular files."""
    path = entry.get("path") if isinstance(entry, dict) else None
    if not isinstance(path, str) or path not in procd_resource_paths(True):
        raise FeatureError("A registered procd resource path is invalid")
    parent = os.path.dirname(path)
    current = "/"
    for part in parent.strip("/").split("/"):
        if not part:
            continue
        current = os.path.join(current, part)
        info = os.lstat(current)
        if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or
                info.st_gid != 0 or stat.S_IMODE(info.st_mode) & 0o022):
            raise FeatureError("Native procd resource directory is not secure")
    info = os.lstat(path)
    common = {"path": path, "mode": stat.S_IMODE(info.st_mode),
              "uid": info.st_uid, "gid": info.st_gid}
    if info.st_uid != 0 or info.st_gid != 0 or info.st_nlink != 1:
        raise FeatureError("Registered procd resource metadata is unsafe")
    if entry.get("type") == "file":
        if not stat.S_ISREG(info.st_mode) or common["mode"] & 0o022:
            raise FeatureError("Registered procd definition is not a regular file")
        observed = {**common, "type": "file"}
        expected = {key: entry.get(key) for key in observed}
    elif entry.get("type") == "symlink":
        if not stat.S_ISLNK(info.st_mode):
            raise FeatureError("Registered procd boot resource is not a symlink")
        target = os.readlink(path)
        observed = {**common, "type": "symlink", "target": target,
                    "sha256": sha256_bytes(target.encode("utf-8"))}
        expected = {key: entry.get(key) for key in observed}
    else:
        raise FeatureError("Registered procd resource type is invalid")
    if observed != expected:
        raise FeatureError("Registered procd resource metadata changed")
    return True


def _service_directory(path):
    info = os.lstat(path)
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_gid != 0 or
            stat.S_IMODE(info.st_mode) & 0o022):
        raise FeatureError("Native procd resource directory is not secure")


def _write_procd_definition(app_root, existing=None, transaction=None):
    if os.path.normpath(app_root) != INSTALL_ROOT:
        raise FeatureError("procd resources are restricted to the verified installation")
    _service_directory("/etc/init.d")
    path = PROCD_INIT
    expected = procd_init_bytes(app_root)
    if os.path.lexists(path):
        if existing is None:
            raise FeatureError("An unregistered procd init path already exists")
        _verify_procd_entry(existing)
        if existing["type"] != "file" or read_file(path) != expected:
            raise FeatureError("The registered procd definition differs from this package")
    else:
        if not re.fullmatch(r"[0-9a-f]{32}", str(transaction)):
            raise FeatureError("The procd definition publication lacks a transaction identity")
        temporary = path + ".pending-" + transaction
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
        fd = os.open(temporary, flags, 0o755)
        try:
            os.fchown(fd, 0, 0)
            os.fchmod(fd, 0o755)
            with os.fdopen(fd, "wb", closefd=False) as stream:
                stream.write(expected)
                stream.flush()
                os.fsync(stream.fileno())
            os.link(temporary, path)
            os.unlink(temporary)
        finally:
            os.close(fd)
        bootstrap = _load_bootstrap_module(app_root)
        bootstrap._sync_directory("/etc/init.d")
    return _procd_entry(path)


def _make_procd_links(existing=()):
    _service_directory("/etc/rc.d")
    known = {entry["path"]: entry for entry in existing}
    created = []
    try:
        for path in (PROCD_START_LINK, PROCD_STOP_LINK):
            if os.path.lexists(path):
                entry = known.get(path)
                if entry is None:
                    raise FeatureError("An unregistered procd boot link already exists")
                _verify_procd_entry(entry)
                if entry.get("target") != PROCD_LINK_TARGET:
                    raise FeatureError("A registered procd boot link has an unexpected target")
            else:
                os.symlink(PROCD_LINK_TARGET, path)
                created.append(path)
        return [_procd_entry(path) for path in
                (PROCD_INIT, PROCD_START_LINK, PROCD_STOP_LINK)]
    except BaseException:
        for path in created:
            if os.path.islink(path) and os.readlink(path) == PROCD_LINK_TARGET:
                os.unlink(path)
        raise


def _set_procd_state(bootstrap, app_root, registry_path, registry, enabled,
                     resources):
    replacement = json.loads(json.dumps(registry))
    feature = replacement["features"].get(FEATURE_ID)
    if not isinstance(feature, dict):
        raise FeatureError("Fluidd is not installed with verified ownership")
    feature["transaction_state"] = "active" if enabled else "disabled"
    feature.pop("runtime", None)
    feature["service_resources"] = resources
    _replace_registry(bootstrap, registry_path, app_root, replacement)
    return replacement


def _write_procd_journal(bootstrap, udisk_root, journal):
    path = os.path.join(udisk_root, PROCD_JOURNAL)
    if os.path.lexists(path):
        raise FeatureError("A procd service recovery transaction is already pending")
    bootstrap.write_exclusive(path, bootstrap.canonical(journal), 0o600)
    bootstrap._sync_directory(udisk_root)
    return path


def _clear_procd_journal(bootstrap, path, udisk_root):
    bootstrap.secure_file(path)
    os.unlink(path)
    bootstrap._sync_directory(udisk_root)


def _report_procd_timing(recovery_manager, stage, elapsed, *, detail=None):
    reporter = getattr(getattr(recovery_manager, "ui", None), "progress", None)
    if not callable(reporter):
        return
    suffix = " ({})".format(detail) if detail else ""
    reporter("[TIME] {} {}: {:.3f}s{}".format(
        FEATURE_LABEL, stage, elapsed, suffix))


@contextlib.contextmanager
def _defer_sigint():
    """Defer Ctrl+C across a journaled camera disable transaction.

    Once the disable journal is published, an interrupt must not split the
    service, route, and webcam updates. The requested operation is completed;
    the caller is told that the interrupt was deferred at the safe boundary.
    """
    state = {"requested": False, "supported": False}
    if threading.current_thread() is not threading.main_thread():
        yield state
        return
    try:
        previous = signal.getsignal(signal.SIGINT)
        signal.signal(signal.SIGINT, lambda _signum, _frame: state.__setitem__(
            "requested", True))
    except (AttributeError, OSError, ValueError):
        yield state
        return
    state["supported"] = True
    try:
        yield state
    finally:
        signal.signal(signal.SIGINT, previous)


def _disable_procd_confirmation():
    return "Disable and stop the independently owned {} service?".format(FEATURE_LABEL)


def _feature_payload_matches_registry(feature, feature_id, version, files):
    """Return true only when an incoming pinned payload exactly matches ownership."""
    if (not isinstance(feature, dict) or feature.get("version") != version or
            not isinstance(feature.get("owned_paths"), list) or
            not isinstance(files, dict) or not files):
        return False
    prefix = "features/{}/".format(feature_id)
    installed = {}
    for item in feature["owned_paths"]:
        if (not isinstance(item, dict) or
                not isinstance(item.get("path"), str) or
                not item["path"].startswith(prefix) or
                item["path"] in installed):
            return False
        installed[item["path"]] = (item.get("sha256"), item.get("mode"))
    incoming = {}
    for path, entry in files.items():
        if (not isinstance(path, str) or not path.startswith(prefix) or
                not isinstance(entry, tuple) or len(entry) != 3 or
                path in incoming):
            return False
        _data, digest, mode = entry
        incoming[path] = (digest, mode)
    return bool(incoming) and installed == incoming


def _retained_frontend_component(app_root, bootstrap, registry):
    """Reuse a verified installed distribution when only its owned bridge changed."""
    feature = registry["features"].get(FEATURE_ID)
    if not feature or feature.get("version") != FEATURE_VERSION:
        return None
    manifest_path = _feature_owned_source(registry, app_root, FEATURE_ID, MANIFEST_REL)
    with open(manifest_path, "rb") as stream:
        manifest = json.loads(stream.read(MAX_FILE_BYTES + 1).decode("ascii"))
    if (not isinstance(manifest, dict) or set(manifest) !=
            {"schema", "version", "package_sha256", "files"} or
            manifest["schema"] != 1 or manifest["version"] != FEATURE_VERSION or
            not isinstance(manifest["files"], dict) or
            not SHA_RE.fullmatch(str(manifest["package_sha256"]))):
        raise FeatureError("The installed frontend manifest is invalid")
    if manifest["package_sha256"] != EXPECTED_PACKAGE_SHA256:
        return None
    expected = {SERVER_REL, MANIFEST_REL}
    for relative, digest in manifest["files"].items():
        if not _safe_zip_name(relative) or not SHA_RE.fullmatch(str(digest)):
            raise FeatureError("The installed frontend asset manifest is invalid")
        expected.add(FEATURE_REL + "/www/" + relative)
    entries = {item["path"]: item for item in feature["owned_paths"]}
    if ("index.html" not in manifest["files"] or set(entries) != expected or
            any(entries[FEATURE_REL + "/www/" + name]["sha256"] != digest
                for name, digest in manifest["files"].items())):
        raise FeatureError("The installed frontend assets differ from their ownership manifest")
    source = _feature_release_source(registry, app_root, FEATURE_ID, RECOVERY_SERVER_REL)
    with open(source, "rb") as stream:
        data = stream.read(MAX_FILE_BYTES + 1)
    if len(data) > MAX_FILE_BYTES or entries[SERVER_REL]["mode"] != 0o600:
        raise FeatureError("The frontend bridge component is invalid")
    return {SERVER_REL: (data, sha256_bytes(data), 0o600)}, manifest


def _retained_fluidd_presentation(app_root, registry, bridge, manifest):
    """Read verified retained assets only to derive the changed public presentation."""
    files = dict(bridge)
    bootstrap = _load_bootstrap_module(app_root)
    entries = {item["path"]: item for item in registry["features"]["fluidd"]["owned_paths"]}
    for relative, digest in manifest["files"].items():
        path = FEATURE_REL + "/www/" + relative
        absolute = os.path.join(app_root, *path.split("/"))
        bootstrap.reject_symlink_components(absolute)
        bootstrap.secure_file(absolute, entries[path]["mode"])
        with open(absolute, "rb") as stream:
            data = stream.read(MAX_FILE_BYTES + 1)
        if len(data) > MAX_FILE_BYTES or sha256_bytes(data) != digest:
            raise FeatureError("A retained Fluidd asset changed")
        files[path] = (data, digest, entries[path]["mode"])
    encoded = (json.dumps(manifest, sort_keys=True, separators=(",", ":")) + "\n").encode("ascii")
    files[MANIFEST_REL] = (encoded, sha256_bytes(encoded), 0o600)
    return fluidd_presentation_metadata(files, app_root)


def _same_component_layout(feature, files):
    entries = {item["path"]: item["mode"] for item in feature["owned_paths"]}
    return bool(files) and entries == {path: value[2] for path, value in files.items()}


def _call_procd(action, *, runner=subprocess.run, timeout=20):
    result = runner([PROCD_INIT, action], check=False,
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                    text=True, timeout=timeout)
    if result.returncode != 0:
        raise FeatureError("Native procd {} request failed".format(action))


def _procd_health_timeout_message():
    return "{} did not become healthy after procd start".format(FEATURE_LABEL)


def activate_procd(app_root, recovery_manager, *, confirm=None, fault_hook=None,
                   runner=subprocess.run, health_wait=PROCD_HEALTH_TIMEOUT,
                   sleep_fn=time.sleep, prepared_evidence=None):
    """Enable, register, start and verify Fluidd through native procd."""
    if os.path.normpath(app_root) != INSTALL_ROOT:
        raise FeatureError("procd activation is restricted to the verified install path")
    core = recovery_manager.bootstrap
    udisk_root = os.path.dirname(os.path.abspath(app_root))
    with core.operation_lock(udisk_root):
        recovery_manager._require_no_owned_exchange()
        transaction_mount_identity = core._update_mount_identity(udisk_root)
        registry_path, registry = _read_registry_metadata(core, app_root)
        if prepared_evidence is not None:
            if (FEATURE_ID not in ("octoeverywhere", "mobileraker") or
                    prepared_evidence.get("feature_id") != FEATURE_ID or
                    prepared_evidence.get("registry") != registry or
                    prepared_evidence.get("mount") != transaction_mount_identity or
                    not isinstance(prepared_evidence.get("stamps"), dict)):
                raise FeatureError("The prepared companion evidence is no longer valid.")
            recovery_manager._verify_feature_scope(
                FEATURE_ID, verify_content=False, validated_registry=registry,
                verified_file_stamps=prepared_evidence["stamps"])
        else:
            _verify_feature_scope(recovery_manager, FEATURE_ID)
        try:
            printer_state = recovery_manager.state_probe()
        except Exception as error:
            raise FeatureError("Native printer state is unavailable; Fluidd activation is blocked") from error
        recovery = _import(os.path.join(app_root, "scripts", "stock-first-recovery.py"),
                           "stock_first_procd_{}_printer_state".format(FEATURE_ID))
        safe, reason = recovery.evaluate_static_uninstall_status(printer_state)
        if not safe:
            raise FeatureError("Native printer must be idle before Fluidd activation: " + reason)
        healthy, reason = recovery_manager.native_check()
        if not healthy:
            raise FeatureError("Native services are not verified: " + reason)
        moonraker = _import(os.path.join(app_root, "scripts", "stock-moonraker.py"),
                            "stock_first_procd_{}_moonraker".format(FEATURE_ID))
        probe_started = time.perf_counter()
        native_ready = (_companion_native_ready(app_root, registry)
                        if FEATURE_ID in ("octoeverywhere", "mobileraker")
                        else moonraker.probe_native_runtime(timeout=1.0))
        if not native_ready:
            raise FeatureError("{} requires a ready native Moonraker API".format(
                FEATURE_LABEL))
        reporter = getattr(recovery_manager.ui, "progress", None)
        if callable(reporter):
            reporter("[TIME] {} native API readiness: {:.3f}s".format(
                FEATURE_LABEL, time.perf_counter() - probe_started))
        if recovery_manager.reference_module is None:
            recovery_manager._load_reference_module(os.path.join(
                app_root, "scripts", "stock-first-reference.py"))
        if not recovery_manager._verify_library_history():
            raise FeatureError("The approved device history is unavailable")
        feature = registry["features"].get(FEATURE_ID)
        if not feature:
            raise FeatureError("{} must be installed before activation".format(FEATURE_LABEL))
        if feature["transaction_state"] == "active":
            raise FeatureError("{} is already enabled or has stale service state".format(FEATURE_LABEL))
        if feature["transaction_state"] != "disabled":
            raise FeatureError("{} ownership state is not activatable".format(FEATURE_LABEL))
        if FEATURE_ID == "camera" and not camera_ports_available():
            raise FeatureError("A required camera TCP/UDP port is occupied")
        if FEATURE_ID == "timelapse-standalone":
            camera = registry["features"].get("camera", {})
            if camera.get("transaction_state") != "active":
                raise FeatureError("Enable Camera Support before enabling Timelapse")
            if not port_is_available(RUNTIME_PORT):
                raise FeatureError("The Timelapse port is occupied")
        if not (confirm or recovery_manager.ui.confirm)(
                "Enable and start official {} v{} under native procd?".format(
                    FEATURE_LABEL, FEATURE_VERSION)):
            return False
        checkpoint = getattr(recovery_manager.ui, "operation_checkpoint", lambda *_args: None)
        checkpoint(1, "Feature and native readiness verified")
        operation_started = time.perf_counter()
        prior = list(feature.get("service_resources", []))
        journal = {
            "schema": 1, "feature": FEATURE_ID,
            "transaction": secrets.token_hex(16),
            "operation": "enable", "phase": "prepared",
            "prior_registry_digest": core.registry_digest(registry),
            "prior_feature": json.loads(json.dumps(feature)),
        }
        journal_path = _write_procd_journal(core, udisk_root, journal)
        init_entry = _write_procd_definition(app_root,
                    next((item for item in prior if item.get("path") == PROCD_INIT), None),
                    journal["transaction"])
        resources = _make_procd_links([*prior, init_entry])
        if fault_hook:
            fault_hook("boot-links-published")
        published_registry = _set_procd_state(
            core, app_root, registry_path, registry, True, resources)
        journal = core.load_json_unique(journal_path)
        journal["phase"] = "registry-enabled"
        _replace_journal(core, journal_path, udisk_root, journal)
        if fault_hook:
            fault_hook("registry-enabled")
        if core._update_mount_identity(udisk_root) != transaction_mount_identity:
            raise FeatureError("The UDISK mount changed during feature activation")
        # Only the registry and procd resources were published while the
        # operation lock was held. Recheck their metadata and exact resources
        # without hashing the unchanged feature and recovery payloads again.
        verified_registry = _verify_feature_scope(
            recovery_manager, FEATURE_ID, verify_content=False,
            verify_recovery_support=False, validated_registry=published_registry)
        verified_feature = verified_registry.get("features", {}).get(FEATURE_ID)
        if not isinstance(verified_feature, dict):
            raise FeatureError("The enabled feature registry was not verified")
        for item in verified_feature.get("service_resources", []):
            _verify_procd_entry_metadata(item)
        _clear_procd_journal(core, journal_path, udisk_root)
        checkpoint(2, "Owned service registration published")
        ticket = None
        try:
            if prepared_evidence is not None:
                ticket = _publish_startup_evidence(core, FEATURE_ID, published_registry, prepared_evidence)
            start_command_started = time.perf_counter()
            try:
                _call_procd("start", runner=runner)
            finally:
                _report_procd_timing(
                    recovery_manager, "procd start command",
                    time.perf_counter() - start_command_started)
            # The locked activation already verified this manifest and its
            # mount. Read its package identity once, not on every readiness poll.
            expected_package = (None if FEATURE_ID == "fluidd" else
                _package_sha_from_feature(os.path.join(app_root, FEATURE_REL)))
            deadline = time.monotonic() + (min(health_wait, 15.0) if FEATURE_ID in
                                           ("octoeverywhere", "mobileraker") else health_wait)
            health_started = time.perf_counter()
            health_checks = 0
            while time.monotonic() < deadline:
                health_checks += 1
                if procd_health(
                        app_root, core, recovery_manager,
                        verified_transaction=True,
                        validated_registry=verified_registry,
                        verified_mount_identity=transaction_mount_identity,
                        expected_package_sha256=expected_package):
                    _report_procd_timing(
                        recovery_manager, "service readiness",
                        time.perf_counter() - health_started,
                        detail="{} health checks".format(health_checks))
                    _report_procd_timing(
                        recovery_manager, "enable total",
                        time.perf_counter() - operation_started)
                    checkpoint(3, "Owned service readiness verified")
                    return True
                sleep_fn(0.1)
            _report_procd_timing(
                recovery_manager, "service readiness timeout",
                time.perf_counter() - health_started,
                detail="{} health checks".format(health_checks))
            raise FeatureError(_procd_health_timeout_message())
        except BaseException:
            disable_procd(app_root, recovery_manager, confirm=lambda _message: True,
                          runner=runner, _lock_held=True)
            raise
        finally:
            _remove_startup_evidence(ticket)


def procd_health(app_root, bootstrap, recovery_manager=None, *,
                 verified_transaction=False, validated_registry=None,
                 verified_mount_identity=None, expected_package_sha256=None):
    try:
        if verified_transaction:
            # Activation holds the operation lock and passes the registry
            # returned by a full post-publication feature verification. The
            # activation path also verifies the exact service resources once
            # before polling. Re-reading every owned feature path on every
            # readiness retry adds repeated UDISK metadata I/O without adding
            # protection; live process and HTTP readiness are still checked on
            # every poll. Ordinary/user health checks never pass this snapshot.
            if (not isinstance(validated_registry, dict) or
                    not isinstance(verified_mount_identity, dict)):
                return False
            udisk_root = os.path.dirname(os.path.abspath(app_root))
            if bootstrap._update_mount_identity(udisk_root) != verified_mount_identity:
                return False
            registry = validated_registry
        elif recovery_manager is None:
            _path, registry = _read_registry(bootstrap, app_root)
        else:
            _path, registry = _read_registry_metadata(bootstrap, app_root)
            _verify_feature_scope(
                recovery_manager, FEATURE_ID, verify_content=False,
                verify_recovery_support=False,
                validated_registry=registry)
        feature = registry["features"].get(FEATURE_ID)
        if not feature or feature.get("transaction_state") != "active":
            return False
        if set(item["path"] for item in feature.get("service_resources", [])) != set(
                procd_resource_paths(True)):
            return False
        if not verified_transaction:
            for item in feature["service_resources"]:
                _verify_procd_entry_metadata(item)
        if FEATURE_ID == "github-backup":
            return len(_github_processes(app_root, include_supervisor=False)) == 1
        if FEATURE_ID in ("octoeverywhere", "mobileraker"):
            return (len(_companion_processes(app_root)) == 1 and
                    _companion_native_ready(app_root, registry))
        if FEATURE_ID == "fluidd":
            return _fluidd_route_is_healthy(
                app_root, bootstrap, registry, verify_content=False)
        if verified_transaction and expected_package_sha256 is not None:
            if not isinstance(expected_package_sha256, str) or not SHA_RE.fullmatch(
                    expected_package_sha256):
                return False
            package = expected_package_sha256
        else:
            package = _package_sha_from_feature(os.path.join(app_root, FEATURE_REL))
        # A listener that has not started cannot be healthy. Avoid scanning
        # the entire process table on each existing readiness retry.
        if not probe_health(RUNTIME_PORT, package):
            return False
        matches = _find_processes(
            app_root, None, "/proc", procd=True,
            verify_executable_content=False)
        if len(matches) != 1:
            return False
        record = matches[0]
        return (record["executable"] == os.path.realpath(sys.executable) and
                int(record["argv"][-1], 10) == RUNTIME_PORT)
    except (FeatureError, OSError, ValueError, RuntimeError, KeyError):
        return False


def _stop_fluidd_for_disable(app_root, core, feature, runner, *, allow_stopped=False):
    """Stop the verified instance without running the route-restoring init hook.

    The transaction restores the registered route explicitly after shutdown.
    Running the hook as well duplicates that work and can time out the stop.
    """
    if allow_stopped and not _find_fluidd_route_supervisors(
            app_root, verify_executable_content=False):
        result = runner(["ubus", "call", "service", "list", json.dumps({
            "name": "stock-first-fluidd", "verbose": True})], check=False,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=5)
        if result.returncode or json.loads(result.stdout) != {}:
            raise FeatureError("The stopped Fluidd service identity is not verified")
        return
    service = types.SimpleNamespace(
        _verify_procd_entry=_verify_procd_entry,
        procd_init_bytes=procd_init_bytes,
        _find_fluidd_route_supervisors=_find_fluidd_route_supervisors)
    core._stop_fluidd_supervisor_preserving_route(
        service, app_root, PROCD_INIT, feature, runner, 5)


def disable_procd(app_root, recovery_manager, *, confirm=None, runner=subprocess.run,
                  fault_hook=None, _lock_held=False,
                  _allow_camera_webcam_removal=False):
    """Stop one owned service and remove only its registered enablement links."""
    core = recovery_manager.bootstrap
    udisk_root = os.path.dirname(os.path.abspath(app_root))
    with (contextlib.nullcontext() if _lock_held else core.operation_lock(udisk_root)):
        recovery_manager._require_no_owned_exchange(
            allow_camera_webcam_removal=_allow_camera_webcam_removal)
        registry_path, registry = _read_registry_metadata(core, app_root)
        _verify_feature_scope(recovery_manager, FEATURE_ID)
        feature = registry["features"].get(FEATURE_ID)
        if not feature:
            raise FeatureError("Fluidd is not installed")
        if feature["transaction_state"] == "disabled":
            return True
        if FEATURE_ID == "camera" and registry["features"].get(
                "timelapse-standalone", {}).get("transaction_state") == "active":
            raise FeatureError("Disable Timelapse before disabling Camera Support")
        if feature.get("runtime") is not None:
            raise FeatureError("Legacy process state requires explicit lifecycle migration")
        resources = feature.get("service_resources", [])
        if not (confirm or recovery_manager.ui.confirm)(
                _disable_procd_confirmation()):
            return False
        checkpoint = getattr(recovery_manager.ui, "operation_checkpoint", lambda *_args: None)
        checkpoint(1, "Owned service and removal prerequisites verified")
        operation_started = time.perf_counter()
        for item in resources:
            _verify_procd_entry(item)
        journal_path = _write_procd_journal(core, udisk_root, {
            "schema": 1, "feature": FEATURE_ID,
            "transaction": secrets.token_hex(16),
            "operation": "disable", "phase": "prepared",
            "prior_registry_digest": core.registry_digest(registry),
            "prior_feature": json.loads(json.dumps(feature)),
        })
        try:
            stop_started = time.perf_counter()
            try:
                if FEATURE_ID == "fluidd" and feature.get("presentation"):
                    _stop_fluidd_for_disable(app_root, core, feature, runner)
                else:
                    _call_procd("stop", runner=runner, timeout=5)
            finally:
                _report_procd_timing(
                    recovery_manager, "procd stop command",
                    time.perf_counter() - stop_started)
            if FEATURE_ID == "camera":
                stopped_started = time.perf_counter()
                try:
                    _wait_camera_procd_stopped(app_root)
                finally:
                    _report_procd_timing(
                        recovery_manager, "camera process shutdown",
                        time.perf_counter() - stopped_started)
            elif FEATURE_ID == "timelapse-standalone":
                # procd stop is asynchronous; retain the exact process check
                # until the supervised server has actually exited.
                _wait_procd_stopped(app_root)
            else:
                _verify_procd_stopped(app_root)
            if FEATURE_ID == "fluidd" and feature.get("presentation"):
                restore_registered_fluidd_route(app_root, registry=registry)
            # The registry publisher validates the current live ownership records.
            # Keep the old resources in place until the disabled registry is
            # published. The journal binds those exact paths until removal finishes.
            disabled_registry = _set_procd_state(
                core, app_root, registry_path, registry, False, [])
            checkpoint(2, "Owned service stopped and disabled")
            for path in (PROCD_START_LINK, PROCD_STOP_LINK, PROCD_INIT):
                entry = next((item for item in resources if item["path"] == path), None)
                if entry is not None:
                    _verify_procd_entry(entry)
                    os.unlink(path)
            for directory in {os.path.dirname(item["path"]) for item in resources}:
                core._sync_directory(directory)
            if fault_hook:
                fault_hook("boot-links-removed")
            journal = core.load_json_unique(journal_path)
            journal["phase"] = "registry-disabled"
            _replace_journal(core, journal_path, udisk_root, journal)
            # Content and recovery assets were verified before mutation. The
            # payloads are unchanged; recheck exact metadata/tree shape without
            # hashing those same files a second time in this locked transaction.
            _verify_feature_scope(
                recovery_manager, FEATURE_ID, verify_content=False,
                verify_recovery_support=False, validated_registry=disabled_registry)
            _clear_procd_journal(core, journal_path, udisk_root)
            checkpoint(3, "Disabled service state verified")
        except BaseException as error:
            if os.path.lexists(journal_path):
                try:
                    recover_procd_transaction(
                        app_root, app_root, runner=runner,
                        health_wait=PROCD_HEALTH_TIMEOUT)
                except Exception as recovery_error:
                    raise FeatureError(
                        "Service disable failed and its journaled prior state needs recovery: {}".format(
                            recovery_error)) from error
            raise
        _report_procd_timing(
            recovery_manager, "disable total",
            time.perf_counter() - operation_started)
        return True


def _validate_camera_removal_intent(app_root, bootstrap, udisk_root):
    path = os.path.join(udisk_root, CAMERA_WEBCAM_JOURNAL)
    bootstrap.secure_file(path)
    intent = bootstrap.load_json_unique(path)
    required = {"schema", "transaction", "operation", "owner_id",
                "printer_host", "enabled", "create_if_missing"}
    if (not isinstance(intent, dict) or set(intent) != required or
            type(intent.get("schema")) is not int or intent["schema"] != 1 or
            not isinstance(intent.get("transaction"), str) or
            not re.fullmatch(r"[0-9a-f]{32}", intent["transaction"]) or
            intent.get("operation") != "remove" or
            intent.get("enabled") is not False or
            intent.get("create_if_missing") is not False or
            not isinstance(intent.get("owner_id"), str) or not re.fullmatch(
                r"[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}",
                intent["owner_id"]) or
            not isinstance(intent.get("printer_host"), str) or not re.fullmatch(
                r"[A-Za-z0-9.-]{1,253}", intent["printer_host"])):
        raise FeatureError("The pending intent is not an exact camera-removal transaction")
    identity_path = os.path.join(app_root, "features", "camera", "camera.json")
    bootstrap.secure_file(identity_path)
    identity = bootstrap.load_json_unique(identity_path)
    registry_path = os.path.join(app_root, bootstrap.REGISTRY_NAME)
    bootstrap.secure_file(registry_path)
    registry = bootstrap.validate_registry(registry_path, app_root)
    camera = registry.get("features", {}).get("camera")
    if (not isinstance(identity, dict) or set(identity) !=
            {"schema", "owner_id", "printer_host"} or
            type(identity.get("schema")) is not int or identity["schema"] != 1 or
            identity.get("owner_id") != intent.get("owner_id") or
            identity.get("printer_host") != intent.get("printer_host") or
            not isinstance(camera, dict) or
            camera.get("transaction_state") not in ("active", "disabled") or
            (camera.get("webcam") is not None and
             (not isinstance(camera["webcam"], dict) or
              camera["webcam"].get("owner_id") != intent["owner_id"]))):
        raise FeatureError("The camera-removal intent does not match the installed owned feature")
    return intent


def recover_procd_transaction(independent_root, app_root, *, runner=subprocess.run,
                              sleep_fn=time.sleep, health_wait=PROCD_HEALTH_TIMEOUT,
                              _camera_removal_pending=False):
    """Restore the journaled prior enablement state using only exact procd paths."""
    bootstrap = _import(os.path.join(independent_root, "bin",
                                     "stock-first-bootstrap.py"),
                        "stock_first_procd_recovery_bootstrap")
    udisk_root = os.path.dirname(os.path.abspath(app_root))
    journal_path = os.path.join(udisk_root, PROCD_JOURNAL)
    if not os.path.lexists(journal_path):
        return False
    bootstrap.secure_file(journal_path)
    journal = bootstrap.load_json_unique(journal_path)
    if (not isinstance(journal, dict) or set(journal) not in ({
            "schema", "transaction", "operation", "phase",
            "prior_registry_digest", "prior_feature"}, {
            "schema", "feature", "transaction", "operation", "phase",
            "prior_registry_digest", "prior_feature"}) or
            journal["schema"] != 1 or journal["operation"] not in ("enable", "disable", "remove") or
            journal["phase"] not in ("prepared", "registry-enabled", "registry-disabled") or
            not re.fullmatch(r"[0-9a-f]{32}", str(journal["transaction"])) or
            not SHA_RE.fullmatch(str(journal["prior_registry_digest"]))):
        raise FeatureError("The interrupted procd transaction journal is invalid")
    prior = journal["prior_feature"]
    if (not isinstance(prior, dict) or prior.get("transaction_state") not in
            ("disabled", "active") or prior.get("runtime") is not None):
        raise FeatureError("The prior procd feature state is invalid")
    registry_path = os.path.join(app_root, bootstrap.REGISTRY_NAME)
    bootstrap.secure_file(registry_path)
    registry = bootstrap.load_json_unique(registry_path)
    bootstrap.validate_registry_data(registry, app_root, verify_files=False)
    bootstrap.validate_install_layout(app_root, registry)
    if "feature" in journal and journal["feature"] not in FEATURE_PROFILES:
        raise FeatureError("The interrupted service journal names an unknown feature")
    if journal.get("feature") in FEATURE_PROFILES:
        configure_feature(journal["feature"])
    else:
        matches = [feature_id for feature_id, feature in registry["features"].items()
                   if feature_id in FEATURE_PROFILES and
                   feature.get("version") == prior.get("version") and
                   feature.get("owned_paths") == prior.get("owned_paths")]
        if len(matches) != 1:
            raise FeatureError("The interrupted service journal does not identify one exact feature")
        if matches[0] != FEATURE_ID:
            configure_feature(matches[0])
    for registered_feature in registry["features"].values():
        for item in registered_feature["owned_paths"]:
            path = os.path.join(app_root, *item["path"].split("/"))
            bootstrap.secure_file(path, item["mode"])
            if bootstrap.sha256_file(path) != item["sha256"]:
                raise FeatureError("A core-owned file changed during procd recovery")
    current = registry["features"].get(FEATURE_ID)
    camera_removal_intent = None
    if _camera_removal_pending:
        if FEATURE_ID != "camera":
            raise FeatureError("Camera-removal recovery cannot change another feature service")
        camera_removal_intent = _validate_camera_removal_intent(
            app_root, bootstrap, udisk_root)
    temporary = PROCD_INIT + ".pending-" + journal["transaction"]
    if os.path.lexists(temporary):
        info = os.lstat(temporary)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_gid != 0 or
                stat.S_IMODE(info.st_mode) != 0o755 or info.st_nlink not in (1, 2)):
            raise FeatureError("The staged procd definition is unknown; recovery preserved it")
        if os.path.lexists(PROCD_INIT):
            definition = _procd_entry(PROCD_INIT)
            if (definition.get("type") != "file" or definition.get("uid") != 0 or
                    definition.get("gid") != 0 or definition.get("mode") != 0o755 or
                    read_file(PROCD_INIT) != procd_init_bytes(app_root)):
                raise FeatureError("The published procd definition is unknown")
        os.unlink(temporary)
    if journal["operation"] == "remove" and current is None:
        for item in prior.get("service_resources", []):
            path = item["path"]
            if not os.path.lexists(path):
                continue
            _verify_procd_entry(item)
            os.unlink(path)
        _clear_procd_journal(bootstrap, journal_path, udisk_root)
        return True
    if (not isinstance(current, dict) or current.get("version") != prior.get("version") or
            current.get("owned_paths") != prior.get("owned_paths")):
        raise FeatureError("Fluidd files changed during procd transaction recovery")

    if camera_removal_intent is not None:
        if (journal.get("feature") != "camera" or journal["operation"] != "disable" or
                prior.get("transaction_state") != "active" or
                current.get("transaction_state") not in ("active", "disabled")):
            raise FeatureError("The interrupted service change is not the expected camera disable")
        prior_resources = list(prior.get("service_resources", []))
        if {item.get("path") for item in prior_resources} != set(procd_resource_paths(True)):
            raise FeatureError("The prior camera service ownership record is incomplete")
        current_resources = list(current.get("service_resources", []))
        if current.get("transaction_state") == "active" and {
                item.get("path") for item in current_resources} != set(procd_resource_paths(True)):
            raise FeatureError("The active camera service ownership record is incomplete")
        exact = {}
        for item in prior_resources + current_resources:
            previous = exact.setdefault(item.get("path"), item)
            if previous != item:
                raise FeatureError("The camera service ownership records disagree")
        for item in exact.values():
            if os.path.lexists(item["path"]):
                _verify_procd_entry(item)
        if os.path.lexists(PROCD_INIT):
            if read_file(PROCD_INIT) != procd_init_bytes(app_root):
                raise FeatureError("The registered camera service definition is not verified")
            _call_procd("stop", runner=runner)
        elif current.get("transaction_state") == "active":
            raise FeatureError("The active camera service entry point is missing")
        replacement = json.loads(json.dumps(registry))
        replacement["features"][FEATURE_ID]["transaction_state"] = "disabled"
        replacement["features"][FEATURE_ID]["service_resources"] = []
        replacement["features"][FEATURE_ID].pop("runtime", None)
        _replace_registry(bootstrap, registry_path, app_root, replacement)
        for item in exact.values():
            if os.path.lexists(item["path"]):
                _verify_procd_entry(item)
                os.unlink(item["path"])
        for directory in {os.path.dirname(item["path"]) for item in exact.values()}:
            bootstrap._sync_directory(directory)
        _clear_procd_journal(bootstrap, journal_path, udisk_root)
        return True

    # Registry publication validates the currently registered resource files.
    # A prior recovery implementation removed those files first, making an
    # active -> disabled rollback impossible to publish. Reconstitute only the
    # exact active resources recorded by the current registry, then publish the
    # prior state before removing them (the same ordering used by disable_procd).
    current_resources = list(current.get("service_resources", []))
    current_active = current.get("transaction_state") == "active"
    if current_active:
        if {item.get("path") for item in current_resources} != set(
                procd_resource_paths(True)):
            raise FeatureError("The active procd resource registry is incomplete")
        init_record = next(item for item in current_resources
                           if item.get("path") == PROCD_INIT)
        init_entry = _write_procd_definition(
            app_root, init_record, journal["transaction"])
        _make_procd_links(current_resources)
        if init_entry != init_record:
            raise FeatureError("The registered procd resources could not be restored")

    if os.path.lexists(PROCD_INIT):
        current_init = _procd_entry(PROCD_INIT)
        if (current_init.get("type") != "file" or current_init.get("uid") != 0 or
                current_init.get("gid") != 0 or current_init.get("mode") != 0o755 or
                read_file(PROCD_INIT) != procd_init_bytes(app_root)):
            raise FeatureError("The procd definition is unknown; recovery preserved it")
        if FEATURE_ID == "fluidd" and prior.get("presentation"):
            _stop_fluidd_for_disable(app_root, bootstrap, prior, runner, allow_stopped=True)
        else:
            _call_procd("stop", runner=runner)
        if FEATURE_ID == "fluidd" and prior.get("presentation"):
            restore_registered_fluidd_route(app_root, registry=registry)
    if not current_active:
        for path in (PROCD_START_LINK, PROCD_STOP_LINK):
            if os.path.lexists(path):
                if not os.path.islink(path) or os.readlink(path) != PROCD_LINK_TARGET:
                    raise FeatureError("An unknown procd boot resource blocks recovery")
                os.unlink(path)

    prior_resources = list(prior.get("service_resources", []))
    prior_enabled = prior["transaction_state"] == "active"
    if prior_enabled:
        init_entry = _write_procd_definition(app_root,
            next((item for item in prior_resources if item.get("path") == PROCD_INIT), None),
            journal["transaction"])
        resources = _make_procd_links(
            current_resources if current_active else [init_entry])
    elif any(item.get("path") == PROCD_INIT for item in prior_resources):
        _write_procd_definition(app_root,
            next(item for item in prior_resources if item.get("path") == PROCD_INIT))
        resources = [_procd_entry(PROCD_INIT)]
    else:
        resources = []
        if os.path.lexists(PROCD_INIT) and not current_active:
            current_init = _procd_entry(PROCD_INIT)
            if read_file(PROCD_INIT) != procd_init_bytes(app_root):
                raise FeatureError("An unregistered init definition blocks recovery")
            os.unlink(PROCD_INIT)
    replacement = json.loads(json.dumps(registry))
    replacement["features"][FEATURE_ID] = json.loads(json.dumps(prior))
    replacement["features"][FEATURE_ID]["service_resources"] = resources
    replacement["features"][FEATURE_ID].pop("runtime", None)
    _replace_registry(bootstrap, registry_path, app_root, replacement)
    if current_active and not prior_enabled:
        for entry in current_resources:
            path = entry["path"]
            if os.path.lexists(path):
                _verify_procd_entry(entry)
                os.unlink(path)
        for directory in {os.path.dirname(item["path"])
                           for item in current_resources}:
            bootstrap._sync_directory(directory)
    _clear_procd_journal(bootstrap, journal_path, udisk_root)
    if prior_enabled:
        _call_procd("start", runner=runner)
        deadline = time.monotonic() + health_wait
        while time.monotonic() < deadline:
            if procd_health(app_root, bootstrap):
                return True
            sleep_fn(0.1)
        raise FeatureError("The restored procd service did not become healthy")
    return True


def stop_procd_feature_resources(feature, *, runner=subprocess.run):
    """Stop and remove only the exact procd resources in an active feature record."""
    resources = feature.get("service_resources")
    if not isinstance(resources, list) or {item.get("path") for item in resources} != set(
            procd_resource_paths(True)):
        raise FeatureError("The active procd resource registry is incomplete")
    for item in resources:
        _verify_procd_entry(item)
    _call_procd("stop", runner=runner)
    if FEATURE_ID in ("octoeverywhere", "mobileraker"):
        _verify_procd_stopped(INSTALL_ROOT)
    if FEATURE_ID == "fluidd" and feature.get("presentation"):
        restore_registered_fluidd_route()
    for item in resources:
        _verify_procd_entry(item)
        os.unlink(item["path"])
    return True


def recover_procd_lifecycle_journal(independent_root, app_root, journal):
    """Complete an interrupted central Revert disable using its exact feature snapshot."""
    core = _import(os.path.join(independent_root, "bin", "stock-first-bootstrap.py"),
                   "stock_first_procd_revert_bootstrap")
    prior = journal.get("prior_feature")
    if (not isinstance(prior, dict) or prior.get("transaction_state") != "active" or
            "runtime" in prior or not isinstance(prior.get("service_resources"), list) or
            {item.get("path") for item in prior["service_resources"]} !=
            set(procd_resource_paths(True))):
        raise FeatureError("The interrupted Revert procd ownership snapshot is invalid")
    registry_path = os.path.join(app_root, core.REGISTRY_NAME)
    core.secure_file(registry_path)
    registry = core.load_json_unique(registry_path)
    core.validate_registry_data(registry, app_root, verify_files=False)
    core.validate_install_layout(app_root, registry)
    current = registry["features"].get(FEATURE_ID)
    if (not isinstance(current, dict) or current.get("version") != prior.get("version") or
            current.get("owned_paths") != prior.get("owned_paths")):
        raise FeatureError("Fluidd files changed during interrupted Revert recovery")
    resources = prior["service_resources"]
    init_entry = next(item for item in resources if item["path"] == PROCD_INIT)
    if os.path.lexists(PROCD_INIT):
        _verify_procd_entry(init_entry)
        _call_procd("stop")
        if FEATURE_ID == "fluidd" and prior.get("presentation"):
            restore_registered_fluidd_route(app_root, registry=registry)
    for item in resources:
        path = item["path"]
        if not os.path.lexists(path):
            continue
        _verify_procd_entry(item)
        os.unlink(path)
    replacement = json.loads(json.dumps(registry))
    feature = replacement["features"][FEATURE_ID]
    feature["transaction_state"] = "disabled"
    feature["service_resources"] = []
    feature.pop("runtime", None)
    _replace_registry(core, registry_path, app_root, replacement)
    return True


def _record(reference_module, udisk_root, event, details):
    library = os.path.join(udisk_root, "stock-reference")
    reference_module.append_latest_history(library, event, details)


def _load_runtime_runtime(runtime):
    if (not isinstance(runtime, dict) or set(runtime) != EXPECTED_RUNTIME_KEYS or
            type(runtime["pid"]) is not int or runtime["pid"] <= 1 or
            type(runtime["start_ticks"]) is not int or runtime["start_ticks"] <= 0 or
            not isinstance(runtime["boot_id"], str) or
            not re.fullmatch(r"[0-9a-f-]{36}", runtime["boot_id"]) or
            not isinstance(runtime["executable"], str) or not runtime["executable"].startswith("/") or
            not SHA_RE.fullmatch(str(runtime["executable_sha256"])) or
            not SHA_RE.fullmatch(str(runtime["argv_sha256"])) or
            not SHA_RE.fullmatch(str(runtime["server_sha256"])) or
            not SHA_RE.fullmatch(str(runtime["package_sha256"])) or
            type(runtime["port"]) is not int or not 1 <= runtime["port"] <= 65535):
        raise FeatureError("The recorded Fluidd process identity is invalid")
    return runtime


def _proc_start_ticks(stat_text):
    right = stat_text.rfind(")")
    if right < 0:
        raise FeatureError("The process start identity is unavailable")
    fields = stat_text[right + 1:].split()
    if len(fields) <= 19:
        raise FeatureError("The process start identity is incomplete")
    try:
        return int(fields[19], 10)
    except ValueError as error:
        raise FeatureError("The process start identity is malformed") from error


def _process_has_exited(pid, proc_root="/proc"):
    """Treat a reaped or zombie PID as stopped, never as a reusable live PID."""
    path = os.path.join(proc_root, str(pid), "stat")
    try:
        with open(path, "r", encoding="ascii") as stream:
            value = stream.read(8192)
    except OSError:
        return not os.path.exists(os.path.join(proc_root, str(pid)))
    right = value.rfind(")")
    if right < 0:
        return False
    fields = value[right + 1:].split()
    return bool(fields and fields[0] in ("Z", "X"))


def _proc_status_uid(status_text):
    for line in status_text.splitlines():
        if line.startswith("Uid:"):
            fields = line.split()
            if len(fields) >= 2:
                try:
                    return int(fields[1], 10)
                except ValueError:
                    break
    raise FeatureError("The process owner cannot be verified")


def _proc_argv(pid, proc_root="/proc"):
    try:
        with open(os.path.join(proc_root, str(pid), "cmdline"), "rb") as stream:
            return [os.fsdecode(item) for item in
                    stream.read(65536).split(b"\0") if item]
    except (OSError, UnicodeError) as error:
        raise FeatureError("The process command line is unavailable") from error


def _proc_record(pid, proc_root="/proc", *, verify_executable_content=True,
                 argv=None):
    root = os.path.join(proc_root, str(pid))
    try:
        if argv is None:
            argv = _proc_argv(pid, proc_root)
        with open(os.path.join(root, "stat"), "r", encoding="ascii") as stream:
            start_ticks = _proc_start_ticks(stream.read(8192))
        with open(os.path.join(root, "status"), "r", encoding="ascii") as stream:
            uid = _proc_status_uid(stream.read(65536))
        executable = os.path.realpath(os.path.join(root, "exe"))
        boot_path = os.path.join(proc_root, "sys", "kernel", "random", "boot_id")
        with open(boot_path, "r", encoding="ascii") as stream:
            boot_id = stream.read(128).strip()
        executable_sha = (sha256_file(os.path.join(root, "exe"))
                          if verify_executable_content else None)
    except (OSError, UnicodeError) as error:
        raise FeatureError("The recorded process is no longer verifiable") from error
    return {
        "pid": pid,
        "start_ticks": start_ticks,
        "boot_id": boot_id,
        "executable": executable,
        "executable_sha256": executable_sha,
        "argv": argv,
        "argv_sha256": sha256_bytes(b"\0".join(os.fsencode(value) for value in argv)),
        "uid": uid,
    }


def _expected_argv(app_root, port):
    executable = os.path.realpath(sys.executable)
    server = os.path.join(os.path.abspath(app_root), FEATURE_REL, "server.py")
    feature_root = os.path.join(os.path.abspath(app_root), FEATURE_REL)
    return [executable, server, "--feature-root", feature_root,
            "--host", "0.0.0.0", "--port", str(port)]


def _find_processes(app_root, port, proc_root="/proc", *, procd=False,
                    verify_executable_content=True):
    expected = _expected_argv(app_root, port or RUNTIME_PORT)
    if procd:
        expected.insert(1, "-B")
    if port is None:
        expected = expected[:-1]
    results = []
    try:
        pids = [name for name in os.listdir(proc_root) if name.isdigit()]
    except OSError as error:
        raise FeatureError("The process table is unavailable") from error
    for pid_text in pids:
        pid = int(pid_text, 10)
        try:
            argv = _proc_argv(pid, proc_root)
        except FeatureError:
            continue
        matches = (argv == expected if port is not None else
                   argv[:-1] == expected and
                   len(argv) == len(expected) + 1 and
                   argv[-1].isdigit() and
                   1 <= int(argv[-1], 10) <= 65535)
        if matches:
            try:
                record = _proc_record(
                    pid, proc_root,
                    verify_executable_content=verify_executable_content,
                    argv=argv)
            except FeatureError:
                continue
            if record["uid"] != 0:
                raise FeatureError("A matching Fluidd process has unexpected ownership")
            results.append(record)
    return results


def _runtime_from_record(record, app_root, port, package_sha256,
                         server_source_override=None):
    expected = _expected_argv(app_root, port)
    if record["argv"] != expected or record["uid"] != 0:
        raise FeatureError("Fluidd process identity differs from the verified invocation")
    server_path = server_source_override or expected[1]
    return {
        "pid": record["pid"],
        "start_ticks": record["start_ticks"],
        "boot_id": record["boot_id"],
        "executable": record["executable"],
        "executable_sha256": record["executable_sha256"],
        "argv_sha256": record["argv_sha256"],
        "server_sha256": sha256_file(server_path),
        "package_sha256": package_sha256,
        "port": port,
    }


def verify_process(runtime, app_root, proc_root="/proc", server_source_override=None):
    runtime = _load_runtime_runtime(runtime)
    record = _proc_record(runtime["pid"], proc_root)
    if (record["start_ticks"] != runtime["start_ticks"] or
            record["boot_id"] != runtime["boot_id"] or
            record["executable"] != runtime["executable"] or
            record["executable_sha256"] != runtime["executable_sha256"] or
            record["argv_sha256"] != runtime["argv_sha256"] or
            record["uid"] != 0 or
            record["argv"] != _expected_argv(app_root, runtime["port"])):
        raise FeatureError("The running PID no longer matches the recorded Fluidd process")
    server_path = server_source_override or _expected_argv(app_root, runtime["port"])[1]
    if sha256_file(server_path) != runtime["server_sha256"]:
        raise FeatureError("The running Fluidd server source differs from its recorded identity")
    return record


def port_is_available(port, host="0.0.0.0"):
    probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        # Match ThreadingHTTPServer's reuse policy so a clean stop can be
        # followed by an immediate restart despite old TCP TIME_WAIT entries.
        probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        probe.bind((host, port))
        return True
    except OSError:
        return False
    finally:
        probe.close()


def camera_ports_available(*, socket_factory=socket.socket):
    """Require every exclusive camera TCP and UDP port before publication."""
    if any(not port_is_available(port) for port in (1984, 4410, 8555)):
        return False
    probe = socket_factory(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        probe.bind(("0.0.0.0", 8555))
        return True
    except OSError:
        return False
    finally:
        probe.close()


def _verify_procd_stopped(app_root):
    """Verify the exact supervised process and camera listeners are gone."""
    if FEATURE_ID == "github-backup":
        matches = _github_processes(app_root, include_supervisor=True)
    elif FEATURE_ID in ("octoeverywhere", "mobileraker"):
        matches = _companion_processes(app_root)
    elif FEATURE_ID == "fluidd":
        matches = _find_fluidd_route_supervisors(
            app_root, verify_executable_content=False)
    else:
        matches = _find_processes(
            app_root, None, procd=True, verify_executable_content=False)
    if matches:
        raise FeatureError("The owned {} process remains after procd stop".format(
            FEATURE_LABEL))
    if FEATURE_ID == "camera" and not camera_ports_available():
        raise FeatureError(
            "A registered Camera Support listener remains after procd stop")
    return True


def _companion_package(app_root, registry):
    path = _core_owned_source(registry, app_root, "scripts/stock-first-companion-package.py")
    return _import(path, "stock_first_companion_package")


def _companion_native_ready(app_root, registry):
    try:
        package = _companion_package(app_root, registry)
        state = os.path.join(os.path.dirname(app_root), "stock-first-companion-data", FEATURE_ID)
        key = package.private_state(state, FEATURE_ID, None)
        path = _core_owned_source(registry, app_root, "scripts/stock-first-companions.py")
        companions = _import(path, "stock_first_companion_readiness")
        return companions.check_native_readiness(package.native_request, key)
    except Exception:
        return False


def _companion_processes(app_root, include_supervisor=True, proc_root="/proc"):
    root = os.path.join(app_root, "features", FEATURE_ID)
    executable = os.path.join(root, "runtime", "bin", "python3.11")
    expected = [executable, "-B", "-I", os.path.join(root, "server.py"),
                "--serve", "--feature-root", root]
    supervisor = ["/usr/bin/python3", "-B", os.path.join(
        app_root, "scripts", "stock-first-feature-service.py"), "--supervise-" + FEATURE_ID]
    matches = []
    for pid in os.listdir(proc_root):
        if not pid.isdigit():
            continue
        try:
            argv = _proc_argv(int(pid), proc_root)
        except FeatureError:
            continue
        if argv == expected or include_supervisor and argv == supervisor:
            record = _proc_record(int(pid), proc_root, verify_executable_content=False, argv=argv)
            expected_exe = os.path.realpath(executable if argv == expected else "/usr/bin/python3")
            if record["uid"] != 0 or record["executable"] != expected_exe:
                raise FeatureError("The companion process identity differs.")
            matches.append(record)
    return matches


def _github_processes(app_root, include_supervisor=False, proc_root="/proc"):
    """Match only the exact root-owned headless worker or its startup supervisor."""
    python = os.path.realpath("/usr/bin/python3")
    expected = [python, "-B", os.path.join(app_root, "features", "github-backup", "server.py"),
                "--serve", "--feature-root", os.path.join(app_root, "features", "github-backup")]
    supervisor = ["/usr/bin/python3", "-B", os.path.join(app_root, "scripts", "stock-first-feature-service.py"),
                  "--supervise-github-backup"]
    matches = []
    for pid in os.listdir(proc_root):
        if not pid.isdigit():
            continue
        try:
            argv = _proc_argv(int(pid), proc_root)
        except FeatureError:
            continue
        if argv == expected or include_supervisor and argv == supervisor:
            record = _proc_record(int(pid), proc_root, verify_executable_content=False, argv=argv)
            if record["uid"] != 0 or record["executable"] != python:
                raise FeatureError("The GitHub backup process identity differs.")
            matches.append(record)
    return matches


def _wait_procd_stopped(app_root, *, clock=time.monotonic, sleep_fn=time.sleep):
    """Wait for the exact supervised process to exit after asynchronous stop."""
    deadline = clock() + PROCD_TERM_TIMEOUT
    while True:
        matches = _find_processes(
            app_root, None, procd=True, verify_executable_content=False)
        if not matches and (FEATURE_ID != "camera" or camera_ports_available()):
            return True
        remaining = deadline - clock()
        if remaining <= 0:
            raise FeatureError("The owned {} process or listener remains after procd stop".format(
                FEATURE_LABEL))
        sleep_fn(min(0.25, remaining))


def _wait_camera_procd_stopped(app_root, *, clock=time.monotonic,
                               sleep_fn=time.sleep):
    return _wait_procd_stopped(app_root, clock=clock, sleep_fn=sleep_fn)


def probe_health(port, package_sha256, timeout=1.0, opener=None):
    opener = opener or http.client.HTTPConnection
    connection = opener("127.0.0.1", port, timeout=timeout)
    try:
        connection.request("GET", "/healthz", headers={"Connection": "close"})
        response = connection.getresponse()
        if response.status != 200:
            return False
        payload = response.read(4096)
        result = json.loads(payload.decode("ascii"))
        return (result == {"status": "ok", "feature": FEATURE_ID,
                           "version": FEATURE_VERSION,
                           "package_sha256": package_sha256})
    except (OSError, ValueError, UnicodeError, http.client.HTTPException):
        return False
    finally:
        connection.close()


def _identity_is_live(runtime, app_root, proc_root="/proc",
                      server_source_override=None):
    try:
        verify_process(runtime, app_root, proc_root, server_source_override)
        return True
    except (FeatureError, OSError):
        return False


def stop_exact(runtime, app_root, *, proc_root="/proc", kill_fn=None,
               sleep_fn=time.sleep, timeout=PROCESS_STOP_TIMEOUT,
               server_source_override=None):
    """Send SIGTERM only to a PID whose full recorded identity still matches."""
    runtime = _load_runtime_runtime(runtime)
    kill_fn = kill_fn or os.kill
    try:
        verify_process(runtime, app_root, proc_root, server_source_override)
    except FeatureError as error:
        # A missing PID means it is already stopped. A reused or changed PID is
        # intentionally not signalled and remains a recovery blocker.
        if _process_has_exited(runtime["pid"], proc_root):
            return True
        raise error
    kill_fn(runtime["pid"], signal.SIGTERM)
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if not os.path.exists(os.path.join(proc_root, str(runtime["pid"]))):
            return True
        try:
            verify_process(runtime, app_root, proc_root, server_source_override)
        except FeatureError:
            # The exact process was verified immediately before SIGTERM. Once
            # identity no longer matches, the original is gone or has exec'd;
            # never signal the new occupant of a reused PID.
            return True
        sleep_fn(0.05)
    raise FeatureError("Fluidd did not stop after the verified SIGTERM request")


def _package_sha_from_feature(feature_root):
    path = os.path.join(feature_root, "manifest.json")
    try:
        with open(path, "r", encoding="utf-8") as stream:
            value = json.load(stream)
    except (OSError, ValueError) as error:
        raise FeatureError("The installed Fluidd manifest is unavailable") from error
    if (not isinstance(value, dict) or value.get("version") != FEATURE_VERSION or
            value.get("schema") != 1 or
            not SHA_RE.fullmatch(str(value.get("package_sha256")))):
        raise FeatureError("The installed Fluidd manifest is invalid")
    return value["package_sha256"]


def _wait_ready(process, app_root, package_sha256, port, *, timeout=HEALTH_TIMEOUT,
                sleep_fn=time.sleep, proc_root="/proc"):
    expected_argv = _expected_argv(app_root, port)
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise FeatureError("Fluidd exited before its health check passed")
        matches = _find_processes(app_root, port, proc_root)
        if len(matches) > 1:
            raise FeatureError("Multiple processes match the Fluidd feature identity")
        if (len(matches) == 1 and matches[0]["argv"] == expected_argv and
                probe_health(port, package_sha256)):
            return _runtime_from_record(matches[0], app_root, port, package_sha256)
        sleep_fn(0.1)
    raise FeatureError("Fluidd did not pass its exact readiness check")


def start_process(app_root, *, port=RUNTIME_PORT, popen=None,
                  diagnostics_root=None, timeout=HEALTH_TIMEOUT,
                  proc_root="/proc", sleep_fn=time.sleep):
    app_root = os.path.abspath(app_root)
    feature_root = os.path.join(app_root, FEATURE_REL)
    server_path = os.path.join(feature_root, "server.py")
    package_sha256 = _package_sha_from_feature(feature_root)
    server_sha256 = sha256_file(server_path)
    # Verify all distribution bytes before making an executable process.
    from_module = _import(server_path, "stock_first_fluidd_server_verify")
    _root, manifest, _files = from_module.load_distribution(feature_root)
    if manifest["package_sha256"] != package_sha256:
        raise FeatureError("The Fluidd manifest changed during verification")
    matches = _find_processes(app_root, None, proc_root)
    if matches:
        raise FeatureError("A Fluidd process for this owned installation is already running")
    if not port_is_available(port):
        raise FeatureError("Fluidd port {} is already in use".format(port))
    executable = os.path.realpath(sys.executable)
    argv = [executable, server_path, "--feature-root", feature_root,
            "--host", "0.0.0.0", "--port", str(port)]
    if popen is None:
        popen = subprocess.Popen
    diagnostics_root = diagnostics_root or os.path.join(
        os.path.dirname(app_root), "stock-first-helper-diagnostics", FEATURE_ID)
    if not os.path.exists(diagnostics_root):
        os.makedirs(diagnostics_root, mode=0o700)
        os.chown(diagnostics_root, 0, 0)
        os.chmod(diagnostics_root, 0o700)
    info = os.lstat(diagnostics_root)
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_gid != 0 or
            stat.S_IMODE(info.st_mode) != 0o700):
        raise FeatureError("The private Fluidd diagnostics directory is unsafe")
    log_path = os.path.join(diagnostics_root, "service.log")
    flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    log_fd = os.open(log_path, flags, 0o600)
    try:
        log_stat = os.fstat(log_fd)
        if (not stat.S_ISREG(log_stat.st_mode) or log_stat.st_uid != 0 or
                log_stat.st_gid != 0 or log_stat.st_nlink != 1 or
                stat.S_IMODE(log_stat.st_mode) != 0o600):
            raise FeatureError("The private Fluidd service log is unsafe")
        with os.fdopen(os.dup(log_fd), "ab") as log:
            log.write(("Starting Fluidd {} on port {} package {}\n".format(
                FEATURE_VERSION, port, package_sha256)).encode("ascii"))
            log.flush()
            os.fsync(log.fileno())
        process = popen(
            argv, cwd=app_root, stdin=subprocess.DEVNULL,
            stdout=log_fd, stderr=log_fd, close_fds=True, start_new_session=True,
            env={"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1",
                 "HOME": "/mnt/UDISK/stock-first-helper"},
        )
    finally:
        os.close(log_fd)
    try:
        runtime = _wait_ready(process, app_root, package_sha256, port,
                              timeout=timeout, sleep_fn=sleep_fn,
                              proc_root=proc_root)
        if runtime["server_sha256"] != server_sha256:
            raise FeatureError("The Fluidd server source changed during startup")
        return runtime
    except Exception:
        try:
            if process.poll() is None:
                record = _proc_record(process.pid, proc_root)
                candidate = _runtime_from_record(record, app_root, port, package_sha256)
                stop_exact(candidate, app_root, proc_root=proc_root)
        except Exception:
            pass
        raise


def health(runtime, app_root, *, proc_root="/proc"):
    runtime = _load_runtime_runtime(runtime)
    verify_process(runtime, app_root, proc_root)
    return probe_health(runtime["port"], runtime["package_sha256"])


def stop_feature_process(feature, app_root, *, proc_root="/proc", kill_fn=None,
                         sleep_fn=time.sleep):
    runtime = feature.get("runtime")
    if runtime is None:
        raise FeatureError("Active Fluidd has no verified process identity")
    return stop_exact(runtime, app_root, proc_root=proc_root, kill_fn=kill_fn,
                      sleep_fn=sleep_fn)


def validate_feature_package(path, expected_sha256=EXPECTED_PACKAGE_SHA256):
    if not os.path.isfile(path) or os.path.islink(path):
        raise FeatureError("The official Fluidd release archive is unavailable")
    if sha256_file(path) != expected_sha256:
        raise FeatureError("The official Fluidd release archive digest changed")
    return True


def _set_feature_runtime(bootstrap, app_root, registry_path, registry,
                         feature_id, enabled, runtime=None):
    replacement = json.loads(json.dumps(registry))
    feature = replacement["features"].get(feature_id)
    if not isinstance(feature, dict):
        raise FeatureError("Fluidd is not installed with verified ownership")
    if enabled:
        feature["transaction_state"] = "active"
        feature["runtime"] = _load_runtime_runtime(runtime)
    else:
        feature["transaction_state"] = "disabled"
        feature.pop("runtime", None)
    _replace_registry(bootstrap, registry_path, app_root, replacement)
    return replacement


def activate(app_root, recovery_manager, *, feature_id=FEATURE_ID,
             port=RUNTIME_PORT, confirm=None, fault_hook=None):
    if feature_id != FEATURE_ID:
        raise FeatureError("Only the validated Fluidd feature can be activated")
    core = recovery_manager.bootstrap
    udisk_root = os.path.dirname(os.path.abspath(app_root))
    with core.operation_lock(udisk_root):
        recovery_manager._require_no_owned_exchange()
        registry_path, registry = _read_registry_metadata(core, app_root)
        _verify_feature_scope(recovery_manager, FEATURE_ID)
        try:
            printer_state = recovery_manager.state_probe()
        except Exception as error:
            raise FeatureError("Native printer state is unavailable; Fluidd activation is blocked") from error
        recovery = _import(os.path.join(app_root, "scripts", "stock-first-recovery.py"),
                           "stock_first_fluidd_printer_state")
        safe, reason = recovery.evaluate_static_uninstall_status(printer_state)
        if not safe:
            raise FeatureError("Native printer must be idle before Fluidd activation: " + reason)
        if recovery_manager.reference_module is None:
            recovery_manager._load_reference_module(os.path.join(
                app_root, "scripts", "stock-first-reference.py"))
        if not recovery_manager._verify_library_history():
            raise FeatureError("The approved device history is unavailable")
        healthy, reason = recovery_manager.native_check()
        if not healthy:
            raise FeatureError("Native services are not verified: " + reason)
        module_path = os.path.join(app_root, "scripts", "stock-moonraker.py")
        moonraker = _import(module_path, "stock_first_fluidd_moonraker")
        assessment = moonraker.inspect_installed(app_root)
        if assessment.get("classification") != moonraker.STOCK:
            raise FeatureError("Fluidd requires healthy, verified stock Moonraker")
        feature = registry["features"].get(FEATURE_ID)
        if not feature:
            raise FeatureError("Fluidd must be installed before activation")
        if feature["transaction_state"] == "active":
            raise FeatureError("Fluidd is already active or has a stale process record")
        if feature["transaction_state"] != "disabled":
            raise FeatureError("Fluidd ownership state is not activatable")
        if not (confirm or recovery_manager.ui.confirm)(
                "Activate official Fluidd v1.38.1 using original Creality Moonraker?"):
            return False
        feature_runtime_path = os.path.join(app_root, SERVER_REL)
        core.secure_file(feature_runtime_path, 0o600)
        reference = recovery_manager.reference_module
        if reference is None:
            recovery_manager._load_reference_module(os.path.join(
                app_root, "scripts", "stock-first-reference.py"))
            reference = recovery_manager.reference_module
        previous = json.loads(json.dumps(feature))
        journal = {
            "schema": 1, "transaction": secrets.token_hex(16),
            "operation": "activate", "feature": FEATURE_ID,
            "phase": "prepared", "prior_registry_digest": core.registry_digest(registry),
            "prior_feature": previous, "runtime": None, "port": port,
            "package_sha256": _package_sha_from_feature(os.path.join(app_root, FEATURE_REL)),
        }
        journal_path = _write_lifecycle_journal(core, udisk_root, journal)
        if fault_hook:
            fault_hook("prepared")
        runtime = start_process(app_root, port=port)
        journal["phase"] = "process-ready"
        journal["runtime"] = runtime
        _replace_journal(core, journal_path, udisk_root, journal)
        if fault_hook:
            fault_hook("process-ready")
        replacement = _set_feature_runtime(
            core, app_root, registry_path, registry, FEATURE_ID, True, runtime)
        journal["phase"] = "registry-active"
        _replace_journal(core, journal_path, udisk_root, journal)
        if fault_hook:
            fault_hook("registry-active")
        _verify_feature_scope(recovery_manager, FEATURE_ID)
        if not health(runtime, app_root):
            raise FeatureError("Fluidd lost readiness after activation")
        _record(reference, udisk_root, "feature_activation", {
            "feature": FEATURE_ID, "version": FEATURE_VERSION,
            "state": "active", "port": port,
        })
        os.unlink(journal_path)
        core._sync_directory(udisk_root)
        return replacement


def _replace_journal(bootstrap, path, udisk_root, journal):
    parent = os.path.dirname(path)
    bootstrap.secure_file(path)
    previous_digest = sha256_file(path)
    fd, temporary = tempfile.mkstemp(prefix=".feature-lifecycle-", dir=parent)
    try:
        os.fchown(fd, 0, 0)
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "wb") as stream:
            stream.write(bootstrap.canonical(journal))
            stream.flush()
            os.fsync(stream.fileno())
        bootstrap.secure_file(path)
        if sha256_file(path) != previous_digest:
            raise FeatureError("Lifecycle journal changed during publication")
        os.replace(temporary, path)
        bootstrap.secure_file(path)
        bootstrap._sync_directory(udisk_root)
    except BaseException:
        if os.path.exists(temporary):
            os.unlink(temporary)
        raise


def disable(app_root, recovery_manager, *, confirm=None, fault_hook=None,
            proc_root="/proc", kill_fn=None, sleep_fn=time.sleep):
    core = recovery_manager.bootstrap
    udisk_root = os.path.dirname(os.path.abspath(app_root))
    with core.operation_lock(udisk_root):
        recovery_manager._require_no_owned_exchange()
        registry_path, registry = _read_registry(core, app_root)
        feature = registry["features"].get(FEATURE_ID)
        if not feature:
            raise FeatureError("Fluidd is not installed")
        if feature["transaction_state"] == "disabled":
            return True
        if feature["transaction_state"] != "active":
            raise FeatureError("Fluidd state is unknown; no process will be signalled")
        runtime = _load_runtime_runtime(feature.get("runtime"))
        # Health failure does not authorize a broad kill. Shutdown still uses
        # the recorded PID, boot ID, start ticks, executable and exact argv.
        if os.path.exists(os.path.join(proc_root, str(runtime["pid"]))):
            verify_process(runtime, app_root, proc_root)
        if not (confirm or recovery_manager.ui.confirm)(
                "Disable the independently owned Fluidd service?"):
            return False
        journal = {
            "schema": 1, "transaction": secrets.token_hex(16),
            "operation": "disable", "feature": FEATURE_ID,
            "phase": "prepared", "prior_registry_digest": core.registry_digest(registry),
            "prior_feature": json.loads(json.dumps(feature)),
            "runtime": runtime, "port": runtime["port"],
            "package_sha256": runtime["package_sha256"],
        }
        journal_path = _write_lifecycle_journal(core, udisk_root, journal)
        if fault_hook:
            fault_hook("prepared")
        stop_exact(runtime, app_root, proc_root=proc_root, kill_fn=kill_fn,
                   sleep_fn=sleep_fn)
        journal["phase"] = "process-stopped"
        _replace_journal(core, journal_path, udisk_root, journal)
        if fault_hook:
            fault_hook("process-stopped")
        replacement = _set_feature_runtime(
            core, app_root, registry_path, registry, FEATURE_ID, False)
        journal["phase"] = "registry-disabled"
        _replace_journal(core, journal_path, udisk_root, journal)
        if fault_hook:
            fault_hook("registry-disabled")
        _verify_feature_scope(recovery_manager, FEATURE_ID)
        reference = recovery_manager.reference_module
        if reference is None:
            recovery_manager._load_reference_module(os.path.join(
                app_root, "scripts", "stock-first-reference.py"))
            reference = recovery_manager.reference_module
        _record(reference, udisk_root, "feature_disable", {
            "feature": FEATURE_ID, "result": "verified"})
        os.unlink(journal_path)
        core._sync_directory(udisk_root)
        return replacement


def recover_lifecycle_journal(independent_root, app_root, *, proc_root="/proc",
                              kill_fn=None, sleep_fn=time.sleep):
    """Fail-safe rollback to disabled state using only exact owned process IDs."""
    core = _import(os.path.join(independent_root, "bin", "stock-first-bootstrap.py"),
                   "stock_first_feature_recovery_bootstrap")
    service = _import(os.path.join(independent_root, "scripts",
                                   "stock-first-feature-service.py"),
                      "stock_first_feature_recovery_service")
    udisk_root = os.path.dirname(os.path.abspath(app_root))
    journal_path = os.path.join(udisk_root, LIFECYCLE_JOURNAL)
    if not os.path.lexists(journal_path):
        return False
    core.secure_file(journal_path)
    journal = core.load_json_unique(journal_path)
    required = {"schema", "transaction", "operation", "feature", "phase",
                "prior_registry_digest", "prior_feature", "runtime", "port",
                "package_sha256"}
    if (not isinstance(journal, dict) or set(journal) != required or
            journal["schema"] != 1 or journal["feature"] not in FEATURE_PROFILES or
            journal["operation"] not in ("activate", "disable") or
            journal["phase"] not in ("prepared", "process-ready", "process-stopped",
                                     "registry-active", "registry-disabled") or
            not re.fullmatch(r"[0-9a-f]{32}", str(journal["transaction"])) or
            not SHA_RE.fullmatch(str(journal["prior_registry_digest"])) or
            not SHA_RE.fullmatch(str(journal["package_sha256"])) or
            type(journal["port"]) is not int):
        raise FeatureError("The interrupted feature lifecycle journal is invalid")
    configure_feature(journal["feature"])
    service.configure_feature(journal["feature"])
    if journal["prior_feature"].get("service_resources"):
        recovered = service.recover_procd_lifecycle_journal(
            independent_root, app_root, journal)
        if not recovered:
            raise FeatureError("The interrupted procd-backed Revert was not recovered")
        os.unlink(journal_path)
        core._sync_directory(udisk_root)
        return True
    retained_server = os.path.join(
        independent_root, "scripts", "stock-first-feature-payload",
        os.path.basename(RECOVERY_SERVER_REL))
    runtime = journal["runtime"]
    if runtime is not None:
        runtime = service._load_runtime_runtime(runtime)
        if runtime["server_sha256"] != sha256_file(retained_server):
            raise FeatureError("Retained recovery does not match the recorded server source")
        if service._identity_is_live(runtime, app_root, proc_root, retained_server):
            service.stop_exact(runtime, app_root, proc_root=proc_root,
                               kill_fn=kill_fn, sleep_fn=sleep_fn,
                               server_source_override=retained_server)
        elif os.path.exists(os.path.join(proc_root, str(runtime["pid"]))):
            raise FeatureError("The recorded PID exists but its identity changed; recovery will not signal it")
    if journal["runtime"] is None:
        matches = service._find_processes(app_root, None, proc_root)
        if len(matches) > 1:
            raise FeatureError("Multiple Fluidd processes match the interrupted activation")
        if matches:
            matched_port = int(matches[0]["argv"][-1], 10)
            current = service._runtime_from_record(
                matches[0], app_root, matched_port, journal["package_sha256"],
                retained_server)
            service.stop_exact(current, app_root, proc_root=proc_root,
                               kill_fn=kill_fn, sleep_fn=sleep_fn,
                               server_source_override=retained_server)

    checker = os.path.join(independent_root, "scripts", "integrity",
                           "stock-integrity-check.py")
    approved = os.path.join(independent_root, *core.APPROVED_DIR.split("/"))
    if core.run_checker_file(checker, approved, print_output=False) != 0:
        raise FeatureError("Stock integrity failed during interrupted lifecycle recovery")

    registry_path = os.path.join(app_root, core.REGISTRY_NAME)
    if not os.path.exists(app_root):
        registry = None
        feature = None
    else:
        registry_path, registry = _read_registry(core, app_root)
        feature = registry["features"].get(FEATURE_ID)
    if not feature:
        # A partial removal may leave files. Recovery stops the exact process
        # and preserves every remaining file for review.
        reference = _import(os.path.join(independent_root, "scripts",
                                         "stock-first-reference.py"),
                            "stock_first_feature_partial_recovery_reference")
        _record(reference, udisk_root, "feature_recovery", {
            "feature": FEATURE_ID, "transaction": journal["transaction"],
            "result": "process-stopped"})
        os.unlink(journal_path)
        core._sync_directory(udisk_root)
        return True
    current_static = {"version": feature.get("version"),
                      "owned_paths": feature.get("owned_paths")}
    prior = journal["prior_feature"]
    if (not isinstance(prior, dict) or
            current_static != {"version": prior.get("version"),
                               "owned_paths": prior.get("owned_paths")}):
        raise FeatureError("The installed Fluidd files changed during lifecycle recovery")
    if feature.get("transaction_state") == "active" or "runtime" in feature:
        _set_feature_runtime(core, app_root, registry_path, registry,
                             FEATURE_ID, False)
    reference = _import(os.path.join(independent_root, "scripts",
                                     "stock-first-reference.py"),
                        "stock_first_feature_recovery_reference")
    _record(reference, udisk_root, "feature_recovery", {
        "feature": FEATURE_ID, "transaction": journal["transaction"],
        "result": "verified-disabled"})
    os.unlink(journal_path)
    core._sync_directory(udisk_root)
    return True


class FluiddLifecycle:
    """Pinned frontend lifecycle over the accepted feature transaction manager."""

    def __init__(self, app_root, recovery_manager):
        self.app_root = os.path.abspath(app_root)
        self.recovery = recovery_manager
        self.bootstrap = recovery_manager.bootstrap

    def install_and_activate(self, archive_path, *, expected_sha256=None,
                             confirm=None, fault_hook=None):
        expected_sha256 = expected_sha256 or EXPECTED_PACKAGE_SHA256
        if expected_sha256 != EXPECTED_PACKAGE_SHA256:
            raise FeatureError("Only the pinned official {} v{} package is accepted".format(
                FEATURE_LABEL, FEATURE_VERSION))
        registry_path, registry = _read_registry_metadata(self.bootstrap, self.app_root)
        if FEATURE_ID in registry["features"]:
            raise FeatureError("Fluidd is already installed; use its verified update flow")
        server_source = _feature_release_source(
            registry, self.app_root, FEATURE_ID, RECOVERY_SERVER_REL)
        files = prepare_fluidd_files(
            archive_path, expected_sha256, server_source=server_source)
        feature_metadata = (fluidd_presentation_metadata(files, self.app_root)
                            if FEATURE_ID == "fluidd" else None)
        if not (confirm or self.recovery.ui.confirm)(
                "Install and activate official {} v{} with native Moonraker?".format(
                    FEATURE_LABEL, FEATURE_VERSION)):
            return False
        installed = self.recovery.transact_static_feature(
            "install", FEATURE_ID, version=FEATURE_VERSION, files=files,
            confirm=lambda _message: True, feature_metadata=feature_metadata)
        if not installed:
            raise FeatureError("Fluidd files were not installed")
        return activate_procd(self.app_root, self.recovery,
                              confirm=lambda _message: True,
                              fault_hook=fault_hook)

    def health(self, proc_root="/proc"):
        return procd_health(self.app_root, self.bootstrap, self.recovery)

    def activate(self, *, confirm=None, fault_hook=None):
        return activate_procd(self.app_root, self.recovery, confirm=confirm,
                              fault_hook=fault_hook)

    def disable(self, *, confirm=None, **kwargs):
        return disable_procd(self.app_root, self.recovery, confirm=confirm, **kwargs)

    def update(self, archive_path, *, expected_sha256=None,
               confirm=None, fault_hook=None):
        expected_sha256 = expected_sha256 or EXPECTED_PACKAGE_SHA256
        if expected_sha256 != EXPECTED_PACKAGE_SHA256:
            raise FeatureError("Only the pinned official {} v{} package is accepted".format(
                FEATURE_LABEL, FEATURE_VERSION))
        _registry_path, registry = _read_registry_metadata(self.bootstrap, self.app_root)
        feature = registry["features"].get(FEATURE_ID)
        if not feature:
            raise FeatureError("Fluidd is not installed")
        if not (confirm or self.recovery.ui.confirm)(
                "Update the independently owned {} files, preserving native Creality services?".format(
                    FEATURE_LABEL)):
            return False
        # A core-owned bridge can change while the official frontend archive
        # stays identical. Verify the installed ownership and pinned manifest
        # before reusing its assets; never extract or replace them in this case.
        with self.bootstrap.operation_lock(self.recovery.udisk_root):
            self.recovery._require_no_owned_exchange()
            _registry_path, registry = _read_registry_metadata(self.bootstrap, self.app_root)
            _verify_feature_scope(self.recovery, FEATURE_ID)
            feature = registry["features"].get(FEATURE_ID)
            if not feature:
                raise FeatureError("The frontend is not installed")
            retained = _retained_frontend_component(self.app_root, self.bootstrap, registry)
            if FEATURE_ID == "fluidd" and not feature.get("presentation"):
                retained = None
            if retained is not None:
                bridge, manifest = retained
                entry = next(item for item in feature["owned_paths"] if item["path"] == SERVER_REL)
                if bridge[SERVER_REL][1] == entry["sha256"]:
                    reporter = getattr(self.recovery.ui, "progress", None)
                    if callable(reporter):
                        reporter("{} already has the verified bridge and assets; no files changed.".format(
                            FEATURE_LABEL))
                    return True
        if retained is not None:
            was_active = feature["transaction_state"] == "active"
            if was_active and not self.disable(confirm=lambda _message: True):
                return False
            try:
                presentation = None
                if FEATURE_ID == "fluidd":
                    presentation = _retained_fluidd_presentation(
                        self.app_root, registry, bridge, manifest)["presentation"]
            except BaseException:
                if was_active:
                    activate_procd(self.app_root, self.recovery, confirm=lambda _message: True)
                raise
            updated = self.recovery.transact_feature_components(
                FEATURE_ID, bridge, version=FEATURE_VERSION, presentation=presentation,
                confirm=lambda _message: True,
                phase_hook=(lambda phase: fault_hook() if phase == "registry-published"
                            else None) if fault_hook else None)
            if not updated:
                if was_active:
                    activate_procd(self.app_root, self.recovery, confirm=lambda _message: True)
                return False
            if was_active:
                return activate_procd(self.app_root, self.recovery, confirm=lambda _message: True)
            return True
        was_active = feature.get("transaction_state") == "active"
        files = None
        feature_metadata = None
        if FEATURE_ID == "mainsail":
            with self.bootstrap.operation_lock(self.recovery.udisk_root):
                self.recovery._require_no_owned_exchange()
                _registry_path, registry = _read_registry_metadata(
                    self.bootstrap, self.app_root)
                _verify_feature_scope(self.recovery, FEATURE_ID)
                feature = registry["features"].get(FEATURE_ID)
                if not feature:
                    raise FeatureError("Mainsail is not installed")
                server_source = _feature_release_source(
                    registry, self.app_root, FEATURE_ID, RECOVERY_SERVER_REL)
                files = prepare_fluidd_files(
                    archive_path, expected_sha256, server_source=server_source)
                if _feature_payload_matches_registry(
                        feature, FEATURE_ID, FEATURE_VERSION, files):
                    reporter = getattr(self.recovery.ui, "progress", None)
                    if callable(reporter):
                        reporter("{} is already at the verified v{} package; no files changed.".format(
                            FEATURE_LABEL, FEATURE_VERSION))
                    return True
                was_active = feature.get("transaction_state") == "active"
        if was_active:
            disabled = self.disable(confirm=lambda _message: True)
            if not disabled:
                return False
        try:
            if files is None:
                server_source = _feature_release_source(
                    registry, self.app_root, FEATURE_ID, RECOVERY_SERVER_REL)
                files = prepare_fluidd_files(
                    archive_path, expected_sha256, server_source=server_source)
            # An active Full Fluidd presentation overlays /usr/share/fluidd.
            # Verify its replacement metadata only after the owned route is
            # disabled and native Fluidd is visible again.
            feature_metadata = (fluidd_presentation_metadata(files, self.app_root)
                                if FEATURE_ID == "fluidd" else None)
        except BaseException:
            if was_active:
                activate_procd(self.app_root, self.recovery,
                               confirm=lambda _message: True)
            raise
        same_layout = _same_component_layout(feature, files)
        changed = same_layout and any(
            item["sha256"] != files[item["path"]][1] for item in feature["owned_paths"])
        if changed:
            updated = self.recovery.transact_feature_components(
                FEATURE_ID, files, version=FEATURE_VERSION,
                presentation=(feature_metadata or {}).get("presentation"),
                confirm=lambda _message: True,
                phase_hook=(lambda phase: fault_hook() if phase == "registry-published"
                            else None) if fault_hook else None)
        else:
            updated = self.recovery.transact_static_feature(
                "update", FEATURE_ID, version=FEATURE_VERSION, files=files,
                confirm=lambda _message: True, fault_hook=fault_hook,
                feature_metadata=feature_metadata)
        if not updated:
            if was_active:
                activate_procd(self.app_root, self.recovery, confirm=lambda _message: True)
            return False
        if was_active:
            return activate_procd(self.app_root, self.recovery, confirm=lambda _message: True)
        return True

    def remove(self, *, confirm=None, fault_hook=None):
        _registry_path, registry = _read_registry_metadata(self.bootstrap, self.app_root)
        _verify_feature_scope(self.recovery, FEATURE_ID)
        feature = registry["features"].get(FEATURE_ID)
        if not feature:
            return True
        if not (confirm or self.recovery.ui.confirm)(
                "Remove the independently owned {} files and stop only their verified process?".format(
                    FEATURE_LABEL)):
            return False
        was_active = feature.get("transaction_state") == "active"
        if was_active and not self.disable(confirm=lambda _message: True):
            return False
        registry_path, registry = _read_registry_metadata(self.bootstrap, self.app_root)
        _verify_feature_scope(self.recovery, FEATURE_ID)
        feature = registry["features"].get(FEATURE_ID)
        if FEATURE_ID == "fluidd" and feature.get("presentation"):
            restore_registered_fluidd_route(self.app_root, registry=registry)
        resources = feature.get("service_resources", [])
        if any(item.get("path") in (PROCD_START_LINK, PROCD_STOP_LINK)
               for item in resources):
            raise FeatureError("Fluidd boot links remain enabled after disable")
        udisk_root = os.path.dirname(self.app_root)
        journal_path = _write_procd_journal(self.bootstrap, udisk_root, {
            "schema": 1, "feature": FEATURE_ID,
            "transaction": secrets.token_hex(16),
            "operation": "remove", "phase": "prepared",
            "prior_registry_digest": self.bootstrap.registry_digest(registry),
            "prior_feature": json.loads(json.dumps(feature)),
        })
        _set_procd_state(self.bootstrap, self.app_root, registry_path,
                         registry, False, [])
        if fault_hook:
            fault_hook("service-unregistered")
        init_entry = next((item for item in resources
                           if item.get("path") == PROCD_INIT), None)
        if init_entry is not None:
            _verify_procd_entry(init_entry)
            os.unlink(PROCD_INIT)
        if fault_hook:
            fault_hook("service-definition-removed")
        removed = self.recovery.transact_static_feature(
            "remove", FEATURE_ID, confirm=lambda _message: True,
            fault_hook=fault_hook)
        if removed:
            _clear_procd_journal(self.bootstrap, journal_path, udisk_root)
        return removed


class CompanionLifecycle(FluiddLifecycle):
    """Pinned upstream applications, managed by the shared procd transaction."""

    def install_and_activate(self, *, confirm=None, api_key=None):
        _path, registry = _read_registry_metadata(self.bootstrap, self.app_root)
        if FEATURE_ID in registry["features"]:
            raise FeatureError("The companion is already installed.")
        return self._publish("install", registry, confirm=confirm, api_key=api_key)

    def update(self, *, confirm=None):
        _path, registry = _read_registry_metadata(self.bootstrap, self.app_root)
        if FEATURE_ID not in registry["features"]:
            raise FeatureError("The companion is not installed.")
        return self._publish("update", registry, confirm=confirm)

    def activate(self, *, confirm=None, fault_hook=None, prepared_evidence=None):
        return activate_procd(self.app_root, self.recovery, confirm=confirm,
                              fault_hook=fault_hook, prepared_evidence=prepared_evidence)

    def _publish(self, action, registry, *, confirm=None, api_key=None):
        import tempfile
        package = _companion_package(self.app_root, registry)
        companion_path = _feature_release_source(
            registry, self.app_root, FEATURE_ID, "scripts/stock-first-companions.py")
        companions = _import(companion_path, "stock_first_companion_plan")
        if not package.compatible():
            raise FeatureError("The pinned companion requires ARMv7 Linux with glibc 2.29 or newer.")
        state = os.path.join(self.recovery.udisk_root, "stock-first-companion-data", FEATURE_ID)
        if action == "update":
            api_key = package.private_state(state, FEATURE_ID, companions)
        if not companions.check_native_readiness(package.native_request, api_key):
            raise FeatureError("Native Moonraker did not accept the companion credentials.")
        if not (confirm or self.recovery.ui.confirm)(
                "{} connects to its external service when enabled. {} the pinned companion "
                "and preserve native Moonraker configuration?".format(FEATURE_LABEL, action.capitalize())):
            return False
        def source(relative):
            if relative in ("scripts/stock-first-companions.py",
                            "scripts/companion-" + FEATURE_ID + "-lock.json"):
                return _feature_release_source(registry, self.app_root, FEATURE_ID, relative)
            return _core_owned_source(registry, self.app_root, relative)
        if action == "update" and package.installed_package_matches(
                FEATURE_ID, registry, companions, source):
            # A matching manifest is only a candidate for reuse. Verify the
            # complete owned feature under the lock before reporting no change.
            with self.bootstrap.operation_lock(self.recovery.udisk_root):
                self.recovery._require_no_owned_exchange()
                _path, current = _read_registry_metadata(self.bootstrap, self.app_root)
                if current != registry:
                    raise FeatureError("Companion ownership changed during update.")
                self.recovery._verify_feature_scope(FEATURE_ID, verify_recovery_support=False)
            self.recovery.ui.progress(
                "{} already has the verified pinned package; no files changed.".format(FEATURE_LABEL))
            return True
        prepared_evidence = {}
        with tempfile.TemporaryDirectory(prefix=".stock-first-companion-",
                                         dir=self.recovery.udisk_root) as stage:
            files = package.prepare(FEATURE_ID, self.app_root, stage, companions, source,
                                    registry=registry, core=self.recovery.bootstrap)
            if action == "install":
                package.create_private_state(state, FEATURE_ID, companions, api_key)
            was_active = (action == "update" and
                          registry["features"][FEATURE_ID]["transaction_state"] == "active")
            if was_active and not self.disable(confirm=lambda _message: True):
                return False
            try:
                result = self.recovery.transact_static_feature(
                    action, FEATURE_ID, version=FEATURE_VERSION, files=files, payload_root=stage,
                    adopt_prepared_tree=True, verified_output=prepared_evidence,
                    confirm=lambda _message: True)
            except BaseException:
                if was_active:
                    self.activate(confirm=lambda _message: True)
                raise
            if not result:
                if was_active:
                    self.activate(confirm=lambda _message: True)
                return False
        if action == "install" or was_active:
            return self.activate(confirm=lambda _message: True,
                                 prepared_evidence=prepared_evidence)
        return True


class MainsailLifecycle(FluiddLifecycle):
    """Independent Mainsail profile using the same proven transaction engine."""

    def _profile_call(self, method, *args, **kwargs):
        with feature_profile("mainsail"):
            return getattr(super(MainsailLifecycle, self), method)(*args, **kwargs)

    def install_and_activate(self, *args, **kwargs):
        return self._profile_call("install_and_activate", *args, **kwargs)

    def health(self, *args, **kwargs):
        return self._profile_call("health", *args, **kwargs)

    def activate(self, *args, **kwargs):
        return self._profile_call("activate", *args, **kwargs)

    def disable(self, *args, **kwargs):
        return self._profile_call("disable", *args, **kwargs)

    def update(self, *args, **kwargs):
        return self._profile_call("update", *args, **kwargs)

    def remove(self, *args, **kwargs):
        return self._profile_call("remove", *args, **kwargs)


class CameraLifecycle(FluiddLifecycle):
    """Pinned native-source camera package using shared transactions/recovery."""

    def _profile_call(self, callback, *args, **kwargs):
        with feature_profile("camera"):
            return callback(*args, **kwargs)

    def _camera_sources(self, registry):
        mapping = {
            "gateway.py": "camera-gateway.py",
            "server.py": "camera-server.py",
            "viewer.html": "camera-viewer.html",
            "viewer.css": "camera-viewer.css",
            "viewer.js": "camera-viewer.js",
        }
        result = {}
        for name, payload in mapping.items():
            source = _feature_release_source(
                registry, self.app_root, "camera",
                "scripts/stock-first-feature-payload/" + payload)
            data = read_file(source)
            if len(data) > MAX_FILE_BYTES:
                raise FeatureError("A retained camera component exceeds its size limit")
            result[name] = data
        return result

    def _camera_identity(self):
        _path, registry = _read_registry_metadata(self.bootstrap, self.app_root)
        return _read_camera_identity(self.bootstrap, self.app_root, registry)

    def _webcam_client(self, registry, *, verify_content=True, timeout=3.0):
        source = _core_owned_source(
            registry, self.app_root,
            "scripts/stock-first-feature-payload/camera-webcam-registry.py",
            verify_content=verify_content)
        module = _import(source, "stock_first_camera_webcam_registry")
        return module.MoonrakerWebcamRegistry(timeout=timeout)

    def _camera_route_module(self, registry):
        source = _core_owned_source(
            registry, self.app_root,
            "scripts/stock-first-feature-payload/camera-nginx-routes.py")
        return _import(source, "stock_first_camera_nginx_routes")

    def _capture_camera_route_receipt(self, registry):
        """Capture only a native nginx file that passed the approved stock check."""
        if self.bootstrap.run_checker(self.app_root, print_output=False) != 0:
            raise FeatureError(
                "Approved stock integrity must pass before registering the native camera route")
        routes = self._camera_route_module(registry)
        routes.check_nginx()
        return routes.read_receipt()

    def _enable_camera_route(self, registry=None, *, fault_hook=None, verify_stock=True):
        with self.bootstrap.operation_lock(os.path.dirname(self.app_root)):
            _path, current = _read_registry_metadata(self.bootstrap, self.app_root)
            feature = current["features"].get(FEATURE_ID)
            route = feature.get("nginx_route") if isinstance(feature, dict) else None
            if not isinstance(route, dict):
                raise FeatureError("Camera route has no verified native nginx recovery receipt")
            module = self._camera_route_module(current)
            module.enable_route(
                route, fault_hook=(lambda phase: fault_hook("nginx-" + phase)) if fault_hook else None)
            try:
                # The route helper checks the exact registered native bytes,
                # metadata and nginx syntax. A routine enable changes only
                # this route; installs and updates retain the broader audit.
                _current, state = module._validate_live(module.NGINX_CONFIG_PATH, route)
                if state != "routed":
                    raise FeatureError("The registered camera route did not activate")
                if verify_stock and self.bootstrap.run_checker(
                        self.app_root, print_output=False, operation_scoped=True) != 0:
                    raise FeatureError("Stock integrity did not verify after enabling the camera route")
            except BaseException:
                module.disable_route(route)
                raise

    def _disable_camera_route(self, registry=None, *, fault_hook=None):
        with self.bootstrap.operation_lock(os.path.dirname(self.app_root)):
            _path, current = _read_registry_metadata(
                self.bootstrap, self.app_root)
            if registry is not None and current != registry:
                raise FeatureError(
                    "Camera ownership metadata changed before route restoration")
            feature = current["features"].get(FEATURE_ID)
            route = feature.get("nginx_route") if isinstance(feature, dict) else None
            routes = self._camera_route_module(current)
            if route is None:
                # Legacy camera packages did not own a 4408 route. Accept only
                # a clean native server; do not adopt an unknown route as ours.
                routes.read_receipt()
                return False
            if not isinstance(route, dict):
                raise FeatureError("Camera route ownership receipt is malformed")
            result = routes.disable_route(
                route, fault_hook=(lambda phase: fault_hook("nginx-" + phase)) if fault_hook else None)
            # disable_route validates the exact registered native file receipt,
            # preserves metadata, runs nginx -t, reloads nginx, and clears its
            # own durable journal. A comprehensive firmware-wide audit here is
            # unrelated to this exact route transaction and can make a routine
            # disable exceed its 15-second limit.
            routes.restore_original_timestamps(route)
            return result

    def _ensure_webcam_record(self, *, enabled=True):
        return _camera_webcam_transaction(
            self.app_root, "ensure", enabled=enabled)

    def install_and_activate(self, binary_path, *, printer_host,
                             expected_sha256=None, confirm=None, fault_hook=None):
        return self._profile_call(
            self._install_camera, binary_path, printer_host=printer_host,
            expected_sha256=expected_sha256, confirm=confirm,
            fault_hook=fault_hook)

    def _install_camera(self, binary_path, *, printer_host, expected_sha256,
                        confirm, fault_hook):
        expected_sha256 = expected_sha256 or EXPECTED_PACKAGE_SHA256
        _registry_path, registry = _read_registry_metadata(self.bootstrap, self.app_root)
        if FEATURE_ID in registry["features"]:
            raise FeatureError("Camera Support is already installed; use its update flow")
        # Fail before publishing any files if native Moonraker does not
        # authorize this service's exact webcam API path.
        owner_id = str(uuid.uuid4())
        self._webcam_client(registry).preflight_install(owner_id)
        files = prepare_camera_files(
            binary_path, printer_host, expected_sha256=expected_sha256,
            source_files=self._camera_sources(registry), owner_id=owner_id)
        route_receipt = self._capture_camera_route_receipt(registry)
        if not (confirm or self.recovery.ui.confirm)(
                "Install and enable pinned go2rtc Camera Support with the native Creality camera source?"):
            return False
        if not self.recovery.transact_static_feature(
                "install", FEATURE_ID, version=FEATURE_VERSION, files=files,
                confirm=lambda _message: True, fault_hook=fault_hook,
                feature_metadata={"webcam": None, "nginx_route": route_receipt}):
            raise FeatureError("Camera Support files were not transactionally installed")
        try:
            saved = self._ensure_webcam_record(enabled=True)
            if not activate_procd(self.app_root, self.recovery,
                                  confirm=lambda _message: True,
                                  fault_hook=fault_hook):
                raise FeatureError("The camera service did not reach its verified active state")
            self._enable_camera_route(fault_hook=fault_hook)
            return True
        except BaseException as error:
            try:
                self.recovery._require_no_owned_exchange()
                _registry_path, registry = _read_registry_metadata(self.bootstrap, self.app_root)
                feature = registry["features"].get(FEATURE_ID)
                if feature and feature.get("transaction_state") == "active":
                    if not disable_procd(self.app_root, self.recovery,
                                         confirm=lambda _message: True):
                        raise FeatureError("The camera service could not be disabled during rollback")
                _path, registry = _read_registry_metadata(self.bootstrap, self.app_root)
                if registry["features"].get(FEATURE_ID, {}).get("nginx_route"):
                    self._disable_camera_route(registry)
                _camera_webcam_transaction(self.app_root, "remove")
                current = _read_registry_metadata(self.bootstrap, self.app_root)[1]
                feature = current["features"].get(FEATURE_ID)
                if feature and feature.get("transaction_state") == "disabled":
                    self.recovery.transact_static_feature(
                        "remove", FEATURE_ID, confirm=lambda _message: True)
            except Exception as rollback_error:
                raise FeatureError(
                    "Camera installation failed and exact rollback needs recovery: {}".format(
                        rollback_error)) from error
            raise FeatureError("Camera installation failed; its owned record and files were rolled back") from error

    def health(self, *args, **kwargs):
        return self._profile_call(self._camera_health, *args, **kwargs)

    def _camera_health(self, *args, **kwargs):
        if not super(CameraLifecycle, self).health(*args, **kwargs):
            return False
        try:
            _path, registry = _read_registry_metadata(self.bootstrap, self.app_root)
            feature = registry["features"].get(FEATURE_ID)
            if not isinstance(feature, dict) or not isinstance(feature.get("webcam"), dict):
                return False
            identity = _read_camera_identity(self.bootstrap, self.app_root, registry)
            return self._webcam_client(
                registry, verify_content=False, timeout=0.75).verify_owned(
                identity["owner_id"], feature["webcam"])
        except (FeatureError, OSError, RuntimeError, ValueError, KeyError):
            return False

    def activate(self, *args, **kwargs):
        return self._profile_call(self._activate_camera, *args, **kwargs)

    def _activate_camera(self, *, confirm=None, fault_hook=None, verify_stock=False):
        _path, registry = _read_registry_metadata(self.bootstrap, self.app_root)
        feature = registry["features"].get(FEATURE_ID)
        if not feature:
            raise FeatureError("Camera Support is not installed")
        if feature.get("transaction_state") == "active":
            raise FeatureError("Camera Support is already enabled or has stale service state")
        if not (confirm or self.recovery.ui.confirm)(
                "Enable and start Camera Support with its verified native webcam record?"):
            return False
        saved = self._ensure_webcam_record(enabled=True)
        try:
            if not activate_procd(self.app_root, self.recovery,
                                  confirm=lambda _message: True,
                                  fault_hook=fault_hook):
                raise FeatureError("The camera service did not reach its verified active state")
            self._enable_camera_route(registry, fault_hook=fault_hook, verify_stock=verify_stock)
            return True
        except BaseException as error:
            try:
                self.recovery._require_no_owned_exchange()
                _path, current = _read_registry_metadata(self.bootstrap, self.app_root)
                # Stop the camera before removing its native webcam record.
                # Registry validation requires active Camera Support to retain
                # that record; removing it first can strand the service and
                # leave a journal that masks the original route error.
                if not disable_procd(self.app_root, self.recovery,
                                     confirm=lambda _message: True):
                    raise FeatureError("The camera service could not be disabled during rollback")
                if current["features"].get(FEATURE_ID, {}).get("nginx_route"):
                    self._disable_camera_route(current)
                update_camera_record_enabled(self.app_root, False)
            except Exception as rollback_error:
                raise FeatureError(
                    "Camera activation failed; the webcam record needs recovery: {}".format(
                        rollback_error)) from error
            raise

    def disable(self, *args, **kwargs):
        return self._profile_call(self._disable_camera, *args, **kwargs)

    def _disable_camera(self, *, confirm=None, **kwargs):
        _path, registry = _read_registry_metadata(self.bootstrap, self.app_root)
        feature = registry["features"].get(FEATURE_ID)
        if not feature:
            raise FeatureError("Camera Support is not installed")
        was_active = feature.get("transaction_state") == "active"
        prompt = confirm or self.recovery.ui.confirm
        if was_active and not prompt(_disable_procd_confirmation()):
            return False
        if not was_active:
            _verify_feature_scope(self.recovery, FEATURE_ID)
        started = time.perf_counter()
        disable_completed = False
        try:
            with _defer_sigint() as interrupt:
                if was_active and not super(CameraLifecycle, self).disable(
                        confirm=lambda _message: True, **kwargs):
                    return False
                _path, registry = _read_registry_metadata(
                    self.bootstrap, self.app_root)
                self._disable_camera_route(
                    registry, fault_hook=kwargs.get("fault_hook"))
                feature = registry["features"].get(FEATURE_ID)
                saved = feature.get("webcam") if isinstance(feature, dict) else None
                if saved is None:
                    _camera_webcam_transaction(self.app_root, "remove")
                else:
                    update_camera_record_enabled(self.app_root, False)
                final = _read_registry_metadata(self.bootstrap, self.app_root)[1]
                disabled = final["features"].get(FEATURE_ID)
                if (not isinstance(disabled, dict) or
                        disabled.get("transaction_state") != "disabled" or
                        disabled.get("service_resources") != []):
                    raise FeatureError(
                        "Camera Support did not reach its verified disabled state")
                # If Ctrl+C arrives after the verified transaction but while
                # returning to the menu, preserve the completed disabled state
                # instead of treating a late interrupt as a reason to reactivate.
                disable_completed = True
            _report_procd_timing(
                self.recovery, "camera disable total", time.perf_counter() - started)
            if interrupt["requested"]:
                self.recovery.ui.status(
                    "WARN", "Ctrl+C was received during the protected transaction; "
                    "Camera Support disable completed before returning to the menu.")
            return True
        except BaseException as error:
            if was_active and not disable_completed:
                try:
                    # A stop journal can exist if cancellation or a command
                    # failure occurred during service publication. Use the
                    # journaled prior state; never infer it from process names.
                    procd_journal = os.path.join(
                        os.path.dirname(self.app_root), PROCD_JOURNAL)
                    if os.path.lexists(procd_journal):
                        recover_procd_transaction(self.app_root, self.app_root)
                    current = _read_registry_metadata(
                        self.bootstrap, self.app_root)[1]
                    current_feature = current["features"].get(FEATURE_ID)
                    if (isinstance(current_feature, dict) and
                            current_feature.get("transaction_state") == "disabled"):
                        if current_feature.get("nginx_route"):
                            self._enable_camera_route(current)
                        if not super(CameraLifecycle, self).activate(
                                confirm=lambda _message: True):
                            raise FeatureError(
                                "The prior camera service state could not be restored")
                        if current_feature.get("webcam") is not None:
                            update_camera_record_enabled(self.app_root, True)
                    restored = _read_registry_metadata(
                        self.bootstrap, self.app_root)[1]["features"].get(FEATURE_ID)
                    if (not isinstance(restored, dict) or
                            restored.get("transaction_state") != "active"):
                        raise FeatureError(
                            "The prior active camera state was not restored")
                except Exception as rollback_error:
                    raise FeatureError(
                        "Camera disable failed; the prior active state needs recovery: {}".format(
                            rollback_error)) from error
            raise

    def update(self, binary_path, *, printer_host, expected_sha256=None,
               confirm=None, fault_hook=None):
        return self._profile_call(
            self._update_camera, binary_path, printer_host=printer_host,
            expected_sha256=expected_sha256, confirm=confirm,
            fault_hook=fault_hook)

    def _update_camera(self, binary_path, *, printer_host, expected_sha256,
                       confirm, fault_hook):
        expected_sha256 = expected_sha256 or EXPECTED_PACKAGE_SHA256
        _registry_path, registry = _read_registry_metadata(self.bootstrap, self.app_root)
        feature = registry["features"].get(FEATURE_ID)
        if not feature:
            raise FeatureError("Camera Support is not installed")
        if expected_sha256 != EXPECTED_PACKAGE_SHA256:
            raise FeatureError("Only the pinned official go2rtc ARM release is accepted")
        identity = self._camera_identity()
        if printer_host.lower() != identity["printer_host"].lower():
            raise FeatureError("Changing the camera host requires a separate identity migration")
        if not (confirm or self.recovery.ui.confirm)(
                "Update independently owned Camera Support and preserve native Creality services?"):
            return False
        files = prepare_camera_files(
            binary_path, printer_host, expected_sha256=expected_sha256,
            source_files=self._camera_sources(registry),
            owner_id=self._camera_identity()["owner_id"])
        was_active = feature.get("transaction_state") == "active"
        route_receipt = feature.get("nginx_route")
        if route_receipt is None:
            route_receipt = self._capture_camera_route_receipt(registry)
        elif not isinstance(route_receipt, dict):
            raise FeatureError("Camera update is blocked by a malformed nginx recovery receipt")
        self._camera_route_module(registry).check_nginx()
        if was_active and not self.disable(confirm=lambda _message: True):
            return False
        _path, registry = _read_registry_metadata(self.bootstrap, self.app_root)
        feature = registry["features"][FEATURE_ID]
        if not self.recovery.transact_static_feature(
                "update", FEATURE_ID, version=FEATURE_VERSION, files=files,
                confirm=lambda _message: True, fault_hook=fault_hook,
                feature_metadata={"webcam": (feature.get("webcam")
                                               if not was_active else None),
                                  "nginx_route": route_receipt}):
            if was_active:
                self.activate(confirm=lambda _message: True)
            return False
        if was_active:
            return self.activate(confirm=lambda _message: True, verify_stock=True)
        return True

    def remove(self, *, confirm=None, fault_hook=None):
        return self._profile_call(self._remove_camera, confirm=confirm,
                                  fault_hook=fault_hook)

    def _remove_camera(self, *, confirm=None, fault_hook=None):
        _path, registry = _read_registry_metadata(self.bootstrap, self.app_root)
        feature = registry["features"].get(FEATURE_ID)
        if not feature:
            return True
        if not (confirm or self.recovery.ui.confirm)(
                "Remove Camera Support, its exact native webcam record and only its owned files?"):
            return False
        if feature.get("transaction_state") == "active":
            if not self._disable_camera(confirm=lambda _message: True):
                return False
        _path, registry = _read_registry_metadata(self.bootstrap, self.app_root)
        feature = registry["features"][FEATURE_ID]
        route_receipt = feature.get("nginx_route")
        self._disable_camera_route(registry)
        identity = self._camera_identity()
        routes = self._camera_route_module(registry)
        _camera_webcam_transaction(self.app_root, "remove")
        result = super(CameraLifecycle, self).remove(
            confirm=lambda _message: True, fault_hook=fault_hook)
        if result and isinstance(route_receipt, dict):
            routes.restore_original_timestamps(route_receipt)
        return result


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--check-fluidd-enabled", action="store_true")
    modes.add_argument("--supervise-fluidd", action="store_true")
    modes.add_argument("--check-mainsail-enabled", action="store_true")
    modes.add_argument("--supervise-mainsail", action="store_true")
    modes.add_argument("--check-camera-enabled", action="store_true")
    modes.add_argument("--supervise-camera", action="store_true")
    modes.add_argument("--check-timelapse-standalone-enabled", action="store_true")
    modes.add_argument("--supervise-timelapse-standalone", action="store_true")
    modes.add_argument("--supervise-github-backup", action="store_true")
    modes.add_argument("--supervise-octoeverywhere", action="store_true")
    modes.add_argument("--supervise-mobileraker", action="store_true")
    modes.add_argument("--restore-fluidd-route", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.check_mainsail_enabled or args.supervise_mainsail:
            configure_feature("mainsail")
        if args.check_camera_enabled or args.supervise_camera:
            configure_feature("camera")
        if args.check_timelapse_standalone_enabled or args.supervise_timelapse_standalone:
            configure_feature("timelapse-standalone")
        if args.supervise_github_backup:
            configure_feature("github-backup")
        if args.supervise_octoeverywhere:
            configure_feature("octoeverywhere")
        if args.supervise_mobileraker:
            configure_feature("mobileraker")
        if args.restore_fluidd_route:
            configure_feature("fluidd")
            restore_registered_fluidd_route()
            return 0
        if args.check_fluidd_enabled:
            return 0 if _fluidd_service_enabled() else 1
        if (args.check_mainsail_enabled or args.check_camera_enabled or
                args.check_timelapse_standalone_enabled):
            return 0 if _fluidd_service_enabled() else 1
        return run_procd_fluidd()
    except Exception as error:
        print("Stock First {} service is not ready: {}".format(
            FEATURE_LABEL, error),
              file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
