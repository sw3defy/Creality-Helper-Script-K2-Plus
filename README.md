# Creality K2 Plus — Helper Script

## 🎄 Merry Christmas from Sw3Defy! — 24 December 2026

To everyone following the K2 Plus Helper Script project: Merry Christmas, and thank you for your patience, feedback and support!

We've made substantial progress toward our first public release. The development printer is running **Core 0.3.109-dev / Recovery v99**, with independent Git-based updates, a redesigned 23-option menu and installation/removal progress indicators. Fourteen options have passed their documented acceptance scope, including the full Fluidd and Mainsail frontends, live camera video and snapshots, Entware and configuration backup. Timelapse is active with automatic capture and rendering; OctoEverywhere and Mobileraker are installed and awaiting account pairing.

Our remaining work is to complete the final feature integrations and physical acceptance, then significantly reduce installation times. A Better Input Calibration and Advanced Klipper Macros are registered but still await safe activation. We will not compromise native Creality functionality or recovery to rush the release.

**v1.0.0 is not yet released, and public installation remains disabled.** We're excited to share the finished project when it is ready.

Wishing you and your families a wonderful Christmas and happy printing!

— Jimmy / Sw3Defy

[Current acceptance status](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/blob/development/stock-first/docs/v110-physical-acceptance.md) · [Live Wiki](https://sw3defy.github.io/Creality-Helper-Script-Wiki-K2-Plus/)

---

## Current physical acceptance — 24 December 2026

**Core 0.3.109-dev / Recovery v99 is installed on the development printer. Public installation remains disabled.** Direct Git updates are active; the latest guarded update took 32.963 s through the ready menu (30 s maximum). Scoped native protection passed; no pending transaction was detected.

- 14 of 23 options have passed their recorded scope. Full Fluidd, Mainsail and Camera Support are accepted within scope; Timelapse is active with automatic capture/rendering, but real recording/export remain pending.
- A Better Input Calibration 2.2.1 and Advanced Klipper Macros 1.1.1 are registered but not yet active in live Klipper. Native startup also initializes the CFS wrapper; its mechanical behavior is unverified. Do not restart solely to clear the safety gate. Home-Z remains held.
- OctoEverywhere and Mobileraker are installed and active; owner pairing is pending. GitHub Configuration Backup requires private repository setup and authorized upload.
- Approved file-only selective restoration and non-actuating Stock Mode use operation-specific safety checks. Native restoration, final Stock Mode and Complete Uninstall acceptance remain pending.
- Feature installation performance optimization is deferred until functional acceptance is complete.

[Current development release](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/releases/tag/core-v0.3.109-dev) · [Acceptance register](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/blob/development/stock-first/docs/v110-physical-acceptance.md) · [Native startup guidance](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/blob/development/stock-first/docs/native-startup-activation.md) · [Live Wiki](https://sw3defy.github.io/Creality-Helper-Script-Wiki-K2-Plus/)

Earlier records below are historical and do not authorize deployment.

## Earlier development candidate - 22 December 2026

**Public installation remains disabled.** Core 0.3.104-dev / Recovery v97 is
a development candidate. The selected printer baseline remains 0.3.99-dev /
v96. The owner reports successful prints without recurring homing errors.
Mainsail was disabled successfully; standalone Timelapse disable timed out and
its prior state was subsequently healthy. No fresh installation was performed.

Stock Mode still needs a verified CFS activity signal. Complete Uninstall has a
separate guarded path after all add-ons are disabled. Registered camera route
restoration and webcam removal need exact owner approval. Home-Z remains held.
See the [physical acceptance register](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/blob/development/stock-first/docs/v104-physical-acceptance.md).

[Development release](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/releases/tag/core-v0.3.104-dev) |
[Physical acceptance register](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/blob/development/stock-first/docs/v104-physical-acceptance.md) |
[Web Wiki](https://sw3defy.github.io/Creality-Helper-Script-Wiki-K2-Plus/)

Earlier development records below are historical.

## Current release preparation — 21 December 2026

**Public installation remains disabled.** Core 0.3.99-dev / Recovery v96 remains installed on the development printer. Core 0.3.101-dev / Recovery v96 is a source-only functional review, not a released installer. The prior v1.0.0 draft is superseded.

- The revised 22-option interface, feature review and physical acceptance register are published.
- **Option 06 — A Better Input Calibration:** native Klipper compatibility review is implemented; automatic calibration and saving remain blocked because the examined public K2 source saves before a wrapper can validate both axis results, installed-source equivalence is unverified, and the motion hold remains active. Existing read-only analysis is retained.
- Printer/CFS information and refresh require physical acceptance. Additional Klipper macros have been assessed as research only, not approved for installation.
- After owner approval and resolution of applicable guards, the planned acceptance is a complete guarded uninstall, verification of stock functionality, fresh installation and individual physical feature acceptance. The previously accepted timing deviations stand.

[Current interface](https://sw3defy.github.io/Creality-Helper-Script-Wiki-K2-Plus/helper-script/interface/) · [Calibration design](https://sw3defy.github.io/Creality-Helper-Script-Wiki-K2-Plus/helper-script/improved-shapers-calibrations-k2plus/) · [Advanced macro assessment](https://sw3defy.github.io/Creality-Helper-Script-Wiki-K2-Plus/helper-script/advanced-macro-assessment/) · [Functional review](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/blob/development/stock-first/docs/final-functional-review.md) · [Final physical acceptance register](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/blob/development/stock-first/docs/final-physical-acceptance.md)

Earlier release and installation records below are historical, not current installation instructions.

## Previous v1.0.0 draft — superseded

The owner accepted the measured v99 performance deviations. The release retains Core 0.3.99-dev / Recovery v96 and direct Git updates. Public installation remains disabled pending final approval. [Release record and proposed installation command](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/blob/development/stock-first/docs/v1.0.0-release.md).

## Core 0.3.99-dev — installed

Core 0.3.99-dev / Recovery v96 is installed on the development printer. The guarded update and scoped native protection passed. The v98 updater took 34.465 s through the ready menu excluding confirmation waits, above 30 s. Standalone startup took 3.306 s, above 1 s. The v99 updater remains unmeasured. Public installation remains disabled. [Update record](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/blob/development/stock-first/docs/v99-direct-git-update.md).

## Core 0.3.98-dev - previous baseline

Core 0.3.98-dev / Recovery v96 is installed on the development printer. Scoped native protection passed and Klipper and Moonraker were ready. The v96 updater took 36.205 s through the ready menu excluding confirmation waits, above the 30 s limit. Menu relaunch took 1.412 s, above 1 s. The v98 updater remains unmeasured. Public installation is disabled. [Update record](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/blob/development/stock-first/docs/v98-direct-git-update.md).

Previous [v96 update](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/blob/development/stock-first/docs/v96-direct-git-update.md) took 35.107 s. The v95 updater performed that transaction.


## Earlier direct Git update - 21 December 2026

Core 0.3.94-dev / Recovery v96 is selected on the development printer. The single direct Git update took 47.751 s through the ready menu, exceeding the 30 s maximum. The guarded native boundary passed; Klipper and Moonraker were ready, with no pending transaction. Public installation remains disabled.

[Release](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/releases/tag/core-v0.3.94-dev) · [Update record](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/blob/development/stock-first/docs/v94-installation.md)

## Previous v95 development update — 21 December 2026

## Core 0.3.95-dev — installed

Core 0.3.95-dev / Recovery v96 is installed on the development printer. The approved revision and digest matched, the guarded native boundary passed, and Klipper and Moonraker were ready. The complete update took 51.075 s, exceeding the 30 s maximum. The v94 updater performed this transaction. The inner bottleneck remains unmeasured. Public installation remains disabled. [Update record](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/blob/development/stock-first/docs/v95-direct-git-update.md).

## Modular Git migration - 19 December 2026

Core 0.3.85-dev / recovery v88 is a development candidate. Core 0.3.84-dev / recovery v87 remains installed. Option 27 manages separately versioned feature releases. Public installation remains disabled.

[Architecture and migration](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/blob/02351fdf6043a6887f4558a1e2f35d87d2194f8f/docs/modular-git-architecture.md) | [Development release](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/releases/tag/core-v0.3.85-dev) | [Source CI](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/50543391821)

Earlier instructions and measurements below are historical.

## v87 guarded installation - 19 December 2026

Core 0.3.84-dev / recovery v87 is installed. Native readiness, component identity, registered feature states and reference preservation passed. The complete update took 84.084 seconds excluding transfer, above the 30-second limit. Public installation stays disabled.

[Installation evidence](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/blob/development/stock-first/docs/v87-installation.md) | [Source CI](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/50532667709)

Earlier instructions and measurements below are historical.

## v87 offline speed correction - 19 December 2026

Core 0.3.82-dev / recovery v85 remains installed. Core 0.3.84-dev / recovery v87 removes duplicate preparation and native Fluidd reference work. Physical speed remains unverified. Public installation stays disabled.

[Installation evidence](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/blob/development/stock-first/docs/v85-installation.md) | [Candidate design and identity](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/blob/development/stock-first/docs/core-speed-correction-v87.md) | [Source CI](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/50532667709)

Earlier instructions and measurements below are historical.

## v85 installation and v86 candidate — 19 December 2026

Core 0.3.82-dev / recovery v85 is installed. The guarded update completed in 75.811 seconds to the ready menu, or 95.992 seconds including local preparation, excluding transfer. The 30-second limit failed. Core 0.3.83-dev / recovery v86 is an offline correction and requires separate physical authorization. Public installation stays disabled.

[Installation evidence](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/blob/development/stock-first/docs/v85-installation.md) | [Candidate design and identity](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/blob/development/stock-first/docs/core-only-transactions-v86.md) | [Source CI](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/50518425961)

Earlier instructions and measurements below are historical.

## Core-only update candidate — 19 December 2026

Core 0.3.81-dev / recovery v84 remains installed on the owner printer. Core 0.3.82-dev / recovery v85 is an offline candidate that publishes only changed core files without relocating or scanning unrelated add-ons. The v84 update took 202.083 seconds to the ready menu. v85 physical performance is unverified and requires separate authorization. Public installation stays disabled.

[Architecture, package identity and limits](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/blob/development/stock-first/docs/core-only-transactions-v85.md) | [Source CI](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/50515668048)

Earlier instructions and measurements below are historical.

## Guarded v84 installation - 19 December 2026

The owner-installed baseline is Core 0.3.81-dev / recovery v84. The guarded update returned to the menu and preserved registered feature states. The update took 202.083 seconds to the ready menu, exceeding the 30-second limit. No repeat installation was performed. Public installation stays disabled.

[Installation record](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/blob/development/stock-first/docs/v84-installation.md)

Earlier instructions and measurements below are historical.

## Offline performance candidate - 19 December 2026

The installed core remains 0.3.79-dev / recovery v82. Core 0.3.81-dev / recovery v84 is the consolidated offline candidate. It reuses live transaction identities, consolidates recovery and package processing, and defers menu observations. Physical timing remains unverified. Public installation stays disabled.

[Performance record and package identity](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/blob/development/stock-first/docs/project-wide-performance-v84.md) | [Source CI](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/50507068822)

Earlier instructions and measurements below are historical.

## Offline performance candidate - 19 December 2026

The installed core remains 0.3.79-dev / recovery v82. Core 0.3.80-dev / recovery v83 is an offline candidate. It removes duplicate companion staging and reuses transaction-scoped verification. Physical timing remains unverified. Public installation stays disabled.

[Performance record and package identity](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/blob/development/stock-first/docs/project-wide-performance-v83.md) | [Source CI](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/50500727408)

Earlier instructions and measurements below are historical.

## Current physical status - 19 December 2026

Core 0.3.79-dev / recovery v82 is installed after one guarded update.
Scoped native integrity and readiness passed. Options 15 and 16 are installed
locally and disabled; cloud activation, pairing and boot recovery remain pending.
Synthetic Git history passed. Core and companion operations exceeded their
mandatory time limits. Public installation remains disabled.

[Physical acceptance report](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/blob/development/stock-first/docs/v82-physical-acceptance.md) | [Source CI](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/50478996035)

## Earlier verified status — 19 December 2026

**Public installation remains disabled.** Core 0.3.77-dev / recovery v80 is
installed after one scoped physical acceptance. Core 0.3.78-dev / recovery v81
is an offline candidate and has not been installed.

Fluidd 4408, Mainsail 4409, native Moonraker 7125, JPEG snapshots and Timelapse
panels passed scoped checks. Core, startup and Option 14 timing limits failed.
Git and age ran in the private Entware environment. Synthetic encrypted recovery
passed independent decryption and selective review; Git history exposed a
missing random device, corrected in the offline candidate.

Options 15 and 16 have emulated ARMv7 dependency checks. Managed activation
and native authentication remain unverified. HelixScreen desktop setup was
checked in isolation, without a graphical launch. Native touchscreen
integration remains locked. Live GitHub backup requires a separately authorized
private repository and credentials.

[Physical report](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/blob/development/stock-first/docs/v80-physical-acceptance.md) · [Offline correction](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/blob/development/stock-first/docs/v81-functional-review.md) · [CI](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/50434804509)

Earlier instructions below are historical and do not authorize deployment.

## Current development — 18 December 2026

**Public installation remains disabled.** Core 0.3.73-dev / recovery v76 is the
installed scoped-acceptance baseline. Core 0.3.77-dev / recovery v80 is an
offline review candidate. Full Fluidd uses 4408, Full Mainsail 4409 and native
Moonraker 7125. Native Fluidd returns on 4408 when Full Fluidd is disabled.

Option 17 now provides opt-in, user-owned private GitHub configuration history
and separately selected age-encrypted recovery. Option 19 remains independent.
Option 13 has an independent desktop installer. Options 15 and 16 remain
blocked pending a compatible dependency set and target verification.
No live backup or new physical acceptance is claimed.

[Functional review and setup](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/blob/development/stock-first/docs/v80-functional-review.md) · [Regression CI](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/50349185199)

Earlier installation instructions are historical and do not authorize deployment.

## Current development — 18 December 2026

**Public installation remains disabled.** Core 0.3.73-dev / recovery v76 is the
installed scoped-acceptance baseline. Full Fluidd uses 4408, Full Mainsail 4409,
and native Moonraker 7125. Native Fluidd returns on 4408 when Full Fluidd is disabled.

Core **0.3.76-dev / recovery v79** is an offline review candidate. Option 17
supports opt-in private GitHub backup using optional Entware Git. Only
allowlisted reconstructed numeric settings enter the new history or remote;
Option 19 remains an independent full private archive. Option 11 compares existing
PSD exports. Option 09 was retired with owner consent. Options 13, 15 and 16
remain limited or blocked. Native restore is not authorized.

[Functional review and setup](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/blob/development/stock-first/docs/v79-functional-review.md) · [Regression CI](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/50333023097)

Earlier instructions below are historical and do not authorize installation.

## Current development status — 18 December 2026

**Public installation and executable releases remain disabled.** Core 0.3.73-dev
/ recovery v76 remains the installed, scoped functional baseline. Full Fluidd
uses 4408, Full Mainsail 4409 and native Moonraker 7125. Native Fluidd returns
on 4408 when Full Fluidd is disabled or removed. Camera Support is separate.

The consolidated **0.3.75-dev / v78** candidate is offline only. Option 20 adds
private comparisons and a journaled selective-restore path. Native application
remains locked without an exact approved target and verified live safety state.
Options 09, 11 and 13–17 retain their documented limits. No additional options
were retired. Timelapse recording and export await a normal authorized print.

[Candidate and menu review](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/blob/development/stock-first/docs/v78-functional-completion.md)
[CI 50317475544](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/50317475544)
passed 656 tests on both supported Python versions. The v76 update and startup
missed their timing limits. No v78 physical acceptance has occurred.

### Earlier development history

The material below is historical. Legacy installer commands and superseded menu
or port instructions are not current installation instructions.

## Earlier v76 development status (historical)

**Public installation and executable releases remain disabled.** Core 0.3.73-dev
/ recovery v76 passed scoped functional checks on the development printer.
Full Fluidd uses 4408, Full Mainsail 4409 and native Moonraker 7125. Native
Fluidd must return on 4408 when Full Fluidd is disabled or removed. Camera
Support remains separate. Native Creality services and authentication retain
priority.

The update took 88.707 s and standalone SSH launch 1.265 s, exceeding the
30 s and 1 s limits. Both Timelapse panels and saved automatic settings were
checked; recording and export await a normal authorized print. The offline
v77 candidate prepares private selective restore reviews, with native apply
locked. [Development evidence](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/tree/development/stock-first)
and [physical report](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/blob/development/stock-first/docs/v76-physical-acceptance.md)
record the scope and limitations.

### Earlier development history

The following dated material is historical. Legacy installer commands and
superseded ports are not current installation instructions.

## Development status — 3 December 2026

**Public installation and executable releases are disabled.** Do not run legacy installer commands or treat current development work as a production release. Existing installations are not automatically changed.

### Stock First architecture

- Preserve original Creality firmware, Moonraker, Klipper, macros, configuration, calibration, CFS, motor protection, services, touchscreen behavior, and Creality Print communication.
- Keep independently owned features removable and recoverable. Never silently modify or restore native files.
- Current port requirements: Full Fluidd **4408**, Full Mainsail **4409**, native Creality Moonraker **7125**.
- When Full Fluidd is disabled or removed, native Fluidd must be restored on its original 4408 route; native Fluidd has no separate port allocation.
- Camera integration is a separate feature under Option 05.

These are architectural requirements, not a declaration of physical feature acceptance.

### Current development evidence

The next development core package is `0.3.8-dev`; it fixes the Option 04 Mainsail menu dispatch so it reaches the existing independently owned Mainsail v2.19.0 lifecycle on port 4409. This code has not been installed on the printer. GitHub Actions run [47186300940](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/47186300940) passed all 293 tests on Python 3.9.25 and 3.15.2 with Node.js and no skips. Earlier focused Fluidd route/lifecycle evidence remains 154/154. These offline checks do not establish compatibility with the printer's nginx worker, OpenWrt filesystem/overlay, procd, native runtime behavior, or physical startup.

Historical physical tests of the printer, Full Fluidd, camera, CFS and recovery remain historical evidence; they do not accept the current frontend route implementation. An unresolved Home-Z motion incident has suspended physical motion testing. Mainsail target preflight/install is pending explicit owner approval; Full Fluidd target acceptance, native behavioral parity, and Camera Option 05 acceptance remain pending or blocked.

### History and links

The project retains earlier hardware-validation and maintenance records as dated evidence. Legacy menu numbers, ports 8088/8090, and instructions to edit native nginx, firmware, macros, or printer configuration are superseded and must not be used for deployment.

- [Current development Wiki](https://sw3defy.github.io/Creality-Helper-Script-Wiki-K2-Plus/)
- [Development branch](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/tree/development/stock-first)
- [Historical pull request #7](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/pull/7) — retained as historical review; not a release channel.

**STOCK FIRST. NATIVE FIRST. ADD-ONS SECOND. ALWAYS REVERSIBLE.**
