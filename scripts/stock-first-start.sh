#!/bin/sh
# Installed development startup path; bootstrap verifies registry and baseline first.
set -eu
PYTHONDONTWRITEBYTECODE=1 exec python3 -B /mnt/UDISK/stock-first-helper/bin/stock-first-bootstrap.py --menu "$@"
