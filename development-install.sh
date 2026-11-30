#!/bin/sh
# Development-only physical-test entry point. Public helper.sh stays withdrawn.
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
if [ "$(id -u)" -ne 0 ]; then
    echo "Stock First development bootstrap must run as root." >&2
    exit 1
fi
exec python3 "$ROOT/scripts/stock-first-bootstrap.py" \
    --source-root "$ROOT" --menu "$@"
