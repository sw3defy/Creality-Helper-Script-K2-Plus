# Creality K2 Plus - Helper Script

## ACTIVE DEVELOPMENT — 2 December 2026

**Public installation and updates remain suspended.** PR #7 is superseded by our new Stock First architecture and will not be merged as the active solution. Existing installations are not automatically modified.

### Stock First — new development architecture

- Preserve original Creality firmware, scripts, movement macros, CFS, motor protection, calibration and native Creality Print connectivity.
- Prefer stock macros and native APIs; keep add-ons independent wherever possible.
- Install a mandatory Stock Integrity Checker before optional features. Verify integrity before and after installation, update and removal.
- Block modifications on unexplained differences. Never automatically overwrite or restore stock files.
- Validate the new menu options individually in numerical order after reference and recovery acceptance.

### Verified milestones

- Official firmware 1.1.8.0 installed after factory reset. Native self-checks and cutter calibration completed; homing, XYZ movement and Creality Print connectivity passed.
- Four verified stock backup archives and a reference library of 113 files plus checksum manifest.
- V3.1 integrity checker verified 860 unique protected entries with zero unexplained differences. V2 and V3 passed 32 combined isolated regression tests.
- 94 original macros, 73 potential macro dependency links, 206 literal native command names and 156 macro-to-native-command links catalogued. Static analysis does not prove runtime availability.
- Earlier Moonraker, Fluidd, Mainsail and camera work will be reused where compatible; earlier hardware results are historical, not acceptance of the new architecture.

### 2 December 2026 — Stock First foundation progress

- Historical native hardware baseline: single-colour print 12/12, multicolour print 13/13, power-cycle checks 8/8; installed core integrity and startup passed on the test printer.
- Native Fluidd v1.30.0-f3e4ac3 matches the official upstream release 153/153 files. Native nginx and camera routing are separate from the bundle. Native Python is 3.9.12.
- The 94 native macro definitions include five underscore-prefixed macros, explaining the reported 89 visible entries; individual full frontend behavior remains to be verified.
- [Recovery framework](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/commit/1aba78bdeaae36d9220b3ca15226778178aec662): 176/176 offline tests on Python 3.9.25 and 3.15.2.
- [Stock Reference Library](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/commit/ccb39b19c4a8c1aef6380e8be465e9338d95cab8): 191/191 offline tests on Linux Python 3.14.4. Separate ROM and working snapshots, guarded export and recovery preservation are implemented offline. Target capture, full history integration, current ARMv7 execution and target runtime validation remain outstanding.
- Development menu: 01 Stock Reference Library, 02–30 existing features and diagnostics, 31 Revert to Stock, 32 Complete Uninstall. Historical test IDs are unchanged.
- Physical recovery remains blocked where CFS mechanical idle cannot be verified. Creality Print compatibility with the independent upstream Moonraker candidate is unresolved. No new candidate or reference-library deployment has been authorized.

Next: finish SR.02 readiness checks, then controlled physical reference and recovery acceptance followed by individual feature validation. Reuse historical evidence and perform only change-relevant regression tests. Public installation remains suspended; no release date is confirmed.

STOCK FIRST. NATIVE FIRST. ADD-ONS SECOND. ALWAYS REVERSIBLE.

### 2 December 2026 — Physical Stock Reference Library acceptance (SR.03)

[Development commit e2cade2](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/commit/e2cade2eea00ed51bcaf739b6bd784cebe715d00) records the first successful physical reference capture and core update on the test K2 Plus. SR.02 passed 199/199 offline tests on both development Python runtimes; SR.03 passed 205/205 on both.

- Reference: 11,885 ROM entries, 11,728 working entries, one LMDB archive; 386 scoped ROM/active differences recorded, not automatically classified as corruption.
- Storage: approximately 820 MiB; capture approximately 17 minutes (estimated).
- Native Moonraker, Klipper readiness and Fluidd availability were maintained during observed checks.
- Core updated from 0.2.0-dev to 0.3.0-dev; 18 owned paths verified, 11/11 installed source components matched, approved baseline preserved and reference reuse passed.
- Native Python 3.9.12 parsed all 18 packaged Python files; target shell syntax passed. No optional feature was activated.
- CFS snapshot files are not guaranteed to represent atomic state. Physical uninstall/reinstall, external export and power-loss behavior remain unverified. Hardware-affecting Revert to Stock remains blocked pending a reliable CFS idle interlock.

Next: SR.04 controlled Complete Uninstall and reinstall with reference preservation, then sequential feature acceptance. Public installation remains suspended; this is one-printer evidence, not fleet-wide approval.

### 2 December 2026 — Physical recovery independence acceptance (SR.04A)

[Development acceptance commit 5246476](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/commit/5246476314c3c9a432823de4d9850d0d3129f85f).

- SR.04 stopped before removal because approved baseline retention and independent journal resume were incomplete. Both defects were corrected in SR.04A.
- Physical core update, Complete Uninstall and reinstall passed on the test printer. Installed version: 0.3.1-dev; all optional features remain locked.
- Original approved schema-3 bundle retained byte for byte; reference manifest unchanged; independent stock verification passed with the installation absent.
- Owner verified native touchscreen, Creality Print connectivity and camera preview while the core was absent.
- Reinstall reused the existing reference without recapture: 165.12 seconds bootstrap, 168.21 seconds end-to-end SSH. All 11 installed components and native integrity verified.
- 208/208 offline tests passed on each development Python runtime. Interrupted journal resume was tested offline, not by physical power loss.
- External export and physical power-loss recovery remain unverified. Hardware-affecting Revert to Stock remains blocked pending a verified native CFS idle interlock.

Next: option 02 Moonraker compatibility and safe activation, reusing historical evidence. Public installation remains suspended.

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
