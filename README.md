# Creality K2 Plus - Helper Script

A menu-driven helper script for the **Creality K2 Plus** and **K2 Plus Combo (with CFS)**.

Forked and adapted from the excellent [Guilouz Creality Helper Script](https://github.com/Guilouz/Creality-Helper-Script) - rebuilt from the ground up for the K2 Plus architecture.

## Wiki & Documentation

**[https://sw3defy.github.io/Creality-Helper-Script-Wiki-K2-Plus/](https://sw3defy.github.io/Creality-Helper-Script-Wiki-K2-Plus/)**

## Installation and safe updates

**Maintenance branch draft for K2 Plus and K2 Plus Combo.** Back up the active
printer configuration and existing Helper Script before any approved deployment.
Whole-tree installation is blocked. Option 1 verification and its deployment
procedure still require independent review and owner approval.

**Existing installations:** Do not copy the complete GitHub archive over
`/mnt/UDISK/helper-script`. That can overwrite local camera fixes and other
printer-specific files. Use a reviewed selective update instead.

### Read-only update audit

On an installation containing the audit script, run:

```sh
sh /mnt/UDISK/helper-script/scripts/check_updates.sh
```

The audit checks available stable upstream releases where possible, but
does not install, change settings, restart services or reboot. An unknown
installed version does not mean the feature is missing.

For safe upgrade requirements, see the
[Wiki update audit](https://sw3defy.github.io/Creality-Helper-Script-Wiki-K2-Plus/helper-script/safe-update-audit/).

### Offline archive reproducibility

The historical Option 1 shell check failed because Windows archive conversion
introduced CRLF line endings into four shell files. The original Git blobs for
all four files had LF line endings. For reproducible offline validation, record
the archive SHA-256 and test the exact archive bytes. A check on an LF-normalized
copy validates only that copy. See the [offline archive evidence](docs/option1-offline-archive-candidate.md).

## Features

| Option | Feature |
|--------|---------|
| 1 | Moonraker Extensions, maintenance verification |
| 2 | Fluidd, blocked pending overlay validation |
| 3 | Mainsail, port 4409. Changes blocked pending rollback review. |
| 4 | Existing camera integration for Fluidd and Mainsail |
| 5 | Fans Control Macros, blocked |
| 6 | Useful Macros, blocked pending stock/CFS compatibility |
| 7 | Save Z-Offset Macros, blocked |
| 8 | M600 Filament Change Support, blocked |
| 9 | KAMP, blocked |
| 10 | Improved Shapers Calibrations, blocked |
| 11 | Moonraker Timelapse, blocked |
| 12 | HelixScreen, blocked. A future approved installation requires a reboot, and first startup may take longer. |
| 13 | Entware Package Manager, blocked |
| 14 | OctoEverywhere, unavailable |
| 15 | Mobileraker Companion, unavailable |
| 16 | Git Backup, unavailable |
| 29 | Separate Safe Update Manager, blocked |

See the [validation matrix](docs/master-validation-matrix.md) for offline evidence
and hardware prerequisites.
The [maintenance reference](docs/wiki-maintenance-reference.md) covers every
menu action, troubleshooting, dependencies, and the release gate.

## Requirements

- Creality K2 Plus or K2 Plus Combo
- Root SSH access enabled
- SSH client (e.g. PuTTY on Windows)

## Discussions & Support

[Join the discussion](https://github.com/sw3defy/Creality-Helper-Script-Wiki-K2-Plus/discussions)

## Support the Project

<a href="https://buymeacoffee.com/sw3defy"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" height="40"></a>

<a href="https://ko-fi.com/sw3defy"><img src="https://ko-fi.com/img/githubbutton_sm.svg" height="40"></a>

## Credits

- [Guilouz](https://github.com/Guilouz) - Original Creality Helper Script for K1 Series
- [DnG-Crafts](https://github.com/DnG-Crafts/K2-Camera) - K2 camera WebRTC discovery
- [vsevolod-volkov](https://github.com/vsevolod-volkov/K2Plus-entware) - Entware on K2 Plus (wget shim solution)
- [AlexxIT/go2rtc](https://github.com/AlexxIT/go2rtc) - Stream conversion software
- [prestonbrown/HelixScreen](https://github.com/prestonbrown/helixscreen) - Modern touchscreen UI for Klipper
- [Klipper](https://www.klipper3d.org) - 3D printer firmware
- [Moonraker](https://moonraker.readthedocs.io) - API server
- [Fluidd](https://docs.fluidd.xyz) - Web interface
- [Mainsail](https://docs.mainsail.xyz) - Web interface
- [KAMP](https://github.com/kyleisah/Klipper-Adaptive-Meshing-Purging) - Adaptive meshing
- [Material for MkDocs](https://squidfunk.github.io/mkdocs-material/) - Wiki theme
