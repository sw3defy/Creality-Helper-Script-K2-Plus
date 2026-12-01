#!/bin/sh
# Read-only K2 native firmware-version and OTA-state diagnostic.
set -u

printf '%s\n' 'Creality native current-version getter:'
if [ -r /etc/ota_bin/get_ota_current_version.sh ]; then
    sed -n '1,8p' /etc/ota_bin/get_ota_current_version.sh
else
    printf '%s\n' 'UNKNOWN (native getter not present)'
fi

printf '%s\n' 'Secondary system version metadata (sys_version only):'
version_file=/mnt/UDISK/creality/userdata/config/system_version.json
if [ -r "$version_file" ]; then
    sed -n '/"sys_version"[[:space:]]*:/p' "$version_file"
else
    printf '%s\n' 'sys_version=UNAVAILABLE'
fi

if ! command -v fw_printenv >/dev/null 2>&1; then
    printf '%s\n' 'fw_printenv: UNAVAILABLE'
    exit 0
fi

printf '%s\n' 'Primary installed printer firmware (native version variable):'
if ! fw_printenv version 2>&1; then
    printf '%s\n' 'Installed version: UNKNOWN'
fi

printf '%s\n' 'Boot and OTA control state (not installed-version values):'
for key in boot_partition swu_version swu_next swu_mode swu_software; do
    value=$(fw_printenv "$key" 2>/dev/null) || value="$key=UNKNOWN"
    case "$value" in
        "$key"=*) value=${value#*=} ;;
        *) value=UNKNOWN ;;
    esac
    value=$(printf '%s' "$value" | tr -cd 'A-Za-z0-9._:+/-')
    [ -n "$value" ] || value=UNKNOWN
    printf '%s=%s\n' "$key" "$value"
done

if [ -r /sys/devices/platform/swd/update_progress ]; then
    value=$(cat /sys/devices/platform/swd/update_progress 2>/dev/null || true)
    value=$(printf '%s' "$value" | tr -cd 'A-Za-z0-9._:+/-')
    [ -n "$value" ] || value=UNKNOWN
    printf 'update_progress=%s\n' "$value"
else
    printf '%s\n' 'update_progress=UNAVAILABLE'
fi

printf '%s\n' 'OS release metadata (not Creality firmware version):'
for file in /rom/etc/openwrt_release /rom/etc/openwrt_version /etc/os-release; do
    if [ -r "$file" ]; then
        printf '%s\n' "[$file]"
        case "$file" in
            */openwrt_release)
                sed -n -e '/^DISTRIB_ID=/p' -e '/^DISTRIB_RELEASE=/p' "$file" ;;
            */openwrt_version) sed -n '1p' "$file" ;;
            */os-release)
                sed -n -e '/^NAME=/p' -e '/^VERSION_ID=/p' "$file" ;;
        esac
    fi
done

printf '%s\n' 'No firmware variable, partition, service, or file was modified.'
