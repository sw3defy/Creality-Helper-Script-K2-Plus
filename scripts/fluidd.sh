#!/bin/sh
# Fluidd management for Creality K2 Plus.
# Preserve firmware-backed assets and camera configuration.

SCRIPT_DIR=/mnt/UDISK/helper-script
. "$SCRIPT_DIR/scripts/system.sh"

install_fluidd() {
    echo ""
    log_info "Fluidd installation, update or repair."
    log_info "Existing camera customizations are preserved."
    log_info "Previous web assets are retained for rollback."
    log_warn "Initial UDISK migration may reload nginx."

    if python3 "$SCRIPT_DIR/scripts/web_ui_release.py" fluidd; then
        mark_installed "fluidd_updated" || return 1
        is_installed "fluidd_updated" || return 1
        log_success "Fluidd installation verified."
        return 0
    else
        log_error "Fluidd operation did not complete."
        return 1
    fi
}

status_fluidd() {
    python3 -u - <<'STATUSPY'
import sys
import json
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, "/mnt/UDISK/helper-script/scripts")

import web_ui_release as engine
import fluidd_transaction as transaction

root = Path("/mnt/UDISK")

config = Path("/etc/nginx/nginx.conf").read_bytes()
state = engine.fluidd_root_state(config)

target = (
    root / "fluidd"
    if state == "migrated"
    else Path("/usr/share/fluidd")
)

print("Fluidd status:")
print("Port: 4408")
print("Web root:", target)
print("Storage state:", state)

if not (target / "index.html").is_file():
    raise RuntimeError("Fluidd index missing")

version = None

for name in (".helper-release-version", ".version"):
    path = target / name
    if path.is_file():
        version = path.read_text().strip()
        break

if not version:
    metadata = target / "release_info.json"
    if metadata.is_file():
        version = json.loads(
            metadata.read_text()
        ).get("version")

print("Version:", version or "unknown")
print("Static files: present")

pending = transaction.present(
    transaction.journal_path(root)
)

print("Pending transaction:", "yes" if pending else "no")

if pending:
    sys.exit(1)
STATUSPY
}

case "$1" in
    install)
        install_fluidd
        ;;
    status)
        status_fluidd
        ;;
    remove|restore)
        log_error "Stock restoration is not enabled yet."
        log_info "Existing assets and camera routes preserved."
        exit 1
        ;;
    *)
        echo "Usage: $0 [install|status|remove|restore]"
        exit 2
        ;;
esac
