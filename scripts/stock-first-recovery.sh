#!/bin/sh
# Recovery entry point does not start Moonraker or load the terminal menu.
set -eu
PYTHONDONTWRITEBYTECODE=1 exec python3 -B \
    /mnt/UDISK/stock-first-helper/scripts/stock-first-recovery.py "$@"
