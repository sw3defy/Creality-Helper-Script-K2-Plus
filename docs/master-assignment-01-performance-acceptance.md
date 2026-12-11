# Master Assignment 01 — physical performance acceptance procedure

## Master Assignment 02 addendum — measured v40 outcome and v41 candidate (11 December 2026)

The physical v40 invocation recovered the prior interrupted update journal in
210.760 s and then completed the normal core update in 196.612 s; combined
duration was 407.372 s. The update-only and combined measurements both fail a
120-second end-to-end interpretation. Do not combine the recovery duration
with the update-only timer when describing phase attribution, but report both.
The phase breakdown in the current test register shows service stop/route
republication/readiness (including concurrent subtimers), repeated ownership
validation, and post-publication stock verification as the significant
avoidable work; package digest and file-copy phases were negligible.

Candidate core 0.3.39-dev/recovery-v41 removes repeated ownership hashing only
within a valid locked transaction whose installation-tree and mount identity
remain unchanged. It retains full incoming component hashes/syntax checks,
operation-scoped live-stock validation before and after publication, complete
staged owned-file hashes, content verification after feature relocation,
durable recovery journaling, reference byte comparison, post-update service
readiness, and exact rollback.
Post-publication verification binds the atomic root exchange to the full staged
tree metadata, mount, registry digest/content, and expected root inode without
repeating the owned-file hash pass. The operation-scoped native stock check
still runs after publication. Ten focused tests pass on Python 3.9.25 (2.320 s)
and Python 3.15.2 (2.198 s). The consolidated offline suite discovered 458
tests on each version (453 passed; four Node.js skips and one isolated mount
namespace skip) in 35.866 s
and 36.843 s respectively. Node-enabled CI, package identity, and a fresh target
performance result are pending. The 120-second
acceptance limit is not passed until the corrected physical update through
return to `Select an option:` measures within limit. First-install timing stays
pending; do not uninstall a healthy installation solely to measure it.

All prior hardware restrictions still apply: no motion, heat, homing,
calibration, printing, CFS actuation, firmware modification, or reboot.

> **Master Assignment 02 checkpoint, 11 December 2026:** the v39 attempt
> failed after 793.458 seconds, including pending-journal recovery and two
> failed recovery attempts. It is not a clean update benchmark; the measured
> update result is **FAIL** against the 120-second maximum. Timestamped event
> windows were 177 s before the incoming recovery check, 67 s through
> preflight, 19 s for staged verification, 10 s through publication, 52 s
> through post-publication checks, and 243 s plus 171 s in repeated recovery
> integrity windows. The available operation log does not attribute every
> second to an individual checker. The confirmed cycle was that procd
> supervisors waited for the core journal to clear while the updater waited
> for their readiness. A service bytecode artifact was inspected and, after
> the owner's exact-path authorization, copied to root-only review storage and
> quarantined; no other unknown file or journal was changed. A fresh read-only
> native API query reports standby/Ready, but add-on recovery and health remain
> unverified. Local core 0.3.38-dev/recovery-v40 source also removes the
> redundant 18.432-second staged native scan while retaining staged ownership
> hashes and live stock checks before/after publication. Seven focused tests
> pass on both Python versions; exact durations are in the test register.
> Commit/CI and target recovery/update remain pending. The first Actions run
> for commit `bdda2d7` (run `48858251960`) failed because a checker-migration
> test asserted the deliberately removed staged stock scan. It now expects one
> incoming precheck, staged ownership verification, and one post-publication
> scan. Local execution is blocked by the Windows-mounted checkout's source
> ownership guard; a Linux CI rerun is required before packaging/deployment.
> Do not alter the schema-2 journal manually.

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
