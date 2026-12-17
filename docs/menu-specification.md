# Development menu specification

Updated for TEST 01.09. This is the development branch menu; the public
installer and release status remain unchanged.

| Option | Label | Current capability |
|---:|---|---|
| 01 | Stock Reference & Recovery Library | Read-only reference and history verification. |
| 02 | Install / Restore Stock Moonraker | Read-only classification against the device's approved original-ROM reference and live native health. A verified healthy install is a no-operation result. Restoration remains locked until the database, dependency, independent recovery, transaction, and CFS safety requirements pass. |
| 03 | Install / Update Full Fluidd | Locked pending production package and lifecycle acceptance. |
| 04 | Install / Update Full Mainsail | Locked pending production package and lifecycle acceptance. |
| 05 | Camera Support | Locked pending independently owned, persistent, authenticated runtime and recovery acceptance. |
| 06 | Retired | Omitted from the menu. Native fan controls remain unchanged. |
| 07–23 | Printing macros, integrations, backup/restore, and service controls | Locked pending demonstrated additional value and individual compatibility, lifecycle, recovery, and safety acceptance. |
| 24 | View Klipper log | Read-only last 50 lines; common credentials, private IPv4 addresses, and MAC addresses are redacted before display. |
| 25 | View Moonraker log | Read-only last 50 lines; common credentials, private IPv4 addresses, and MAC addresses are redacted before display. |
| 26 | Show installed features | Read-only ownership-registry listing; does not claim runtime health. |
| 27 | Check add-on updates | Read-only informational response; reports unavailable and does not check the network. |
| 28 | Audit Moonraker configuration | Read-only file/topology summary for the two known config files and native startup references. Does not follow unknown includes or validate config semantics. |
| 29 | K2 Plus Firmware Inspector | Read-only approved-reference summary plus current native firmware version/source and separate build-validation status. A missing reference must not hide a detected native version. |
| 30 | Safe Update Manager | Locked pending feature-specific update validation. |
| 31 | Revert to Stock Creality | Shared independent recovery path; CFS mechanical-idle state is unresolved on the verified target. |
| 32 | Complete Uninstall | Shared independent recovery path with its existing static-only safety predicate. |
| 00 | Exit | Exit the development menu. |

`READ ONLY` means selecting the option cannot mutate the printer. The current
Moonraker audit is intentionally limited to file presence, the init-script
config reference, the expected boot-link shape, and direct mutual includes; it
does not validate the active configuration or runtime. Log redaction is a
best-effort display safeguard, not a substitute for access-controlled logs.
`LOCKED`
means the requested installation, restoration, or runtime action has not
passed all required verification. A displayed status must not imply a feature
is installed, healthy, or verified unless the corresponding live check passed.

The legacy options continue as 07 Useful Macros,
08 Save Z-Offset Macros, 09 M600 Filament Change Support, 10 KAMP, 11 Improved
Shapers Calibrations, 12 Timelapse, 13 HelixScreen, 14 Entware, 15
OctoEverywhere, 16 Mobileraker Companion, 17 Git Backup, 18 Remove a feature,
19 Backup Klipper configuration, 20 Restore Klipper configuration, 21 Restart
Klipper, 22 Restart Moonraker, 23 Restart Nginx, 24 View Klipper log, 25 View
Moonraker log, 26 Show installed features, 27 Check add-on updates, 28 Audit
Moonraker configuration, 29 K2 Plus Firmware Inspector, and 30 Safe Update
Manager. Option 06 is retired and its number is reserved. Other options and
historical test IDs are not renumbered.
