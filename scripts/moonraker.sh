#!/bin/sh
# Verified adoption and activation entrypoint.
SCRIPT_DIR=/mnt/UDISK/helper-script
. "$SCRIPT_DIR/scripts/system.sh"
case "$1" in
install)
    printf '%s\n' "Option 1 verifies object processing. A fresh install or recovery may restart Moonraker and briefly disconnect dashboards."
    printf '%s' "Continue with verification and allow Moonraker restart if required? [y/N] "
    read -r answer
    case "$answer" in y|Y|yes|YES) ;; *) exit 0 ;; esac
    PYTHONDONTWRITEBYTECODE=1 python3 "$SCRIPT_DIR/scripts/moonraker_install.py" || {
        log_error "Moonraker verification or activation failed. Inspect output before retrying."
        exit 1
    }
    is_installed "moonraker_extensions" || exit 1
    log_success "Moonraker Extensions verified and registered."
    ;;
remove)
    printf '%s\n' "Adopted corrections are kept. Owned removal restores backed-up files and may restart Moonraker."
    printf '%s' "Continue with removal and allow Moonraker restart if required? [y/N] "
    read -r answer
    case "$answer" in y|Y|yes|YES) ;; *) exit 0 ;; esac
    PYTHONDONTWRITEBYTECODE=1 python3 "$SCRIPT_DIR/scripts/moonraker_remove_entry.py" || {
        log_error "Removal refused or failed. Existing files retained where possible."
        exit 1
    }
    log_success "Moonraker removal checks completed."
    ;;
*) exit 2 ;;
esac
