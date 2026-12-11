# Master Assignment 01 — physical performance acceptance procedure

> **Master Assignment 02 checkpoint, 11 December 2026:** a 0.3.36-dev /
> recovery-v38 target update failed Fluidd readiness after 570.219 seconds and
> left a schema-2 core-update journal. The target's exact previous/incoming
> directory identities match that journal; recovery is not verified and the
> Full Fluidd route is currently inactive. Do not retry the v38 package or
> alter the journal manually. Current local correction is 0.3.37-dev/recovery
> v39, with eight focused offline tests passing in 0.589 seconds. Commit/CI,
> package verification, journal recovery, and a fresh target update remain
> pending. The 120-second performance maximum was not met; latest measured
> total including menu return is 583.308 seconds. This is direct target evidence.

> **Status update, 11 December 2026:** the exact 0.3.32-dev / recovery-v34
> package described by this original procedure was superseded by offline
> corrections to shared service readiness and the stock-integrity walker. Do
> not deploy that old archive/digest as containing those corrections. Current
> source candidate is 0.3.33-dev / recovery-v35; its package identity has not
> yet been prepared. The owner subsequently lifted the installation freeze
> and authorized controlled performance acceptance under Master Assignment 02.
> Follow that assignment for current authorization and preconditions.

**Historical procedure.** This document describes the original v34 preparation
checkpoint. Its freeze/approval language is superseded by the owner's explicit
Master Assignment 02 authorization; do not use its obsolete package identity.
Execute only the bounded actions in the current assignment.

## Candidate identity

- Core: `0.3.32-dev`
- Independent recovery: `v34`
- Source commit: `0bd7dacfb40bbc5d2976e344143b2c8ec1fef90e`.
- Source-package SHA-256: `6268d6328218a6296b154443257feac46036cac0765c3afe1f990ca1b842c79e`
  (Git ZIP archive of the exact source commit above; 3,144,055 bytes).
  Recompute and compare this identity before any later transfer.
- Reference: reuse the existing device-specific approved reference and manifest;
  do not recapture or regenerate them.
- Previously reported target baseline `0.3.31-dev` / recovery `v33` is historical
  until confirmed by an authorized read-only preflight.

## Preconditions and protection

1. Verify the exact source commit and archive SHA-256 against the owner-controlled
   development branch. Verify the package contents and shell/Python syntax before
   transfer.
2. With the owner-authorized target access, perform a read-only preflight for
   model/firmware identity, installed core/recovery, printer idle state, native
   Moonraker/Klipper readiness, active Fluidd/Mainsail/Camera state, pending
   journals, approved reference identity/manifest, ownership state, and independent
   recovery readiness. Do not copy or stage the package until those checks pass.
3. Stop if state is active, unknown, contradictory, a transaction is pending, the
   approved reference or recovery entry point fails verification, a protected
   native difference is unexplained, or any required identity is not verified.
4. No motion, homing, heating, calibration, printing, CFS actuation, firmware
   changes, native service restart, or reboot is included in this procedure.

## Timing run

Record the target clock source, core/recovery identity, elapsed seconds, result,
and whether the measurement includes package transfer. Exclude only network
download time and user input waits. Use the operation's own `[TIME]` records and
the return-to-menu display; do not infer timing from shell prompt gaps.

| Measurement | Preferred | Maximum | Method |
|---|---:|---:|---|
| Startup to menu-ready | 1 s | 3 s | Start the normal Helper Script entry point; stop the timer when `Select an option:` is ready. |
| Open submenu | 0.2 s | 1 s | Select one installed-feature submenu and record until its action list is ready. |
| Return to main menu | 0.2 s | 1 s | Cancel/return and record until the main prompt is ready. |
| Display installed features | 0.5 s | 1 s | Open the installed-feature view; confirm recorded state is not presented as live health. |
| Explicit health check | 2 s | 5 s | Run one scoped health check for an installed service-managed feature; no content audit. |
| Enable or disable | 5 s | 15 s | Use one already accepted feature at a time; verify only its owned procd service/resources and preserved prior state. |
| Install, update or repair | 15 s | 60 s | Measure one already approved feature transaction, including local verification, rollback preparation, publication, service readiness, cleanup, and return to menu. |
| Feature removal | 10 s | 60 s | Measure one already approved owned-feature removal through verified native return and menu readiness. |
| Core update | 30 s | 120 s | Update once to the exact candidate; include all local checks, staging, recovery preparation, publication, post-checks, cleanup, and menu readiness. |
| First installation/reference capture | 60 s | 120 s | Measure only if a device genuinely lacks an approved reference. This target is not accepted from prior workstation timing. |

Measure comprehensive stock audits and independent recovery separately from
routine operations, and record their durations without adding them to a routine
health-check timing. The current health path is scoped; hardware timing remains
unverified.

## Acceptance, stop and rollback

- After each approved transaction, verify its exact ownership records, relevant
  protected stock state, independent recovery readiness, native Moonraker/Klipper
  readiness, and unaffected frontend/service states. Do not label a scoped check
  as a comprehensive integrity audit.
- Stop the operation and report **FAIL** if an applicable maximum is exceeded,
  verification fails, a duplicate or unknown service appears, a native service
  degrades, or any protected state changes unexpectedly.
- On a failed transaction, use only its existing journaled rollback and
  independent recovery route. Verify the complete prior add-on state and stock
  integrity before any retry. Preserve journals and unknown artifacts if recovery
  cannot be verified.
- Do not reboot for this performance run. Reboot/startup persistence requires a
  separate owner-approved acceptance procedure after these bounded checks pass.
- Report target measurements independently from the offline Linux fixture and
  GitHub Actions results. A passed desktop suite is not target performance
  acceptance.
