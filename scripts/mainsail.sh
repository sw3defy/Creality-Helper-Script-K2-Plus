#!/bin/sh
# Preserve an existing Mainsail installation while mutation safety is reviewed.
case "${1-}" in
    install|update|repair|remove|restore)
        printf '%s\n' 'Mainsail option 3 is blocked pending verified health-check rollback.' >&2
        exit 1
        ;;
    status) ;;
    *) printf 'Usage: %s [install|update|repair|remove|restore|status]\n' "$0" >&2; exit 2 ;;
esac

SCRIPT_DIR=/mnt/UDISK/helper-script
. "$SCRIPT_DIR/scripts/system.sh"
MAINSAIL_DIR=/usr/share/mainsail
NGINX_CONF=/etc/nginx/nginx.conf

check_mainsail_nginx_block() {
    grep -q "listen 4409" "$NGINX_CONF" 2>/dev/null
}

status_mainsail() {
    echo ""
    echo "Mainsail status:"
    if [ -f "$MAINSAIL_DIR/index.html" ]; then
        log_success "Static files present at $MAINSAIL_DIR"
        if [ -f "$MAINSAIL_DIR/version" ]; then
            echo "  Version: $(cat $MAINSAIL_DIR/version)"
        fi
    else
        log_warn "Static files NOT found at $MAINSAIL_DIR"
    fi

    if check_mainsail_nginx_block; then
        log_success "Nginx block present (port 4409)"
    else
        log_warn "Nginx block NOT found for port 4409"
    fi

    if pgrep -f nginx > /dev/null; then
        log_success "Nginx is running"
    else
        log_warn "Nginx is NOT running"
    fi
    echo ""
}

status_mainsail
