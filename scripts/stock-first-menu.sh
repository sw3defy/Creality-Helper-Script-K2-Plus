#!/bin/sh
# Development-only shared terminal UI; all feature mutations remain locked.
set -eu
exec python3 /mnt/UDISK/stock-first-helper/scripts/stock-first-menu.py \
    /mnt/UDISK/stock-first-helper
