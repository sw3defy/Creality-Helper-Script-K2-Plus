## Registered macros still absent

A read-only native object query found no live calibration, resonance or
mesh-comparison registration despite the retained configuration registrations.
Native startup would load the configuration and the CFS wrapper, whose
mechanical startup behavior remains unverified. No activation was attempted.

## Core 0.3.109-dev update timing

The guarded update took 32.963 s through the ready menu, above the 30 s maximum.
Release verification took 7.997 s and native pre/post checks 6.756/4.889 s.
The phases do not isolate each underlying cost. Earlier feature timing failures
remain recorded; no feature was reinstalled to measure them again.

## Stock Mode blocked by an unavailable CFS signal — 23 December 2026

The installed Stock Mode used the strict CFS predicate for all steps. The
native adapter cannot currently report whole-unit mechanical inactivity.
The development candidate uses the existing static predicate for non-actuating
work and journals each owned feature before moving to the next. Native Klipper
reload remains separately gated. Physical acceptance of this correction is pending.

## v110 remaining limits

Companion installation and activation phases exceeded 15 s. The recorded
times are internal phases rather than complete menu timings. CFS mechanical
inactivity remains unknown, preventing the gated reload and Stock Mode.
[Register](../v110-physical-acceptance.md).

## v109 acceptance limits

Camera installation (273.224 s) and Timelapse installation/activation
(56.326 s excluding Git selection) exceeded the 15 s feature limit.
A native Klipper reload was withheld because CFS mechanical inactivity was
unknown. This is an unverified safety gate, not a detected CFS fault.
See the [register](../v109-physical-acceptance.md).

## Selective Restore and native registration — current acceptance

Selective Restore failed before a native write because the installed core fallback
lacks the `respond_only` argument. Selecting the published 1.1.0 component
through Git was rejected because the bundled feature manifest differs from the
installed fallback. The guard preserved the prior state. The original 1.0.0
baseline exists at commit `e55be56`; a correction must initialize only an exact
verified matching baseline before fast-forwarding, preserving the existing
journal and rollback safeguards. No correction has been deployed.

The native calibration plan also stopped because response prompts are not
configured. Advanced macro preflight requests `gcode.commands`, which the
installed Klipper does not expose in status. Native `gcode/help` is not a full
command inventory. Do not treat it as a complete substitute. [Register](../v106-physical-acceptance.md).

## Timelapse asynchronous shutdown — 22 December 2026

The installed v99 menu observed the exact Timelapse process after procd stop and triggered guarded rollback. The diagnostic returned to the ready menu in 413.659 s. Read-only follow-up found the prior active state and no pending journal. The v105 source uses the existing bounded shutdown wait before the original process guard. Physical acceptance is pending. See [the register](../v105-physical-acceptance.md).

## Final physical acceptance — installed lifecycle observations

The standalone Timelapse disable did not return to the menu within the
observation limit after its stop command. The prior active state was subsequently
healthy and no journal remained. The underlying exception was not captured.
Do not infer a native Moonraker configuration change or restart from this result.
Mainsail disable completed with verified ownership, but took 43.222 s through
the ready menu. See the [current register](../v104-physical-acceptance.md).

## Scoped calibration compatibility limits

## Remaining native compatibility boundaries

The global native save remains unsuitable for scoped persistence. New graph
data requires a successful authorized calibration and retained spectra. Native
Moonraker links, changed service definitions and unsupported file differences
block targeted restoration. Custom response prefixes and motion, CFS or
safety settings remain outside selective restore. No physical acceptance is
claimed for the new paths.

The native global save remains unsuitable for scoped persistence. The owned
coordinator avoids it. Unsupported native identities, conflicting includes,
missing safety clearance or unavailable live state stop calibration. Physical
compatibility and prompt behavior remain unverified. See the
[design](../input-calibration-design.md).

## Installed calibration save boundary

The native command can apply one axis before a later failure. Its global
CXSAVE_CONFIG has no scoped save or caller checkpoint and can rewrite
included files. A native address-table change can also request a save.
This is source evidence of a possible conflict, not an observed calibration
incident. [Review](../installed-input-calibration-review.md).

## Native calibration save boundary

The public K2 SHAPER_CALIBRATE implementation saves through CXSAVE_CONFIG
before the caller can validate the result. A wrapper cannot guarantee a
restricted save. Its Y-only path also copies to X. Installed-source identity
remains unverified. Option 06 is blocked, with no native modification.
[Detailed source analysis](../input-calibration-design.md).

## Core 0.3.95-dev — performance limit failed

Selection through ready took 51.075 s against 30 s. The measured partitions
were 8.698 s to confirmation and 42.377 s from confirmation to ready. The
selection segment included a separate tag-identity request. Inner phase costs
were not captured; no specific cause is established. The v94 updater performed
this operation. [Result](../v95-direct-git-update.md).

## Direct update timing and duplicate work

The v94 update exceeded 30 s at 47.751 s. Its two recorded segments do not
establish an inner bottleneck. Source-level duplicate retrieval and module reads
are corrected in the offline v95 candidate. Actual target speed remains unknown.

## Direct Git update performance — Core 0.3.94-dev

The authorized 0.3.93-dev to 0.3.94-dev direct update took 47.751 s from
Option 27 selection to the ready menu, exceeding the 30 s maximum. The
selection/release-resolution segment was 7.347 s and the final-confirmation to
ready segment was 40.404 s. These do not identify the inner Git, native-check,
publication, or launcher costs. No cause is established. Do not infer one or
repeat the installation solely for profiling. The installed v94 revision is
healthy under its guarded native boundary and basic read-only readiness check.

## v96 migration performance and uninstall boundary

The authorized migration took 205.331 s to the ready menu, above 30 s. It used
the one-time guarded updater and Git setup. The v96 uninstall retained Git state;
the 0.3.94-dev offline candidate adds guarded cleanup. Neither a future Git
update time nor physical uninstall has been measured. [Result](../v96-migration.md).

## v95 migration exceeds the core update limit

The single guarded update took 132.205 s against 30 s. It used the v94 updater, so this does not measure a future v95 Git update. The available trace does not establish phase costs. [Result](../v95-installation.md).

## Resolved on target - private Git fetch crash

The guarded private zlib replacement completed and the subsequent single v94 Git update succeeded. The original instruction-level cause remains unconfirmed. The installed v94 update took 97.723 s through the ready menu, above the 30 s limit.

## v94 first Git update — shallow fetch failed

The first private checkout's filtered shallow fetch failed before publication. A diagnostic fetch reproduced `--shallow-file died of signal 11` followed by `index-pack failed`. The precise cause is unconfirmed. The installed v93 remained unchanged, native readiness passed and no pending transaction was found. Do not retry the installation without separate authorization.

## Resolved offline — Option 17 setup handoff

The v93 menu saved the repository connection before returning, leaving selection and the first backup to a separate, undisclosed step. The v94 candidate resumes selection and offers the separately confirmed upload. Live GitHub synchronization remains unverified on a user-controlled private repository.

## v91 update exceeded the limit

The single authorized update took 96.258 s through the ready menu, above the
30 s maximum. Native scoped checks passed. The controller initially missed the
new menu version in its prompt detection; a read-only identity check confirmed
installation. No retry was performed. The large pre-check route phase remains
unresolved.

## v90 complete update exceeded the limit

The 97.937 s update exceeded the mandatory 30 s maximum. Existing timings
include 19.328 s scoped stock verification and 22.205 s core publication and
verification. Phases may overlap. No repeat installation is needed for profiling.
The v91 memory correction has no physical timing evidence.

## v90 staging out of memory

The authorized detached Option 27 attempt reached staging, then the kernel
killed the menu process for lack of memory. v89 remained installed and the
verified partial staging was preserved. The v89 downloader requests up to
64 MiB per read and can fetch four changed components concurrently. This is a
likely source of peak allocation; the kernel log does not identify individual
allocations. No complete update timing exists. The offline bounded-read launcher
preserves the installed menu and its guards for a separately authorized attempt.

## v90 update interrupted during staging

The single authorized Option 27 attempt ended before publication. The local
SSH controller exited without a success prompt, leaving partial release
staging. A subsequent read-only check found v89 still installed and no pending
transaction journal. The connection termination cause was not captured. The
first changed component later downloaded and matched its digest in a read-only
check. Do not retry without fresh authorization. The 30 s limit remains unmeasured.

## v88 core update performance

## v89 core update performance

The [single guarded update](../v89-installation.md) took 99.285 s excluding
transfer, exceeding the mandatory 30 s limit. Functional installation passed.
The installation was retained without another attempt.

The [single guarded update](../v88-installation.md) took 130.521 s locally
through the ready menu, exceeding the 30 s limit. The healthy installation
was retained. No repeat installation was performed.

## v87 update performance

The complete local update took 84.084 s against the 30 s maximum. The native
route/presentation pre-check took 8.552 s and recovery consistency 6.541 s.
The successful installation is retained. [Evidence](../v87-installation.md).

## v87 performance remains unaccepted

The v85 complete update took 95.992 s against the 30 s maximum. The v87
correction has no physical timing yet. The preparation trace does not isolate
all controller costs, and overlapping subphases cannot be added.

## v85 performance remains unaccepted

The v84 update took 202.083 s to the ready menu. The new core-only path has no
physical timing evidence. The historical native pre/post phases alone totaled
33.649 s, so the 30 s limit remains open. See the
[measured evidence](../core-only-transactions-v85.md).

## v84 update timing

The single authorized update reached the ready menu in 202.083 seconds, exceeding the 30-second limit. The installation was retained without retry.

## v84 physical performance not yet verified

The v82 95.070 s core update exceeded the 30 s limit. The v84 candidate changes the critical path, but the target filesystem's reflink support and complete timing remain unknown.

## v83 physical performance remains unverified

The installed v82 update and companion transactions exceeded their limits.
Offline staging changes address duplicate work, but target timings and the
other mandatory limits remain unverified. No new physical installation was
performed. See the [performance record](../project-wide-performance-v83.md).

## v82 measured timing failures — 19 December 2026

The core reached the ready menu in 95.070 s against 30 s. Companion scoped transactions took 85.058 s and 85.140 s against 15 s, before preparation time. The installations completed safely. Full menu-return timing for the companion operations was not measured. Future performance work should use these observations without repeating the installations.

## v82 acceptance boundaries

The v80 Git history failure remains historical. The v81 random-device fix is
included offline. Companion runtime startup, cloud pairing and performance on
the printer are still unverified. Do not interpret process readiness as pairing.

## v80 measured and functional gaps

The complete core update exceeded 30 seconds, standalone startup exceeded
one second, and Option 14 exceeded 15 seconds. The
[physical report](../v80-physical-acceptance.md) distinguishes timing boundaries.
Synthetic encrypted recovery passed, while Git history failed in the private
chroot without a random device. The fix is offline and uninstalled. No live
GitHub backup was attempted. Companion service lifecycle and authentication
remain blocked.

## Companion target dependency gap

No complete reviewed CPython 3.11 ARMv7 wheel set is available for the pinned
companions. Examined Pillow releases lacked matching official ARMv7 wheels;
Mobileraker pins websockets 10.1 without a matching CPython 3.11 ARMv7 wheel.
The isolated materializer requires a complete compatible lock. Services remain
disabled until target execution, authentication and recovery can be verified.

## v79 outstanding compatibility limits — 18 December 2026

On-printer HelixScreen remains blocked by upstream native screen and AI changes.
OctoEverywhere and Mobileraker have pinned source and launch plans, but lack a
verified complete ARMv7 dependency bundle and target execution evidence. Do not
mark their services installed or healthy. Option 11 compares separate
single-dataset PSD exports; multi-dataset formats remain unsupported. Option 17 remote
history deliberately excludes unsupported fields and files. Native Option 20
application remains blocked until an exact safe target is approved.

## v78 remaining limitations — 18 December 2026

No native restore target is approved and native CFS idle is not verified.
Options 13–16 remain locked for the specific compatibility, dependency or
authorization reasons in the [review](../v78-functional-completion.md).
Option 17 lacks a verified trusted Git dependency. No new option was retired.
v76 update and startup timing remain outside mandatory limits.

## v76 performance limits — 18 December 2026

The update took 88.707 s through the ready menu and standalone SSH launch took
1.265 s. Both exceed their 30 s and 1 s limits. Live stock verification and
service handling remain significant costs. The shared service entry point
changed in v76, so the current conservative comparison restarted Fluidd even
though the source diff changed lifecycle methods. No safety guard was bypassed
and no repeat installation is justified. See the [report](../v76-physical-acceptance.md).

## v75 timing and menu status - 18 December 2026

The authorized v75 core, Fluidd and Mainsail operations took 77.840 s,
104.414 s and 59.279 s through the ready menu, exceeding 30/15/15 s limits.
The installed menu still labels Option 17 available despite missing trusted
Git. Do not retry or patch the printer without authorization. The offline
candidate addresses redundant frontend processing and locks Option 17.
See the [physical report](../v75-physical-acceptance.md).

## v74 checker omitted standalone Timelapse — 18 December 2026

The incoming checker failed closed on the existing registered Timelapse
service. See the [physical report](../v74-physical-acceptance.md). The v75
source adds the exact version-bound owner and resources; v74 must not be retried.

## v73 timelapse discovery and timing — 18 December 2026

The installed bridges registered the timelapse listener after the frontend
handler. Both direct panel routes loaded, but normal navigation omitted
Timelapse. The proposed source correction restored navigation in an isolated
browser and has not been installed. The core and frontend update durations
exceeded their limits. See the [physical report](../v73-physical-acceptance.md).
Do not repeat the successful installation or cycle services for timing.

## v72 automatic capture mismatch — 18 December 2026

The approved v72 source defaulted capture and automatic rendering to off and
blocked service startup without FFmpeg. Do not deploy that archive for the
requested automatic workflow. The correction is a separately versioned candidate;
no physical result is claimed.

## Native timelapse loader remains blocked — 18 December 2026

The v71 native-loader path cannot be safely activated on the observed target
because its configuration and loader assumptions differ and bytecode/CFS
safety gates were unverified. The new standalone path avoids native loading.
It has not been physically accepted. An installed v71 native timelapse
registration is not automatically migrated or overwritten.

## v70 performance and controller measurement - 18 December 2026

The internal update took 69.962 s against the 30 s limit. The startup timer
through the first prompt was 72.298 s, already above the limit. The acceptance
controller misread the uppercase success banner and did not emit its complete
elapsed value. Installed identity and health were subsequently verified;
no update was retried. See the [physical report](../v70-physical-acceptance.md).

## Consolidated candidate verification - 17 December 2026

No physical performance or compatibility result exists for the v70 candidate. Do not treat offline validation as a target pass.

## Option 10 consolidation - 17 December 2026

No new physical failures were observed. The candidate has no measured target performance or installation result.

## Owner option decision - 17 December 2026

No new physical failures were observed. Option 13 remains locked pending its own compatibility and recovery evidence.

## Option 19 limits

The offline backup rejects links, filesystem crossings, changing source files,
unsafe destination permissions and oversized configuration trees. These are
fail-closed outcomes. Target filesystem support and the 15 s operation limit
have not been measured. Interrupted writes may leave a private partial archive
for review. No native restore or automatic deletion is provided.

## Retired fan option and remaining uncertainty

The exact frontend fan-slider command mapping remains unverified. A native
macro button does not prove slider behavior. Retiring Option 06 does not claim
physical slider parity. Preserve native macros and avoid direct pin overrides.

## v69 performance acceptance - 17 December 2026

The healthy v69 installation exceeded the 30 s core-update and 1 s startup
limits at 90.448 s and 1.221 s. The sequential live stock checks took 32.206 s
combined. Do not retry for profiling or automatically prepare v70. The cause of
the shift between ROM and route costs remains unproven.
[Physical report](../v69-physical-acceptance.md)

## Critical-path limits remain unproven

The v68 complete update took 97.197 s and startup took 1.902 s. The two
sequential stock checks alone took 36.163 s. Offline removal of duplicate work
does not establish a physical pass for the 30 s update or 1 s startup limits.
The cause of the opposing ROM and presentation phase changes remains unknown.
See the [critical-path analysis](../v69-critical-path-correction.md).

## v68 performance acceptance — 17 December 2026

Functional checks passed within scope. The 97.197 s complete update and 1.902 s
standalone startup exceeded their mandatory 30 s and 1 s limits. Scoped stock
checks totalled 36.163 s. The healthy installation was retained without retry.
See the [phase evidence](../v68-physical-acceptance.md).

# Known failures and recovery findings

## Verification performance — target still unverified

The last physical update took 96.199 s with 37.893 s in scoped stock checks.
The offline walker improvement does not establish a 30 s target pass.
Larger-file fixture gains were small. The C prototype adds a separate process
and an unverified OpenSSL dependency without a consistent advantage.
See the [benchmark report](../v68-verification-efficiency.md).


## v67 diagnostic truncation — corrected in source

The private logger truncated checker stdout before stock subphase timings.
The source correction records bounded numeric phase data separately, including
an incomplete marker for interrupted checks. The original v67 measurements
cannot be reconstructed. No target deployment or new scan was performed.
The 30 s update and 1 s startup limits remain unachieved on the last target
measurement.


## v67 physical performance — FAIL

The complete update took 96.199 s excluding transfer and standalone startup
took 1.310 s. Both exceed their 30 s and 1 s limits. Scoped stock verification
took 37.893 s combined. Captured checker stdout was truncated by the
diagnostic logger before its subphase timings, preventing attribution to
traversal, hashing or parsing. The measured totals remain valid. See the
[physical report](../v67-physical-acceptance.md).

## v67 performance acceptance remains open

The v66 stock checks took 49.501 s and the full update exceeded 30 s.
The v67 source removes duplicate service verification and reduces repeated
work, but the live stock subphase costs and the target launch time remain
unmeasured on the printer. The 30 s budget is an allocation, not a pass.

## v66 physical performance — FAIL

Core update reached the ready menu in 101.875 s from SSH launch, above 30 s.
Standalone target startup took 1.101 s, above 1 s. The two live scoped stock
checks alone took 49.501 s. The unchanged-service verification ran in parallel
with the post-check and again afterward for 8.754 s. The duplicate branch is
confirmed in source. Removing it alone cannot meet the limit. Do not repeat
the update for profiling or weaken live integrity checks.

## v66 performance remains unaccepted on hardware

The v65 physical update took 121.182 s against 30 s and startup took 4.626 s
against 1 s. The offline candidate removes repeated work, but the retained trace
does not establish that the revised critical path meets 30 s or that feature
operations meet 15 s. No physical deployment was authorized or performed.

## v65 physical performance — FAIL

The guarded update completed in 121.182 s against 30 s; standalone startup
took 4.626 s against 1 s. The two live scoped stock checks took 25.725 s and
21.572 s. Service stop/start and unaffected-service verification also consumed
time. Do not repeat the update to obtain a better measurement.

## Shared-engine performance remains unaccepted on hardware

The latest physical evidence is v63. Startup, Camera lifecycle and core update
exceeded the mandatory limits. v65 removes demonstrated duplicate work offline;
its end-to-end target timings remain unknown. Do not treat workstation fixture
results as physical performance acceptance.

## Mandatory performance limits — current physical evidence

The v63 startup was 3.061 s, Camera disable 44.641 s and activation 58.415 s.
All exceed the new 1 s / 15 s limits. The update took 121.530 s excluding
transfer, with initial preflight still outside the timer, exceeding the new
30 s limit. The v64 candidate has no physical timing result. Do not mark
these limits passed on the strength of offline tests.

## MA05 - v63 performance gaps - 17 December 2026

Startup took 3.061 s against a 3 s maximum. Camera disable and activation took
44.641 s and 58.415 s through the ready menu, within 60 s but above the 15 s
preference. Activation readiness used 113 checks over 12.918 s. The core
transfer-through-menu interval was 122.312 s, or 121.530 s excluding transfer,
before the initial local hash and pre-transfer gate. The inclusive 120 s
maximum was missed despite the 108.363 s internal update timer.


## MA05 - performance acceptance remains open

The v62 physical observations remain the latest target evidence. The 0.3.60-dev
candidate addresses redundant processing offline; it has not demonstrated the
3 s startup, 15 s activation/disable or 120 s inclusive update maxima on target.
The first candidate CI failed three stale fixtures; the corrected run passed.

## MA05 - v62 physical performance remains open - 16 December 2026

Startup 3.154 s exceeds the 3 s maximum. Camera disable 42.481 s and activation
96.479 s exceed the 15 s maximum. The base Camera disable took 15.927 s;
Camera disable reported 39.371 s before the menu. Base activation reported
34.399 s, including 14.311 s of service readiness over 59 checks. The remaining
outer-operation time was not fully attributed. No retries were made.

The updater reached the ready menu in 117.797 s from SSH launch. The initial
transfer and extraction were outside that timer, so a fully inclusive duration
is not established. Do not treat this as proof of the preferred 30 s target.


## Physical performance gaps after 0.3.58-dev — 16 December 2026

The installed update passed the 120 s maximum at 107.948 s. Startup took
3.758 s and failed the 3 s maximum. Fluidd disable/activate took 19.060/50.518 s,
Mainsail 10.604/33.577 s, and Camera disable 44.947 s against the 15 s limit.
Camera activation completed, but the terminal lost its exact ready-prompt time.
The route publication and comprehensive history record establish a post-route
interval of at least approximately 188 s. Do not substitute an invented total.

Fluidd and Mainsail readiness spent 36.859 s and 19.982 s respectively. The
source contains repeated whole-installation and distribution checks during
startup; their individual target costs were not isolated. The offline candidate
removes the duplicate wait-loop checks and scopes camera route verification.
Physical performance acceptance is still open. No timeouts or integrity guards
were relaxed.

## Fluidd disable timeout after core 0.3.57 — 16 December 2026

The physical disable timed out in the init stop command after 5 s and returned
to the menu after 92.147 s. Rollback restored the active registry and Full
Fluidd mount. The stop hook and the lifecycle both restore the route in source;
their individual wall times were not measured. A scoped offline correction is
prepared in 0.3.58-dev / v61. Physical acceptance remains pending.

Menu startup also exceeded 3 s in the two observed post-update launches.

## MA05 and Camera Support — current disposition, 16 December 2026

The owner reports CFS loaded/ready after removing stuck white filament.
MA05 is closed on that report; no software change or isolation established
causation. The separate Camera Support disable failure remains physically
unverified after the offline bounded-stop correction. The prior 60.583 s
rollback and 15 s limit remain historical evidence. Do not retry isolation.

## MASTER ASSIGNMENT 05 — Orca file lookup crash and reported slot-1 retraction (13 December 2026)

The supplied Klippy log shows the native virtual-SD lookup did not find the
requested uploaded filename in its indexed file list; the deployed Klipper
error path then accessed `current_file.name` when `current_file` was `None`,
producing an internal `SDCARD_PRINT_FILE` error and Klipper shutdown. Moonraker
logged upload HTTP 201 followed by print-start HTTP 400. The request's upload
root/path and response body are not retained, so wrong upload-root versus
publication/index timing versus another file-state cause remains unresolved.
This is not evidence that print-start G-code or CFS selection ran.

After the owner restarted Klipper and Moonraker, the owner observed CFS
initialization pull white filament in slot 1 entirely out while slots 2–4
tested correctly. The supplied logs predate the restart and contain no record
of this event. Cause is UNKNOWN: native initialization/recovery, stale slot or
sensor state, an unrelated slot-specific mechanical issue, and indirect
interaction remain open. No direct Helper Script CFS write path was found in
the reviewed metadata/presentation code; no causal exclusion is claimed. Do
not reproduce, command CFS, remap filament, clear state, or modify native code
without a separately authorized and safe diagnostic procedure. Preserve the
post-restart logs when available.

## MA04 continuation — unresolved performance and Orca acceptance (12 December 2026)

- **Startup remains mixed:** the recorded 3.415-second launch fails the 3-second
  maximum, while the immediate repeat is 2.603 seconds. The launches do not
  prove cold/warm cache conditions; startup is not consistently accepted.
- **Core-update preferred performance remains unmet:** the accepted v57 update
  took 112.989 seconds through menu readiness. The pre/post scoped stock checks
  consume 53.906 seconds together and are required safeguards. This trace gives
  no verified basis to omit either check; no physical repeat is planned solely
  for profiling.
- **Orca 4409 profile mismatch remains unresolved by client retest:** the local
  profile and retained logs show Creality Print agent/API requests against the
  standard Moonraker Mainsail route, producing 404. No proxy shim is justified.
  Select Moonraker agent mode in Orca and perform a harmless upload-only check
  before calling Orca upload compatibility accepted.

## Master Assignment 04 — .54/v56 measured performance failure (12 December 2026)

**FAIL:** Core 0.3.54-dev / recovery v56 completed, but took 152.122 s in the
updater and 162.873 s from SSH launch through the ready menu prompt, exceeding
the 120-second limit. Menu startup took 3.063 s, 0.063 s above its 3-second
maximum. The raw timing trace is retained privately; nested phase times
overlap.

Measured avoidable work included revalidating/rebuilding Full Fluidd
presentation (19.790 s), stopping Fluidd while restoring its route (20.427 s),
and republishing the route (19.568 s). Two live stock-integrity checks took
24.857 s and 18.194 s and are mandatory; they are not candidates for removal.
The focused source correction reuses the already operation-verified route only
within the locked core transaction, verifies its exact mount before/after the
supervisor stop, and skips journal-less stale-stage scanning on ordinary menu
startup. Focused offline tests pass 5/5 in 0.177 s; CI and a new physical timing
measurement remain pending. Recovery store v57 retains v56 unchanged.

## Master Assignment 04 — .54/v55 target update failure (12 December 2026)

**FAIL:** the authorized Core 0.3.54-dev / recovery-v55 update did not reach a
successful menu return. All reported scoped stock checks and atomic publication
completed; Fluidd startup then timed out at the 45-second readiness bound.
Journaled recovery restored the previous installation and reported verified.
The installed target remains .53-dev/v54.

**Confirmed root cause:** the new transaction-scoped readiness path required
the validated ownership registry and mount-identity snapshot, but the core
update's service-manager call omitted both. `procd_health()` returned false on
each attempt, producing a false negative and eventual timeout. The source
correction now passes the snapshot and checks registry/mount identity before
polling. Target retest is pending; neither the failure nor its correction is
an acceptance pass.

A second corrected .54/v55 attempt stopped before publication after 78.045
seconds. The retained `approved-recovery-v55` path already contained support
bytes from the earlier candidate; the corrected bootstrap/service support had
different digests. The immutability guard correctly refused to replace them.
This is a candidate-versioning mismatch, not a damaged installation. Keep the
existing v55 bundle; use a new recovery version for the corrected contents.
The corrected `.54/v56` source passes the focused retained-bundle test 1/1;
CI, package verification, and target retry remain pending.

Updater timer: 733.688 seconds; external SSH launch-to-failure window:
770.558 seconds (**FAIL**, 120-second maximum). The long duration includes the
readiness timeout and journaled rollback; the exact per-phase emitted trace is
in the corresponding test-register entry. Nested timer values overlap and
must not be summed. The 45-second false-health wait was avoidable; successful
updated-core timing and remaining overhead are not yet known.

## Master Assignment 04 — current performance limits (12 December 2026)

Physical .53/v54 core update took 123.645 s (**FAIL**, 120 s maximum); Mainsail
activation took 39.333 s (**FAIL**, 15 s maximum). Candidate .54/v55 removes a
repeated feature-scope walk from the activation readiness loop after the
feature and registered service resources have been verified, while retaining
live process and HTTP health probes and checking the UDISK mount identity.
The target improvement is not yet measured. Exact target timing distribution
must be read from candidate operation output; no duration is inferred from the
old 5.739-second startup interval.

History review found the missing menu fields were an accidental consequence
of splitting display presentation away from expensive startup guards. The old
5.739-second measurement cannot be decomposed: the repository retains neither
the original command/session record nor phase timings. Current source timing
can measure future launches but cannot reconstruct that old result.

## Master Assignment 04 — remaining measured lifecycle limits (12 December 2026)

On installed core .52/recovery v53, the complete core update returned to the
menu in 138.333 seconds (FAIL, 120-second maximum). Mainsail no-op update was
7.478 seconds (PASS); Mainsail disable was 24.665 seconds (FAIL, 15-second
maximum); reactivation was 51.514 seconds (PASS, 60-second maximum). The
separate activation/disable paths are not added as if they were one transaction.
Candidate .53/v54 scopes exact journal-bound Mainsail/Fluidd registry state
transitions; it has only focused offline evidence so far. Physical timings are
pending the corrected candidate and current mandatory preflight.

Menu metadata is no longer missing in .52: reference-classified firmware,
live printer/CFS fields and explicit `NOT AUDITED` stock status were observed.
The old 5.739-second startup measurement has no phase log and cannot be
reconstructed. Current source instruments available startup phases; the
historical unaccounted interval remains unknown.

## Master Assignment 04 — timing limits and OrcaSlicer-specific upload report (12 December 2026)

The earlier .49 core update measured 166.432 seconds (FAIL), superseded by the
.52 update at 138.333 seconds (also FAIL) recorded above. The earlier result's
notable contributors included two required operation-scoped live-stock checks
and Fluidd route/service work when its dashboard assets changed. Those timers
overlap; no additive total is claimed. The current .53 candidate has not yet
been deployed for another timing measurement.

The latest changed-content Mainsail update remains 95.119 seconds against the
60-second maximum; its static transaction took 13.782 seconds and 81.337
seconds were outside that timer. The later exact same-package no-op took 7.478
seconds and does not replace the changed-content update result. The latest
separate disable/reactivation pair measured 24.665 seconds (FAIL, 15-second
maximum) and 51.514 seconds (PASS, 60-second maximum). Earlier values 24.753 /
53.274 seconds are retained as historical measurements, not current results.
Do not lower safety/readiness bounds without evidence.

Installed .52-dev/v53 also avoids service disruption when a requested Mainsail
update is already the exact installed pinned package. It performs package
verification, then compares the full owned path/digest/mode set under the
operation lock and returns early only on exact equality. This is a safe
no-change optimization, not a fix for genuinely changed-package updates or the
separate 24.665-second disable operation. The .53/v54 candidate targets that
state-transition path; target timing remains pending.

The 0.3.50-dev / recovery-v51 candidate was attempted once on the target and
failed closed before publication because the changed bootstrap component no
longer matched the retained recovery-v51 support manifest. The updater
verified the prior installation. Its operation log measured 282.003 s total;
the shell timer measured 287 s. The failure path then redundantly ran a full
installed ownership and stock check despite the failure occurring before
publication. The target remained at 0.3.49-dev / v51 with active add-ons,
standby/Ready/Klipper-ready, and no known journal. Candidate .51 advances the
recovery store to v52 and reuses the already verified prior-installation state
only when the exact tree/mount identity is unchanged. Changed or unavailable
identity still escalates to full verification. The focused regression passes;
CI and target timing are pending.

The recorded Mainsail feature update took 101.537 seconds through menu return,
while its inner lifecycle transaction reported 12.714 seconds. Source review
found an unmeasured, full Mainsail affected-feature/recovery hash in the outer
native preflight, followed by scoped verification in the serialized lifecycle
transaction. The preflight hash was redundant for mutation safety because the
transaction revalidates the affected scope under the operation lock. It has
been removed from preflight; live idle/native/Moonraker prerequisites and the
transaction's ownership/integrity checks remain. No target retiming has
confirmed the savings, and the 60-second feature limit remains unverified.

The OrcaSlicer-reported HTTP 404 was not reproduced through the standard native
Moonraker multipart upload API on either Full Fluidd 4408 or Full Mainsail
4409. Both actual port tests accepted a harmless upload, reported no print
start/queue, and removed only the test fixture afterward. Because the actual
OrcaSlicer application's exact request was not captured, retain its client-
specific 404 as unresolved rather than declaring OrcaSlicer accepted.

The previous approximately 5.739-second startup figure has no retained
phase-level record. Instrumentation now splits bootstrap initialization and
dispatch, menu import/loading, metadata, native query, rendering, and elapsed
time through the first prompt. These phases have not yet been observed on a
deployed printer build.

## Master Assignment 03 — physical frontend operation timing limits failed (12 December 2026)

The camera dashboard function passed in the installed desktop frontends, but the
corrective core update took 166.432 s (120 s maximum) and the Mainsail menu
update took 101.537 s through menu readiness (60 s maximum). The inner Mainsail
lifecycle timer reported only 12.714 s, leaving an 88.823 s discrepancy in the
outer operation timer. Do not claim either duration passed or infer a specific
cause for the missing Mainsail time. Do not repeat a healthy update merely to
re-measure it; investigate the timer/preflight distribution before another
physical update is needed.

An initial same-Chrome multi-tab camera attempt showed Fluidd media error 4
while its background tab had not opened the signaling socket. The result was
not reproducible in separate visible browser processes: both installed
frontends streamed concurrently. Treat background-tab scheduling as a test
environment artifact, not evidence that concurrent camera streaming fails.

## Master Assignment 03 — active Fluidd overlay rejected as native mismatch (12 December 2026)

Core 0.3.48-dev / recovery v50 failed before publication. Its presentation
preparation compared the active `/usr/share/fluidd` route, intentionally
overlaid by Full Fluidd, with the approved native reference and raised a false
stock mismatch. That single phase took 188.111 s. The correction verifies the
registered read-only native view and exact route mounts while the overlay is
active, keeps direct native-root checking when unmounted, and uses the
manifest-only reference validator after the transaction's stock/recovery
checks. Core 0.3.49-dev / recovery v51 passes nine focused tests on Python
3.15.2; CI and target timing are pending. Do not retry the .48/v50 package.

## Master Assignment 03 — stale Fluidd presentation digest caused v49 rollback

The physical 0.3.47-dev / recovery-v49 core update safely rolled back after
the staged Fluidd public tree differed from its registered digest. The
presentation-preparation helper skipped every active Fluidd record that
already had presentation metadata, so the registry digest was not recomputed
after the candidate added its dashboard activation script. Retaining the
staged-tree guard was correct. Candidate 0.3.48-dev / recovery-v50 recalculates
the derived presentation and permits only the public-tree digest to differ;
native/reference identity drift still blocks. The first Actions run on the
correction failed on both Python jobs because a separate Mainsail lifecycle
fixture mocked presentation metadata with only two fields. The production
validator intentionally requires its complete schema. The fixture was corrected
without changing production code; the targeted test passes, and four focused
Linux tests now pass. Corrective commit
`4cfd2592087220cf25d60843fe9d8d324f4eee40` passed Actions run `48917334017`
with 475 tests on both Python versions. Target installation and timing remain
pending.

## Master Assignment 03 — dashboard delivery and preflight performance (12 December 2026)

The installed .45 Fluidd feature update transaction took 14.887 s, while the
complete operation through menu readiness took 424.201 s, failing the 60 s
maximum. The internal phase responsible for the excess was not separately
timed. A bounded native API probe replaced a repeated full Moonraker source
classification during service activation; whether this correction reduces the
measured total remains unverified on the target.

The dashboard activation script was also absent from actual installed delivery:
Fluidd 4408 served an index without its script reference and Mainsail 4409
returned 404 for the script. Source review traced the Fluidd gap to the public
static-tree publisher adding only the authentication bridge. The candidate
adds the fixed activation script to that tree and includes it in the owned
digest. Mainsail requires its normal feature update to receive the new server
implementation. At that historical checkpoint, .47/v49 and CI were pending;
the candidate subsequently passed CI but failed closed and rolled back on the
stale presentation digest as recorded above.

## Master Assignment 03 — dashboard camera panel absent in current integrations (11 December 2026)

The installed target had visible camera dashboard panels but no camera media.
Creality Moonraker omitted the client-only `enabled` field from its webcam-list
response. Fluidd 1.38.1 also derived a doubled `/api/api/ws` signaling path from
the canonical `/go2rtc/api/webrtc` stream URL, causing a 404. Mainsail's direct
preview path was otherwise compatible, but its dashboard also required the
`enabled` flag. The candidate corrects these mismatches in derived browser
state only; the fixed rows and verified current URL transformation passed
headless target-browser tests. Initial Actions run 48904706622 exposed a
Python 3.9 test-fixture API mismatch and two stale response expectations; the
fixtures were corrected without changing runtime behavior. Corrective Actions
run 48905249763 passed on both supported Python versions. Core 0.3.44/recovery
v46 has since been installed; the frontend feature update remains pending, so
installed dashboard acceptance is pending.


## Master Assignment 02 — 0.3.41-dev update exceeds the 120-second limit (11 December 2026)

The physical core update completed and returned to the menu, but failed the
mandatory duration: 156.791 s for the transaction and 158.204 s through the
ready prompt. The major measured costs were unnecessary Fluidd stop and route
work, repeated Camera/Mainsail readiness after a helper-only change, and two
operation-scoped live-stock checks. Service sub-timers overlap and are not
additive. The focused 0.3.42-dev / recovery-v44 correction targets only the
confirmed redundant service restarts and healthy-route republication; it does
not remove integrity checks. Its target timing is unverified until deployed.

The v43 candidate archive also extracted with group/world write bits under the
staging environment's permissions. The production updater correctly refused
the unsafe stage before mutation. The exact task-owned stage was normalized
and revalidated; archive bytes were not modified. Future deployment packaging
must ensure restrictive extracted modes from the outset and let the normal
updater validate them. No journal was manually changed.

## Master Assignment 02 — Fluidd health exceeded the five-second maximum (11 December 2026)

On core 0.3.40-dev / recovery v42, the physical Fluidd health action took
5.552 s through the ready menu, 0.552 s above the 5 s maximum. Native
Moonraker/Klipper readiness took 0.169 s and the owned Fluidd health routine
2.638 s. Source review showed repeated full registry metadata validation in
the menu health action, scoped feature verification, and post-check status
refresh. A narrowly scoped candidate now validates once in the service-health
path, passes that validated snapshot to feature-scoped path verification, and
skips the status refresh after a read-only health/cancel action. Six focused
offline tests pass on Python 3.9.25 and 3.15.2. The physical result remains
**FAIL** until retested on a corrected package. No native file or target
service changed for this correction.

## Master Assignment 02 — v41 update exceeded the 120-second limit (11 December 2026)

Core 0.3.39-dev / recovery v41 installed successfully but the physical update
took 123.603 s, so performance acceptance remains **FAIL**. Source review
confirmed that the Fluidd entry in `CORE_SERVICE_RUNTIME_IMPACTS` used the
installed destination path instead of the source-relative key that
`SOURCE_COMPONENTS` resolves. This falsely stopped Fluidd and republished its
4408 route although the loaded helper was unchanged. Timed phases were Fluidd
stop 17.267 s, route publication 16.262 s, and readiness 4.230 s. Native stock
checks consumed 20.532 s before publication and 16.896 s after. Other
significant phases are in the test register; aggregate/per-service timers
overlap. A focused regression now covers source-key resolution and no restart
for unchanged registered runtime components, passing on Python 3.9.25 and
3.15.2. The 459-test consolidated suite passes on both versions (454 passed,
five environment-dependent skips per version). Candidate 0.3.40-dev / recovery-v42
still needs CI, package verification and a fresh controlled target update. Do not claim the
120 s limit is met until measured through ready menu return.

## Master Assignment 02 — bytecode integrity block resolved; core recovery remains pending — 11 December 2026

The v39 attempt found the unregistered regular file
`scripts/stock-first-feature-service.pyc` (SHA-256
`db669059093f18277eb3224ce4226f8834b87d5b015725ffdc59aed5fd40f91a`, 97,015
bytes, root:root, mode 0600, one link). The owner authorized quarantine of
that exact path. A root-only review copy with the original metadata and a
separate root-only quarantine copy are preserved outside the managed
installation; both have the original digest. The artifact's provenance remains
unknown. No other unknown artifact or journal was altered.

The source prevention gap was that bytecode suppression was not enforced
consistently across managed Python launchers, direct service execution and
dynamic `exec_module` import paths. All managed shell launchers now set
`PYTHONDONTWRITEBYTECODE=1` and use `python3 -B`; direct procd/subprocess paths
use `-B`/the environment, and dynamic importers set `sys.dont_write_bytecode`
before executing imported source. A focused static regression covers these
paths. Physical confirmation that no new bytecode appears is pending.

The remaining physical failure is the schema-2 core-update journal left by
v39, with the old core root active and the owned Full Fluidd route not
restored. A v39 rollback/recovery path also created a service/update deadlock:
the old supervisor waited for journal removal before becoming ready, while
recovery waited for it before clearing the journal. Corrected source clears
the journal only after the previous installation and registry verify, then
starts the registered services. Target recovery has not yet been rerun with the
corrected implementation.

## Master Assignment 02 — 0.3.36 Fluidd readiness and rollback pending — 11 December 2026

The 0.3.36-dev/recovery-v38 core update failed Fluidd readiness after atomic
publication, took 570.219 seconds, and left the schema-2 core-update journal
because recovery could not verify the old Full Fluidd presentation. Direct
read-only evidence found the previous core root and incoming stage roots at
the exact inode identities in the journal; the old core remains authoritative,
but its Full Fluidd route is inactive and recovery is not verified. Do not
delete the journal, relaunch the obsolete package, or bypass ownership and
recovery checks.

The cause is a circular readiness wait: the Fluidd supervisor waits for the
core-update journal to clear, and the updater waits for Fluidd readiness before
clearing it. Candidate v39's route preparation did not fix rollback startup.
Corrected local source validates exact schema-2 root identities and feature-tree
digest before allowing incoming service startup; rollback verifies the prior
installation, then durably clears the journal before starting old supervisors.
Target recovery, service restoration, and a corrected update remain pending.

## Master Assignment 02 — 0.3.35-dev update readiness failure

The physical 0.3.35-dev/v37 update failed during Fluidd readiness after atomic
publication, ran 395.610 seconds, and did not roll back because the source
removed the core-update journal too early. The printer remained on 0.3.35-dev;
later read-only status showed standby/ready and Fluidd, Mainsail and Camera
health all passed in under two seconds. The transient Fluidd timeout's cause
is unknown. The 0.3.36-dev/v38 correction is intended to keep rollback
available through readiness and history and to avoid restarting service
runtimes untouched by the update; target proof is pending.

## Core 0.3.34 update remains over the 120-second maximum — 11 December 2026

The target update completed and passed operation-scoped live, staged, and
post-publication checks, but measured 184.841 s (195.990 s through menu exit).
Measured live/staged/post checks were 24.943/18.913/21.251 s. The combined
registered add-on service stop/start/readiness phases were 19.865/60.889 s.
The previous candidate did not report timings per service, so no single
service is yet identified as the cause. The `0.3.35-dev` / recovery-v37
candidate runs the independent service commands and bounded health probes in
parallel and emits per-feature timings. Performance remains FAIL until the
corrective target update meets 120 s.

## Corrected pre-publication timing-wrapper keyword collision — 11 December 2026

The first consolidated run of the `0.3.34-dev` candidate found that the timing
wrapper's formal parameter names collided with forwarded `ui` and `operation`
keywords used by core staging calls. That caused update-fixture exceptions and
two interrupted-recovery assertions to receive the wrong failure point. The
wrapper parameters were renamed without changing the wrapped operations; the
final consolidated suite then passed 442 tests with four existing skips. No
package was published or installed with the defective wrapper.

## Master Assignment 02 — first physical core update exceeded its maximum — 11 December 2026

The authorized 0.3.33-dev/recovery-v35 update completed with its scoped
pre-/post-publication checks passing and preserved the approved reference, but
took 198.346 s; the ready menu was returned after 208.803 s. This exceeds the
120 s core-update limit. Recorded subchecks were incoming live integrity
27.431 s, staged verification 22.165 s, and post-publication verification
20.453 s. Staging durability, active add-on service stop/start/readiness,
history, and cleanup were not individually timed in that execution. Their
contribution is unknown and must be measured, not inferred. No transaction
remains active and no rollback occurred. A focused candidate adds those phase
timings and removes one redundant ownership verification after the post-check.
The performance failure remains open until a corrective target update passes.

The first explicit target health measurement also found Fluidd at 5.101 s
through menu readiness, 0.101 s above the 5 s maximum; Mainsail (4.182 s) and
Camera (4.324 s) met the maximum. The candidate removes one duplicate Klipper
status query and adds nested native/feature health timings. Target confirmation
is pending.

## Master Assignment 02 — incoming checker helper archive mode — 11 December 2026

The exact incoming operation-scoped checker ran read-only on the printer for
10.182 seconds and exited 1 with `The retained route verification component is
insecure`. The loaded component was identified as the incoming
`stock-first-reference.py`: root-owned, one hard link, mode 0644 from the Git
archive. The generic retained-module loader only accepted modes 0600/0700,
although the normal core publication copies this owned helper with mode 0700.
The checker now permits 0644 only for its adjacent incoming reference helper in
operation scope and still rejects group/world-write permissions. Installed
route helpers remain limited to 0600/0700. This read-only failure caused no
transaction or installed change; the correction is not yet published or
target-verified.

## Master Assignment 02 — retained update-stage audit overhead — 11 December 2026

The failed 0.3.33-dev/v35 update took 311 seconds overall, but the recorded
subphase timings did not account for that total. Source review found that
journal-less startup recovery comprehensively checked every retained
`.stock-first-update-*` directory even when the current install was ownership
valid. These directories must remain preserved for review. The fast path now
uses the scoped installed-ownership guard and returns without auditing retained
stages when the install is valid; a failed guard still enters the original
comprehensive, fail-closed recovery. This is a plausible contributor to
unmeasured overhead, not a proven attribution of the prior elapsed time. The
new physical update measurement will determine whether further correction is
needed.

## Master Assignment 01B — excessive normal health work corrected — 11 December 2026

Menu status for active Fluidd and Mainsail previously called the full native
Moonraker classifier, which verifies reference history and hashes/compares the
Moonraker source tree. Normal Camera Support status also ran a duplicate
service-health request, and its lifecycle path performed full registry/helper
hashing. The corrected source uses bounded live native API readiness and shared
feature-scoped metadata checks; Camera Support checks its exact native webcam
row with bounded requests. Fluidd's periodic route watchdog now checks live
mount identity without recurring tree hashes. Focused offline regressions pass;
physical timing remains unverified. Full source and stock audits are retained
for operations and explicit verification, so this is not a reduction in their
integrity guarantees.

The architecture review also found that Revert to Stock and Complete Uninstall
could spend time in stock audits and registered-file removal without showing
the active phase. Both paths now announce verification stages, and the
journal-resumed Complete Uninstall reports measured progress over its exact
owned-file manifest. A focused offline interruption/resume test verifies the
count and completion signal; target-time behavior remains unverified.

## Master Assignment 01A review corrections — 11 December 2026

The schema-2 core recovery path rejected a valid state if interrupted after it
moved the feature tree from the incoming root back to the previous root but
before exchanging installation roots. Recovery now recognizes that exact
journal-bound layout and safely resumes; additional interruption points after
the move and root exchange are covered by targeted retry tests. Scoped feature
rollback now makes the rename durability boundaries explicit and tolerates a
retry after candidate quarantine or prior-tree restoration. Unverified or
duplicate tree locations still fail closed.

`validate_registry_data(..., verify_files=False)` previously imported and ran
the camera nginx receipt helper during metadata-only validation. It now performs
shape checks only; content-bound receipt validation remains in relevant
feature/comprehensive/recovery verification. The scoped transaction also
repeatedly fsynced payload files after `write_exclusive()` had already done so;
the duplicate payload fsync was removed while retaining directory and registry
durability. These are offline source findings, not physical recovery results.

The first consolidated run exposed that bypassing journal-less backup recovery
when the install directory exists would fail to restore a damaged installation
from an older matching stage directory. That optimization was reverted. Legacy
recovery remains, and its stage scan now uses one scandir pass without invoking
full tree checks when there are no matching stage directories. The final suite
passed after this correction.

## Master Assignment 01 offline transaction corrections — 11 December 2026

An integration run rejected the staged core registry because it initially
referenced feature files before the features/ tree moved. Publication was
reordered: validate the core-only candidate, write the durable journal,
relocate the existing feature tree, merge/validate its unchanged registry
records, then exchange roots.

A rollback fixture also exposed recovery attempting to start an active feature
that had no registered procd resources. Recovery now restarts only active
services with exact registered resources. The corrected full offline suite
passed. No printer or native file/service was touched.

A final activation-path review found the affected-feature ownership recheck was
nested under the optional fault-injection hook. The recheck now runs
unconditionally after registry publication; a focused regression passed with
the hook absent, followed by the final full-suite pass. This was an offline
source defect and correction, not a physical service test.

## Option 05 source address drift — corrected offline, 5 December 2026

Historical `scripts/camera.sh` and the accepted source description use the
native Creality WebRTC relay on loopback port 8000 with go2rtc's
`#format=creality` modifier. The current Option 05 template and package builder
had preserved the format modifier but interpolated the printer's LAN address
for that same local source. Both now use the verified loopback endpoint; the
go2rtc API remains loopback-only. Focused configuration tests pass. This does
not resolve the separate authenticated browser identity handoff or establish
target-side stream operation.

## Option 05 browser authorization handoff — corrected in source, 5 December 2026

The camera HTML and HTTP response both suppress referrer information, but the
viewer used `document.referrer` as a prerequisite for requesting its authenticated
session from the parent frontend. With an empty referrer it displayed the
waiting/open-from-frontend state and never sent the nonce challenge. The viewer
now sends a nonce-only message to its parent, validates the response source,
nonce, same-host protocol, and exact 4408/4409 parent port, while the parent
bridge retains its exact iframe-origin check. A focused Node fixture verified
empty-referrer handoff, rejection of a disallowed parent port, and authenticated
signaling. This establishes the source defect and offline correction; actual
browser and target operation are not yet reverified.

The previous player also marked a stream live immediately after `play()` even
when no frames advanced. It now reports live only after playback time advances,
disables the snapshot control on a stall, and starts a fresh signaling session
after a bounded no-progress interval. This is offline-tested only.

The previous webcam record also had an empty `snapshot_url`, so Fluidd could
not use the candidate's decoded-frame snapshot path as its native snapshot
source. The offline implementation now registers a same-host gateway URL and
backs it with a bounded in-memory JPEG cache from the authenticated viewer.
The source defect is corrected; browser rendering, target behavior and
multi-viewer freshness remain unverified. The native webcam migration accepts
only the exact previously owned snapshot-less row, journals its delete/add
sequence, and preserves unrelated rows.

## Option 05 procd rollback — source correction prepared (5 December 2026)

The initial camera activation did not start go2rtc. The post-publication stock
check rejected camera service resources because its allowlist included only
Fluidd and Mainsail. Recovery then removed the registered init and boot-link files before
updating the ownership registry; registry validation then failed because the
still-active registry referenced missing files. The pending procd journal and
camera row remained. This is a confirmed recovery-order defect, not evidence
that the selected camera implementation is unsuitable.

Core 0.3.17-dev/recovery-v22 adds the exact camera service paths to the checker
and changes recovery to restore only the registered resources needed for
current-registry validation, publish the prior state, and then remove exact
owned resources. Fifteen focused Linux tests pass. Target
recovery and camera activation must be completed before claiming Option 05.

## Full Fluidd route recovery — source correction prepared (4 December 2026)

Read-only inspection confirmed that the ownership registry pins the temporary
Full Fluidd public tree `/tmp/stock-first-fluidd-<registered package digest>`, but this path no longer exists. `/usr/share/fluidd` exists; the registered native-view mountpoint is absent; the mount table has no entry for the Fluidd target/view/source. The installed `fluidd-mounts.py` validates `full_source` unconditionally before checking mount state. Thus the missing temporary source is the confirmed bind-path component that breaks old route restoration when the route is already native. The updater used this installed helper in its pre-stop path, before publishing the new core; rollback then attempted service recovery through the same old route logic.

Development core `0.3.12-dev`/recovery v18 now supplies the validated incoming
mount helper for the update pre-stop route check. The existing helper accepts
native-route recovery if no Full Fluidd mount exists and still rejects a
missing source when an actual Full Fluidd mount must be verified. Focused
offline tests pass; the correction is not installed. The target remains on
0.3.9-dev and Full Fluidd remains unavailable. Do not claim target recovery
until the exact package is approved, installed, and Full Fluidd health is
verified. No native file or service was changed.

## Option 04 displayed but not dispatched — corrected in development source (3 December 2026)

Menu option 04 was present in the UI and Mainsail's lifecycle/service code was
implemented, but `stock-first-menu.py` had no option-04 branch. Selecting it
fell through to the generic locked-feature message. The dispatcher now calls
the Mainsail lifecycle, and a focused regression covers the dispatch. The
Windows full UI test run also showed platform-only failures in color/TTY
assertions and root-owned logging (`os.chown` unavailable); these are not
attributed to the Mainsail correction. The complete file passed 20/20 under
root-owned Ubuntu WSL Python 3.9.25; the Windows limitations are not Mainsail
defects. The pushed correction then passed the complete 293-test regression
suite on both Python 3.9.25 and 3.15.2 in Actions run 47186300940.
No printer operation occurred.

Updated 2026-12-02. “Known” includes resolved historical defects so they are not
reintroduced. A resolved defect is not evidence that the broader feature is
accepted.

| Failure / issue | Status and evidence | Guardrail |
|---|---|---|
| Duplicate Moonraker processes and address-in-use errors after a legacy startup replacement. | Historical printer recovery report records canonical procd service restored and a normal reboot with one healthy process. | Never start Moonraker with the extension-only config, replace the service link, or kill processes indiscriminately. |
| Fluidd UI directory promotion failed with `EXDEV` on a merged ROM/overlay filesystem. | Historical K2-MR-020–033 report; protected fingerprints/camera endpoints remained intact. | Do not retry whole-directory rename; require a separately reviewed overlay-safe design. |
| Earlier option-1 reinstallation and owned-removal regressions. | K2-MR-068 initially 21/23; later offline lifecycle changes and 25/25, then 38/38 reported in successive records. | Preserve chronology; use current code tests and exact archives; offline success is not printer power-loss validation. |
| Commit marker rename followed by directory sync failure. | Offline fault injection reproduced the ordering issue; retry was hardened and verified in a disposable fixture. | Do not claim real power-loss durability on the printer. |
| Windows-generated archive shell line endings differed from Git blobs. | Corrected archive report records exact Git archive bytes, LF verification and shell/import checks. | Validate the exact archive bytes; do not normalize after the fact and claim the original payload passed. |
| Pending firmware label `1.2.3.4-pending` was accepted by a broad version regex. | Corrected by shared validator and regression test in commit history; primary/secondary policy preserved. | Do not present pending OTA target as installed; retain targeted regression assertion. |
| ShellCheck SC1007 on `CDPATH=`. | Existing DEV-ENV-03B report verified the idiom's behavior under BusyBox `ash`; no behavior change was made. | Keep the intentional portable idiom unless a semantics-preserving correction is proven. |
| Timelapse/clog causation is uncertain. | Historical investigation found configured `PAUSE_BASE`/`RESUME_BASE`, but no proof that Timelapse caused clogs. | Do not claim causal link or repeat completed prints without a change-specific rationale. |
| Fan-slider command mapping is unknown. | Existing design report explains that macro buttons do not prove slider command paths. | Do not add direct-pin or generic fan overrides; inspect the exact frontend command and native object first. |
| Legacy Moonraker activation designs altered native config/startup or used broad replacement behavior. | Original Helper Script history and reviews document prior installers, rollbacks and risks. | Historical implementation is not automatically reusable; no stock/native modification without a separately approved exact exception. |
| Moonraker v0.11.0 is not Python 3.9 compatible by declared project metadata. | uv dry-run with the installed Python 3.9.25 reports the upstream requirement `>=3.10`; no package install was attempted for this interpreter. | Do not infer native deployability from Python 3.15.2 desktop tests. A Python 3.9 port needs a separate reviewed engineering effort. |
| Upstream v0.11.0 pytest harness did not initialize `base_server` under the temporary current test environment. | With pytest-asyncio 1.5.0, upstream `EventLoop.reset()` requested a running loop from a synchronous fixture; test infrastructure also expects an external Klipper source tree for integration tests. | Record the blocked test; do not claim the full Moonraker suite passed. Candidate-specific synthetic readiness tests are isolated from this fixture. |
| TEST 01.03 initial root SSH key authentication failed when only `/root/.ssh/authorized_keys` was populated. | Resolved during the authorized setup: this Creality Dropbear build reads `/etc/dropbear/authorized_keys`. The dedicated Ed25519 public key was enrolled there and key-only root SSH succeeded. | Keep the private key local. The existing host-key pin was not verified out of band. Do not edit the printer's SSH configuration or key files outside a separately authorized credential operation. |
| Revert to Stock cannot prove CFS mechanical idle on the inspected printer. | Live read-only `box` state exposes connectivity and slot metadata; static review of the compiled CFS wrapper did not identify a verified busy/idle field. Offline Revert tests still block when CFS activity is UNKNOWN. | Never treat connected, standby, or print-idle status as proof that CFS motors are idle. Revert and hardware/service-affecting actions remain blocked until a safe native idle source or interlock is verified. Complete Uninstall has a separate static-only predicate and cannot invoke hardware or change native services. |
| Moonraker restoration cannot yet be safely enabled. | TEST 01.08 found the current native runtime healthy and ROM-matched. The CFS mechanical-idle state is unresolved, and pre-restoration database/configuration preservation and independent recovery migration are not qualified. | Option 02 performs read-only classification only. Do not repair files, migrate a database, or restart a service until those gates are implemented and separately accepted. |
| Recovery crash simulation does not establish real target power-loss recovery. | The Linux ext4 synthetic test injects an exception after an owned-file removal and verifies journal cursor resumption. It does not cut power or test the target overlay/UDISK filesystem. | Preserve as an explicit limitation; separately test install/update failure and the final cleanup boundary before physical deployment. |
| Docker ARMv7 binfmt registration was temporarily unavailable. | Resolved in authorized DEV-ENV-03B using the documented Docker Desktop restart procedure; actual ARMv7 container and cross-compiled executable checks passed after two restarts. SR.02 reused that result and performed no restart. | Keep the documented Docker Desktop restore procedure. Cross-compiled/emulated execution is not physical target compatibility. |
| First TEST SR.03 reference capture stopped at `/rom/mnt/UDISK`. | **Resolved in code; physical retry pending.** The full ROM selector traversed Creality's empty UDISK mountpoint and the explicit UDISK recursion guard rejected it before any reference content, LMDB snapshot, or journal stage was created. The authorized attempt left only the library `.capture.lock`. The corrected walker allowlists and records exactly `mnt/UDISK`, prunes only that subtree, and preserves other `/rom/mnt` entries; targeted and complete offline suites pass. | Verify the corrected package and retry the already-authorized capture. Do not remove the known lock or report a reference until the complete capture and manifest verification succeed. |
| Corrected TEST SR.03 capture stopped at `/bin/adb_shell`. | **Resolved in code; physical retry pending.** The previous `st_dev` equality check treated an overlay lower-layer ROM file as a nested mount because its squashfs device differs from the merged overlay directory. Read-only inspection found the same file under `/rom/bin`; it is not a mountpoint. The failure occurred before reference staging or a database snapshot. The walker now compares nearest mount IDs from `/proc/self/mountinfo`, with targeted tests for a real nested mount and an overlay lower-layer device difference. | Repackage the verified correction and retry target parsing/capture. Keep the existing fail-closed behavior for actual nested mount IDs. |
| Target reference copy encountered Wi-Fi control sockets under `/etc`. | **Resolved in code; physical retry pending.** The active snapshot contains two AF_UNIX sockets created by native `wpa_supplicant` (`p2p-dev-wlan0` and `wlan0`). They are runtime IPC endpoints, not persistent source/configuration files. No FIFOs, character devices, or block devices were found in the selected active roots. The walker now omits socket objects, records their relative paths in the private capture manifest and requires the same set during final rescan; all other unsupported special files remain fatal. The offline synthetic socket test passes. | Repackage the verified correction and retry target parsing/capture. Do not copy or recreate runtime sockets. |
| Target reference failed its final source-stability check during long capture. | **Root cause corrected and physically accepted.** Temporary private diagnostics identified continuously changing native CFS state JSON and Creality GUI state JSON files. The reviewed implementation permits variance only for the exact CFS/GUI allowlist and dated GUI pipe-file pattern, preserving path membership, type, uid/gid/mode, per-copy digest verification, and private changed-path recording. On the accepted retry, two allowlisted CFS paths changed; the capture completed. Full target reference validation passed for 11,885 ROM entries, 11,728 working entries, and one LMDB archive. | Captured volatile CFS files are individually content-verified but do not form a database transaction or prove mutually consistent sensor/material state. They are archival evidence only and are never automatically restored. |
| First post-update diagnostic failed the ownership check. | **Resolved; verifier artifact, not package/update defect.** The installed startup/menu check had passed before an auxiliary verifier was run without Python's `-B` flag. That diagnostic created one unregistered `.pyc` file in the Helper Script-owned tree. The exact root-owned file was positively identified and removed; the same full verifier then passed under `-B`/`PYTHONDONTWRITEBYTECODE=1`. | Diagnostic scripts must disable bytecode generation before importing installed modules. No stock/native file was touched; the final installed core and registry were verified clean. |

No failure in this table is being re-run as part of knowledge consolidation.

## TEST SR.04 preflight blockers

- **Approved baseline preservation.** Complete Uninstall includes the four
  approved schema-3 bundle files in its removal list. Its verified checker
  bundle holds copies only until finalization. A later bootstrap uses the
  existing Stock Reference Library entry and separately generates and
  publishes a new schema-3 baseline and inventory. The original bundle
  therefore needs verified retention outside the installation and a
  supported reinstall path that consumes it byte for byte.
- **Recovery entry point during removal.** The installed launcher reads the
  recovery script from the installation being removed. The recovery script
  also loads bootstrap support from that tree. Uninstall removes those
  dependencies before finalization, and the temporary checker bundle omits
  the launcher, bootstrap and UI. Acceptance requires a verified journal
  resume entry point and its dependencies outside the removal list.

SR.04A corrected both designs and exercised the fixes in Linux fixtures.
The installed registry file is now recorded explicitly for removal. Resume
validates journal metadata separately from still-present files and uses the
durable unlink intent to handle interruption after removal but before cursor
publication. The physical option 32 run passed in SR.04A. With the installation
removed, the independent entry point passed stock verification, the retained
approved files and capture manifest matched their original digests, and the
history chain validated. The separately approved physical reinstall then reused
the original approved files byte for byte and verified the existing capture.
The installed component hashes and ownership registry passed. Journal
interruption and resume were exercised with disposable Linux fixtures.

## TEST 01.03B candidate blockers

- The initial broad runtime extraction exceeded the diagnostic deadline.
  Staging just the interpreter and standard library allowed the same pinned
  runtime archive to pass the physical probe.
- A new ARMv7 Debian container launch failed before starting its shell with
  `exec format error`. DEV-ENV-03B's successful emulation is historical.
  Direct execution of the pinned diagnostic on the printer passed.
- Six pinned dependencies have no matching published wheel in the upstream
  lock for ARMv7 CPython 3.11 with the target glibc ceiling. See the [readiness
  report](../moonraker-target-readiness-0103b.md) for the exact versions.
- The historical Creality Print connectivity failure persisted after
  restoring native Moonraker. Its cause and candidate compatibility remain
  unresolved.

## TEST 01.04 direct frontend gaps

- Native Moonraker returned an empty webcam list, and native nginx returned
  502 for stream and snapshot on all four tested camera routes. The separate
  workstation relay displayed the live native feed and decoded JPEG snapshots.
- Fluidd's WebSocket user and users-list calls received native -32601.
  Corresponding HTTP reads returned 200. Mainsail received native 403 for
  some directory requests. Keep both error behaviors visible.
- The native Mainsail settings namespace was absent. The local read policy
  refused both clients' settings writes. This is separate from native failure.

## TEST 01.05 clarifications

- Native Moonraker reserves `config_examples` and `docs` for direct
  directory access. Preserve the observed 403 on both browser RPC and HTTP.
  Native source confirms the authorization endpoints at issue are HTTP-only.
- Neither official camera player restored video on its own after the
  diagnostic terminated its signaling socket. The ordinary browser refresh
  recovered both. Retain the gap as a release blocker.

In TEST 01.06 the independent iframe viewer retried WebRTC signaling and
received new SDP answers after the forced drop. No automatic decoded video
was observed in either frontend's bounded WebRTC recovery window.
The HTTP H.264 trial restored both browsers after the local transfer and
network faults. It missed the ordinary refresh checkpoint for both clients
and had a short target camera CPU sample of 60.75% of one core.

In TEST 01.07 the old retry reached ICE checking without inbound RTP while
the native producer and a control viewer continued. The relay temporarily
counted up to five consumers. TCP-only did not establish initial video.
Preserving the working peer or reinitializing only the failed iframe
recovered the tested WebRTC scenarios without using the HTTP MP4 fallback.

## TEST 01.09A

- The first authorized 0.3.3-dev target update stopped before transaction
  staging because the incoming layout validator required the new
  `scripts/stock-first-feature-payload/` directory in the installed 0.3.2-dev
  tree. That directory was not present in the prior core's ownership manifest.
  No core exchange, reference change, Fluidd install or activation occurred.
  The validator now derives required directories only from exact registered
  file paths, preserving strict rejection of unowned directories while allowing
  old-core migration. The old-layout regression and Python 3.9.25 suite pass;
  The correction was committed as `3612949`; the transaction then completed
  physically and installed core 0.3.3-dev with recovery v3. The first Fluidd
  install attempt later stopped before any feature transaction because the
  installer looked for `features/fluidd/server.py` before that feature existed.
  It did not create files, update the registry, start a process, or leave a
  journal. The retained, registry-verified source is the core-owned
  `scripts/stock-first-feature-payload/fluidd-server.py`; install and update
  now bind package preparation to that source. Two focused tests pass on
  Windows Python 3.15.2 and Linux Python 3.9.25; the full Linux 3.9.25 suite
  passes 242/242. The authorized corrected physical install retry is pending.

- The first Fluidd retry after the package-source fix stopped before feature
  staging because installed recovery support differed from the retained
  recovery-v3 bundle only at `scripts/stock-first-feature-service.py`. The
  preceding same-version core update had changed that registered recovery
  component, while the publisher reused the existing v3 path after comparing
  only approved reference files. Fluidd's independent-recovery gate correctly
  blocked installation; read-only checks found no feature files, registry
  entry, process or journal, and native services remained healthy. The fix
  advances the recovery store to v4 and makes same-version reuse compare every
  recovery-support digest, failing closed if any differ. Focused migration and
  mismatch tests and the full Linux Python 3.9.25 suite pass. Physical v4
  publication and the authorized Fluidd retry remain pending.

- The first `stop_exact` smoke test exposed that a just-exited child can remain
  briefly visible in `/proc` and can leave TCP TIME_WAIT state. Stop handling
  now ceases checking/signaling once the recorded identity no longer matches;
  the port probe matches the server's `SO_REUSEADDR` behavior. Immediate
  restart, duplicate-start and PID-reuse tests passed after the correction.
- Docker Desktop ARMv7 execution remains unavailable in this session: direct
  execution of the cached ARM/v7 Python image and ARMv7 Alpine both fail with
  `exec format error`. No binfmt/QEMU or Docker Desktop settings were changed.
- A preliminary regression run from the Windows-mounted checkout as an
  unprivileged WSL user failed tests that require root ownership and POSIX
  directory modes. This was invalid test context; the final suite ran on a
  root-owned Linux checkout and passed on both supported Python versions.

## TEST 01.09A automatic-service correction

The earlier implementation relied on manual process start and did not satisfy
the owner's automatic-service requirement. That architecture is superseded.
Offline code now prepares core `0.3.4-dev` and retained recovery v5 with an
independently owned procd service, exact registry/integrity handling, recovery
journaling, dependency waiting and core-update service management. The physical
printer remains at the last historically verified core `0.3.3-dev`/recovery
v3; no Fluidd files, procd service or boot link are installed. Physical service
and reboot behavior are unresolved rather than accepted.

## TEST 01.10 — Fluidd activation defects found before deployment

The accepted offline implementation tried to use the activation journal's
transaction ID before binding the journal object. It would leave a journal and
stop before publishing the init definition. The procd health matcher also
omitted the Python bytecode flag used by the supervised process, and startup
failure attempted to reacquire the non-reentrant operation lock during cleanup.
The deployment candidate binds the journal before publishing, measures health
against the exact supervised command, and reuses the held lock for rollback.
These defects were found by source inspection before target activation.

The first production Option 03 install committed 257 distribution paths with
Fluidd disabled. Activation then failed because the procd service manager
imported the bootstrap from the source layout (`scripts/`) instead of its
registered installed path (`bin/`). The retained v5 recovery command removed
the incomplete startup definition and journal, but returned failure during
its final history check because that route had not loaded the retained
reference module. The history chain independently validated afterward.

The correction uses the installed bootstrap path and loads and validates the
independent history before procd recovery under the operation lock. It records
verified recovery after the stock and native health checks. The new core
package is 0.3.5-dev with retained recovery v6. The prior v5 bundle remains
available for historical verification.

On the physically installed v1.38.1 origin, native WebSocket
`access.get_user` and `access.oneshot_token` returned JSON-RPC `-32601`.
The pinned frontend determines whether the session is trusted using the
current user returned by `access.get_user`. For a session it does not
recognize as trusted, it awaits the WebSocket one-shot token before sending
the native upload POST. The real UI opened its upload dialog but never sent
the POST. The earlier real-UI fixture supplied both capabilities and did not
identify this live failure. Do not spoof a trusted identity or token. An
authorized compatibility design would have to preserve native identity,
token issuance and request authorization across the transport boundary.

The physical disable test stopped the owned service and unlinked its startup
resources before updating the registry. Atomic registry publication validates
the current resources, so it raised a missing-init-file error and left the
transaction pending. Independent recovery v6 restored the previous active
registration and startup resources, cleared the journal and started Fluidd.
The resume command reported a health timeout. A follow-up check then confirmed
one matching procd process, HTTP 200 on the pinned health endpoint and native
readiness. Do not count this as a passing recovery command or disable test.

Core 0.3.6-dev and retained recovery v7 contain a candidate correction. Disable
publishes the new registry while the old live resources are still verifiable.
The pending journal binds those exact paths until removal and directory sync
complete. Procd start and resume use a 45-second health window. Production
disable and reactivation passed on the target. Independent v7 stock
verification passed while Fluidd was stopped. A new interrupted-service
resume under v7 was not induced.

The central Revert to Stock path has a separate source-level ordering issue:
its Fluidd handler removes procd resources before publishing the replacement
registry. Target Revert remains outside this test because the native CFS
mechanical-idle gate is unresolved. A passing Option 03 disable does not
qualify central Revert.

## TEST 01.10A — Fluidd authentication transport gap

The physical Fluidd v1.38.1 browser asked native Moonraker for
`access.get_user` and `access.oneshot_token` over WebSocket; native returned
`-32601`, and the upload dialog never issued a POST. This is a genuine
transport incompatibility, not a bad native credential response.

A first local reverse-proxy candidate was rejected before deployment. Target
loopback `/access/user` did not identify as a native trusted client, and no
`trusted_proxies` configuration exists. Forwarding through the printer would
therefore change the caller identity and could break native trust and
IP-bound one-shot-token checks. The rejected proxy was discarded. The current
candidate performs those HTTP calls in the browser directly to native
Moonraker, leaving the client's source address and all other WebSocket traffic
unchanged. Owner-assisted upload, file listing, metadata, and toolpath preview
have passed at observed UI level; no bridge RPC trace exists, and invalid or
expired credential behavior remains unverified in a live browser.

The earlier actual Fluidd upload failure occurred before the browser bridge was
installed and is evidence of the native WebSocket transport gap. The later
owner-assisted browser check supersedes the earlier missing-file-chooser
checkpoint for upload behavior: the first owner upload was an STL and the
second was G-code; that G-code appeared in the installed Full Fluidd v1.38.1
file list, and its metadata and toolpath preview rendered. The current
authenticated UI upload path therefore passes at application level. No
protocol trace of the bridge RPCs or raw file-change notification was
captured. Thumbnail rendering was then directly tested with valid existing
data: four G-code files in Moonraker's active G-code directory each contained
two base64-encoded PNGs whose decoded dimensions, PNG CRCs, IEND markers, and
encoded lengths were internally consistent. Fluidd v1.38.1's Jobs table still
showed a generic file icon, and its G-code Preview view rendered toolpaths
rather than the embedded bitmap. This is a confirmed physical UI failure with
valid test data. The cause is unresolved; compare the native thumbnail API
response with the frontend's request before changing any implementation.
This finding does not block the separate controlled reboot acceptance.
Settings persistence across refresh, existing-session reconnection, and the
focused macro-parameter display passed. One controlled reboot subsequently
passed automatic Fluidd startup and reconnect checks; production removal and
reinstall remain unperformed.

### TEST 01.10A — Owner-reported native homing fault

After the reboot, the owner verified the touchscreen responded and the CFS
self-test ran. While checking touchscreen operation, the owner selected its
native Home-Z control. The head moved toward the rear with motor grinding and
the printer reported `[CM2728-x]` abnormal X-axis resistance / motor released;
the owner reports X-Y and then Z homing followed. The user-provided Klipper
log independently contains an X position-tracking error (`key789`) at
11:51:26.888, then Y homing no-trigger errors (`key22`) in the `G28` path at
11:51:29.060. This corroborates an axis/motion fault but does not identify its
cause or prove the later motion was safe. The log also contains frequent
Serial_485 buffer/parser errors around the same interval; their relationship
is unknown. Do not attribute this event to the Helper Script or native
firmware without further evidence. Stop physical acceptance and do not repeat
homing or printing until the owner resolves the native motion fault through
Creality service guidance. No corrective changes were made.

### TEST 01.10B — Root cause remains unresolved

The owner-reported Home-Z action from the native touchscreen caused rearward
head motion with grinding and an X-axis resistance warning. The supplied
Klipper log corroborates an X position-tracking error and Y homing no-trigger
error. Read-only comparison established that the five support configuration
files loaded by Klippy are the same files served by Moonraker and are
byte-identical to the matching F008 ROM template. The live `printer.cfg`
differs from ROM through native SAVE_CONFIG serialization, but its main body
matches the approved working snapshot and the SAVE_CONFIG backup; no homing,
movement, or motor-protection setting change was detected. Its timestamp
matches the logged native SAVE_CONFIG operation. The June timestamps on the
five support files match ROM and its BusyBox build timestamp, so they do not
indicate a June Fluidd edit or establish a wrong system clock. Serial_485
messages are frequent across the log and overlap the incident minute without
a unique count spike. Source audit found no motion path in the Full Fluidd auth
bridge or Fluidd procd server. The ROM-identical native homing override shows
that `G28 Z` can home Y, then X, then Z if either X or Y is unhomed, but the
owner clarifies the observed rearward motion was an additional wrong-way move
before the later normal XY/Z sequence. It must not be dismissed as the normal
Y-first leg. Active X/Y endstop values match the approved snapshot and ROM;
native Klipper infers positive X and negative Y homing directions. The
owner's usual frontward homing is consistent with the normal physical Y
direction, but the X spatial mapping is distinct; neither explains the
reported initial rearward movement. The supplied log records one failed
initial homing attempt (Y no-trigger and X position tracking) followed 110 ms
after the final error response by a second homing-override invocation. Later
XY/Z homing is owner-reported and consistent with Klipper's subsequent
probe/homing callbacks. Historical native logs also show the same `G28 X Y`
request ID dispatched twice about 10.55 seconds apart; the outcome of that
specific historical retry is unavailable. The exact native retry trigger
remains unknown. A source review found that ROM-matching `homing.py` checks
`box.has_flushing_sign()` before axis parsing/homing and calls
`LEAVE_FLUSH_AREA` when true; the ROM-matching macro forces `stepper_y` +100.
This is not logical Y +100. The active/ROM CoreXY transform maps that
individual motor-coordinate change to logical X +50/Y -50, a front-right
move if the motor follows its command. Thus stock code has an unguarded
pre-homing individual-stepper path accessible through the nested `G28 Y`, but
it does not explain the reported rearward movement under the configured
kinematics. This differs from the later `BOX_GO_TO_EXTRUDE_POS` block,
which follows the Y/X G28 calls in the visible override. However,
`run_gcmd()` emits an INFO `run_gcmd:LEAVE_FLUSH_AREA` record before the forced
move. That marker is absent from the retained incident interval; this weighs
against execution but does not definitively exclude it because log completeness
and effective logging configuration are not proven. The event-time guard value
is unavailable. The compiled box wrapper also contains set/reset/has APIs and
stores a marker under `/mnt/UDISK/creality/userdata/config/flushing_sign`; the
path is absent now and Moonraker's read-only box object does not expose it.
No editable caller reveals initialization, CFS set/reset behavior, or boot
clearing. The UDISK location could persist across reboot if the compiled code
does not clear it, so a stale marker remains plausible, but unproven.
`FORCE_MOVE` uses a relative stepper-only move and bypasses Cartesian homing/range
checks; it does not assign an absolute logical Y coordinate. The override sets
`MOTOR_STALL_MODE DATA=1` and parameter ID 70 before the nested G28, and
`FORCE_MOVE` gates on motor-control readiness when enabled. The exact
protection behavior of those proprietary values remains unknown.
`_HOME_Y` also has a normal Y10 retreat after successful Y homing, but the
first failed attempt should not reach it. The logged no-trigger error is
re-raised after `motor_off()`, which clears Cartesian homed limits, so that
specific failed first attempt cannot flow into the visible BOX/PRES block.
However, native `HomingMove` suppresses a missing-trigger error if compiled
PRTouch reports `suspended_det_status=True`; in that branch the G28 call may
return through `home_rails_end()` without a recorded trigger and allow the
macro to continue while the requested kinematic homing limits set at move
start remain active. PRTouch status semantics are opaque, and the incident's
first Y attempt logged the no-trigger error, so this branch is a potential
native safety gap rather than an identified incident cause. No
`SET_KINEMATIC_POSITION` invocation is present in active macros/logs, while
the proprietary PRTouch binary references it in SAFE_MOVE_Z help text; opaque
internal behavior remains unverified. There is no evidence establishing
frontend, bridge, service, runtime, Serial_485, or mechanical causation. Leave
the cause UNKNOWN and keep physical motion acceptance on hold. The
[behavioral matrix](../test-0110b-native-behavioral-parity.md) records the
evidence and limits.

### TEST 01.10B — Owner evidence: fault-code labels and extruder activity

The owner confirms no filament was loaded and Home-Z was the only manual
command requested. Klippy logged `key789` at 11:51:26.888 with
`values:["x"]` and a native message translating to “position tracking error
too large.” The adjacent native motor-status exchange addresses X/Y controller
IDs `0x81`/`0x82`; the reviewed incident window contains no explicit `G1 E`,
`G92 E`, E-axis movement, extruder position-tracking error, or extruder
motor-release entry. Klippy's log is not a full command trace, and the native
`BOX_*` implementations are compiled, so it is not proven that no extension
internally requested E motion.

The native `G28 Z` override calls `BOX_GO_TO_EXTRUDE_POS` and
`BOX_NOZZLE_CLEAN` only after its Y and X G28 calls return without an error.
The first logged Y homing attempt failed; it should not reach those later
pre-Z calls. Whether the opaque `BOX_*` commands use E during a later
successful retry is unknown. The reported initial rearward move occurred
before the later normal XY/Z sequence, so these post-XY calls do not explain
that initial motion from the visible configuration ordering.

Native `master-server` logs map `key789` to numeric code 2789; the touchscreen
log records `CM2789-x` and the X-axis movement-resistance message. This
conflicts with the owner's earlier `[CM2728-x]` recollection; no CM2728 event
is recorded in the reviewed incident logs. Creality's official
[CM2789 entry](https://wiki.creality.com/en/printers-general-documents/CM2789)
describes generic movement-direction resistance, not an extruder blockage.
The owner's Creality Print extruder/blockage wording conflicts with the native
X-specific display evidence and official generic definition; its translation
source is unavailable.

The approved active `box.cfg` places `extrude_pos` at X=133, Y=378, near the
rear of the Y range (-6.2 to 400); a call from a smaller Y moves rearward.
Nozzle-wipe settings target X=160..170 at Y=374, while post-purge sweep
settings use X=135..160 at Y=378. Exact compiled movement paths and whether
they use E remain unknown. The native touchscreen log shows Home-Z sends
`G28 Z` and resends the same request after the first error; it does not show a
separate pre-XY `BOX_*`/`PRES_CHECK` dispatch. The visible homing override calls
the box/nozzle routines after its Y/X G28 calls return. The first attempt's
logged Y-home failure precedes those calls; the successful retry later reaches
`PRES_CHECK` and records sensor-detection success, with telemetry showing rear
Y=345 before Z is homed. This identifies a rearward destination in the later
routine path but does not explain the owner's earlier pre-fault rearward
movement. That movement's origin and the code-display discrepancy remain
unresolved; motion remains suspended.

### External reports of direction faults (unverified reports)

Community posts include K2 Plus users reporting hard homing/side impacts and
one user attributing wrong-way homing to an unspecified, not-yet-official beta
firmware. That user says the beta reduced but did not eliminate thrashing. A
separate K2 Pro owner reports Y tracking/homing failures on 1.1.7.0, while
listing hardware and firmware as possible causes. Another K2 Plus owner says
they swapped X/Y motor pins on 1.1.4.11 to restore printing. These are
first-person claims, not controlled firmware comparisons or verified fixes.
The pin-swap and stall-sensitivity suggestions are not approved remedies and
must not be applied. No authoritative release note or official source located
in this review names a retail build that introduced or fixed the reported
direction behavior.

The source-confirmed `LEAVE_FLUSH_AREA` command is `FORCE_MOVE` on the
`stepper_y` motor coordinate +100. Native CoreXY maps that to X +50/Y -50,
front-right, assuming correct motor response. Its comment says “leave flush
area”, but the physical region, intended start point, and clearance check are
not exposed. For the incident, execution is unconfirmed: the expected
pre-execution log marker was not found, and the historical flag value is
unavailable. The owner's rearward observation is not explained by this
command under the configured transform; there is no adequate incident-time
command/step/encoder trace to distinguish a different rearward request from
incorrect physical motor response.

## First G28 Z motor-control incident: cause unresolved

The visible native Home-Z override begins with `_HOME_Y`/`G28 Y`, which is
intended to home logical Y-negative toward the front. Under the recorded
CoreXY transform, constant-X travel requires opposite stepper-coordinate
changes; no incident trace records those per-motor commands or encoder
feedback. The first G28's logged Y no-trigger error and X tracking alert
preceded the same-ID retry. Native error handling calls `motor_off()`, clears
homed-axis tracking, and re-raises, so the first failed request changed
Klipper's software/motor-enable state before the next G28. It is not known
whether the driver or encoder state was reinitialized. Host `ready` after
reboot does not prove motor readiness. Historical MR54.01 reports 9/9 homing
passes but lacks raw traces; the same-incident retry completed without enough
per-motor detail to compare it to the first attempt. The rearward motion's
command origin and actual motor response remain unknown. No corrective
parameter, motor, firmware, or configuration change is supported by this
evidence. A sanitized question list for Creality is in
[`creality-native-motion-incident-report-draft.md`](../creality-native-motion-incident-report-draft.md).

Mainsail's offline package/service/lifecycle is now implemented and covered by
synthetic tests. Physical UI behavior, automatic startup/reboot acceptance,
macro parity, and native behavioral parity remain unverified. Keep option 04
locked until those gates are separately accepted. Historical Mainsail
publication logic remains ineligible for restoration.

## TEST 01.11A — Full Fluidd port collision (superseded requirement)

**HISTORICAL BLOCKER, superseded by the master assignment:** native nginx
serves native Fluidd and camera endpoints on 4408, so a second direct listener
cannot bind there. The current requirement keeps native nginx and presents the
Full Fluidd document root through that existing listener; native Fluidd must
return on 4408 after disable/removal. This historical collision remains true,
but it is not itself a blocker to the new design. Later master-assignment work implemented the mount-aware ownership, stock-integrity, transaction, and recovery path offline. The route remains unverified on target nginx/OpenWrt and is not physically accepted; see the current test-register entry for the evidence boundary.

## Camera relay dependency risk — go2rtc RTSP parser

Official-source review found that go2rtc v1.9.15 still allocates using an
unvalidated signed RTSP `Content-Length`; a public advisory demonstrates a
panic if a configured RTSP endpoint is malicious. Option 05 must reject RTSP
sources, keep the API listener private, and hard-code only the verified native
Creality WebRTC source. This does not fix upstream parser code and is not
protection for arbitrary camera sources. The previously tested v1.9.14 has the
same path and is not the package candidate. The fixed-source restriction and
runtime package pin require offline tests and review before any installation.

## Option 05 WHEP feature remains locked

The offline gateway/viewer and authenticated native-credential handoff now have
partial integration with the existing camera profile, procd resource registry,
feature ownership and recovery paths. The runtime package loader originally
rejected the owner_id field emitted by the package builder; that schema defect
was corrected and covered with a focused offline test. The webcam entry is now
created disabled and enabled only after the owned service activation path
returns healthy.

The feature is still not production-ready. No durable journal currently spans
Moonraker's webcam database and the Helper Script ownership registry, so power
loss or API failure between the two publications is not covered end to end.
There is no native Moonraker snapshot_url in the proposed record; canvas JPEG
capture is only a viewer-local action. Target ARMv7 execution, target auth/API
write behavior, real WebRTC frames, reconnection, exact recovery after database
availability loss, simultaneous load, and CPU/RSS remain unverified. Keep
Option 05 locked.

## Post-push Mainsail fixture failure (4 December 2026)

GitHub Actions 47333215841 failed both Python jobs because a synthetic service module in `test_core_update_verifies_mainsail_on_port_4409` lacked the `RUNTIME_PORT` attribute expected by the production health check. The fixture stubbed `configure_feature` without reproducing its profile assignment. The fixture now supplies the required 4409 value; targeted WSL Python 3.9.25 test passed. Full CI rerun is pending. No production service port was changed.
Correction verified by CI: commit `841a1701278b5dc0c15c6bfa5882079b4a742f53` fixes only the Mainsail health-test fixture. Actions run 47333616774 passed 333/333 tests on each required Python version, with zero skips. Run 47333215841 remains a historical failed attempt.

## Option 05 cross-store journal gap — corrected offline (4 December 2026)

The earlier lifecycle implementation had no durable journal between native
Moonraker webcam API writes and local ownership-registry publication. It also
had a missing-row disable cleanup path that could mutate Moonraker without the
new journal. Both paths are corrected: changes are serialized and journaled,
with independent fail-safe recovery. Focused Windows tests cover interrupted
ensure/enable and removal. This corrects the offline source gap; target API
behavior and power-loss recovery are still unverified, so the feature remains
unavailable pending physical acceptance.

## CI run 47367082010 — camera profile state leak (4 December 2026)

The first push of the journal implementation failed both Python jobs because
the new helper selected the camera profile through module globals and did not
restore the prior Fluidd profile. Later existing Fluidd tests then read camera
paths/ports. The helper now executes within the existing `feature_profile`
save/restore context, and its regression asserts profile restoration. The
focused Windows Python 3.15.2 set passes 16/16 after the correction.
Corrective commit `bebe3b7f9367ac996810c2058b02e257082478e4` passed Actions run
47367800928: 334/334 tests on both Python 3.15.2 and Python 3.9.25. This was an
actual test-isolation defect in the new helper and is corrected at source.

## Installed recovery bundle predates camera transaction journal — 4 December 2026

Read-only physical preflight found core `0.3.8-dev` and matching independent
recovery v14. Both pass current native integrity/recovery verification, but
neither contains the new webcam API/ownership-registry cross-store journal
recovery. This is a genuine feature prerequisite gap, not corruption of the
approved reference. Do not install Option 05 against this pair. Source core
`0.3.9-dev`/recovery v15 is prepared, and the owner approved the exact update.
The transaction stopped at the installed ownership check due an unregistered
stale `bin/stock-first-bootstrap.pyc`. The file is root-owned, mode 0600, and
its embedded path points to the bootstrap, but its compiled code does not match
the installed source; provenance is unresolved. It was preserved, not adopted
or deleted. Do not bypass the guard. The v15 migration source was committed in
`99117fed8b3f37a6845b5349d4ddb6ea9027e8b5`; Actions run 47373689477 passed
all 334 tests on Python 3.15.2 and all 334 on Python 3.9.25, with zero skips.

## Fluidd recovery-v15 update failure — 4 December 2026

The owner-authorized core 0.3.9-dev update published recovery v15 and passed
post-publication stock integrity, but Full Fluidd did not recover. Installed
logs report `The staged public Fluidd tree differs from its manifest`. Read-only
digest reconstruction confirmed the registry's Full Fluidd tree hash matches
recovery v14's embedded bridge exactly and does not match recovery v15's changed
bridge. The current core recovery bundle therefore changed generated public
content without migrating the registered presentation digest. The installed
feature-owned Fluidd server retains the bridge matching the recorded digest.

The updater's secondary rollback failure was `MountError: A bind path component
is unavailable`. The route was already unmounted and the native Fluidd tree was
present, but `restore_fluidd` validated the now-absent temporary Full Fluidd
source before checking whether it needed to unmount anything. Offline source
corrections now use the exact registered feature-owned bridge for route
activation and validate the temporary source only when an exact Full Fluidd
mount is recorded. Focused Python 3.15.2 and 3.9.25 tests pass. These source
changes are not installed on the printer.

Current read-only target checks: core registry says 0.3.9-dev; independent
recovery v15 `--verify` passes; native Moonraker 7125 `/server/info` returns
HTTP 200; native Fluidd answers on 4408; Mainsail 4409 `/healthz` returns HTTP
200. Full Fluidd's supervisor is absent, so the feature is not healthy or
accepted. Camera Support remains uninstalled. Do not retry the update or
activate the camera until a corrected package is prepared, separately
authorized, and its target route health is verified.

### Second Fluidd update failure — 4 December 2026

The authorized 0.3.10-dev/recovery-v16 retry still failed: procd repeatedly
reported that the staged public Fluidd tree differed from its manifest. The
first correction changed only activation; legacy presentation generation
continued to calculate the manifest with the core recovery bridge. The
confirmed source correction now uses the exact registry-verified Fluidd
feature bridge in both generation and activation. Offline focused regressions
pass on Python 3.15.2 and 3.9.25. The 0.3.10 physical update did not succeed;
independent v15 recovery/stock verification passed afterward.

To contain the add-on crash loop, the exact owned Fluidd procd init service was
stopped after its registered definition and boot links verified against the
ownership registry. The registry remains `active`; its boot links were not
removed. Native 4408, Moonraker 7125, and Mainsail 4409 health checks passed.
No native service/configuration or hardware action occurred. Keep Full Fluidd
and Option 05 unaccepted until a new core package passes target route recovery.

Both retained recovery v15 and v16 were subsequently verified on the target;
each --verify exited 0 with “Independent recovery and approved stock
integrity verified.” This supersedes any implication that v16 was absent or
unverified. The current package correction uses the exact registry-verified
feature server to generate the route digest that activation later checks.

### 0.3.11-dev publication failure — missing Fluidd bind-path component

The 0.3.11-dev update passed its incoming and staged stock checks but failed
during publication/recovery with `MountError("A bind path component is
unavailable")`. Target registry is back at 0.3.9-dev, no core-update journal
remains, and retained recovery v17 passed its independent verifier. Full
Fluidd was stopped again after its owned procd service crash-looped.

The precise missing component was not recorded. Rollback removed transient
source/view paths, so the path cannot be inferred from their current absence.
The older digest-mismatch procd lines occurred under the restored 0.3.9
implementation and are not proof of the 0.3.11 failure cause. The next package
adds the exact component to the fail-closed diagnostic; until a healthy route
is verified, Full Fluidd and Option 05 remain blocked.

## Camera authorization preflight correction — 4 December 2026

The earlier report that native Moonraker returned `trusted=false` was
incorrect. Creality's installed `/access/info` response contains
`available_sources` and `default_source`, but omits the upstream `trusted`
field. The previous registry guard treated that missing field as denial.
Read-only local `GET /access/user` returned Moonraker's reserved
`_TRUSTED_USER_` identity (the result was evaluated without logging the user
record). Installed authorization source confirms the route checks trusted
client IPs and provides native API-key/JWT authentication as alternatives.

The registry guard now checks the native trusted identity through
`/access/user`; it does not retrieve or store a key/token, inspect browser
sessions, or change trusted-client configuration. The fail-closed preflight
still validates the webcam list and reserved name before feature files are
published. Target webcam API writes have not yet been attempted.

## Option 05 webcam transaction failure — native schema mismatch, 5 December 2026

Physical camera installation reached its first supported Moonraker write. The
native implementation stores records by name and returns normalized webcam
objects without upstream UIDs, `enabled`, or `extra_data`; the source is
`database`, not an ownership marker. The previous registry helper required
those unsupported fields, so it could not verify the posted row, and v19
recovery repeated the error by trying to restore a disabled record.

The exact row was corroborated against the pending root-only transaction and
removed using the native Moonraker DELETE-by-name API. The old independent
recovery correctly refused to treat it as owner-marked. A pending webcam
transaction remains and must be completed by recovery-v20 before retrying.
No native service/configuration or printer hardware operation occurred.

Source correction: retain only the native webcam fields, use the exact
name/field tuple recorded in the Helper Script registry, delete by name after
exact field comparison, remove the row when disabling the feature, and make
pending recovery roll the camera to disabled. The corrected source has passed
17 targeted Python 3.15.2 camera registry/lifecycle/journal tests. The broader
feature service suite and Linux-only bootstrap suite could not be established
on this Windows session (`fcntl` and POSIX process semantics are unavailable);
GitHub Linux CI is pending. Actual v20 recovery, target go2rtc startup and
browser camera acceptance are not yet verified.


## Option 05 camera frontend setup ? 5 December 2026

The physical camera UI was not accepted. Fluidd requires a valid snapshot URL
and aspect ratio before enabling its camera profile; the current authenticated
iframe player provides canvas JPEG download but no distinct snapshot endpoint.
Mainsail lists the camera row from native Moonraker, but no live preview was
observed in the inspected settings view. The camera server correctly rejects
unauthenticated standalone viewing. Reuse the original Helper Script's proven
frontend camera configuration; do not expose unauthenticated snapshots or
introduce a new transport.

## Option 05 trusted-session iframe authorization — 5 December 2026

Actual Fluidd and Mainsail camera previews load the owned iframe but do not
reach video: Mainsail displays “Waiting for native authorization…”, while
Fluidd's profile remains disabled with missing snapshot/aspect-ratio fields.
Both derived frontend bridges only hand off an access token/API key when
`server.connection.identify` contains one. A trusted-client browser connection
may have no such credential; the camera gateway correctly rejects a request
without native validation. The browser identify payload was not captured, so
this is the source-supported leading cause, not a fully isolated runtime
cause; iframe-origin/frame-match rejection also remains possible. This is an
integration incompatibility, not evidence that the native camera or go2rtc
source is defective.

Moonraker's oneshot alternative is single-use, five-second, issuing-IP-bound,
and URL-query based. Under current policy, using it would put credentials in a
URL and would not authenticate the gateway's separate local request. The
global API key must not be fetched or disclosed to the iframe. These oneshot
properties are official upstream documentation/source findings; target
Moonraker 1.0.5 behavior was not directly exercised. No compliant fix was
identified in the single bounded review; Option 05 remains blocked.
Do not disable authentication or implement a second camera transport.

## Windows limitations in read-only menu regression — 5 December 2026

The initial complete `test_stock_first_ui.py` run under Windows Python 3.15.2
had two existing terminal-color/TTY failures, one new redaction assertion
failure (fixed and then passed in focused tests), and one error because
`os.chown` is unavailable. The Moonraker audit's POSIX symlink rejection test
skipped on Windows but passed under Ubuntu WSL Python 3.14.4. The full UI file
was not rerun after the focused correction; do not report the whole file as
passing based on the focused cases.

## Owner-reported Mainsail upload failure — 8 December 2026

The owner reports that OrcaSlicer upload through Full Mainsail on port 4409
returned HTTP 404, while upload through the printer's default HTTP address
worked. This has not been independently reproduced or traced to the Mainsail
server, authentication bridge, native Moonraker, or client request path.
Full Fluidd upload through port 4408 remains unverified. Keep this as a
separate corrective assignment after Option 05 camera acceptance; do not alter
the camera work to address it.

## Option 05 4408 route source blocker — resolved offline, 8 December 2026

The earlier source blocker stating that no ownership, integrity, lifecycle, or
independent recovery existed for the Fluidd 4408 camera route is superseded by
the `0.3.22-dev`/recovery-v24 candidate. A root-only exact nginx route receipt
is carried by the Camera Support record; its core-owned helper journals atomic
updates, validates nginx, restores only the exact marked block, and is included
in independent recovery. Focused offline results are in `test-register.md`.

This resolves source readiness for the route only. No target nginx file or
runtime was inspected or modified. The installed 4408 server shape, real
`nginx -t`, browser credential handoff, Fluidd profile persistence, live video,
snapshots, reconnect, native-camera coexistence, and target resource use remain
unverified. Do not treat Option 05 as accepted.

## Option 05 live camera acceptance — 8 December 2026

In a hidden Codex browser, Mainsail v2.19.0 displayed the owned webcam entry,
but its preview stayed at “Waiting for native authorization…” and the snapshot
control remained disabled. Fluidd v1.38.1 accepted an enable/16:9 edit in its
camera dialog, but reopening the entry showed disabled/blank values; the
read-only `fluidd/webcams` Moonraker database value remained empty. The direct
UI result is verified, while the reason the profile did not persist is not
isolated.

Native `/access/user` returned `_TRUSTED_USER_`; the read-only users-list
summary found no non-trusted user. The owned frontend bridges pass camera
credentials only when their Moonraker WebSocket identify parameters contain a
bearer token or API key. The identify payload was not captured, so the exact
handoff failure remains unresolved. Do not bypass native authorization, trust
the gateway's local identity as browser proof, or put oneshot tokens in URLs.
The camera was not observed live in either frontend; snapshot, reconnection,
simultaneous access, native camera coexistence, and resource acceptance remain
pending. Option 05 is not accepted.

## Option 05 secure camera correction remains incomplete — 8 December 2026

The last target report did not observe advancing Fluidd or Mainsail camera
video, snapshots, reconnection, coexistence, or resource results. Current
offline changes add a fixed go2rtc route and native authorization checks, but
do not create the required 4408 route in the native nginx listener. The
feature registry, stock-integrity path, and independent recovery bundle also
do not yet own and restore that native configuration change. This is a source
readiness blocker, not evidence that the historical go2rtc transport failed.
Do not deploy until the exact native route has complete lifecycle and
independent recovery coverage.

## Option 05 core update blocked by expanded nginx integrity scope — 8 December 2026

The approved 0.3.22-dev update stopped before journal creation or publication.
The updater reported ambiguous interrupted-update recovery and preserved all
existing `.stock-first-update-*` directories. Source tracing shows that this
pre-publication resolver checks the installed and staged trees with the
incoming checker and refuses recovery when the current tree is invalid and
there is not exactly one valid backup. Separately, running that incoming
checker against the current approved schema-3 reference confirmed that its
new `/etc/nginx` root made the reference-to-ROM comparison fail. Do not remove
the staging directories, regenerate the approved reference, or bypass the
checker.

The correction in commit `9b78c9616289567bc0d373a500a71762084e98a0` retains
exact validation of the old reference scope, compares the newly covered nginx
entries to ROM, and admits only the two empty temporary directories when their
exact mode and ownership match the live nginx worker identity. A managed nginx
route remains separately accepted only through its registered receipt whose
original bytes match ROM. Focused WSL tests and GitHub Actions run 48175680266
passed. The corrected package has a new identity and requires separate owner
approval before printer deployment. The original approved package is blocked.

## Corrected Option 05 bundle rejected exact nginx group metadata — 9 December 2026

The owner-approved replacement bundle `c472a71b9e6f5ee11fdb7edd471dcebd711e751bcd639f8ec9fd9e249c631327`
passed its remote package digest check, but its incoming integrity preflight
stopped before the update transaction. It rejected the empty native path
`/etc/nginx/scgi_temp` because the checker required the directory's GID to
match the worker's effective GID. Direct read-only inspection showed both
allowlisted temp directories are exactly `uid 65534`, `gid 0`, mode `0700`,
empty, while the nginx worker is `uid/gid 65534:65534`. No update journal,
service operation, nginx change, or webcam change occurred. The bundle and
new staging directory are retained. The source now requires the live worker
UID and exact `gid 0` instead of equating the group to the worker's effective
GID; all other exact-path, mode, empty-directory, and no-symlink guards remain.
The focused source correction was published in commit
`f054324230073cd8666dfdcb9578e1c3a48c8b12`; GitHub Actions run 48261939996
passed on Python 3.9.25 and 3.15.2. The latest package is recorded in the
physical acceptance procedure. It has not been transferred or physically
approved. The prior staged c472 package must not be retried.

## Option 05 camera update stopped on exact webcam URL drift — 9 December 2026

The authorized f054324 core update completed as 0.3.22-dev with recovery v24;
Full Fluidd and Mainsail remained healthy. The subsequent camera repair failed
closed because the registered `Stock First Camera` row was saved as an `iframe`
to the same printer on port 4410 while Moonraker's single live row used the
paired stream/snapshot URLs on port 4409. The camera feature is disabled, the
row is preserved, and no go2rtc process or camera route is active. The original
native nginx digest is unchanged and `nginx -t` passes.

The failed exact row removal left its root-only `.stock-first-camera-webcam`
transaction journal in place. Do not delete it or proceed with ordinary feature
operations while it exists. The next core update must publish recovery v25,
preserving recovery v24; use the verified v25 independent entry point to resume
the journal after the package update.

The failure comes from a missing exact legacy variant in the owned-row migration
allowlist, not from Moonraker authorization or nginx. The fix adds only the
same-host 4409 iframe/snapshot pair as an allowed legacy representation, carries
the registered prior webcam record through a disabled-feature update, and tests
that 4408, foreign hosts, altered paths, and unrelated camera rows remain
rejected or untouched. Offline focused registry/lifecycle tests pass (18/18 and
37/37 under Ubuntu WSL root). Physical camera behavior remains unverified.

## Option 05 core update selected the installed recovery-store version — 9 December 2026

The authorized 0.3.23-dev/recovery-v25 update passed its incoming source and
stock-integrity gates, then stopped before publication with
`Installed recovery support differs from the retained bundle; advance the
recovery version before updating.` The installed 0.3.22-dev bootstrap used its
own `RECOVERY_STORE` constant (v24) while attempting to publish the incoming
recovery support. Its refusal protected the valid v24 bundle; the defect was
that the update path did not use the already-verified incoming bootstrap's
versioned recovery publisher.

The update transaction reported verified rollback. Direct read-only checks
confirmed core 0.3.22-dev, recovery v24, the approved reference, the pending
camera-webcam journal, and no core-update journal remained. No native service,
nginx route, webcam record, or camera process was changed by this failed
attempt. The exact source correction imports the checked incoming bootstrap
from the staged core and asks it to publish its own recovery version in a
separate retained directory. The old bundle is preserved; no checker or
integrity condition is bypassed. A focused WSL ext4 regression passed. The
replacement package must complete its transactional target update before the
pending camera journal can be resumed.

## Option 05 activation rollback masked the route failure — 9 December 2026

After the 0.3.24-dev/recovery-v26 update, the camera activation attempt reported
`Camera activation failed; the webcam record needs recovery: Only disabled
Camera Support may have no native webcam record`. Direct read-only inspection
found an active camera service, an exact pending removal journal, and no native
Moonraker webcam rows. The approved native nginx file remained unchanged.

Source review confirms the rollback-order defect: it asked Moonraker to remove
the owned webcam record while Camera Support was still registered active. That
correctly failed registry validation. The error hid the original failure from
camera-route activation. The rollback now stops the exact owned procd service
first, restores the registered route if applicable, and only then removes the
exact webcam row. Independent recovery validates the exact camera-removal
journal and stops the owned service before reconciling the row; its narrow
interrupted-procd path recognizes only the matching camera disable and
completes it to disabled. The corrected recovery/core package is not yet
installed, so this is not a target recovery result. The original route failure
remains unknown pending a corrected retry.
## Option 05 — live snapshot and stale Mainsail proxy (9 December 2026)

Target camera acceptance is still failing. go2rtc's allowed snapshot URL
returned 404 because its configuration omitted the required `mjpeg` module;
Fluidd's gateway consequently returned 503. Mainsail 4409 returned 404 because
its installed server was older than the current source and did not proxy the
camera snapshot/session routes. This is a confirmed target configuration and
installed-component mismatch, not evidence that native Moonraker is
incompatible. A focused source correction adds `mjpeg` and advances the core
payload to `0.3.26-dev`; a transactional core update followed by camera repair
and Mainsail update is required before retesting. No camera playback pass is
claimed.


The first 0.3.26-dev update attempt then stopped before publication because
the corrected go2rtc template is part of `RECOVERY_SUPPORT`, and recovery v27
is immutable. The installed v27 bundle was verified and left untouched. The
candidate advances the versioned recovery store to v28; no integrity or
ownership gate was bypassed, and no camera/Moonraker/native configuration
change occurred in the failed attempt.

### Correction to the generated-config finding — 9 December 2026

The earlier statement that the 0.3.26-dev correction enabled `mjpeg` in the
generated camera config was incomplete. It updated the template, but
`prepare_camera_files()` still emitted a hard-coded list without the module.
Camera Support repair consequently failed its supervised startup health check
and rolled back to disabled. The target config mismatch also explains the
snapshot 404. The generator is corrected in source and its focused Linux tests
pass; physical retry with core 0.3.27-dev/recovery v29 remains pending. Do not
claim camera acceptance before real frames and snapshots pass.

## Option 05 webcam signaling URL omitted `/api` — 9 December 2026

The physical camera record used `/go2rtc/webrtc?src=k2plus`. Official Mainsail
v2.19 relative go2rtc support expects `/go2rtc/api/webrtc?src=k2plus`, from
which the frontend derives `/go2rtc/api/ws?src=k2plus&media=video`. The owned
Fluidd/Mainsail routes permit `/go2rtc/api/ws`, not the malformed path implied
by the old record. In an isolated browser, Mainsail's camera editor stayed at
“connecting”; its snapshots still returned JPEGs through both 4408 and 4409.
This establishes a webcam URL defect but does not yet explain the separate
502 returned by a direct websocket-handshake probe to `/go2rtc/api/ws`. The
source now updates the canonical URL and migrates only the exact old camera
row when its ownership registry matches. Physical video acceptance remains
pending; do not broaden the camera route or authentication to mask the 502.

## Immutable recovery payload blocked URL-fix package — 9 December 2026

The first 0.3.28-dev package still named recovery store v29 even though its
`scripts/stock-first-feature-payload/camera-webcam-registry.py` component is in
the retained independent recovery bundle and changed with the corrected URL.
The production updater refused publication and verified the prior installation
recovery. No installed state changed. The source now advances the recovery store
to v30; v29 and older bundles must remain byte-identical.

## Official frontend WHEP POST was not routed — 10 December 2026

The current physical webcam row points to `/go2rtc/api/webrtc?src=k2plus`, but
the camera gateway only accepted its legacy custom-viewer `/webrtc` POST. The
Mainsail server also rejected `/go2rtc/api/webrtc` as an unsupported camera
path. Both go2rtc configuration generators also omitted `/api/webrtc` from the
restricted `api.allow_paths` list. Official go2rtc security guidance documents
an explicit allow-path list and includes `/api/webrtc` when WHEP signaling is
needed: https://go2rtc.org/ . These source gaps are consistent with the
isolated Mainsail webcam editor's `disconnected` state and no video frames;
snapshot HTTP 200 does not validate WebRTC signaling. A focused correction now
adds only the fixed WHEP path with native-origin and native trusted-client/
session/auth checks, bounded SDP forwarding, and no retry. Offline tests pass,
but the correction has not yet been deployed; actual signaling, video, and
target authorization remain unverified. Keep Option 05 incomplete until live
frames are observed in both frontends.

## Master Assignment 02 core-update timing exceeded — 11 December 2026

In the authorized single update attempt, the incoming core's live stock
integrity check took 255.868 seconds, exceeding the 120-second core-update
maximum before the confirmation prompt. The owner-facing update was declined
at that prompt; publication had not started, no transaction journal was
created, and no installed files or services were changed. The target remained
at the previously read-only verified core 0.3.31-dev/recovery v33 state. This
confirmed a target performance failure, not evidence that native stock
integrity failed. An offline source correction now walks directories using
descriptor-relative, no-follow access and checks file identity before and
after hashing; six focused synthetic checker tests pass. The measured target
scan has not been repeated, so the 120-second limit is still unmet/unverified.
The earlier 0.3.32-dev/v34 package digest predates this correction and is
superseded; do not deploy it as containing the fix. Current source candidate is
0.3.33-dev/recovery v35. The owner has since lifted the freeze and authorized a
corrected candidate attempt under Master Assignment 02. Target measurements
remain outstanding pending publication, package verification, and fresh
preflight.
# Master Assignment 02 — slow live stock check

On 11 December 2026 the authorized 0.3.33-dev/v35 update attempt measured
255.010 seconds for live stock integrity and was declined before any transaction
journal or publication. A separate instrumented read-only checker passed in
239.352 seconds. The target's native root inventory walks were individually
measured at about 7.3 seconds total. Source review showed that the subsequent
registered-procd/Fluidd presentation validation rehashed the complete ROM and
working Stock Reference Library and repeated Fluidd tree hashing. The precise
time inside each nested operation was not measured, so this is a source-traced
cause supported by the phase timings, not a separately timed subphase result.

The corrective candidate separates reference manifest identity from full
reference content verification. Routine core-update checks use the operation
scope while preserving live native inventory and relevant Fluidd tree checks;
explicit comprehensive checks and recovery retain full content verification.
Focused offline tests pass, but target timing and deployment remain pending.
The earlier attempt caused no filesystem transaction and changed no installed
files or services.

## Master Assignment 02 — incoming checker/helper version mismatch — 11 December 2026

The first corrected physical update attempt used source commit
`cae1fad2ff7053ba8b28449ce2e1292a18d16ccb`. It safely stopped before journal
creation because the operation-scoped incoming integrity checker imported
`stock-first-reference.py` from the still-installed core 0.3.31-dev. That older
module does not define `validate_reference_manifest()`, which the new checker
requires for its scoped Fluidd reference validation. The exact incoming checker
reproduced this error in a read-only target invocation. Separately, the
retained independent recovery v33 completed its comprehensive stock audit
successfully in 252 seconds, so the scoped failure was a code-version pairing
defect, not evidence of a stock difference.

The failed update took 311 seconds through the error, including a 16.054-second
scoped checker phase; it exceeded the operation maximum and did not publish.
The prior installed core, ownership registry, services, and native files stayed
unchanged; no transaction journal or updater process remained. A focused source
correction now loads the reference helper adjacent to the checker, ensuring
incoming checker/helper versions stay paired. This change is not yet published
or deployed. Do not retry before CI, exact package verification, and fresh
read-only preflight pass.



## Master Assignment 02 — v44 update exceeded maximum — 11 December 2026

Core 0.3.42-dev / recovery v44 installed consistently but its measured core
update total was 134.508 seconds, exceeding the 120-second maximum. The phase
record is in `test-register.md`. Source comparison confirms that v44 changed
the active service helper, so the declared impact map stopped Fluidd and its
normal route recovery/republication ran. Camera and Mainsail were not restarted.
This was an avoidable runtime-impact cost, not a failed/rolled-back filesystem
transaction. The next 0.3.43-dev / recovery-v45 candidate changes only core/
recovery version metadata; target performance remains pending.

The earlier exact unregistered `.pyc` artifact is absent from the current
managed tree, and the current target-wide managed-tree scan found no bytecode.
Current launchers/import paths set Python bytecode suppression. Available
evidence does not establish how the old artifact was created; do not claim a
specific root cause or quarantine a different path.


## Master Assignment 02 — remaining bytecode and performance limits (12 December 2026)

The earlier reported unregistered `scripts/stock-first-feature-service.pyc`
was not present after the 0.3.43-dev/v45 update; the managed tree contained no
`.pyc`, and current launch/import paths suppress bytecode generation. Its
historical provenance remains UNKNOWN. No new or unrelated artifact was
quarantined. The v45 core update passed the 120-second maximum (91.814 seconds,
approximately 93.002 seconds through the menu prompt) but missed the 30-second
preferred target. Other feature lifecycle and first-install target timings are
still unmeasured, not failures or passes.
# Master Assignment 04 — OrcaSlicer upload 404 remains client-specific

The user's reported OrcaSlicer upload HTTP 404 through Mainsail 4409 was not
reproduced through the standard Moonraker upload endpoint. Existing authorized
uploads through the standard API on 4408 and 4409 returned HTTP 201; a new
offline Mainsail proxy test confirms the multipart request reaches native
Moonraker once and its response is passed through unchanged. No Mainsail
production-code defect is demonstrated. An official OrcaSlicer K2 issue
reports that version 2.4.2's Creality K2 preset forces `host_type=crealityprint`
and then calls endpoints absent from local Moonraker, producing 404s. This is
a strong matching external explanation, but not confirmed for the owner's
local Orca version or selected profile. See unresolved questions and the
official issue: https://github.com/OrcaSlicer/OrcaSlicer/issues/15065.

The historical 101.537-second Mainsail update remains a performance FAIL.
It was not repeated solely to collect a new measurement. The current MA04
core update took 116.014 seconds through the menu, under the 120-second
maximum but above the 30-second preferred goal.

## Master Assignment 04 — installed Orca profile uses Creality API mode (12 December 2026)

The client-specific 4409 404 is now attributable from local read-only evidence.
The Orca printer setting for the Mainsail connection has
`printer_agent_id=crealityprint`; its retained log shows Creality-specific
`/upload/...` and server-info calls receiving 404. Mainsail's port 4409
transparently proxies Moonraker endpoints, including `/server/files/upload`,
and must not impersonate Creality Print or fabricate unsupported success
responses. Earlier uploads via the standard Moonraker API succeeded on 4408
and 4409. Therefore the confirmed failure is the configured client protocol
against the selected endpoint, not a demonstrated Mainsail upload-proxy defect.

No owner Orca settings were modified and no desktop UI was opened. Resolution
requires the user to select a Moonraker/Klipper agent in Orca for this
connection, if supported by build `02.00.00.31`, and then perform a harmless
upload-only retest. Exact host-mode availability and a fresh Orca upload remain
**PENDING**. Upstream issue [OrcaSlicer #15065](https://github.com/OrcaSlicer/OrcaSlicer/issues/15065)
describes the same Creality-K2 `crealityprint` versus local Moonraker API
mismatch for a different Orca version (2.4.2); it corroborates the API-mode
interpretation but does not establish this installed build's UI behavior.

## Master Assignment 05 — CFS dialog absent and API/UI host mismatch (13 December 2026)

The owner confirms Orca did not show a CFS filament selection dialog before
upload. Earlier local profile/log review found the 4409 entry using
`printer_agent_id=crealityprint` while Creality-specific requests received
404 through Mainsail. This matches the upstream failure pattern where a
frontend port is used as the Creality API host: `/info` receives dashboard
HTML or 404, CFS/model detection fails, and Creality CFS handling cannot run.
The current local Orca machine profile is Moonraker mode with a bare printer
address, no explicit Moonraker port, and the dashboard URL separately set to
4409. Its application log says the Moonraker agent's server-info request
returned 404 but omits the URL/path/body. Official Orca source constructs
`/server/info` against that host; a live read-only request to native port 80
`/server/info` returns HTTP 404 HTML, while the same endpoint succeeds on
7125/4408/4409. The 404 is therefore explained by Moonraker mode targeting
the bare host's port 80, which is the native Creality API listener. Do not
change native routes or add Creality API emulation. The exact client request
was not captured, so retain that evidence qualifier.

Upstream Orca v2.5.3's Moonraker agent supports querying the Moonraker `box`
object for a CFS tray inventory. This does not by itself prove the required
native Creality mapping dialog or start preparation: its generic print flow
uses the Moonraker upload and `SDCARD_PRINT_FILE` path, while the Creality host
source prepares native `colorMatch`/`multiColorPrint` or `opGcodeFile` messages.
Do not conflate inventory detection with complete CFS print-workflow parity.

The owner-reported pre-upload dialog failure is a separate open compatibility
failure. Official v2.5.1 source supports Creality native mapping in its
Creality agent; Moonraker `box` data synchronization alone is not evidence that
the same mapping is transmitted under the Moonraker agent. The installed
Orca build `02.00.00.31` is not mapped to an upstream release, and actual
behavior remains unverified.

The upstream Creality Print dialog/mapping workflow is available only when the
Creality host path is actually selected and its native `/info` model probe and
`boxsInfo` query succeed. The owner-reported missing dialog is consistent with
using the Moonraker agent or sending Creality `/info` to a frontend port; its
exact active agent/profile during that event is not recorded. Do not equate
standard Moonraker connection or CFS slot inventory synchronization with this
dialog and native mapping workflow.

## MA05 — native virtual-SD lookup error escalates to shutdown (13 December 2026)

The supplied Klippy log confirms that `SDCARD_PRINT_FILE` could not find the
requested G-code name in the active virtual-SD file index. The deployed native
error path then dereferenced `self.current_file.name` while `current_file` was
`None`, raising `AttributeError` and transitioning Klipper to shutdown. This
is a confirmed unsafe failure path separate from why the file was missing.
Moonraker returned HTTP 201 for the initial upload, but logs do not retain its
multipart root/path, file-list state, or publication timing. A second upload
was metadata-processed under the configured gcodes path only after Klipper
had shut down; this cannot prove the first upload used that path or was visible
to Klipper. Do not alter native Klipper in this assignment or reproduce the
failure with a print-start command.

## MA05 — slot-1 CFS retraction and auto-load failure repeated after full reboot (13 December 2026)

The owner reports the same slot-1 white-filament pull-out during CFS startup
after a complete printer reboot, and now reports that inserting filament to
its normal limit does not trigger automatic loading. Slots 2–4 reportedly
tested correctly. Current read-only target state remains CFS-connected, but
the native Moonraker `box` and filament-state projections do not expose usable
slot-presence transitions or per-slot feeder-motor health. The general
Klipper toolhead filament sensor is unrelated to slot-specific CFS detection.
Klippy repeatedly logs the native label `RETRUDE_ERR2[0x14]`, whose exact K2
meaning is not established by the available source. Treat this as a repeated
native-reported CFS state, not a root-cause diagnosis.

The targeted CFS configuration files match their ROM counterparts; the known
`printer.cfg` difference remains outside this targeted check. No Helper Script
direct CFS actuation path was found in the reviewed runtime source, but this
does not rule out indirect influence. Do not test by loading/retracting,
clearing errors, restarting services, or resetting CFS state. Cause remains
unresolved among slot sensor, feeder/connection, firmware/device state,
persistent state, and indirect integration influence.

### MA05 — slot-1 CFS fault semantics and triage (13 December 2026)

The owner reports repeated slot-1 retraction after full reboot and no automatic
take-up when filament is inserted, while slots 2–4 reportedly work. Static
strings from the installed 1.1.8.0 `box_wrapper` establish that `RETRUDE_ERR2`
is in the native retract-state vocabulary; its error entries key865 and key849
say “retrude error, failed to exit connections.” Creality's public FR2865 entry
describes filament failing to exit the extruder. The direct mapping from this
logged instance to either message key/FR2865 and the bracketed argument's
meaning remain unproven. Do not label it an inlet-sensor or feeder-motor fault.

The closest specific symptom match found is the Creality regional distributor's
TL4856 article: filament present at the inlet but no automatic take-up and an
empty-slot indication is attributed there to a worn or jammed independent
inlet sensor. The owner has not supplied the matching current 1A LED/display
indication. The article's confirmation step moves filament/tube and its repair
step disassembles the module; those actions remain excluded. This is a
prioritized support lead, not a confirmed fault.

### MA05 update — slot input reports correctly, automatic feed remains failed (13 December 2026)

The owner now reports that removing slot-1 filament turns off its CFS
indicator and touchscreen presence state, while reinsertion turns both back
on. The feeder motor is completely silent on reinsertion. This supersedes the
earlier missing-observation note for slot-presence reporting and makes a
completely failed inlet presence input less likely. It does not verify the hub
sensor or activation/drive path. Creality's K2-series instructions expect
automatic loading on insertion; the owner-observed result is a functional
failure. `RETRUDE_ERR2[0x14]` may be relevant, but no available K2-specific
evidence proves it is a sticky lockout or that it suppresses preloading. Do not
recommend inlet-module replacement, reset, retry, error clearing, or another
CFS movement without model-specific evidence and separate approval.

### P0 update — all four CFS slots reportedly fail to load (13 December 2026)

The owner now reports that all four slots fail to load. The earlier confirmed
slot-1 presence/status transition does not establish that slots 2–4 sensors,
the common hub/outlet, shared bus/controller, or downstream path are healthy.
Read-only comparison found no mismatch in the inspected native CFS-related
payloads against ROM, but the CFS controller's flashed firmware and opaque
persistent/runtime state remain unverified. The current native log associates
two `RETRUDE_ERR2[0x14]` records with `key849` and 1A; this is not evidence that
the condition is global or inhibits feeding. The all-slot failure's cause is
unresolved; do not clear/reset state, disconnect components, restart, reboot,
or actuate CFS. Request a firmware-specific non-actuating Creality diagnosis.
# MA05 P0 — four-slot CFS load failure remains unresolved (13 December 2026)

The owner reports that no CFS slot currently loads. Earlier physical evidence
establishes slot-1 presence indication changes correctly while the feeder was
silent; it does not establish hub sensing, feeder drive/feedback, or controller
health. Targeted read-only comparison found no semantic active-configuration
difference from the approved working snapshot, but the saved material-box
address table is CFS-relevant and its origin before retained backups is
unknown. The observed native version-like status is not a verified flashed
firmware identity. No causal link to Helper Script, OrcaSlicer, or a native
hardware fault is established. Do not reset, clear errors, restore old config,
restart services, reboot, or actuate CFS absent a specific approved procedure.

## Controlled Camera Support disable did not remain disabled (13 December 2026)

During the owner-authorized isolation attempt, the menu reported Camera Support
disable at 18.044 s, then emitted a procd start and an enable/readiness sequence
ending with safe cancellation. A fresh read-only check showed Camera Support,
Mainsail, and Fluidd active, all checked transaction journals absent, and
native/frontend HTTP routes still returning 200. The precise trigger is
unknown. No further disable was attempted. This is a Helper Script lifecycle
failure requiring focused review before retry; it is not evidence that the CFS
fault recovered or that native functionality was lost.


# MA05 — Camera Support disable timeout and rollback (13 December 2026)

The first controlled isolation attempt failed its 15-second disable limit
(owner/session transcript: 18.044 s). An interrupt while native camera-route
restoration was pending entered the lifecycle's explicit rollback, which
reactivated the previously active camera service; the top-level handler then
reported safe cancellation. The owner-facing transcript does not identify the
exact interrupt instant, so that detail remains unverified. Type-ahead on the
SSH terminal could leave a stale line for a later prompt, but source review
does not support it as the cause of the start/enable rollback.

The corrected offline path has 5-second procd stop timeout and journal recovery,
scoped post-verification, no comprehensive stock scan in routine route disable,
deferred Ctrl+C after confirmation, fresh-input confirmation, and operation
boundary type-ahead discard. Focused and complete offline suites pass. The
physical ≤15-second result and successful isolation remain unverified; the
deployment authorization was granted, but the normal updater stopped at a
separate configuration-integrity precondition. This correction does not
establish CFS recovery.

## MA05 — corrected core deployment stopped by user G-code in config root

The authorized Core 0.3.54-dev update candidate passed local/target package
identity, component digest, and syntax verification. The normal updater stopped
before user confirmation or any publication because the active config-root
snapshot rejected an extra G-code entry as `Unknown configuration addition`.
The same file content exists under the printer's G-code root. This is user data,
not an approved native configuration file; preserve both copies. Do not weaken
the checker, update the baseline, or move/delete the file without owner approval.
The installation, recovery version, registry, services, and add-on states were
unchanged; no transaction journal was left. Controlled isolation remains
blocked until the owner decides how to handle the misplaced duplicate.

## MA05 — misplaced configuration-root G-code precondition (13 December 2026)

The prior updater rejection `Unknown configuration addition` was caused by an unrelated user G-code file present in the active configuration root, alongside a byte-identical copy in the G-code root. Following explicit owner authorization, only the configuration-root duplicate was quarantined; the legitimate G-code copy and the integrity guard/reference were left untouched. The one authorized updater preflight then passed and stopped at confirmation without publishing. This clears that specific precondition only. The system-wide native CFS loading failure remains P0/open and causation is unresolved.

## MA05 — corrected-core update blocked by recovery-v57 content mismatch (14 December 2026)

**Correction:** the previously stated 14/17 mismatch count is superseded. The
comparison used raw archive names instead of `SOURCE_COMPONENTS`' destination
mapping. Correct mapping finds 3/17 differences: the bootstrap, terminal UI,
and feature-service helper. The installed support matches the retained v57
bundle; the update safely stopped before publication. These reviewed recovery
changes are being packaged as Core 0.3.55-dev / recovery v58, leaving v57
untouched. The prior successful updater preflight missed this mismatch because
it validated the incoming archive digest and performed live target checks but
did not compare mapped recovery-support content to the retained bundle until
the publication stage. The new offline package-consistency check performs that
comparison before live integrity work. A follow-up source review also found
that the new gate initially passed the incoming store label as the installed
one; the gate now reads the verified installed bootstrap's literal version.
Focused and consolidated local tests pass (518 passed, 8 Node-dependent skips
under WSL Python 3.14.4). Exact package identity and required
Python 3.9.25/3.15.2 CI must pass before a new physical deployment request.
Native CFS and add-on isolation remain P0/open.


# MA05 — recovery version collision safely rejected (14 December 2026)

The previous updater attempt rejected Core `0.3.54-dev` while it still declared
recovery v57, because 3 of 17 mapped support files had changed. The earlier
14/17 count was incorrect: it compared archive paths without the installer's
source-to-destination mapping. The old preflight did not compare the mapped
candidate payload against retained recovery content early enough. The published
correction advances to Core `0.3.55-dev` / v58 and performs package consistency
validation before live integrity work. CI passed on both supported Python
versions. No physical installation has occurred; the candidate awaits owner
approval, and native CFS failure remains unresolved.

# MA05 — v58 core update blocked by Fluidd route drift (14 December 2026)

The one owner-authorized physical update attempt failed during publication with
`The verified Full Fluidd route changed while stopping its supervisor` and
journaled recovery returned the prior Core 0.3.54-dev / recovery v57. Source
review confirms the owned procd stop hook intentionally restores native Fluidd,
so the exact bind-mount predicate became false after a successful stop. The
updater raised before its existing verified transaction route preparation.
This was expected route lifecycle behavior caught at the wrong stage, not
unowned drift or a mount-parser false positive. A focused source correction
re-establishes the registered Full Fluidd route under a validated core-update
journal and performs mount plus HTTP 4408 checks before continuing; unexpected
states still fail closed. No physical retry is authorized or performed.

The logged 306.355 seconds is the updater function elapsed from entry, including
package/preflight and confirmation time, rather than a rollback-only duration
or elapsed time through menu return. Retained event timestamps and the 18.672 s
service-stop timing show that recovery spent most of its remaining time in the
full incoming-checker verification of the unchanged prior installation, then
journal completion and service restart/verification. Per-subphase recovery
timings and owner confirmation waiting time were not captured separately. No
shutdown delay or recovery integrity check was reduced.

The published v58 package from commit `6b55212397f6e4a74e231f6fd046806399c8c5ae`
is superseded for deployment: it predates the route-ordering correction. A new
Core `0.3.55-dev` / v58 ZIP was prepared from commit
`3a3274ba847c1ae69dc227de8e2cec7c2e9369c3`; use only SHA-256
`23b23c8ad187cae971b71896042a27e3e81f45dd9e3abe9556780df8295f6c56` and
component digest
`700bde770193eb83813507d5c0b7d7f324b9b07b18c68aa14bffc4715db42220` if the
owner separately authorizes a new attempt. The earlier physical attempt rolled
back to v57 and did not retain v58. The prepared package passed the existing
offline v57-to-v58 fixture; no transfer or target update occurred during this
preparation.

The subsequent owner-authorized attempt transferred the corrected `.55-dev` /
v58 package, but the normal updater rejected it before confirmation or
publication. A read-only check found an already retained schema-2 v58 bundle
for core `.55-dev`; only its `bin/stock-first-bootstrap.py` support digest
conflicts with the incoming route correction. Preserve the prior v58 bundle.
Do not overwrite it or bypass the collision guard. The updater left installed
`.54-dev` / v57 unchanged and no transaction journal remained. Establish a safe
sequential migration before preparing or attempting another package.

# MA05 — recovery-v58 collision resolution path (14 December 2026)

The v58 collision is not safe to resolve by replacing the retained bundle.
Read-only inspection shows installed v57 plus retained v58 for the same
approved identity/build. The former strict updater required a candidate exactly
one version above installed v57, so v59 was not supported despite a valid
retained v58. A narrow source correction now permits only the v57-to-v59 case
when v58 is present and passes the existing full verification, version-bound
metadata checks, and approved-reference equality check. Missing, invalid,
wrong-identity, or reference-drifted v58 still fails closed. The focused bridge
and refusal tests pass, and the published correction passed CI. The exact v59
package was subsequently installed under one owner authorization; preserve both
v57 and v58. The installation completed and essential checks passed, but the
measured 129.979-second updater duration and 135.602-second return-to-menu
duration exceed the 120-second maximum. Historical v45/v57 updates were faster;
current scoped stock checks took less time than v57 and are not the observed
regression contributor. Source inspection found that the core-update stop path
preserves the route in the bootstrap, but the registered Fluidd procd
`service_stopped()` callback still requests unconditional route restoration;
route preparation runs again afterward. This is the smallest confirmed
redundant lifecycle path. The current installed callback runs before incoming
core code is published, so a core-only source fix will not remove the first
stop-hook cost; a safe migration of the exact owned procd resource is still
unimplemented. Preserve route guards and normal disable/removal behavior. No
performance correction has been deployed; do not repeat a physical update until
the correction and deployment order have been reviewed.

## MA05 P0 — Camera Support cannot be disabled in current installed state (14 December 2026)

The authorized normal-menu Option 05 disable failed because the exact owned Camera Support process remained after the registered procd stop hook returned. The operation guard rejected the transition and the prior active registry state was restored. The complete operation took 60.583 s through the ready menu, exceeding the 15 s limit. No feature resources were intentionally removed; checked transaction journals were absent afterward. The cause of the process surviving `procd stop` is not established by this attempt. Do not retry or continue with Mainsail/Fluidd isolation until the lifecycle blocker has been reviewed and a new procedure authorized. Do not stop or signal camera processes manually.

**Disposition:** the owner subsequently suspended Camera Support shutdown work and add-on isolation for the P0 native CFS investigation. Keep all three add-ons installed and active. This is a separate deferred lifecycle defect; no evidence currently links it causally to CFS loading failure.
## Performance acceptance remains open - 16 December 2026

The installed v62 camera enable/disable and standalone startup exceeded their
limits. The v63 source correction reduces repeated registry and route checks;
physical durations remain unverified. Core time is still dominated in the
retained trace by mandatory stock checks. No target performance pass is claimed.
## Controller timing banner - 18 December 2026

The v70 controller checked mixed-case success text while the terminal emitted
`UPDATE SUCCESSFUL`. It could raise before reporting the full elapsed time.
The offline observer now recognizes the actual banner and measures through the
subsequent ready prompt. It records elapsed time on failure without inventing a
ready time. The historical v70 result remains incomplete and was not rerun.

## Timelapse native activation gate — 18 December 2026

The known native CFS interface does not expose a verified operation-idle
predicate. The existing recovery safety gate returns unknown, so timelapse
activation and recovery requiring that gate fail closed. No target activation
or frontend acceptance is claimed. Do not substitute connectivity or slot
presence for CFS idle evidence.

The [native review](../option12-native-compatibility-review.md) also found that
the v71 expected configuration and `server.py` are absent, while the running
native configuration differs in location. The native startup does not establish
the required bytecode policy. The candidate must not be activated on this layout.


## v85 core timing — 19 December 2026

The guarded update passed functionally but exceeded the 30 s limit at
95.992 s including local preparation, excluding transfer. Native route and
presentation verification took 10.234 s before and 2.477 s after publication.
The trace does not establish a finer cause. The v86 offline correction
addresses repeated core verification; physical improvement remains unknown.


## v87 menu and performance correction

The initial menu could remain at PENDING after background observations
finished. The offline source now refreshes the prompt automatically. The
84.084 s physical result still fails the 30 s limit; no replacement has been
timed. [Evidence](../v87-critical-path-correction.md).

## Modular migration boundary — 19 December 2026

The v88 candidate is uninstalled. Existing frontend and camera upstream pins
remain enforced by shared compatibility checks. A future upstream pin change
requires explicit compatibility work. Do not treat release discovery or offline
fixtures as target acceptance.

## v89 update time

The [published v89 update](../v89-installation.md) took 99.285 s excluding
transfer, exceeding the 30 s limit. The v90 source correction has not yet been
measured on the printer.
## Superseded routine publication path

The v95 migration took 132.205 s against the 30 s maximum. The v96 candidate
replaces routine publication with direct Git execution. Its target timing is
unmeasured. The historical v95 result remains valid for that migration.
## Core 0.3.95-dev — update timing

The observed 51.075 s update failed the 30 s limit. Its 42.377 s
confirmation-to-ready segment lacks inner phase timings. The v96 candidate
adds bounded timings; no physical improvement has been measured.

## Core 0.3.96-dev — update timing

The v95 updater took 35.107 s through the ready menu excluding confirmation
waits, exceeding 30 s. It did not emit v96's new phase timings. The precise
remaining bottleneck is unknown. [Update record](../v96-direct-git-update.md).

## Core 0.3.96-dev — performance remains unaccepted

The observed v95-to-v96 operation took 35.107 s against 30 s. The v95 updater
did not emit the new phase timings. The v97 source removes duplicate core
manifest retrieval and defers site initialization at relaunch, with no measured
printer saving. [Correction](../v97-final-performance.md).

## Withdrawn v97 candidate

The fast menu could skip deferred site initialization when a bootstrap module
was supplied. The v98 source restores initialization at operation dispatch.
The v97 tag remains pinned and its release is a draft.

## Core 0.3.98-dev — installed performance

The v96 updater took 36.205 s through the ready menu excluding waits, above
30 s. Live native checks took 6.963 s before and 4.855 s after publication;
release verification took 8.283 s. Menu relaunch took 1.412 s against 1 s.
[Phase evidence](../v98-direct-git-update.md). These are measurements of the
v96 update path, and the v98 updater remains unmeasured.

## Core 0.3.99-dev — performance not yet accepted

The last observed v96-driven update took 36.205 s against 30 s, and menu
relaunch took 1.412 s against 1 s. The new updater has not been measured on the
printer. No physical repeat is authorized. [Evidence](../v98-direct-git-update.md).

## Core 0.3.99-dev — measured acceptance failure

The v98-driven update took 34.465 s excluding confirmation waits, above 30 s.
Standalone startup took 3.306 s, above 1 s. The update was functional and native
protection passed. Keep the installation; no repeat or speculative candidate was
authorized. [Evidence](../v99-direct-git-update.md).

## v1.0.0 accepted timing deviations

The observed v98-to-v99 update took 34.465 s excluding confirmation waits
and 36.698 s externally. Standalone startup took 3.306 s, with 0.872 s
internal. The 30 s and 1 s limits were exceeded. The owner accepted these
specific deviations for v1.0.0; the original measurements remain failures
against those limits. No further performance cycle is requested.

## Interface finalization — offline review

The earlier v1.0.0 draft contains the previous interface and is superseded for review. The draft remains disabled; the revised interface has no physical acceptance evidence.

## Complete Uninstall journal amplification

The observed v99 uninstall rewrote the full schema-2 journal twice per owned
file. With 4,289 entries and a 2.23 MB journal, this would write roughly 19 GB
of journal data. The operation was stopped at a durable cursor. The scoped
resume tool batches journal checkpoints while retaining exact ownership,
native and stock checks and the independent recovery bundle. Its synthetic
interruption and rejection checks passed. Physical completion remains pending.

## Fresh reinstall across recovery versions

After a verified uninstall, v105 stopped before publishing because its fresh
bootstrap required a v98 bundle even though the approved reference remained in
v96. The v106 correction verifies the retained older bundle and copies its
approved reference byte-for-byte, while publishing recovery v99 separately.
Newer or ambiguous retained versions fail closed.

## v107 source corrections awaiting physical acceptance

The v106 calibration registration required an absent native RESPOND command.
The new source uses the native macro response action. The advanced macro guard
now uses supported read-only requests. The restore initializer selects the
pinned matching fallback before a fast-forward to the published feature.
These corrections have not established physical acceptance. See the
[v107 register](../v107-remaining-acceptance.md).

## Restore review without a native respond section

The v107 physical restore review stopped before writing native configuration.
The selected 1.1.0 feature expected a `[respond]` section that is absent on the
observed printer. Feature 1.1.1 handles the absent section for comparison and
refuses to create one. The focused offline check and one private physical comparison
passed. Native application remains pending exact approval. See the [v107 register](../v107-remaining-acceptance.md).
## Calibration prompt cancellation

The v2 cancel prompt could leave a token valid until expiry. The v3 source
revokes it immediately; the corrected registration remains physically pending.
