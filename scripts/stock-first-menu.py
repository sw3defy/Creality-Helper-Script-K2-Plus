#!/usr/bin/env python3
"""Read-only Stock First development menu."""

import sys

sys.dont_write_bytecode = True
import importlib.util
import json
import os


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run(app_root, already_verified=False):
    ui_module = load(os.path.join(app_root, "scripts", "stock-first-ui.py"),
                     "stock_first_ui")
    bootstrap = load(os.path.join(app_root, "bin", "stock-first-bootstrap.py"),
                     "stock_first_bootstrap")
    ui = ui_module.TerminalUI()
    startup_error = None
    registry = {}
    if not already_verified:
        ui.progress("Verifying original Creality firmware and configuration...")
    try:
        registry = bootstrap.validate_registry(
            os.path.join(app_root, bootstrap.REGISTRY_NAME), app_root)
        bootstrap.validate_install_layout(app_root, registry)
        if (not already_verified and
                bootstrap.run_checker(app_root, print_output=False) != 0):
            raise RuntimeError("Stock integrity verification failed")
    except Exception as error:
        startup_error = str(error)
        ui.status("FAIL", "Stock integrity could not be verified; ordinary menu actions are blocked.")
        ui.status("WARN", "The independent recovery entry point remains available for diagnosis.")
    try:
        bootstrap.load_approved_identity(app_root)
        verified_identity = bootstrap._live_firmware_identity(app_root, "/")
    except (OSError, RuntimeError):
        verified_identity = None
    info = bootstrap.display_information(
        "VERIFIED" if startup_error is None else "UNKNOWN", verified_identity)
    statuses = ui_module.safe_status_from_registry(registry)
    recovery_path = os.path.join(app_root, "scripts", "stock-first-recovery.py")
    statuses[31] = "AVAILABLE" if os.path.isfile(recovery_path) else "LOCKED"
    statuses[32] = "AVAILABLE" if os.path.isfile(recovery_path) else "LOCKED"
    if startup_error is not None:
        statuses = {number: "LOCKED" for number in ui_module.FEATURES}
        statuses[31] = "AVAILABLE" if os.path.isfile(recovery_path) else "LOCKED"
        statuses[32] = "AVAILABLE" if os.path.isfile(recovery_path) else "LOCKED"
    logs = "/mnt/UDISK/printer_data/logs"
    while True:
        choice = ui.menu(info, statuses)
        if choice == 0:
            ui.line("Goodbye.", ui_module.CYAN)
            return 0
        if choice in (31, 32):
            manager = None
            try:
                recovery = load(recovery_path, "stock_first_recovery")
                manager = recovery.RecoveryManager(
                    app_root, ui, bootstrap_module=bootstrap)
                if choice == 31:
                    manager.revert_to_stock()
                else:
                    manager.complete_uninstall()
                if not os.path.isdir(app_root):
                    return 0
                continue
            except Exception as error:
                try:
                    if manager is not None:
                        manager._record_library_event("operation_failure", {
                            "operation": "revert-to-stock" if choice == 31 else "complete-uninstall"})
                except Exception:
                    pass
                ui.status("FAIL", "Recovery could not be verified; no success was reported.")
                ui.status("WARN", str(error))
                continue
        if startup_error is not None:
            ui.status("FAIL", "Verify stock integrity before using other menu actions.")
            continue
        if choice == 1:
            _reference_library(ui, app_root)
        elif choice == 2:
            _stock_moonraker(ui, app_root)
        elif choice == 24:
            _tail(ui, os.path.join(logs, "klippy.log"), "Klipper log")
        elif choice == 25:
            _tail(ui, os.path.join(logs, "moonraker.log"), "Moonraker log")
        elif choice == 26:
            _show_features(ui, registry)
        elif choice == 27:
            ui.status("INFO", "Update information is unavailable; no network check was made.")
        elif choice == 28:
            ui.status("INFO", "Moonraker configuration audit is not yet validated.")
        elif choice == 29:
            _firmware_summary(ui, app_root)
        else:
            name = ui_module.FEATURES[choice]
            ui.status("WARN", name + " is locked pending individual validation.")


def _tail(ui, path, title):
    ui.divider()
    ui.line(title, "\033[96m")
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as stream:
            lines = stream.readlines()[-50:]
        for line in lines:
            ui.line(line.rstrip("\n"))
    except OSError:
        ui.status("WARN", title + " is unavailable.")
    ui.divider()


def _show_features(ui, registry):
    for feature_id, feature in sorted(registry["features"].items()):
        ui.status("OK", "{} v{} is installed and registry-verified.".format(
            feature_id, feature["version"]))


def _firmware_summary(ui, app_root):
    path = os.path.join(app_root, "references", "approved-v3",
                        "stock-baseline-v3.json")
    try:
        with open(path, encoding="utf-8") as stream:
            baseline = json.load(stream)
        identity = baseline["identity"]
        ui.line("Architecture: {}".format(identity.get("architecture", "UNKNOWN")))
        ui.line("Kernel: {}".format(identity.get("kernel", "UNKNOWN")))
        ui.line("ROM template: {}".format(identity.get("rom_template", "UNKNOWN")))
    except (OSError, ValueError, KeyError, TypeError):
        ui.status("FAIL", "The approved firmware summary could not be read.")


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
