#!/bin/sh
# The presentation-only menu loads the operation engine after a selection.
set -eu
if [ -f /mnt/UDISK/stock-first-helper/bin/stock-first-direct-launch.py ]; then
    PYTHONDONTWRITEBYTECODE=1 exec python3 -S -B /mnt/UDISK/stock-first-helper/bin/stock-first-direct-launch.py "$@"
fi
if [ "$#" -gt 0 ]; then
    PYTHONDONTWRITEBYTECODE=1 exec python3 -B /mnt/UDISK/stock-first-helper/bin/stock-first-bootstrap.py --menu "$@"
fi
# Site initialization is deferred until an operation is selected.
PYTHONDONTWRITEBYTECODE=1 exec python3 -S -B /mnt/UDISK/stock-first-helper/scripts/stock-first-menu.py /mnt/UDISK/stock-first-helper
