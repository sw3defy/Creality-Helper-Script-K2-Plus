#!/bin/sh
# Validate a staged maintenance snapshot without installing it.
set -eu

check_option1() (
    cd "$1"
    for path in helper.sh scripts/moonraker.sh scripts/system.sh; do
        sh -n "$path"
    done
    cd scripts
    python3 -I -B -c 'import sys; sys.path.insert(0, "."); import moonraker_install, moonraker_remove_entry'
)

if [ "${1-}" = "--check-option1" ]; then
    [ "$#" -eq 2 ] || { echo "Usage: $0 --check-option1 TREE" >&2; exit 2; }
    check_option1 "$2"
    exit
fi
[ "$#" -eq 0 ] || { echo "Unknown installer argument" >&2; exit 2; }

printf '%s\n' 'Whole-tree maintenance installation is blocked. Use the reviewed pinned Option 1 deployment plan.' >&2
exit 1
