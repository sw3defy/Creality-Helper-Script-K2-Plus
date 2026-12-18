## Follow-up — 18 December 2026

Option 17 now has an offline local Git history implementation. It reuses the
verified configuration snapshot, creates private full bundles and never
contacts a remote. The printer's Git availability and timing remain untested.
Options 13–16 retain the restrictions below. See
[Option 17 scope](option17-local-git-backup.md).

# Remaining option value review

This review uses the existing native/frontend findings, the menu source and
the historical scripts at `2cc1e1b9bc72bb9a4caa7a11ca7867df3c5f1cb7`.
It does not establish new physical parity. The owner approved retirement of
07, 08, 10, 18, 21, 22, 23 and 30 on 17 December 2026. HelixScreen (13) is
an alternative screen and remains listed and locked. Numbers 31 and 32 remain reserved for recovery.

| Option | Existing capability and assessment | Recommendation |
|---|---|---|
| 07 Useful Macros | Native START_PRINT and END_PRINT are preserved by the historical script. Its extra calibration and chamber wrappers add no demonstrated required workflow. | Retired |
| 08 Save Z-Offset Macros | The historical wrapper calls Z_OFFSET_APPLY_PROBE and SAVE_CONFIG, and its set/reset commands request movement. The probe command is available when the matching probe implementation is configured. Removing the wrappers leaves native probe support unchanged. | Retired |
| 09 M600 Filament Change | Native CFS and pause paths exist. The historical single-spool wrapper adds a different manual workflow with movement and heating. Safe native equivalence is unverified. | Keep locked |
| 10 KAMP | The owner approved retirement. The historical installer adds external adaptive meshing and purge macros and modifies native configuration. Native meshing and purging remain untouched; equivalent KAMP behavior is not claimed. | Retired |
| 11 Improved Shapers | Native SHAPER_CALIBRATE exists. Additional belt and graph workflows have unverified hardware requirements. | Keep locked |
| 12 Timelapse | The [standalone service](option12-standalone.md) supplies capture and export through existing camera and frontend panels without loading a native component. | Installed; panels and settings verified. Recording and export await a normal authorized print. |
| 13 HelixScreen | An alternative touchscreen retained by the owner. The [upstream K2 guide](option13-helixscreen-preparation.md) describes native screen and AI changes that require further review. | Prepared for subsequent review; keep locked |
| 14 Entware | A package manager supplies external tools beyond native controls. Its broad system changes and dependencies need a separately justified scope. | Keep locked |
| 15 OctoEverywhere | Remote access may differ from Creality's existing remote workflow. External account, network and security requirements remain unverified. | Keep locked |
| 16 Mobileraker Companion | External notifications may add value beyond the native app. The integration and account requirements remain unverified. | Keep locked |
| 17 Git Backup | The offline local-only implementation requires a trusted Git executable. No remote publication is allowed. | Locked until trusted Git is available |
| 18 Remove a feature | Existing feature menus already provide removal. A separate generic removal path would duplicate ownership and recovery controls. | Retired |
| 19 Backup Klipper configuration | The stock reference is a fixed recovery baseline. An on-demand copy of the current configuration provides a distinct user backup without altering native files. | One v70 physical backup passed in 7.843 s |
| 20 Restore Klipper configuration | Private selective review bundles contain requested and current bytes from selected existing files. Bulk restoration could overwrite calibration, CFS or safety state. | Review implemented offline; native apply locked pending exact approval and recovery design. |
| 21 Restart Klipper | Native service supervision already manages the service. A standalone restart adds disruption and no new capability. | Retired |
| 22 Restart Moonraker | Native service supervision already manages the service. A standalone restart adds disruption and no new capability. | Retired |
| 23 Restart Nginx | Native service supervision already manages the service. A standalone restart adds disruption and no new capability. | Retired |
| 24 View Klipper log | The existing redacted local viewer remains useful when the web interface is unavailable. | Keep |
| 25 View Moonraker log | The existing redacted local viewer remains useful when the web interface is unavailable. | Keep |
| 26 Show installed features | Helper ownership metadata is distinct from native frontend status. | Keep |
| 27 Check add-on updates | The offline implementation compares recorded installed versions with public stable releases for Fluidd, Mainsail and go2rtc after confirmation. It never installs or changes anything. | Implemented offline; target network and certificate behavior unverified |
| 28 Audit Moonraker configuration | The existing bounded native topology audit provides information beyond a general config editor. | Keep |
| 29 K2 Plus Firmware Inspector | The existing native version and build-reference summary provides a distinct compatibility view. | Keep |
| 30 Safe Update Manager | The guarded core updater already handles core publication and recovery. A separate generic manager has no established additional scope. | Retired |

## Option 19 scope

The menu creates a private, timestamped archive of the current configuration
folder. It preserves file bytes and records metadata and SHA-256 values in the
archive. The stock reference, native configuration, G-code and existing backups
remain untouched. Archives are user data outside the removable installation and
are preserved by recovery and uninstall. Option 20 can prepare a private selective review without modifying the source.

The operation uses the shared lock, verifies the affected core components and
checks native readiness before reading. It rejects links, special files,
filesystem crossings, unsafe destination permissions, changing source files and
oversized trees. It verifies the archive before a no-overwrite publication.
The archive can contain credentials. The directory is root-only and archives
are root-readable only. Interrupted writes may leave a private `.partial` file
for review. No automatic cleanup of unknown files is performed.

The limit is 4,096 entries, 32 MiB total, 8 MiB per file and 32 directory
levels. These bounds prevent an incomplete backup from being reported as
successful. Physical timing and compatibility remain unverified.


## Option 20 review boundary

The next offline candidate selects files from an existing private Option 19
archive and writes a new root-only review archive. It verifies selected backup
content and records the current bytes and metadata alongside the requested
bytes. It does not write, delete, apply or restart anything in native
configuration. Missing current files, links, changed archives and unsafe
metadata fail closed. Native application remains locked until an exact
path-specific change and rollback have been reviewed and authorized.
