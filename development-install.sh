#!/bin/sh
# Development-only physical-test entry point. Public helper.sh stays withdrawn.
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
if [ "$(id -u)" -ne 0 ]; then
    echo "Stock First development bootstrap must run as root." >&2
    exit 1
fi
PYTHONDONTWRITEBYTECODE=1 exec python3 -B "$ROOT/scripts/stock-first-bootstrap.py" \
    --source-root "$ROOT" --menu "$@"
