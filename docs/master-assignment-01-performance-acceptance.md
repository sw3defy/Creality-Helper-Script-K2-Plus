# Master Assignment 01 — physical performance acceptance procedure

## Mandatory performance limits — owner decision, 17 December 2026

These limits supersede all earlier preferred and maximum times for the listed
operations. They apply to every existing and future option.

| Operation | Mandatory maximum |
|---|---:|
| Main menu startup | 1 s |
| Submenu startup | 0.2 s |
| Return to menu | 0.2 s |
| Feature install, activation, deactivation, update, repair or removal | 15 s |
| Core update | 30 s |
| First installation | 60 s |

Measure from the requested operation through the next usable menu prompt.
Include local preparation, validation, extraction, publication, service work,
cleanup and rendering. Report external downloads and transfers separately, and
exclude user input wait. Never move a measurement boundary to obtain a pass.
Health checks remain scoped and within their existing 5 s maximum.

Optimize the shared engine and reuse verified results only within a valid,
unchanged transaction. Preserve stock integrity, ownership, authentication,
durability and independent rollback. Do not increase timeouts or skip safeguards.
Record an exceeded limit as a failure. When a limit cannot be met safely, identify
the demonstrated bottleneck and propose a practical solution. Offline timings
are preliminary and do not establish printer acceptance. Consolidate fixes before
preparing a package and use focused tests and existing CI.

This section supersedes the older limits in historical results below. The
current v63 physical results remain evidence of failures under the new limits.

## Master Assignment 02 addendum — v45 physical result (12 December 2026)

Core 0.3.43-dev / recovery v45 was installed from commit
`99ffac24d7b6369f1220c95add7336872e558e00`, Actions run `48894329267` passed
on Python 3.9.25 and 3.15.2, and the deployed 5,457,920-byte package matched
SHA-256 `cce4c6b31f6132c145e6ec979b8c8a09a189646078e4f27737ccfd3f4f710433`.
The update took 91.814 seconds; subsequent emitted menu-startup and render
timers were 1.152 and .036 seconds (approximately 93.002 seconds through the
ready prompt). The 120-second maximum passed; the preferred 30-second target
was not met.

Target menu measurements passed their maximums: startup .370–.438 seconds,
main render .025–.067 seconds, installed-feature display .096 seconds,
Mainsail submenu open/cancel/return .063 seconds, and return after cancel .029
seconds. The scoped Mainsail health check took 1.274 seconds (native readiness
.144 seconds and owned-feature health 1.130 seconds), or 2.432 seconds through
the main prompt. The submenu measurement combines open, cancel and return; its
open-only duration was not separately instrumented.

Operation-scoped stock verification passed before and after publication;
ownership, reference-manifest identity, retained v45/v44 recovery, native
readiness and HTTP checks on 4408/4409/7125 passed. This is not a comprehensive
ROM audit or camera/video, motion, reboot, or printing acceptance. Enable/
disable, feature installation/update/repair/removal and first-install timings
remain unmeasured. Preserve the active physical-operation restrictions.

## Master Assignment 02 addendum — v44 target result and v45 timing correction (11 December 2026)

Core 0.3.42-dev / recovery v44 was installed and the transaction completed, but
the updater measured 134.508 seconds to completion, failing the 120-second
maximum. The exact CI-passed package and physical observations are recorded in
the permanent project test register. The main avoidable phase was a Fluidd
service-helper change in v44, which caused Fluidd stop/route restoration and
route reactivation; the source impact map correctly limited restarts to
Fluidd, while Mainsail and Camera were left running.

Candidate 0.3.43-dev / recovery v45 changes only core/recovery version metadata.
The focused tests verify that this bootstrap-only update does not restart
unchanged add-on services and that publishing the new recovery version retains
prior bundles. A fresh read-only standby/readiness and journal check passed
after v44. The v45 candidate's CI, archive identity, target update, and measured
total through menu return remain required. Do not claim physical performance
acceptance until that update is at or below 120 seconds. First-install and
other per-operation target timings remain pending.

## Master Assignment 02 addendum — v43 update performance failure and v44 correction (11 December 2026)

Core 0.3.41-dev / recovery v43 is installed. Its physical update completed,
but took 156.791 seconds (158.204 seconds through the ready menu), failing the
120-second limit. The largest measured costs were the Fluidd stop and route
transaction, repeated Camera/Mainsail readiness after a helper-only change,
and pre/post operation-scoped live-stock checks. Service sub-timers overlap.

Candidate 0.3.42-dev / recovery v44 changes the core service-impact map so
changes to the shared feature-service helper restart only Fluidd, whose
persistent route supervisor uses that helper. Camera and Mainsail procd
supervisors exec into independent servers. Fluidd startup also avoids
re-publishing the route when the exact registered route is already healthy;
it continues to activate an absent or unhealthy route. Five focused tests pass
on both supported Python versions. Final offline suite, CI and target timing
remain required before performance can be accepted. Do not weaken or omit
operation-scoped stock verification to meet the time limit.

## Master Assignment 02 addendum — v42 update and scoped health correction (11 December 2026)

Core 0.3.40-dev/recovery-v42 is installed on the target. Its update took
89.957 s and the ready menu was measured at approximately 91.147 s, passing
the 120 s limit. The approved stock reference was preserved, recovery v41 and
v42 remain retained, operation-scoped live-stock checks and the post-update
reference-identity comparison passed, and no transaction journal remained.
Read-only status showed Moonraker/Klipper ready, print state standby/Ready,
active Full Fluidd/Mainsail/Camera records and HTTP 200 on ports 4408/4409.
This does not constitute a fresh comprehensive stock audit or physical motion,
printing, reboot, or camera-viewing acceptance.

Measured normal menu startup/render was 0.497/0.038 s. Mainsail health through
the ready main menu was 4.638 s (pass). Fluidd health was 5.552 s (fail by
0.552 s); its native readiness subphase was 0.169 s and owned-feature health
was 2.638 s. Source review found repeated registry metadata traversals during
the read-only health path. Candidate 0.3.41-dev/recovery-v43 reuses one
validated registry snapshot within the scoped health call and avoids a second
menu refresh after health/cancel. Six focused tests pass on Python 3.9.25 and
3.15.2. The final consolidated suite passes 461 tests, 457 passed and four
environment-dependent skips on Python 3.9.25 (24.219 s) and Python 3.15.2
(25.649 s). These tests and the source line-ending check ran from a root-owned
Linux scratch copy. The physical limit remains failed until this candidate is
built, verified, installed, and timed. Submenu-open and first-install
performance are unmeasured; do not remove the working installation to obtain
first-install timing.

Commit `8680fc3e906a76899d7ddc6003a5ecb1e7de8784` passed GitHub Actions run
`48877557236`, 459/459 tests on Python 3.9.25 and 3.15.2 with zero skips. Its
exact deployment archive SHA-256 was
`bb223c53e82d3fb8c43e55c4ed32a6977184996a6276e431042234cd745ab40a`.

## Master Assignment 02 addendum — v41 physical result and v42 candidate (11 December 2026)

The physical v40 invocation recovered the prior interrupted update journal in
210.760 s and then completed the normal core update in 196.612 s; combined
duration was 407.372 s. The update-only and combined measurements both fail a
120-second end-to-end interpretation. Do not combine the recovery duration
with the update-only timer when describing phase attribution, but report both.
The phase breakdown in the current test register shows service stop/route
republication/readiness (including concurrent subtimers), repeated ownership
validation, and post-publication stock verification as the significant
avoidable work; package digest and file-copy phases were negligible.

Candidate core 0.3.39-dev/recovery-v41 was installed after its CI-passing
package verification. The physical update completed but took 123.603 s, above
the 120-second limit. The phase record is in the test register. Source tracing
confirmed that a wrong destination-path key caused the runtime-impact resolver
to treat the unchanged Fluidd mount helper as changed, triggering Fluidd stop
and route publication. The correction maps the source path and has a focused
test on both supported Python versions. Candidate 0.3.40-dev/recovery-v42
passes the consolidated offline suite (459 discovered; 454 pass and five
environment-dependent skips on each supported Python). Actions, exact package
verification, and one fresh controlled update remain. No claim is made that the
corrected update meets the limit until its measured return-to-menu duration
passes. First-install timing stays pending; do not uninstall a healthy
installation solely to measure it.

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
