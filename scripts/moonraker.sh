#!/bin/sh
# Verified adoption and activation entrypoint.
SCRIPTS_DIR=$(CDPATH= cd "$(dirname "$0")" && pwd) || exit 1
case "${1-}" in
install)
    printf '%s\n' "Option 1 verifies object processing. A fresh install or recovery may restart Moonraker and briefly disconnect dashboards."
    printf '%s' "Continue with verification and allow Moonraker restart if required? [y/N] "
    read -r answer || exit 2
    case "$answer" in y|Y|yes|YES) ;; *) printf '%s\n' "Cancelled."; exit 0 ;; esac
    exec python3 -B "$SCRIPTS_DIR/moonraker_install.py"
    ;;
remove)
    printf '%s\n' "Adopted corrections are kept. Owned removal restores backed-up files and may restart Moonraker."
    printf '%s' "Continue with removal and allow Moonraker restart if required? [y/N] "
    read -r answer || exit 2
    case "$answer" in y|Y|yes|YES) ;; *) printf '%s\n' "Cancelled."; exit 0 ;; esac
    exec python3 -B "$SCRIPTS_DIR/moonraker_remove_entry.py"
    ;;
*) exit 2 ;;
esac
