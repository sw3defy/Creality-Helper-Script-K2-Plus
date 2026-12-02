# Development menu specification

Updated for TEST 01.08. This is the development branch menu; the public
installer and release status remain unchanged.

| Option | Label | Current capability |
|---:|---|---|
| 01 | Stock Reference & Recovery Library | Read-only reference and history verification. |
| 02 | Install / Restore Stock Moonraker | Read-only classification against the device's approved original-ROM reference and live native health. A verified healthy install is a no-operation result. Restoration remains locked until the database, dependency, independent recovery, transaction, and CFS safety requirements pass. |
| 03 | Install / Update Full Fluidd | Locked pending production package and lifecycle acceptance. |
| 04 | Install / Update Full Mainsail | Locked pending production package and lifecycle acceptance. |
| 05 | Camera Support | Locked pending independently owned, persistent, authenticated runtime and recovery acceptance. |
| 06–30 | Existing development options in their current order | Existing read-only diagnostics remain available; unvalidated changes remain locked. |
| 31 | Revert to Stock Creality | Shared independent recovery path; CFS mechanical-idle state is unresolved on the verified target. |
| 32 | Complete Uninstall | Shared independent recovery path with its existing static-only safety predicate. |
| 00 | Exit | Exit the development menu. |

`READ ONLY` means selecting the option cannot mutate the printer. `LOCKED`
means the requested installation, restoration, or runtime action has not
passed all required verification. A displayed status must not imply a feature
is installed, healthy, or verified unless the corresponding live check passed.

The legacy options continue as 06 Fans Control Macros, 07 Useful Macros,
08 Save Z-Offset Macros, 09 M600 Filament Change Support, 10 KAMP, 11 Improved
Shapers Calibrations, 12 Timelapse, 13 HelixScreen, 14 Entware, 15
OctoEverywhere, 16 Mobileraker Companion, 17 Git Backup, 18 Remove a feature,
19 Backup Klipper configuration, 20 Restore Klipper configuration, 21 Restart
Klipper, 22 Restart Moonraker, 23 Restart Nginx, 24 View Klipper log, 25 View
Moonraker log, 26 Show installed features, 27 Check add-on updates, 28 Audit
Moonraker configuration, 29 K2 Plus Firmware Inspector, and 30 Safe Update
Manager. Historical test IDs are not renumbered.
