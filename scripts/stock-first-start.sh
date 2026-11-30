#!/bin/sh
# Installed development startup path; bootstrap verifies registry and baseline first.
set -eu
exec python3 /mnt/UDISK/stock-first-helper/bin/stock-first-bootstrap.py --menu "$@"
