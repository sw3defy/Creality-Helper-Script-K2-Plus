# Permanent development rules

These requirements apply to every agent and future assignment in this repository.

## Stock First

**STOCK FIRST. NATIVE FIRST. ADD-ONS SECOND.** Native Creality functionality has
absolute priority. These requirements cannot be relaxed, bypassed, or temporarily
suspended and apply to all 29 menu options, dependencies, and future updates.

- Preserve original Creality firmware, scripts, macros, configuration, calibration,
  startup scripts, service definitions, `rc.local`, movement, homing, CFS, fan
  selection, motor protection, and Creality Print connectivity.
- Prefer native macros, commands, and APIs. Never replace working native
  functionality with generic alternatives or sacrifice it for third-party
  compatibility.
- Require a complete change analysis before feature installation. Verify stock
  integrity before and after every installation, update, and removal. Verify native
  runtime functionality as well as file integrity.
- Never automatically modify or restore stock files. If an add-on compromises
  native functionality, redesign or abandon the add-on.
- Prefer original Creality macros and supported native interfaces. Use independent
  Helper Script-owned files. Never create hidden stock modifications, broad path
  exceptions, or automatic stock-file restoration.
- If a feature cannot work without changing a protected stock file, state the
  specific blocker and obtain explicit project-owner approval before developing
  that change. A normal Yes/No confirmation does not grant an exception.
- Never access or deploy to a physical printer unless the project owner explicitly
  authorizes that separate validation assignment.
- Do not enable the public installer or enable features before their individual
  validation. Preserve menu numbering and validate features in numerical order.
- Preserve the established camera functionality requirements for future feature
  work; do not claim camera support until separately validated.
- Future Moonraker acceptance must verify native CFS power-on initialization,
  automatic filament-presence detection across all slots, native spool recognition
  where supported, correct touchscreen filament information, native filament
  loading, unloading, cutting, retraction, feeding, purging, and switching, native
  motor protection and safety behavior, and native communication after a full
  power cycle. Integrity checks alone do not establish acceptance.

## User experience and confirmations

- Ordinary users must not enter hashes, digests, tokens, or uppercase approval
  words. Candidate, identity, configuration, backup, ownership, and package hashes
  remain internal and are verified automatically.
- Use one shared confirmation implementation and exactly:
  `yes (y) / no (n)?` after describing the operation. Accept y/yes and n/no in any
  case, trim whitespace, treat empty input as No, repeat after invalid input, and
  cancel on EOF or Ctrl+C. Invalid input is never consent.
- Obtain separate consent for a materially different operation or missing required
  dependency. Do not silently install optional dependencies or repair existing
  software. Do not repeat consent for an already-approved shared dependency.
- Resolve dependencies deterministically. Detect cycles, compatibility and
  version failures. Preserve pre-existing dependencies. Never remove shared
  dependencies with a feature. A failed operation must not continue into its
  dependent feature.
- Display concise progress only for work that is occurring. Report success only
  after verification. Explain errors and recovery in plain English; retain useful
  technical detail in private, bounded diagnostic logs.
- Show READY, INSTALLED, HEALTHY, or VERIFIED only after the corresponding live
  check passes. Use UNKNOWN when data cannot be verified.

## Integrity, ownership, and transactions

- Preserve the V3.1 checker and schema-3 approved references. Run mandatory stock,
  configuration, calibration, ROM, ownership, and package checks before and after
  relevant mutations. Fail closed; consent never bypasses a failed check.
- Never adopt an existing stock or unknown file into the add-on ownership registry.
  Registry paths must be exact, Helper Script-owned paths with verified content,
  permissions, and ownership. Registry updates need independent validation and
  atomic publication.
- Serialize operations with a secure transaction lock. Stage and verify complete
  changes before publication. Preserve a recoverable prior state through post-checks.
  Roll back only exact Helper Script-owned paths and verify the recovery. Preserve
  unknown files and artifacts for review; do not silently delete them.
- Preserve the existing approved baseline and inventory byte-for-byte during core
  updates. Never regenerate an already-approved baseline during update.
- A local ownership registry helps detect accidental changes; it does not protect
  against a malicious root user who can change both files and registry.
- Keep the public installer disabled. Development entry points must remain separate.

## Terminal interface

- Use the shared Sw3Defy terminal UI module: cyan/blue identity and prompts, green
  verified results, yellow warnings, red errors, dim locked options, aligned menu
  groups, and meaningful text alongside color.
- Respect `NO_COLOR`, `TERM=dumb`, redirected output, and terminals without color.
  Use ASCII framing when Unicode is unsupported, reset color after every message,
  handle narrow widths, and require no UI package beyond the native runtime.
- Preserve menu option numbers 1-29 and option 0. Keep unvalidated mutations
  locked; read-only status must describe actual capabilities.

## Runtime and validation

- Shell and Python source committed to the repository must use LF line endings.
  Preserve BusyBox shell compatibility and the printer's supported Python runtime;
  avoid unnecessary dependencies.
- Run regression tests in the isolated Linux environment. Use synthetic fixtures;
  never point tests at real firmware paths or a physical printer.
- Report skipped tests separately. Do not claim physical compatibility from offline
  tests. Review the complete diff, Git archive line endings, and archived shell
  syntax before committing.
- Document platform limitations and the next required controlled physical checks.
- Review existing verified hardware results before introducing detection methods or
  requesting tests.
- Reuse previously verified implementations and reference information.
- Never repeat completed physical tests without a documented technical reason.
- Combine related diagnostics and validation steps.
- Test against actual recorded Creality environment values, not only idealized
  synthetic Linux values.
- Retest only affected functionality and relevant safety dependencies.
- Separate automatic device fact detection from compatibility validation. Detect
  the current model identifier, architecture, Creality firmware identity, OS,
  network address, and operating state on installation and startup where
  applicable; show `UNKNOWN` when a fact has no verified native source.
- Keep compatibility decisions in a centralized, extensible registry of verified
  model, firmware, and build identities. Never treat a shared SoC, architecture,
  OS release, owner IP address, or test-printer configuration as a unique model
  or universal detected value. Unknown or contradictory identities fail closed
  for incompatible mutations while their observed facts remain truthfully
  reported.
- Reuse authoritative native Creality identity sources and verified build
  fingerprints. Add support for another model or firmware only through an
  explicit verified registry entry; do not rewrite or bypass the detection layer.
