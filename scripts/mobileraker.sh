#!/bin/sh
case "${1-}" in
    install|remove)
        printf '%s\n' 'Mobileraker Companion is unavailable on K2 Plus. No changes were made.' >&2
        exit 1
        ;;
    *) printf 'Usage: %s [install|remove]\n' "$0" >&2; exit 2 ;;
esac
