#!/usr/bin/env python3
"""Owned timelapse integration and independent, fail-closed recovery.

The native component is never installed unless the running loader, effective
configuration, bytecode policy and native authorization can be established.
Only the exact receipt-bound configuration suffix and module link are managed.
"""

import sys

sys.dont_write_bytecode = True

import hashlib
import http.client
import importlib.util
import json
import os
import re
import stat
import subprocess
import time
import urllib.request

CONFIG = "/mnt/UDISK/printer_data/config/moonraker.conf"
MODULE = "/usr/share/moonraker/components/timelapse.py"
STATE = "/mnt/UDISK/.stock-first-timelapse-state"
CORE_SOURCE = "scripts/stock-first-feature-payload/timelapse-component.py"
CORE_LIFECYCLE = "scripts/stock-first-feature-payload/timelapse-lifecycle.py"
FEATURE_SOURCE = "features/timelapse/component.py"
VERSION = "1.0.0"
ENTRYPOINT = "/usr/share/moonraker/moonraker.py"
INIT = "/etc/init.d/moonraker"
API = "http://127.0.0.1:7125"
FFMPEG = "/usr/bin/ffmpeg"


def _read_owned(root, registry, relative, owner):
    entries = [entry for entry in registry["features"].get(owner, {}).get("owned_paths", [])
               if entry.get("path") == relative]
    path = os.path.join(root, *relative.split("/"))
    if len(entries) != 1 or os.path.realpath(path) != path:
        raise ValueError("Timelapse component ownership is unverified")
    info = os.lstat(path)
    entry = entries[0]
    if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or
            (info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)) !=
            (entry["uid"], entry["gid"], entry["mode"]) or
            info.st_uid != 0 or info.st_gid != 0 or info.st_mode & 0o022):
        raise ValueError("Timelapse component metadata changed")
    with open(path, "rb") as stream:
        data = stream.read(2 * 1024 * 1024 + 1)
    if len(data) > 2 * 1024 * 1024 or hashlib.sha256(data).hexdigest() != entry["sha256"]:
        raise ValueError("Timelapse component content changed")
    return path, data, entry["sha256"]


def _load_lifecycle(root, registry, recovery_root=None):
    if recovery_root is None:
        path, _data, _digest = _read_owned(root, registry, CORE_LIFECYCLE, "stock-first-core")
    else:
        entries = [item for item in registry["features"]["stock-first-core"]["owned_paths"]
                   if item.get("path") == CORE_LIFECYCLE]
        path = os.path.join(recovery_root, CORE_LIFECYCLE)
        if len(entries) != 1 or os.path.realpath(path) != path:
            raise ValueError("Independent timelapse transaction support is unverified")
        info = os.lstat(path)
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != 0 or
                info.st_gid != 0 or stat.S_IMODE(info.st_mode) != 0o700):
            raise ValueError("Independent timelapse transaction metadata differs")
        with open(path, "rb") as stream:
            data = stream.read(2 * 1024 * 1024 + 1)
        if len(data) > 2 * 1024 * 1024 or hashlib.sha256(data).hexdigest() != entries[0]["sha256"]:
            raise ValueError("Independent timelapse transaction content differs")
    spec = importlib.util.spec_from_file_location("stock_first_timelapse_files", path)
    if spec is None or spec.loader is None:
        raise ValueError("Independent timelapse recovery is unavailable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _transaction(root, registry, *, config=CONFIG, module=MODULE, state=STATE, lifecycle=None):
    lifecycle = lifecycle or _load_lifecycle(root, registry)
    source, _data, _digest = _read_owned(root, registry, FEATURE_SOURCE, "timelapse")
    return lifecycle.FileTransaction(config, module, source, os.path.join(state, "receipt.json"))


def inspect_registered(root, registry, *, config=CONFIG, module=MODULE, state=STATE,
                       lifecycle=None):
    """Return exact receipt evidence, including intermediate states for recovery."""
    feature = registry["features"].get("timelapse")
    journal = os.path.join(state, "receipt.json")
    if feature is None:
        if os.path.lexists(journal):
            raise ValueError("A timelapse receipt has no registered owner")
        return None
    if feature.get("version") != VERSION or feature.get("transaction_state") not in ("active", "disabled"):
        raise ValueError("Invalid timelapse feature state")
    if not os.path.lexists(journal):
        if feature["transaction_state"] == "active":
            raise ValueError("Active timelapse has no recovery receipt")
        return None
    lifecycle = lifecycle or _load_lifecycle(root, registry)
    tx = _transaction(root, registry, config=config, module=module, state=state,
                      lifecycle=lifecycle)
    receipt, original = tx._load()
    if os.path.lexists(tx.temporary):
        staged, _ = lifecycle._read(tx.temporary, lifecycle.LIMIT + len(lifecycle.BLOCK))
        if (receipt["state"] not in ("prepared", "removing") or
                not (original + lifecycle.BLOCK).startswith(staged)):
            raise ValueError("Unrecognized timelapse staging file")
    _source, _data, digest = _read_owned(root, registry, FEATURE_SOURCE, "timelapse")
    if receipt["source_sha256"] != digest:
        raise ValueError("Timelapse receipt does not bind the owned component")
    routed, linked = tx._state(receipt, original)
    allowed = {
        "prepared": {(False, False), (False, True), (True, True)},
        "staged": {(True, True)}, "installed": {(True, True)},
        "removing": {(True, True), (False, True), (False, False)},
        "restored": {(False, False)},
    }
    if (routed, linked) not in allowed[receipt["state"]]:
        raise ValueError("Timelapse transaction has an ambiguous filesystem state")
    return {"state": receipt["state"], "routed": routed, "linked": linked,
            "original_sha256": receipt["original_sha256"],
            "routed_sha256": receipt["routed_sha256"],
            "pending": not (feature["transaction_state"] == "active" and
                            receipt["state"] == "installed")}


def _api(path, method="GET", timeout=2):
    request = urllib.request.Request(API + path, method=method,
                                     headers={"Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        raw = response.read(512 * 1024 + 1)
    if len(raw) > 512 * 1024:
        raise ValueError("Native response exceeds the limit")
    result = json.loads(raw.decode("utf-8"))
    if not isinstance(result, dict) or "result" not in result:
        raise ValueError("Native response is invalid")
    return result["result"]


def _native_loader(proc="/proc", config=CONFIG, allow_missing=False):
    """Require one root-owned native process with the exact config and no pyc writes."""
    matches = []
    for pid in os.listdir(proc):
        if not pid.isdigit():
            continue
        try:
            with open(os.path.join(proc, pid, "cmdline"), "rb") as stream:
                args = stream.read(65536).split(b"\0")
            if ENTRYPOINT.encode() not in args:
                continue
            with open(os.path.join(proc, pid, "environ"), "rb") as stream:
                env = stream.read(1024 * 1024).split(b"\0")
            owner = os.stat(os.path.join(proc, pid)).st_uid
        except (FileNotFoundError, ProcessLookupError):
            continue
        configs = []
        for index, arg in enumerate(args):
            if arg in (b"-c", b"--configfile") and index + 1 < len(args):
                configs.append(args[index + 1])
            elif arg.startswith(b"--configfile="):
                configs.append(arg.split(b"=", 1)[1])
        if (owner != 0 or configs != [config.encode()] or
                not (b"-B" in args or b"PYTHONDONTWRITEBYTECODE=1" in env)):
            raise ValueError("Native Moonraker loader, configuration or bytecode policy is unverified")
        matches.append(pid)
    if not matches and allow_missing:
        return False
    if len(matches) != 1:
        raise ValueError("Exactly one verified native Moonraker process is required")
    return True


def _native_ready(expected, api=_api):
    info = api("/server/info")
    config = api("/server/config")
    if (not isinstance(info, dict) or info.get("klippy_connected") is not True or
            info.get("klippy_state") != "ready" or info.get("failed_components") != [] or
            not isinstance(info.get("components"), list) or not isinstance(config, dict) or
            not isinstance(config.get("config"), dict)):
        return False
    return (("timelapse" in info["components"]) == expected and
            ("timelapse" in config["config"]) == expected)


def _restart_and_verify(expected, restart, api=_api, sleep=time.sleep, clock=time.monotonic):
    # Never replay a restart after an ambiguous response.
    restart()
    deadline = clock() + 10
    while clock() < deadline:
        try:
            if _native_ready(expected, api):
                return
        except (OSError, ValueError):
            pass
        sleep(0.25)
    raise ValueError("Native Moonraker readiness was not confirmed after restart")


def _approved_references(bundle, manifest):
    """Read the verified references once within the locked operation."""
    references = {}
    for name in ("stock-baseline-v3.json", "stock-config-inventory-v3.json"):
        relative = "references/approved-v3/" + name
        with open(os.path.join(bundle, relative), "rb") as stream:
            raw = stream.read()
        if hashlib.sha256(raw).hexdigest() != manifest["files"][relative]:
            raise ValueError("Approved native reference differs")
        references[name] = json.loads(raw)
    return references


def _verified_native_file(path, entry):
    info = os.lstat(path)
    if (not entry or entry.get("type") != "file" or os.path.realpath(path) != path or
            not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or
            (info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)) !=
            (entry["uid"], entry["gid"], entry["mode"]) or info.st_uid != 0 or
            info.st_gid != 0 or info.st_mode & 0o022):
        raise ValueError("Native Moonraker file metadata is unverified")
    with open(path, "rb") as stream:
        data = stream.read(1024 * 1024 + 1)
    if len(data) > 1024 * 1024 or hashlib.sha256(data).hexdigest() != entry["sha256"]:
        raise ValueError("Native Moonraker file content is unverified")
    return data


def _verified_init(references):
    """Only retained, byte-identical native loader and init files are eligible."""
    reference = references["stock-baseline-v3.json"]["firmware"]
    for path in (ENTRYPOINT, "/usr/share/moonraker/server.py",
                 "/usr/share/moonraker/components/__init__.py"):
        _verified_native_file(path, reference.get(path))
    data = _verified_native_file(INIT, reference.get(INIT))
    lines = [line.strip() for line in data.splitlines()
             if line.strip() and not line.lstrip().startswith(b"#")]
    bytecode_disabled = any(
        re.search(rb"(?:^|\s)(?:export\s+)?PYTHONDONTWRITEBYTECODE=1(?:\s|$)", line) or
        (b"python" in line.lower() and re.search(rb"(?:^|\s)-B(?:\s|$)", line))
        for line in lines)
    if (b"moonraker" not in data.lower() or
            not bytecode_disabled):
        raise ValueError("Native Moonraker init or bytecode policy is unverified")
    return reference[INIT]["sha256"]


def _native_restart(references):
    _verified_init(references)
    running = _native_loader(allow_missing=True)
    # This is the stock service control, not an authentication-policy change.
    # A timeout is ambiguous and must be handled through independent recovery.
    try:
        subprocess.run([INIT, "restart" if running else "start"], check=True, timeout=10,
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL)
    except subprocess.SubprocessError as error:
        raise ValueError("Native Moonraker service control is unverified; use recovery") from error


def _camera_ready(manager, registry):
    camera = registry["features"].get("camera")
    if not camera or camera.get("transaction_state") != "active":
        raise ValueError("The existing Camera Support feature must be active")
    relative = "scripts/stock-first-feature-service.py"
    path, _data, _digest = _read_owned(manager.app_root, registry, relative, "stock-first-core")
    spec = importlib.util.spec_from_file_location("stock_first_timelapse_camera", path)
    if spec is None or spec.loader is None:
        raise ValueError("Camera Support verification is unavailable")
    service = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(service)
    with service.feature_profile("camera"):
        if not service.procd_health(manager.app_root, manager.bootstrap, manager):
            raise ValueError("The existing Camera Support service is not healthy")
    connection = http.client.HTTPConnection("127.0.0.1", 1984, timeout=2)
    try:
        connection.request("GET", "/api/frame.jpeg?src=k2plus")
        response = connection.getresponse()
        data = response.read(8 * 1024 * 1024 + 1)
        if (response.status != 200 or len(data) > 8 * 1024 * 1024 or
                not data.startswith(b"\xff\xd8") or not data.endswith(b"\xff\xd9")):
            raise ValueError("The fixed camera snapshot is unavailable")
    finally:
        connection.close()


def _encoder_ready():
    info = os.lstat(FFMPEG)
    if (os.path.realpath(FFMPEG) != FFMPEG or not stat.S_ISREG(info.st_mode) or
            info.st_uid != 0 or info.st_gid != 0 or info.st_mode & 0o022 or
            not info.st_mode & 0o111):
        raise ValueError("The native FFmpeg executable is unverified")
    try:
        result = subprocess.run([FFMPEG, "-hide_banner", "-encoders"], check=True,
                                timeout=3, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    except subprocess.SubprocessError as error:
        raise ValueError("FFmpeg encoder support is unavailable") from error
    if b"libx264" not in result.stdout:
        raise ValueError("The required FFmpeg H.264 encoder is unavailable")


def _state_directory():
    try:
        os.mkdir(STATE, 0o700)
        fd = os.open(os.path.dirname(STATE), os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    except FileExistsError:
        pass
    info = os.lstat(STATE)
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_gid != 0 or
            stat.S_IMODE(info.st_mode) != 0o700 or os.path.realpath(STATE) != STATE):
        raise ValueError("Timelapse recovery directory is unsafe")


def _cleanup_state():
    """Remove only the verified lock after the receipt has been removed."""
    _state_directory()
    receipt = os.path.join(STATE, "receipt.json")
    if os.path.lexists(receipt):
        return
    lock = receipt + ".lock"
    if os.path.lexists(lock):
        info = os.lstat(lock)
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != 0 or
                info.st_gid != 0 or stat.S_IMODE(info.st_mode) != 0o600 or info.st_size):
            raise ValueError("Timelapse lock metadata changed")
        os.unlink(lock)
    if not os.listdir(STATE):
        os.rmdir(STATE)
    fd = os.open(os.path.dirname(STATE), os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


class Coordinator:
    """Use the shared lock, ownership registry and live safety gates."""

    def __init__(self, app_root, manager, recovery_root=None):
        self.root = app_root
        self.manager = manager
        self.core = manager.bootstrap
        self.references = None
        self.recovery_root = recovery_root

    def _registry(self):
        path = os.path.join(self.root, self.core.REGISTRY_NAME)
        self.core.secure_file(path)
        registry = self.core.load_json_unique(path)
        self.core.validate_registry_data(registry, self.root, verify_files=False)
        return registry

    def _safe(self):
        safe, reason = self.manager._activity_status()
        if not safe:
            raise ValueError("Printer state is not safe: " + reason)
        healthy, reason = self.manager.native_check()
        if not healthy:
            raise ValueError("Native services are not ready: " + reason)

    def _preflight(self):
        # Also verifies the installed feature, independent support and history.
        registry, history, identity = self.manager._verify_static_feature_preconditions(
            "timelapse", return_context=True)
        bundle, manifest = self.manager._retained_bundle(
            audit_live=False, installed_support_verified=True, history=history, identity=identity)
        self.references = _approved_references(bundle, manifest)
        return registry

    def _publish_state(self, registry, state):
        replacement = json.loads(json.dumps(registry))
        replacement["features"]["timelapse"]["transaction_state"] = state
        path = os.path.join(self.root, self.core.REGISTRY_NAME)
        self.core.atomic_registry_update(path, self.root, replacement,
                                         self.core.registry_digest(replacement))
        return replacement

    def _confirm(self, message):
        return self.manager.ui.confirm(message)

    def activate(self):
        with self.core.operation_lock(self.manager.udisk_root):
            self.manager._require_no_owned_exchange()
            registry = self._preflight()
            feature = registry["features"].get("timelapse")
            if not feature or feature["transaction_state"] != "disabled":
                raise ValueError("Timelapse is not installed and disabled")
            if inspect_registered(self.root, registry) is not None:
                raise ValueError("Resolve the pending timelapse transaction first")
            _camera_ready(self.manager, registry)
            _encoder_ready()
            _native_loader()
            init_digest = _verified_init(self.references)
            if not _native_ready(False):
                raise ValueError("An existing native timelapse component cannot be replaced")
            lifecycle = _load_lifecycle(self.root, registry)
            source, _data, source_digest = _read_owned(self.root, registry, FEATURE_SOURCE, "timelapse")
            original, _info = lifecycle._read(CONFIG, lifecycle.LIMIT)
            config_digest = lifecycle.digest(original)
            expected = self.references["stock-config-inventory-v3.json"].get(CONFIG)
            if (not expected or expected.get("type") != "file" or
                    expected.get("sha256") != config_digest or
                    (expected["uid"], expected["gid"], expected["mode"]) !=
                    (_info.st_uid, _info.st_gid, stat.S_IMODE(_info.st_mode))):
                raise ValueError("Native Moonraker configuration differs from the approved reference")
            if not self._confirm(
                    "Enable passive timelapse? This adds the fixed [timelapse] section to "
                    + CONFIG + " (SHA-256 " + config_digest + "), links " + MODULE +
                    " to " + source + ", and restarts only native Moonraker. "
                    "The verified native init script has SHA-256 " + init_digest + ". "
                    "The original configuration and metadata are retained for rollback. "
                    "No printer movement is requested."):
                return False
            self._safe()
            _native_loader()
            _verified_init(self.references)
            _state_directory()
            tx = _transaction(self.root, registry, lifecycle=lifecycle)
            tx.install(config_digest, source_digest, native_section_absent=True,
                       bytecode_disabled=True, recovery_ready=True)
            native_confirmed = False
            try:
                self._safe()
                _verified_init(self.references)
                _restart_and_verify(True, lambda: _native_restart(self.references))
                native_confirmed = True
                tx.commit(native_verified=True)
                self._publish_state(registry, "active")
            except BaseException:
                # An ambiguous restart must never be replayed automatically.
                # Independent recovery retains the receipt until native
                # restoration can be explicitly authorized and verified.
                if (not native_confirmed or
                        self._registry()["features"]["timelapse"]["transaction_state"] == "active"):
                    raise
                self._safe()
                tx.rollback()
                self._safe()
                _verified_init(self.references)
                _restart_and_verify(False, lambda: _native_restart(self.references))
                tx.finish_restore(native_verified=True)
                _cleanup_state()
                raise
            return True

    def disable(self, *, _lock_held=False, _approved=False):
        import contextlib
        lock = contextlib.nullcontext() if _lock_held else self.core.operation_lock(self.manager.udisk_root)
        with lock:
            self.manager._require_no_owned_exchange()
            registry = self._preflight()
            feature = registry["features"].get("timelapse")
            lifecycle = _load_lifecycle(self.root, registry, self.recovery_root)
            evidence = inspect_registered(self.root, registry, lifecycle=lifecycle)
            if not feature or feature["transaction_state"] != "active" or not evidence or evidence["pending"]:
                raise ValueError("Timelapse is not in a verified active state")
            _native_loader()
            _verified_init(self.references)
            if not _approved and not self._confirm(
                    "Disable timelapse, restore the recorded original " + CONFIG +
                    " and remove its exact component link. This restarts only native Moonraker."):
                return False
            self._safe()
            tx = _transaction(self.root, registry, lifecycle=lifecycle)
            tx.remove()
            self._safe()
            _verified_init(self.references)
            _restart_and_verify(False, lambda: _native_restart(self.references))
            self._publish_state(registry, "disabled")
            tx.finish_restore(native_verified=True)
            _cleanup_state()
            return True

    def health(self):
        registry = self._registry()
        evidence = inspect_registered(self.root, registry)
        active = registry["features"]["timelapse"]["transaction_state"] == "active"
        return (not evidence or not evidence["pending"]) and _native_ready(active)

    def pending(self):
        registry = self._registry()
        lifecycle = _load_lifecycle(self.root, registry, self.recovery_root)
        evidence = inspect_registered(self.root, registry, lifecycle=lifecycle)
        return bool(evidence and evidence["pending"])

    def recover(self):
        """Converge interrupted activation/removal to disabled, after explicit consent."""
        with self.core.operation_lock(self.manager.udisk_root):
            safe, reason = self.manager._activity_status()
            if not safe:
                raise ValueError("Printer state is not safe: " + reason)
            registry = self._registry()
            lifecycle = _load_lifecycle(self.root, registry, self.recovery_root)
            evidence = inspect_registered(self.root, registry, lifecycle=lifecycle)
            if not evidence or not evidence["pending"]:
                raise ValueError("No verified pending timelapse transaction")
            bundle, manifest = self.manager._retained_bundle(audit_live=False)
            self.references = _approved_references(bundle, manifest)
            _native_loader(allow_missing=True)
            init_digest = _verified_init(self.references)
            if not self._confirm("Recover the interrupted timelapse transaction by restoring " +
                                 CONFIG + " and starting or restarting only native Moonraker "
                                 "(verified init SHA-256 " + init_digest + ")?"):
                return False
            safe, reason = self.manager._activity_status()
            if not safe:
                raise ValueError("Printer state is not safe: " + reason)
            tx = _transaction(self.root, registry, lifecycle=lifecycle)
            if evidence["state"] in ("staged", "installed"):
                tx.rollback()
            else:
                tx.recover()
            safe, reason = self.manager._activity_status()
            if not safe:
                raise ValueError("Printer state is not safe: " + reason)
            _restart_and_verify(False, lambda: _native_restart(self.references))
            if registry["features"]["timelapse"]["transaction_state"] != "disabled":
                self._publish_state(registry, "disabled")
            tx.finish_restore(native_verified=True)
            _cleanup_state()
            return True
