# Creality K2 Plus Helper Script — Stock First development

## Development status — 3 December 2026

**Public installation and release remain disabled.** The active branch is
`development/stock-first`. No unfinished executable code has been merged into
`main`. Do not use cached or historical installers.

## Current architecture

- Original Creality Moonraker remains authoritative on **7125**.
- Full Fluidd v1.38.1 uses **4408** in the development architecture, through
  the existing native nginx listener. Disabling or removing its reversible
  route must restore access to native Fluidd on 4408.
- Full Mainsail v2.19.0 uses **4409** in the development architecture.
- Creality Print keeps its original communication paths. Native touchscreen,
  macros, CFS, calibration, camera services, and motor protection retain
  priority.
- Camera Support is a separate Option 05. Physical acceptance remains blocked
  because camera streaming and snapshots are both unverified on the target.

The next development core package is 0.3.8-dev and corrects the missing Option
04 Mainsail menu dispatch. Full Mainsail v2.19.0 is prepared for the first
practical installation on port 4409, subject to owner approval and live
preflight. The target's recorded core/recovery state predates the current
recovery-store v9 source and must be checked before installation. No printer
contact or installation has occurred in this step.

The Full Fluidd 4408 route now has independently owned read-only mount,
registry, integrity, service, and recovery code with offline regressions. It is
not physically installed or accepted. Target mount/overlay behavior and native
nginx access remain unverified. Mainsail's Option 04 menu wiring is implemented
in the next core package; target installation and physical acceptance remain
pending owner approval, live preflight, and any required recovery migration.

## Verification on 3 December

- Latest full GitHub Actions regression: **293/293 passed, no skips** on both
  Python 3.9.25 and 3.15.2, run 47186300940 for commit
  `50ecb786515ed5976c28965dbae75fd75fb9b473`. The earlier local 291-test WSL
  result below is retained as historical environment evidence.
- Focused Fluidd/Mainsail route and lifecycle suite: **154/154 passed** on Python
  3.15.2, including actual bind mounts in an isolated Linux test environment.
  Two Linux integration tests verified simultaneous synthetic listeners for
  Fluidd on 4408, Mainsail on 4409, and Moonraker on 7125, and verified that the
  isolated Fluidd helper requires an explicit test port.
- The two WSL skips require Node.js; the six-test Fluidd authentication bridge
  suite passed on Windows Python 3.15.2 with Node.js 26.13.1.
- These are offline results. They do not prove target compatibility, native
  nginx integration, automatic reboot startup, or frontend behavioral parity.
- **Home-Z safety hold remains in effect.** Physical motion testing remains
  suspended while the native Home-Z incident is under investigation. No printer
  contact occurred in this development step.

## Stock First rules

Preserve original Creality firmware, files, configuration, calibration, native
services, macros, CFS, and recovery behavior. Use only separately owned,
reversible add-ons. Keep verified and historical evidence distinct in the
[project knowledge](docs/project-knowledge/README.md).

The separate [Web Wiki](https://sw3defy.github.io/Creality-Helper-Script-Wiki-K2-Plus/)
contains current public status and historical guidance. Historical pages may
not describe the active development architecture; check their status notices
before following any operation.
