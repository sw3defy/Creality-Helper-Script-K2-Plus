# Creality K2 Plus - Helper Script

## ACTIVE DEVELOPMENT — 30 November 2026

**The project is actively maintained. Public installation remains temporarily suspended** while we rebuild and validate the Helper Script in dependency order. Existing installations are not automatically modified.

### Latest development progress

- Moonraker Extensions (option 1): existing installation verified on the physical K2 Plus, including object and metadata processing. Fresh installation and removal remain unverified.
- Fluidd (option 2): v1.38.1 live installation and repair passed using persistent UDISK storage, atomic update transactions, verified rollback data and preserved original firmware-backed assets. Browser acceptance passed. First-time migration interruption recovery and automated stock restoration remain release blockers.
- Live camera playback confirmed in both Fluidd and Mainsail. Reboot persistence and automatic recovery remain unverified.
- Physical validation: 2 of 29 menu options completed within the tested scope. Next: option 3 Mainsail. [Hardware-tested source snapshot](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/commit/2f04320590aab62d4311a11d468bff71c7df720d) is available for development review, not public installation.
- The existing camera fix, stock firmware, CFS, touchscreen and stock macros remain protected requirements.
- Timelapse and nozzle-clogging reports remain under investigation; causation is not established.
- Native Moonraker Update Manager remains disabled; the separate Safe Update Manager is not yet available.

Development continues with verified backups, rollback, compatibility checks and beginner-friendly installation guidance. Isolated test results do not establish compatibility with every firmware version or physical printing and CFS behavior.

Follow [development PR #7](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/pull/7) and the [project Wiki](https://sw3defy.github.io/Creality-Helper-Script-Wiki-K2-Plus/) for progress. The previous 29 November target is not a confirmed release date. Public installation will resume only after acceptance checks pass.

A menu-driven helper script for the **Creality K2 Plus** and **K2 Plus Combo (with CFS)**.

Forked and adapted from the excellent [Guilouz Creality Helper Script](https://github.com/Guilouz/Creality-Helper-Script) - rebuilt from the ground up for the K2 Plus architecture.

## Wiki & Documentation

**[https://sw3defy.github.io/Creality-Helper-Script-Wiki-K2-Plus/](https://sw3defy.github.io/Creality-Helper-Script-Wiki-K2-Plus/)**

## Installation

**Installation temporarily suspended.** The legacy Helper Script has been withdrawn while stock firmware and CFS compatibility are reviewed. Do not download or run older installers. Existing installations are not automatically modified. Development testing is tracked in [PR #7](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/pull/7).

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
