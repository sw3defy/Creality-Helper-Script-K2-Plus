# Development menu specification

Updated for TEST 01.09. This is the development branch menu; the public
installer and release status remain unchanged.

| Option | Label | Current capability |
|---:|---|---|
| 01 | Stock Reference & Recovery Library | Read-only reference and history verification. |
| 02 | Install / Restore Stock Moonraker | Read-only classification against the device's approved original-ROM reference and live native health. A verified healthy install is a no-operation result. Restoration remains locked until the database, dependency, independent recovery, transaction, and CFS safety requirements pass. |
| 03 | Install / Update Full Fluidd | Managed Full Fluidd on 4408. Updating the owned bridge is required for the new timelapse panels. |
| 04 | Install / Update Full Mainsail | Managed Full Mainsail on 4409. Updating the owned bridge is required for the new timelapse panels. |
| 05 | Camera Support | Managed camera bridge. Standalone Timelapse requires Camera Support to be active. |
| 06, 07, 08, 10, 18, 21, 22, 23, 30 | Retired | Omitted from the menu with owner approval. Native controls remain unchanged. |
| 09, 11, 13–17, 20 | Printing, integrations and restore | Locked. HelixScreen remains listed as an alternative touchscreen. |
| 12 | Standalone Timelapse | [Guarded offline implementation](option12-standalone.md) using Camera Support and the existing frontend panels. Physical acceptance pending. |
| 19 | Backup Klipper configuration | Creates a private, verified copy of the current configuration. One v70 physical backup passed in 7.843 seconds. |
| 24 | View Klipper log | Read-only last 50 lines; common credentials, private IPv4 addresses, and MAC addresses are redacted before display. |
| 25 | View Moonraker log | Read-only last 50 lines; common credentials, private IPv4 addresses, and MAC addresses are redacted before display. |
| 26 | Show installed features | Read-only ownership-registry listing; does not claim runtime health. |
| 27 | Check add-on updates | After confirmation, compares recorded add-on versions with public upstream stable releases. No installation. Offline only; target network behavior unverified. |
| 28 | Audit Moonraker configuration | Read-only file/topology summary for the two known config files and native startup references. Does not follow unknown includes or validate config semantics. |
| 29 | K2 Plus Firmware Inspector | Read-only approved-reference summary plus current native firmware version/source and separate build-validation status. A missing reference must not hide a detected native version. |
| 30 | Retired | The guarded core updater covers core publication and recovery. |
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

The owner retired options 06, 07, 08, 10, 18, 21, 22, 23 and 30. Their numbers
remain reserved. HelixScreen remains listed at 13 as an alternative touchscreen.
All other option numbers and historical test IDs are unchanged.

Option 12 uses the [standalone timelapse service](option12-standalone.md).
The earlier native-loader candidate remains blocked. [Option 13 preparation](option13-helixscreen-preparation.md)
records the native-functionality conflict in the upstream on-printer installer.
