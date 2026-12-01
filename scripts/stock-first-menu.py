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
    registry = bootstrap.validate_registry(
        os.path.join(app_root, bootstrap.REGISTRY_NAME), app_root)
    if not already_verified:
        ui.progress("Verifying original Creality firmware and configuration...")
    if not already_verified and bootstrap.run_checker(app_root, print_output=False) != 0:
        ui.status("FAIL", "Stock integrity verification failed; menu operations are blocked.")
        return 1
    try:
        bootstrap.load_approved_identity(app_root)
        verified_identity = bootstrap._live_firmware_identity(app_root, "/")
    except (OSError, RuntimeError):
        verified_identity = None
    info = bootstrap.display_information("VERIFIED", verified_identity)
    statuses = ui_module.safe_status_from_registry(registry)
    logs = "/mnt/UDISK/printer_data/logs"
    while True:
        choice = ui.menu(info, statuses)
        if choice == 0:
            ui.line("Goodbye.", ui_module.CYAN)
            return 0
        if choice == 23:
            _tail(ui, os.path.join(logs, "klippy.log"), "Klipper log")
        elif choice == 24:
            _tail(ui, os.path.join(logs, "moonraker.log"), "Moonraker log")
        elif choice == 25:
            _show_features(ui, registry)
        elif choice == 26:
            ui.status("INFO", "Update information is unavailable; no network check was made.")
        elif choice == 27:
            ui.status("INFO", "Moonraker configuration audit is not yet validated.")
        elif choice == 28:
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
            ui.line(line.rstrip("\r\n"))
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


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Menu requires the installed Helper Script directory.", file=sys.stderr)
        sys.exit(2)
    try:
        sys.exit(run(sys.argv[1], already_verified=False))
    except Exception:
        print("The Helper Script menu could not verify its installation.", file=sys.stderr)
        sys.exit(1)
