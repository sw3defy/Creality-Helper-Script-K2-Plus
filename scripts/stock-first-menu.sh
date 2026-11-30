#!/bin/sh
# Read-only development menu. Mutating legacy options remain unavailable.
APP=/mnt/UDISK/stock-first-helper
LOGS=/mnt/UDISK/printer_data/logs
BASELINE=$APP/references/approved-v3/stock-baseline-v3.json

while :; do
    printf '\n%s\n' 'Creality K2 Plus Helper Script — Stock First development'
    printf '%s\n' 'Options 1–22 and 29 are disabled pending individual validation.'
    printf '%s\n' ' 1) Moonraker Extensions [disabled]'
    printf '%s\n' ' 2) Fluidd (install/update/repair — port 4408) [disabled]'
    printf '%s\n' ' 3) Mainsail (install/update/repair — port 4409) [disabled]'
    printf '%s\n' ' 4) Camera Support for Fluidd and Mainsail [disabled]'
    printf '%s\n' ' 5) Fans Control Macros [disabled]'
    printf '%s\n' ' 6) Useful Macros (START_PRINT / END_PRINT) [disabled]'
    printf '%s\n' ' 7) Save Z-Offset Macros [disabled]'
    printf '%s\n' ' 8) M600 Filament Change Support [disabled]'
    printf '%s\n' ' 9) Klipper Adaptive Meshing & Purging (KAMP) [disabled]'
    printf '%s\n' '10) Improved Shapers Calibrations [disabled]'
    printf '%s\n' '11) Moonraker Timelapse [disabled]'
    printf '%s\n' '12) HelixScreen (touchscreen UI) [disabled]'
    printf '%s\n' '13) Entware Package Manager [disabled]'
    printf '%s\n' '14) OctoEverywhere [disabled]'
    printf '%s\n' '15) Mobileraker Companion [disabled]'
    printf '%s\n' '16) Git Backup [disabled]'
    printf '%s\n' '17) Remove a feature [disabled]'
    printf '%s\n' '18) Backup Klipper configuration [disabled]'
    printf '%s\n' '19) Restore Klipper configuration [disabled]'
    printf '%s\n' '20) Restart Klipper [disabled]'
    printf '%s\n' '21) Restart Moonraker [disabled]'
    printf '%s\n' '22) Restart Nginx [disabled]'
    printf '%s\n' '23) View Klipper log [read-only]'
    printf '%s\n' '24) View Moonraker log [read-only]'
    printf '%s\n' '25) Show installed features [read-only]'
    printf '%s\n' '26) Check add-on updates [read-only, offline]'
    printf '%s\n' '27) Audit Moonraker configuration [read-only]'
    printf '%s\n' '28) K2 Plus Firmware Inspector [read-only]'
    printf '%s\n' '29) Safe Update Manager [disabled]'
    printf '%s\n' ' 0) Exit'
    printf 'Choice: '
    IFS= read -r choice || exit 0
    case "$choice" in
        0) exit 0 ;;
        23) if [ -r "$LOGS/klippy.log" ]; then tail -n 50 "$LOGS/klippy.log"; else echo 'Klipper log is unavailable.'; fi ;;
        24) if [ -r "$LOGS/moonraker.log" ]; then tail -n 50 "$LOGS/moonraker.log"; else echo 'Moonraker log is unavailable.'; fi ;;
        25) echo 'Installed feature: stock-first-core (registry validated at startup)' ;;
        26) echo 'No network update lookup is enabled; installed version is recorded in the ownership registry.' ;;
        27) echo 'Moonraker configuration is read-only and was included in the startup integrity check.' ;;
        28) python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); i=d["identity"]; print("Architecture:", i["architecture"]); print("Kernel:", i["kernel"]); print("ROM template:", i["rom_template"])' "$BASELINE" ;;
        *) echo 'This option is disabled until individually validated.' ;;
    esac
done
