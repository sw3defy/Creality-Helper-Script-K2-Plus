# Creality K2 Plus - Helper Script

## ACTIVE DEVELOPMENT — 1 December 2026

**Public installation and updates remain suspended.** PR #7 is superseded by our new Stock First architecture and will not be merged as the active solution. Existing installations are not automatically modified.

### Stock First — new development architecture

- Preserve original Creality firmware, scripts, movement macros, CFS, motor protection, calibration and native Creality Print connectivity.
- Prefer stock macros and native APIs; keep add-ons independent wherever possible.
- Install a mandatory Stock Integrity Checker before optional features. Verify integrity before and after installation, update and removal.
- Block modifications on unexplained differences. Never automatically overwrite or restore stock files.
- Validate options 1–29 individually in numerical order.

### Verified milestones

- Official firmware 1.1.8.0 installed after factory reset. Native self-checks and cutter calibration completed; homing, XYZ movement and Creality Print connectivity passed.
- Four verified stock backup archives and a reference library of 113 files plus checksum manifest.
- V3.1 integrity checker verified 860 unique protected entries with zero unexplained differences. V2 and V3 passed 32 combined isolated regression tests.
- 94 original macros, 73 potential macro dependency links, 206 literal native command names and 156 macro-to-native-command links catalogued. Static analysis does not prove runtime availability.
- Earlier Moonraker, Fluidd, Mainsail and camera work will be reused where compatible; earlier hardware results are historical, not acceptance of the new architecture.

### 1 December 2026 — Native hardware detection milestone

Development commit [`ad6afd3`](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/commit/ad6afd348cfde93d1d1443fbb68454e0d3fcdecd) reports 148/148 passing offline regression tests. The core uses per-printer stock references, supports compatibility assessment independently of firmware version display, and provides a technical menu with simple Yes/No confirmations. Native firmware detection uses `fw_printenv version` with validated `sys_version` JSON as a secondary source. Native read-only Moonraker `box` status detects CFS units and slot capacity without inferring loaded filament. One connected CFS was observed on the test printer; multiple-unit and no-CFS regression cases are synthetic. No new core deployment or Moonraker changes have been performed. Public installation remains suspended.

Next: complete native single- and multicolor baseline prints, assess OrcaSlicer native connectivity and CFS synchronization, then validate the controlled core update before Option 1. No public release date is confirmed. STOCK FIRST. NATIVE FIRST. ADD-ONS SECOND.

No replacement installer or release date is confirmed. Follow the [Web Wiki](https://sw3defy.github.io/Creality-Helper-Script-Wiki-K2-Plus/) for current progress. [PR #7](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/pull/7) is historical evidence only.

A menu-driven helper script for the **Creality K2 Plus** and **K2 Plus Combo (with CFS)**.

Forked and adapted from the excellent [Guilouz Creality Helper Script](https://github.com/Guilouz/Creality-Helper-Script) - rebuilt from the ground up for the K2 Plus architecture.

## Wiki & Documentation

**[https://sw3defy.github.io/Creality-Helper-Script-Wiki-K2-Plus/](https://sw3defy.github.io/Creality-Helper-Script-Wiki-K2-Plus/)**

## Installation

**Installation temporarily suspended.** The legacy Helper Script has been withdrawn while stock firmware and CFS compatibility are reviewed. Do not download or run older installers. Existing installations are not automatically modified. Current development status is tracked in the [Web Wiki](https://sw3defy.github.io/Creality-Helper-Script-Wiki-K2-Plus/).

## Features under review (legacy menu numbering; not currently available for public installation)

| Option | Feature |
|--------|---------|
| 1 | Moonraker Extensions & Update Manager |
| 2 | Fans Control Macros |
| 3 | Useful Macros (START_PRINT / END_PRINT) |
| 4 | Save Z-Offset Macros |
| 5 | M600 Filament Change Support |
| 6 | KAMP (Klipper Adaptive Meshing & Purging) |
| 7 | Improved Shapers Calibrations |
| 8 | Fluidd (install/update/repair - port 4408) |
| 9 | Mainsail (install/update/repair - port 4409) |
| 10 | Moonraker Timelapse |
| 11 | Camera Support for Fluidd and Mainsail (WebRTC via go2rtc) |
| 12 | HelixScreen (modern touchscreen UI) |
| 13 | OctoEverywhere |
| 14 | Mobileraker Companion |
| 15 | Entware Package Manager |
| 16 | Git Backup |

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
