#!/usr/bin/env python3
"""Read-only Stock First development menu."""

import sys

sys.dont_write_bytecode = True
import importlib.util
import json
import os
import re
import time
from collections import deque


_LOG_SECRET_VALUE = re.compile(
    r"(?i)([\"']?\b(?:password|passwd|secret|credential|api[ _-]?key|"
    r"[\w-]*token|authorization|cookie|set-cookie|session(?:[_-]?id)?|"
    r"sid|jwt|csrf|serial(?:[_ -]?number)?|uuid|ssid|wpa[_-]?passphrase)"
    r"\b[\"']?\s*[:=]\s*)"
    r"(?:\[[^\]]*\]|\"[^\"]*\"|'[^']*'|[^\s,;}\]]+)"
)
_LOG_AUTH_HEADER = re.compile(
    r"(?i)(\bAuthorization\s*[:=]\s*)"
    r"(?:\"[^\"]*\"|'[^']*'|[A-Za-z][A-Za-z0-9_-]*\s+[^\s,;}]+|[^\s,;}]+)"
)
_LOG_COOKIE_HEADER = re.compile(
    r"(?i)(\b(?:set-cookie|cookie)\s*[:=]\s*).+"
)
_LOG_TOKEN_QUERY = re.compile(
    r"(?i)([?&](?:[\w-]*token|api[_-]?key|jwt)=)[^&\s]+"
)
_LOG_PRIVATE_IPV4 = re.compile(
    r"(?<![\d.])(?:10(?:\.\d{1,3}){3}|192\.168(?:\.\d{1,3}){2}|"
    r"172\.(?:1[6-9]|2\d|3[01])(?:\.\d{1,3}){2}|169\.254(?:\.\d{1,3}){2}|"
    r"127(?:\.\d{1,3}){3})"
    r"(?![\d.])"
)
_LOG_MAC = re.compile(r"(?i)\b(?:[0-9a-f]{2}:){5}[0-9a-f]{2}\b")


def _redact_log_line(line):
    """Hide common credentials and private network identifiers in displayed logs."""
    line = _LOG_COOKIE_HEADER.sub(r"\1[redacted]", line)
    line = _LOG_AUTH_HEADER.sub(r"\1[redacted]", line)
    line = _LOG_SECRET_VALUE.sub(r"\1[redacted]", line)
    line = _LOG_TOKEN_QUERY.sub(r"\1[redacted]", line)
    line = _LOG_PRIVATE_IPV4.sub("[private-ip]", line)
    return _LOG_MAC.sub("[mac]", line)[:1000]


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run(app_root, already_verified=False, bootstrap_module=None):
    startup_started = time.perf_counter()
    ui_module = load(os.path.join(app_root, "scripts", "stock-first-ui.py"),
                     "stock_first_ui")
    bootstrap = bootstrap_module if bootstrap_module is not None else load(
        os.path.join(app_root, "bin", "stock-first-bootstrap.py"),
        "stock_first_bootstrap")
    ui = ui_module.TerminalUI()
    startup_error = None
    registry = {}
    # Presentation only: do not hash installed payloads or audit live stock.
    try:
        bootstrap.secure_directory(app_root, exact_mode=0o700)
        registry_path = os.path.join(app_root, bootstrap.REGISTRY_NAME)
        bootstrap.reject_symlink_components(registry_path)
        bootstrap.secure_file(registry_path)
        registry = bootstrap.load_json_unique(registry_path)
        if (registry.get("schema") != 1 or
                registry.get("transaction_state") != "committed" or
                not isinstance(registry.get("features"), dict)):
            raise RuntimeError("Installation metadata is invalid")
        for journal in (bootstrap.CORE_UPDATE_JOURNAL, bootstrap.FEATURE_UPDATE_JOURNAL):
            if os.path.lexists(os.path.join(os.path.dirname(app_root), journal)):
                raise RuntimeError("An interrupted transaction requires recovery")
    except Exception as error:
        startup_error = str(error)
        registry = {}
        ui.status("WARN", "Installation metadata unavailable; ordinary actions blocked.")
    info = {"version": bootstrap.APP_VERSION, "stock_integrity": "NOT AUDITED"}
    try:
        approved = bootstrap.load_approved_identity(app_root)
        observed = bootstrap.detect_device_identity(approved)
        for key in ("model", "model_code", "firmware", "architecture",
                    "platform", "os", "openwrt_version", "firmware_warning"):
            info[key] = observed.get(key, "UNKNOWN")
        info["firmware_validation"] = "NOT AUDITED"
    except (OSError, RuntimeError, ValueError):
        pass
    # Avoid network service probes on presentation. Health is on demand.
    info["ip"] = os.environ.get("SSH_CONNECTION", "").split()[2] if len(
        os.environ.get("SSH_CONNECTION", "").split()) == 4 else "UNKNOWN"
    statuses = ui_module.safe_status_from_registry(registry)
    for number, name in ((3, "fluidd"), (4, "mainsail"), (5, "camera")):
        feature = registry.get("features", {}).get(name)
        statuses[number] = ("AVAILABLE" if feature is None else
                            "INSTALLED" if isinstance(feature, dict) and
                            feature.get("transaction_state") in ("active", "disabled")
                            else "UNKNOWN")
    recovery_path = os.path.join(app_root, "scripts", "stock-first-recovery.py")
    statuses[31] = "AVAILABLE" if os.path.isfile(recovery_path) else "LOCKED"
    statuses[32] = "AVAILABLE" if os.path.isfile(recovery_path) else "LOCKED"
    if startup_error is not None:
        statuses = {number: "LOCKED" for number in ui_module.FEATURES}
        statuses[31] = "AVAILABLE" if os.path.isfile(recovery_path) else "LOCKED"
        statuses[32] = "AVAILABLE" if os.path.isfile(recovery_path) else "LOCKED"
    logs = "/mnt/UDISK/printer_data/logs"
    ui.progress("[TIME] Menu startup and metadata: {:.3f}s".format(
        time.perf_counter() - startup_started))
    while True:
        choice = ui.menu(info, statuses)
        if choice == 0:
            ui.line("Goodbye.", ui_module.CYAN)
            return 0
        if choice in (31, 32):
            def recovery_action():
                manager = None
                try:
                    recovery = load(recovery_path, "stock_first_recovery")
                    manager = recovery.RecoveryManager(
                        app_root, ui, bootstrap_module=bootstrap)
                    if choice == 31:
                        manager.revert_to_stock()
                    else:
                        manager.complete_uninstall()
                except Exception as error:
                    try:
                        if manager is not None:
                            manager._record_library_event("operation_failure", {
                                "operation": "revert-to-stock" if choice == 31
                                else "complete-uninstall"})
                    except Exception:
                        pass
                    ui.status("FAIL", "Recovery could not be verified; no success was reported.")
                    ui.status("WARN", str(error))
            label = "Revert to Stock" if choice == 31 else "Complete Uninstall"
            _timed_operation(ui, label, recovery_action)
            if not os.path.isdir(app_root):
                report_timing = getattr(ui, "report_timed_operation_without_menu", None)
                if callable(report_timing):
                    report_timing()
                return 0
            continue
        if startup_error is not None:
            ui.status("FAIL", "Verify stock integrity before using other menu actions.")
            continue
        if choice == 1:
            _timed_operation(ui, "Stock reference action",
                             lambda: _reference_library(ui, app_root))
        elif choice == 2:
            _timed_operation(ui, "Stock Moonraker assessment",
                             lambda: _stock_moonraker(ui, app_root))
        elif choice == 3:
            registry, statuses = _timed_operation(
                ui, "Fluidd operation", lambda: _frontend_menu_action(
                    choice, ui, app_root, bootstrap, ui_module,
                    registry, statuses))
        elif choice == 4:
            registry, statuses = _timed_operation(
                ui, "Mainsail operation", lambda: _frontend_menu_action(
                    choice, ui, app_root, bootstrap, ui_module,
                    registry, statuses))
        elif choice == 5:
            registry, statuses = _timed_operation(
                ui, "Camera operation", lambda: _frontend_menu_action(
                    choice, ui, app_root, bootstrap, ui_module,
                    registry, statuses))
        elif choice == 24:
            _timed_operation(ui, "Klipper log viewer",
                             lambda: _tail(ui, os.path.join(logs, "klippy.log"), "Klipper log"))
        elif choice == 25:
            _timed_operation(ui, "Moonraker log viewer",
                             lambda: _tail(ui, os.path.join(logs, "moonraker.log"), "Moonraker log"))
        elif choice == 26:
            _timed_operation(ui, "Installed feature display",
                             lambda: _show_features(ui, registry))
        elif choice == 27:
            ui.status("INFO", "Update information is unavailable; no network check was made.")
        elif choice == 28:
            _timed_operation(ui, "Moonraker topology audit",
                             lambda: _moonraker_audit(ui, app_root))
        elif choice == 29:
            _timed_operation(ui, "Firmware inspector",
                             lambda: _firmware_summary(ui, app_root, bootstrap))
        else:
            name = ui_module.FEATURES[choice]
            ui.status("WARN", name + " is locked pending individual validation.")


def _timed_operation(ui, label, callback):
    begin = getattr(ui, "begin_timed_operation", None)
    finish = getattr(ui, "finish_timed_operation", None)
    token = begin() if callable(begin) and callable(finish) else None
    started = time.perf_counter() if token is None else None
    input_before = getattr(ui, "input_wait_seconds", 0.0)
    try:
        return callback()
    finally:
        if token is not None:
            finish(token, label)
        else:
            elapsed = max(0.0, time.perf_counter() - started -
                          (getattr(ui, "input_wait_seconds", input_before) - input_before))
            reporter = getattr(ui, "progress", None)
            if callable(reporter):
                reporter("[TIME] {}: {:.3f}s (confirmation wait excluded)".format(
                    label, elapsed))
            if hasattr(ui, "return_to_menu_started"):
                ui.return_to_menu_started = time.perf_counter()


def _frontend_menu_action(choice, ui, app_root, bootstrap, ui_module,
                          registry, statuses):
    _dispatch_frontend_action(choice, ui, app_root, bootstrap)
    return _refresh_frontend_statuses(
        ui_module, app_root, bootstrap, registry, statuses)


def _refresh_frontend_statuses(ui_module, app_root, bootstrap, registry, statuses):
    """Refresh recorded state only; health checks are explicit menu actions."""
    statuses = dict(statuses)
    try:
        path = os.path.join(app_root, bootstrap.REGISTRY_NAME)
        bootstrap.reject_symlink_components(path)
        bootstrap.secure_file(path)
        current = bootstrap.load_json_unique(path)
        if (current.get("schema") != 1 or
                current.get("transaction_state") != "committed" or
                not isinstance(current.get("features"), dict)):
            raise RuntimeError("Installation metadata is invalid")
        for journal in (bootstrap.CORE_UPDATE_JOURNAL, bootstrap.FEATURE_UPDATE_JOURNAL):
            if os.path.lexists(os.path.join(os.path.dirname(app_root), journal)):
                raise RuntimeError("An interrupted transaction requires recovery")
        registry = current
        statuses.update(ui_module.safe_status_from_registry(registry))
        for number, name in ((3, "fluidd"), (4, "mainsail"), (5, "camera")):
            feature = registry["features"].get(name)
            statuses[number] = ("AVAILABLE" if feature is None else
                                "INSTALLED" if isinstance(feature, dict) and
                                feature.get("transaction_state") in ("active", "disabled")
                                else "UNKNOWN")
    except Exception:
        registry = {}
        for number in (3, 4, 5):
            statuses[number] = "UNKNOWN"
    return registry, statuses


def _fluidd_status(app_root, bootstrap, registry):
    feature = registry.get("features", {}).get("fluidd")
    if feature is None:
        return "AVAILABLE"
    if feature.get("transaction_state") == "disabled":
        return "INSTALLED"
    if feature.get("transaction_state") != "active":
        return "UNKNOWN"
    try:
        service = load(os.path.join(app_root, "scripts", "stock-first-feature-service.py"),
                       "stock_first_menu_fluidd_service")
        recovery = load(os.path.join(app_root, "scripts", "stock-first-recovery.py"),
                        "stock_first_menu_fluidd_recovery")
        manager = recovery.RecoveryManager(app_root, None, bootstrap_module=bootstrap)
        moonraker = load(os.path.join(app_root, "scripts", "stock-moonraker.py"),
                         "stock_first_menu_fluidd_moonraker")
        assessment = moonraker.inspect_installed(app_root)
        native_healthy, _reason = manager.native_check()
        if (service.procd_health(app_root, bootstrap) and native_healthy and
                assessment.get("classification") == moonraker.STOCK):
            return "HEALTHY"
        return "NEEDS REPAIR"
    except Exception:
        return "UNKNOWN"


def _mainsail_status(app_root, bootstrap, registry):
    feature = registry.get("features", {}).get("mainsail")
    if feature is None:
        return "AVAILABLE"
    if feature.get("transaction_state") == "disabled":
        return "INSTALLED"
    if feature.get("transaction_state") != "active":
        return "UNKNOWN"
    try:
        service = load(os.path.join(app_root, "scripts", "stock-first-feature-service.py"),
                       "stock_first_menu_mainsail_service")
        service.configure_feature("mainsail")
        recovery = load(os.path.join(app_root, "scripts", "stock-first-recovery.py"),
                        "stock_first_menu_mainsail_recovery")
        manager = recovery.RecoveryManager(app_root, None, bootstrap_module=bootstrap)
        moonraker = load(os.path.join(app_root, "scripts", "stock-moonraker.py"),
                         "stock_first_menu_mainsail_moonraker")
        assessment = moonraker.inspect_installed(app_root)
        native_healthy, _reason = manager.native_check()
        if (service.procd_health(app_root, bootstrap) and native_healthy and
                assessment.get("classification") == moonraker.STOCK):
            return "HEALTHY"
        return "NEEDS REPAIR"
    except Exception:
        return "UNKNOWN"


def _camera_status(app_root, bootstrap, registry):
    feature = registry.get("features", {}).get("camera")
    if feature is None:
        return "AVAILABLE"
    if feature.get("transaction_state") == "disabled":
        return "INSTALLED"
    if feature.get("transaction_state") != "active":
        return "UNKNOWN"
    try:
        service = load(os.path.join(app_root, "scripts", "stock-first-feature-service.py"),
                       "stock_first_menu_camera_service")
        service.configure_feature("camera")
        recovery = load(os.path.join(app_root, "scripts", "stock-first-recovery.py"),
                        "stock_first_menu_camera_recovery")
        manager = recovery.RecoveryManager(app_root, None, bootstrap_module=bootstrap)
        lifecycle = service.CameraLifecycle(app_root, manager)
        native_healthy, _reason = manager.native_check()
        if (service.procd_health(app_root, bootstrap) and native_healthy and
                lifecycle.health()):
            return "HEALTHY"
        return "NEEDS REPAIR"
    except Exception:
        return "UNKNOWN"


def _dispatch_frontend_action(choice, ui, app_root, bootstrap):
    if choice == 3:
        return _fluidd_action(ui, app_root, bootstrap)
    if choice == 4:
        return _mainsail_action(ui, app_root, bootstrap)
    if choice == 5:
        return _camera_action(ui, app_root, bootstrap)
    raise ValueError("Not a supported frontend menu option")


def _camera_action(ui, app_root, bootstrap):
    service_path = os.path.join(app_root, "scripts", "stock-first-feature-service.py")
    recovery_path = os.path.join(app_root, "scripts", "stock-first-recovery.py")
    try:
        registry_path = os.path.join(app_root, bootstrap.REGISTRY_NAME)
        bootstrap.reject_symlink_components(registry_path)
        bootstrap.secure_file(registry_path)
        registry = bootstrap.load_json_unique(registry_path)
        if registry.get("schema") != 1 or registry.get("transaction_state") != "committed":
            raise RuntimeError("Installation metadata is invalid")
        feature = registry["features"].get("camera")
        state = feature.get("transaction_state") if feature else "absent"
        if state not in ("absent", "disabled", "active"):
            raise RuntimeError("Camera ownership state is not safe to manage.")
        if state == "active":
            ui.line("Camera actions: health, disable, update/repair, remove, cancel")
            action = _read_feature_action(ui, ("health", "disable", "repair", "remove"))
        elif state == "disabled":
            ui.line("Camera actions: activate, update/repair, remove, cancel")
            action = _read_feature_action(ui, ("activate", "repair", "remove"))
        else:
            action = "install"
        if action in (None, "cancel"):
            return
        ui.status("INFO", "Verifying selected operation...")
        verified = bootstrap.load_json_unique(registry_path)
        bootstrap.validate_registry_data(verified, app_root, verify_files=False)
        if verified != registry:
            raise RuntimeError("Installation metadata changed; reopen the menu.")
        service = load(service_path, "stock_first_camera_lifecycle")
        recovery = load(recovery_path, "stock_first_camera_lifecycle_recovery")
        manager = recovery.RecoveryManager(app_root, ui, bootstrap_module=bootstrap)
        lifecycle = service.CameraLifecycle(app_root, manager)
        if action == "health":
            healthy = lifecycle.health()
            ui.status("OK" if healthy else "FAIL",
                      "Camera process and native webcam ownership passed health checks."
                      if healthy else "Camera Support is not healthy.")
            return
        if action in ("install", "activate"):
            _native_feature_preflight(ui, app_root, bootstrap, manager)
            printer_host = bootstrap.detect_ip_address()
            if not printer_host or printer_host == "UNKNOWN":
                raise RuntimeError("The printer network address could not be verified.")
            if action == "install":
                binary = "/mnt/UDISK/.stock-first-staging/camera-v1.9.15/go2rtc_linux_arm"
                result = lifecycle.install_and_activate(binary, printer_host=printer_host)
            else:
                result = lifecycle.activate()
        elif action in ("repair",):
            _native_feature_preflight(ui, app_root, bootstrap, manager)
            printer_host = bootstrap.detect_ip_address()
            if not printer_host or printer_host == "UNKNOWN":
                raise RuntimeError("The printer network address could not be verified.")
            binary = "/mnt/UDISK/.stock-first-staging/camera-v1.9.15/go2rtc_linux_arm"
            result = lifecycle.update(binary, printer_host=printer_host)
        elif action == "disable":
            result = lifecycle.disable()
        else:
            result = lifecycle.remove()
        if result is False:
            ui.status("WARN", "Camera Support operation was cancelled; no success was reported.")
        elif ((action in ("install", "activate") or
               (action == "repair" and state == "active")) and
              not lifecycle.health()):
            raise RuntimeError("Camera Support failed its post-operation health check.")
        else:
            ui.status("OK", "Camera Support operation completed and its ownership state was verified.")
    except Exception as error:
        ui.status("FAIL", "Camera Support operation failed; verify recovery before retrying.")
        ui.status("WARN", str(error))


def _fluidd_action(ui, app_root, bootstrap):
    service_path = os.path.join(app_root, "scripts", "stock-first-feature-service.py")
    recovery_path = os.path.join(app_root, "scripts", "stock-first-recovery.py")
    try:
        registry_path = os.path.join(app_root, bootstrap.REGISTRY_NAME)
        bootstrap.reject_symlink_components(registry_path)
        bootstrap.secure_file(registry_path)
        registry = bootstrap.load_json_unique(registry_path)
        if registry.get("schema") != 1 or registry.get("transaction_state") != "committed":
            raise RuntimeError("Installation metadata is invalid")
        feature = registry["features"].get("fluidd")
        state = feature.get("transaction_state") if feature else "absent"
        if state not in ("absent", "disabled", "active"):
            raise RuntimeError("Fluidd ownership state is not safe to manage.")
        if state == "active":
            ui.line("Fluidd actions: health, disable, update, remove, cancel")
            action = _read_feature_action(ui, ("health", "disable", "update", "remove"))
        elif state == "disabled":
            ui.line("Fluidd actions: activate, update, remove, cancel")
            action = _read_feature_action(ui, ("activate", "update", "remove"))
        else:
            action = "install"

        if action in (None, "cancel"):
            return
        ui.status("INFO", "Verifying selected operation...")
        verified = bootstrap.load_json_unique(registry_path)
        bootstrap.validate_registry_data(verified, app_root, verify_files=False)
        if verified != registry:
            raise RuntimeError("Installation metadata changed; reopen the menu.")
        service = load(service_path, "stock_first_fluidd_lifecycle")
        recovery = load(recovery_path, "stock_first_fluidd_lifecycle_recovery")
        manager = recovery.RecoveryManager(app_root, ui, bootstrap_module=bootstrap)
        lifecycle = service.FluiddLifecycle(app_root, manager)
        if action == "health":
            healthy = lifecycle.health()
            ui.status("OK" if healthy else "FAIL",
                      "Fluidd process identity and health check passed." if healthy
                      else "Fluidd is not healthy.")
            return
        if action in ("install", "activate"):
            _fluidd_native_preflight(ui, app_root, bootstrap, manager)
            archive = "/mnt/UDISK/.stock-first-staging/fluidd-v1.38.1/fluidd.zip"
            if action == "install":
                result = lifecycle.install_and_activate(archive)
            else:
                result = lifecycle.activate()
        elif action == "update":
            if state == "active":
                _fluidd_native_preflight(ui, app_root, bootstrap, manager)
            archive = "/mnt/UDISK/.stock-first-staging/fluidd-v1.38.1/fluidd.zip"
            result = lifecycle.update(archive)
        elif action == "disable":
            result = lifecycle.disable()
        else:
            result = lifecycle.remove()
        if result is False:
            ui.status("WARN", "Fluidd operation was cancelled; no success was reported.")
        else:
            ui.status("OK", "Fluidd operation completed and its ownership state was verified.")
    except Exception as error:
        ui.status("FAIL", "Fluidd operation failed; verify recovery before retrying.")
        ui.status("WARN", str(error))


def _mainsail_action(ui, app_root, bootstrap):
    service_path = os.path.join(app_root, "scripts", "stock-first-feature-service.py")
    recovery_path = os.path.join(app_root, "scripts", "stock-first-recovery.py")
    try:
        registry_path = os.path.join(app_root, bootstrap.REGISTRY_NAME)
        bootstrap.reject_symlink_components(registry_path)
        bootstrap.secure_file(registry_path)
        registry = bootstrap.load_json_unique(registry_path)
        if registry.get("schema") != 1 or registry.get("transaction_state") != "committed":
            raise RuntimeError("Installation metadata is invalid")
        feature = registry["features"].get("mainsail")
        state = feature.get("transaction_state") if feature else "absent"
        if state not in ("absent", "disabled", "active"):
            raise RuntimeError("Mainsail ownership state is not safe to manage.")
        if state == "active":
            ui.line("Mainsail actions: health, disable, update, remove, cancel")
            action = _read_feature_action(ui, ("health", "disable", "update", "remove"))
        elif state == "disabled":
            ui.line("Mainsail actions: activate, update, remove, cancel")
            action = _read_feature_action(ui, ("activate", "update", "remove"))
        else:
            action = "install"

        if action in (None, "cancel"):
            return
        ui.status("INFO", "Verifying selected operation...")
        verified = bootstrap.load_json_unique(registry_path)
        bootstrap.validate_registry_data(verified, app_root, verify_files=False)
        if verified != registry:
            raise RuntimeError("Installation metadata changed; reopen the menu.")
        service = load(service_path, "stock_first_mainsail_lifecycle")
        recovery = load(recovery_path, "stock_first_mainsail_lifecycle_recovery")
        manager = recovery.RecoveryManager(app_root, ui, bootstrap_module=bootstrap)
        lifecycle = service.MainsailLifecycle(app_root, manager)
        if action == "health":
            healthy = lifecycle.health()
            ui.status("OK" if healthy else "FAIL",
                      "Mainsail process identity and health check passed." if healthy
                      else "Mainsail is not healthy.")
            return
        if action in ("install", "activate"):
            _native_feature_preflight(ui, app_root, bootstrap, manager, "mainsail")
            archive = "/mnt/UDISK/.stock-first-staging/mainsail-v2.19.0/mainsail.zip"
            if action == "install":
                result = lifecycle.install_and_activate(archive)
            else:
                result = lifecycle.activate()
        elif action == "update":
            if state == "active":
                _native_feature_preflight(ui, app_root, bootstrap, manager, "mainsail")
            archive = "/mnt/UDISK/.stock-first-staging/mainsail-v2.19.0/mainsail.zip"
            result = lifecycle.update(archive)
        elif action == "disable":
            result = lifecycle.disable()
        else:
            result = lifecycle.remove()
        if result is False:
            ui.status("WARN", "Mainsail operation was cancelled; no success was reported.")
        else:
            ui.status("OK", "Mainsail operation completed and its ownership state was verified.")
    except Exception as error:
        ui.status("FAIL", "Mainsail operation failed; verify recovery before retrying.")
        ui.status("WARN", str(error))


def _read_feature_action(ui, choices):
    while True:
        ui._write("Choose an action (" + "/".join(choices) + "/cancel): ")
        try:
            answer = ui._read()
        except (EOFError, KeyboardInterrupt):
            return None
        if answer is None:
            return None
        answer = str(answer).strip().casefold()
        if answer in choices or answer == "cancel":
            return answer
        ui.status("WARN", "Choose one of the listed frontend actions.")


def _fluidd_native_preflight(ui, app_root, bootstrap, manager):
    return _native_feature_preflight(ui, app_root, bootstrap, manager, "fluidd")


def _native_feature_preflight(ui, app_root, bootstrap, manager, feature_id="camera"):
    manager._verify_feature_scope(feature_id)
    status = manager.state_probe()
    recovery = load(os.path.join(app_root, "scripts", "stock-first-recovery.py"),
                    "stock_first_fluidd_preflight_recovery")
    safe, reason = recovery.evaluate_static_uninstall_status(status)
    if not safe:
        raise RuntimeError("Printer must be idle before frontend activation: " + reason)
    native_healthy, reason = manager.native_check()
    if not native_healthy:
        raise RuntimeError("Native services are not verified: " + reason)
    moonraker = load(os.path.join(app_root, "scripts", "stock-moonraker.py"),
                     "stock_first_fluidd_preflight_moonraker")
    assessment = moonraker.inspect_installed(app_root)
    if assessment.get("classification") != moonraker.STOCK:
        raise RuntimeError("The frontend requires healthy, verified stock Moonraker.")


def _tail(ui, path, title):
    ui.divider()
    ui.line(title, "\033[96m")
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as stream:
            lines = deque(stream, maxlen=50)
        for line in lines:
            ui.line(_redact_log_line(line.rstrip("\n")))
    except OSError:
        ui.status("WARN", title + " is unavailable.")
    ui.divider()


def _show_features(ui, registry):
    for feature_id, feature in sorted(registry["features"].items()):
        ui.status("OK", "{} v{} is installed and registry-verified.".format(
            feature_id, feature["version"]))


def _firmware_summary(ui, app_root, bootstrap=None):
    path = os.path.join(app_root, "references", "approved-v3",
                        "stock-baseline-v3.json")
    try:
        with open(path, encoding="utf-8") as stream:
            baseline = json.load(stream)
        identity = baseline["identity"]
        ui.line("Approved ROM template: {}".format(
            identity.get("rom_template", "UNKNOWN")))
        ui.line("Architecture: {}".format(identity.get("architecture", "UNKNOWN")))
        ui.line("Kernel: {}".format(identity.get("kernel", "UNKNOWN")))
    except (OSError, ValueError, KeyError, TypeError):
        ui.status("WARN", "Approved firmware reference details are unavailable.")
    try:
        if bootstrap is None:
            bootstrap = load(os.path.join(app_root, "bin", "stock-first-bootstrap.py"),
                             "stock_first_firmware_summary")
        try:
            approved_identity = bootstrap.load_approved_identity(app_root)
        except Exception:
            approved_identity = None
        detected = bootstrap.detect_device_identity(
            approved_identity, system_root="/")
        ui.line("Currently detected native firmware: {} ({})".format(
            detected.get("firmware", "UNKNOWN"),
            detected.get("firmware_source", "UNKNOWN")))
        ui.line("Firmware detection: {}  |  Build validation: {}".format(
            detected.get("firmware_detection_status", "UNKNOWN"),
            detected.get("firmware_build_validation", "UNKNOWN")))
        if detected.get("firmware_warning"):
            ui.status("WARN", detected["firmware_warning"])
    except Exception:
        ui.status("WARN", "The current native firmware version is UNKNOWN.")


def _moonraker_audit(ui, app_root):
    """Show a bounded, read-only view of Moonraker config topology."""
    module_path = os.path.join(app_root, "scripts", "stock-first-moonraker-audit.py")
    try:
        audit = load(module_path, "stock_first_moonraker_audit")
        for line in audit.report(audit.inspect("/")):
            ui.line(line)
    except Exception:
        ui.status("FAIL", "Moonraker configuration topology could not be read safely.")


def _stock_moonraker(ui, app_root):
    """Read-only health check; restoration is separately gated and locked."""
    module_path = os.path.join(app_root, "scripts", "stock-moonraker.py")
    try:
        module = load(module_path, "stock_moonraker")
        result = module.inspect_installed(app_root)
        classification = result.get("classification", "UNKNOWN OR UNVERIFIABLE")
        api_version = result.get("api_version", "UNKNOWN")
        version = result.get("moonraker_version", "UNKNOWN")
        ui.line("Moonraker classification: " + classification)
        ui.line("Detected Moonraker version: " + version)
        ui.line("Native API version: " + api_version)
        if classification == module.STOCK:
            ui.status("OK", "Original stock Moonraker is already installed; no operation was performed.")
        else:
            for reason in result.get("reasons", []):
                ui.status("WARN", reason)
            ui.status("WARN", "No files or services were changed. Restoration remains locked pending verified recovery and CFS safety gates.")
        extras = result.get("extra_paths", [])
        if extras:
            ui.status("WARN", "{} additional Moonraker path(s) were left untouched and are not adopted as stock.".format(
                len(extras)))
    except Exception as error:
        ui.status("FAIL", "Moonraker could not be classified; no operation was performed.")
        ui.status("WARN", str(error))


def _reference_library(ui, app_root):
    """Show references without exposing device identities or private manifests."""
    library = os.path.join(os.path.dirname(app_root), "stock-reference")
    if not os.path.isdir(library) or os.path.islink(library):
        ui.status("WARN", "No external Stock Reference Library is available.")
        return
    module_path = os.path.join(app_root, "scripts", "stock-first-reference.py")
    try:
        module = load(module_path, "stock_first_reference")
        history = module.validate_history(library)
        references = [name for name in os.listdir(library)
                      if len(name) == 64 and all(ch in "0123456789abcdef" for ch in name)]
        if not references:
            ui.status("WARN", "No device-specific reference is recorded.")
            return
        for name in sorted(references):
            module.validate_reference(os.path.join(library, name))
        ui.status("OK", "{} device-specific reference(s) and {} history event(s) passed integrity verification.".format(
            len(references), len(history)))
    except (OSError, ValueError, RuntimeError) as error:
        ui.status("FAIL", "A reference failed verification: {}".format(error))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Menu requires the installed Helper Script directory.", file=sys.stderr)
        sys.exit(2)
    try:
        sys.exit(run(sys.argv[1], already_verified=False))
    except Exception:
        print("The Helper Script menu could not verify its installation.", file=sys.stderr)
        sys.exit(1)
