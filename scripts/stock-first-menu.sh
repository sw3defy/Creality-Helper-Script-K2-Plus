#!/bin/sh
# Development-only shared terminal UI; all feature mutations remain locked.
set -eu
PYTHONDONTWRITEBYTECODE=1 exec python3 -B /mnt/UDISK/stock-first-helper/scripts/stock-first-menu.py \
    /mnt/UDISK/stock-first-helper
