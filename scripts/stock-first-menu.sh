#!/bin/sh
# Development-only shared terminal UI; all feature mutations remain locked.
set -eu
if [ -f /mnt/UDISK/stock-first-helper/bin/stock-first-direct-launch.py ]; then
    PYTHONDONTWRITEBYTECODE=1 exec python3 -S -B /mnt/UDISK/stock-first-helper/bin/stock-first-direct-launch.py --menu
fi
PYTHONDONTWRITEBYTECODE=1 exec python3 -B /mnt/UDISK/stock-first-helper/scripts/stock-first-menu.py \
    /mnt/UDISK/stock-first-helper
