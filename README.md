## Current development installation

Core 0.3.107-dev / Recovery v99 is installed on the development printer.
Input Shapers 2.2.0, Advanced Macros 1.1.0 and Config Restore 1.1.1 are selected.
The private restore comparison passed without a native write. Native changes and
physical calibration remain separately authorized. See the [v107 register](docs/v107-remaining-acceptance.md).

## Previous physical acceptance

Core 0.3.106-dev / Recovery v99 is installed with the direct Git checkout.
Fluidd and Mainsail are active; scoped native readiness passed. Complete
acceptance remains open. See the [23-option register](docs/v106-physical-acceptance.md)
for timings, failed reviews and owner actions. Public installation remains disabled.

# Creality K2 Plus Helper Script — Stock First development

Core 0.3.108-dev / Recovery v99 is installed on the development printer.
Camera streams and snapshots passed scoped checks in both frontends.
Calibration and advanced macros are registered but await a safe Klipper
reload. Timelapse is enabled; recording and export await a normal print.
See the [current acceptance register](docs/v109-physical-acceptance.md).
Public installation remains disabled.

## Physical-acceptance candidate

Core 0.3.104-dev / Recovery v97 adds shared, phase-based operation progress.
It retains the frozen 23-option feature set and direct Git updates. The progress
bar reaches 100% after the operation returns successfully. [Acceptance register](docs/v104-physical-acceptance.md)
tracks the partial physical run and remaining gates. Mainsail disable succeeded;
standalone Timelapse disable timed out. Native route restoration needs exact
owner approval. Public installation remains disabled.

## Consolidated feature-freeze candidate

Core 0.3.103-dev / Recovery v96 retains direct Git updates and the 23-option
interface. The owner-reported installed baseline remains 0.3.99-dev / v96.
The [feature freeze](docs/final-feature-freeze.md), [menu preview](docs/final-feature-interface-preview.html),
[advanced macros](docs/advanced-klipper-macros.md) and [native restoration guide](docs/native-restoration.md)
describe the offline implementation and its remaining physical acceptance gates.
The public installer remains disabled. No printer operation was performed for
this candidate. Earlier sections below retain their historical numbering.

## Stock First and advanced macros

Stock First protects native functionality. Necessary, narrowly scoped native
changes can be considered with documented compatibility, ownership, backup,
recovery and exact physical approval. Safety holds remain active.
The [advanced macro review](docs/advanced-klipper-macros-review.md) proposes
resonance graphs and conditional bed mesh comparison for owner approval.
No additional macros or printer changes are installed by this review.

## A Better Input Calibration — offline candidate

Core 0.3.102-dev / Recovery v96 adds the Option 06 coordinator, scoped
persistence and recovery. The [calibration design](docs/input-calibration-design.md)
explains installation and separate physical authorization. Home-Z remains held.
The candidate is not installed and the public installer remains disabled.

## Final functional review — offline

The source-only 0.3.101-dev / Recovery v96 review retains the 22-option menu.
Option 06, **A Better Input Calibration**, has an offline scoped-save coordinator.
Physical motion remains held pending separate safety resolution and approval. The separate
HelixScreen desktop installer is usable on its documented Linux scope; native
screen integration remains locked. Public installation stays disabled.

See the [functional review](docs/final-functional-review.md),
[calibration design](docs/input-calibration-design.md),
[installed-source review](docs/installed-input-calibration-review.md),
[interface previews](docs/calibration-interface-preview.html),
[physical acceptance register](docs/final-physical-acceptance.md) and
[Advanced Klipper Macros assessment](docs/advanced-macro-assessment.md).
The installed printer baseline remains 0.3.99-dev / v96.

## Interface review — offline only

Core 0.3.100-dev retains Recovery v96 and introduces the approved 22-option
visible menu. See the [colored terminal previews](docs/interface-preview.html),
[dispatch mapping](docs/interface-finalization.md) and
[physical acceptance register](docs/final-physical-acceptance.md).
The earlier v1.0.0 draft contains the previous interface. Public installation
remains disabled until owner review and separate acceptance.

## v1.0.0 — staged for release approval

The owner accepted the measured v99 performance deviations. The release
retains Core 0.3.99-dev / Recovery v96 and direct Git updates. The public
installer remains disabled pending final approval. See the
[release record, proposed installation command and limitations](docs/v1.0.0-release.md).

## Core 0.3.99-dev — installed

Core 0.3.99-dev / Recovery v96 is installed on the development printer. The
guarded native checks passed and no transaction remains. The v98 updater took
**34.465 s** excluding confirmation waits, above 30 s. External selection to
ready took 36.698 s. Standalone launch to prompt took 3.306 s, above 1 s.
[Update record](docs/v99-direct-git-update.md). Public installation remains
disabled. The v99 updater itself remains unmeasured.

## Core 0.3.98-dev — installed

Core 0.3.98-dev / Recovery v96 is installed on the development printer.
The guarded native checks passed. The update took **36.205 s** through the
ready menu excluding confirmation waits, above the 30 s limit. Menu relaunch
took 1.412 s, above the 1 s limit. The v96 updater performed the transaction;
the v98 updater remains unmeasured.
[Update record](docs/v98-direct-git-update.md). Public installation remains disabled.

## Core 0.3.96-dev — installed

Core 0.3.96-dev / Recovery v96 is installed. The guarded native boundary passed
and native services were ready. The update took **35.107 s** through the ready
menu excluding confirmation waits, exceeding the 30 s limit. The v95 updater
ran the transaction; v96 phase timings remain unmeasured.
[Update record](docs/v96-direct-git-update.md). Public installation remains disabled.

## Core 0.3.96-dev — release status

The installed revision reuses the verified approved reference for firmware
identity and adds bounded update phase timings. The v95 updater performed the
installation, so the new timing and reference changes remain physically
unmeasured. [Release status](docs/final-release-proposal.md).

## Core 0.3.95-dev — direct Git update

Core 0.3.95-dev / Recovery v96 is installed on the development printer. The
approved revision and component digest matched, the guarded native boundary
passed, and Klipper and Moonraker were ready. The update took **51.075 s**
through the ready menu, exceeding the **30 s** maximum.
[Update record](docs/v95-direct-git-update.md). Public installation remains disabled.

## Core 0.3.95-dev — direct Git candidate

The installed baseline remains Core 0.3.94-dev / Recovery v96. The offline
[0.3.95-dev candidate](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/releases/tag/core-v0.3.95-dev)
keeps v96 recovery and direct Git execution. It batches release metadata
retrieval, removes duplicate bootstrap parsing and selected-module reads, and
carries operation timing through the restarted menu. Physical performance and
deployment remain unverified. The 30 s core-update limit is mandatory.
Public installation remains disabled.

Core 0.3.94-dev / Recovery v96 is now selected through the direct Git
architecture. The single authorized update took 47.751 s through the ready
menu, so it did not meet the 30 s maximum. Native boundary verification passed,
Klipper and Moonraker were ready, and no update transaction remained. See the
[v94 installation record](docs/v94-installation.md). Public installation
remains disabled.

---

## Historical development — Core 0.3.92-dev / Recovery v95

The authorized v94-to-v95 Git update completed on the development printer. Scoped native protection passed, native services were ready and no transaction remained pending. The complete update took **132.205 seconds**, exceeding the **30-second** limit. The migration used the prior updater; future Git update performance remains unmeasured.

[Installation result](docs/v95-installation.md) | [Development release](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/releases/tag/core-v0.3.92-dev) | [Git architecture](docs/modular-git-architecture.md) | [Option 17 setup](docs/option17-github-backup.md)

Public installation remains disabled. Earlier release notes below are historical.

---

## Offline critical-path correction

## Fast modular updates — Core 0.3.86-dev / recovery v89 candidate

The reported installed baseline is v88. The offline candidate stages changed
Git components and uses the existing guarded transactions. The first migration
still starts with the v88 launcher. Target performance remains unverified.
[Architecture and limits](docs/modular-git-architecture.md).

## Modular Git migration candidate — Core 0.3.85-dev / recovery v88

The installed v87 baseline remains unchanged. Option 27 manages independently
versioned feature code and guarded core releases. The initial development
prerelease includes the core and twelve feature archives. Frontend and camera
upstream pins remain subject to the existing compatibility checks. Physical
migration and performance acceptance are pending. [Architecture and release
procedure](docs/modular-git-architecture.md). Public installation remains disabled.

Installed v87 remains unchanged. [The offline correction](docs/v87-critical-path-correction.md)
reduces duplicate work and refreshes menu information automatically. The 30 s
limit remains unverified; no replacement package has been prepared.




Core 0.3.93-dev / recovery v96 is installed on the development printer with
direct Git execution selected. The [single migration](docs/v96-migration.md)
took 205.331 s to the ready menu and exceeded the 30 s limit. The next Git-only
candidate, 0.3.94-dev, corrects Complete Uninstall cleanup of owned Git state.
It is not installed. [Direct Git and recovery](docs/direct-git-execution.md).
Public installation remains disabled.

## Direct Git execution migration

Core 0.3.93-dev / recovery v96 enables direct execution from private Git
worktrees. The one-time migration used the existing guarded updater. Routine
updates fast-forward only the selected core or feature. Native files and user
data remain separate. [Architecture and recovery](docs/direct-git-execution.md).
The one-time migration result is recorded above. Subsequent direct Git update
performance remains unverified.

## Git checkout candidate — Core 0.3.90-dev / recovery v93

Option 27 uses isolated Git checkouts for independent core and feature updates.
Native files, user data and recovery remain outside Git. The reported installed
baseline is v91; the first migration uses its existing guarded updater.
[Architecture and limits](docs/modular-git-architecture.md). Public installation
remains disabled.

## Installed Core 0.3.84-dev / recovery v87

The guarded v87 update passed functional installation checks. Preparation
through the ready menu took 84.084 seconds excluding transfer, above the
30-second limit. [Installation evidence](docs/v87-installation.md).
Public installation remains disabled.


## Offline speed correction — Core 0.3.84-dev / recovery v87

The installed v85 remains unchanged. The candidate removes duplicate package
and native Fluidd reference work while retaining live native checks and rollback.
[Design and acceptance boundary](docs/core-speed-correction-v87.md).


## Installed Core 0.3.82-dev / recovery v85

The [guarded v85 update](docs/v85-installation.md) passed functional installation
checks and took 95.992 s including local preparation, excluding transfer.
The 30-second limit failed. An offline [v86 correction](docs/core-only-transactions-v86.md)
reduces repeated core-file verification. Its physical performance is unverified.
Public installation remains disabled.

# Creality K2 Plus Helper Script — Stock First development

## Offline core-only candidate — Core 0.3.82-dev / recovery v85

Core updates leave installed add-ons in place. The physical baseline remains
0.3.81-dev / v84; target timing is unverified. [Architecture and evidence](docs/core-only-transactions-v85.md).
Public installation remains disabled.

## Installed baseline — Core 0.3.81-dev / recovery v84

The [guarded installation](docs/v84-installation.md) completed with feature states preserved. The 202.083-second update exceeded the 30-second limit. No retry was performed.

## Offline performance candidate — Core 0.3.81-dev / recovery v84

The consolidated candidate preserves the installed v82 baseline. See the [performance record](docs/project-wide-performance-v84.md) for changes, limitations and the required physical acceptance.


## Offline performance candidate — Core 0.3.80-dev / recovery v83

The installed v82 baseline remains unchanged. The candidate removes duplicate
companion staging and verification, reuses transaction-scoped evidence, and
moves optional native wheels to pinned feature downloads. Physical timing remains
unverified. [Architecture and acceptance scope](docs/project-wide-performance-v83.md).
Public installation remains disabled.


## Current physical status — 19 December 2026

Core 0.3.79-dev / recovery v82 is installed. Options 15 and 16 are installed locally and disabled; external pairing and service operation remain pending. Synthetic Git history passed. Native readiness and scoped integrity passed. Core and companion timing limits failed. Public installation remains disabled. [Acceptance report](docs/v82-physical-acceptance.md).

## Current development — Core 0.3.79-dev / recovery v82

Options 15 and 16 have an offline managed companion lifecycle with pinned
ARMv7 inputs and private native authentication. Physical installation, boot,
cloud pairing and timing acceptance remain pending. The installed v80 baseline
is unchanged and the public installer remains disabled.
[Functional review](docs/v82-functional-review.md)

## Current verified state — 19 December 2026

Core 0.3.77-dev / recovery v80 is installed after one scoped acceptance update.
Native readiness, frontend routes, snapshots and Timelapse settings passed.
Timing limits failed. Entware Git and age ran on target; synthetic encrypted
recovery passed, while Git history exposed a chroot defect corrected only in
offline v81 work. Options 15 and 16 remain blocked for managed activation.

[Physical acceptance](docs/v80-physical-acceptance.md) ·
[Offline correction](docs/v81-functional-review.md).
The public installer remains disabled. No later candidate is physically approved.

## Current offline candidate — Core 0.3.77-dev / recovery v80

The installed v76 baseline is unchanged. [The functional review](docs/v80-functional-review.md)
covers the new private GitHub configuration history and optional age-encrypted
recovery, independent HelixScreen desktop tooling, dependency preparation and
remaining target limitations. Option 19 remains independent. Public installation
is disabled. No physical deployment is authorized by this work.

## Current offline development — Core 0.3.76-dev / Recovery v79

Public installation remains disabled. The installed v76 baseline is unchanged.
The [functional review](docs/v79-functional-review.md) records the current
menu, limitations and Option 17 private GitHub backup setup. Option 17 uses
optional Entware Git and uploads only allowlisted, reconstructed settings after
explicit private-repository authorization. Option 19 remains independent.
Options 13, 15 and 16 retain the documented compatibility limits. No physical
acceptance or live GitHub backup has been performed for v79.

## Current offline candidate — 18 December 2026

Core 0.3.75-dev / recovery v78 extends Option 20 with private comparisons and
an independently recoverable, exact-policy transaction. Native application
remains locked pending separate approval and verified safety conditions.
The installed v76 baseline is unchanged. See the
[functional review](docs/v78-functional-completion.md). The public installer
remains disabled.

## Current development status — 18 December 2026

Core 0.3.73-dev / recovery v76 passed scoped functional checks on the
development printer. The update (88.707 s) and standalone startup (1.265 s)
missed the 30 s and 1 s limits. Full Fluidd 4408, Full Mainsail 4409 and
native Moonraker 7125 remain the required ports. Camera snapshots and both
Timelapse panels passed within scope. Actual recording and export await a
normal authorized print. See the [physical report](docs/v76-physical-acceptance.md).

The offline Core 0.3.74-dev / recovery v77 candidate adds a private selective
restore review for Option 20. It does not apply changes to native configuration.
See the [candidate record](docs/v77-selective-restore-review.md). The public
installer remains disabled.


Core 0.3.62-dev / recovery v65 is installed on the development printer. Basic
native and add-on health checks passed. The update and standalone startup exceeded mandatory
performance limits. See the [test register](docs/project-knowledge/test-register.md).

## Current performance acceptance

The mandatory limits are 1 s for startup, 0.2 s for submenu and return,
15 s for feature operations, 30 s for core updates and 60 s for first
installation. Measure through the ready menu, including local preparation.
The installed v65 baseline has not met the limits. See the [performance procedure](docs/master-assignment-01-performance-acceptance.md)
and [test register](docs/project-knowledge/test-register.md).

## Latest physical update attempt — failed safely (14 December 2026)

The owner-authorized Core `0.3.55-dev` / Recovery v58 package matched its
approved archive SHA-256 on the printer. The normal updater passed package,
retained-recovery and scoped stock checks, then stopped because the verified
Full Fluidd route changed while its supervisor was stopping. Journaled recovery
verified restoration of the previous Core `0.3.54-dev` / Recovery v57. The
measured operation took 306.355 seconds (**FAIL** against the 120-second limit)
and exited on failure before returning to the menu. Fluidd, Mainsail, Camera
Support and native Moonraker/Klipper remained available in read-only checks;
no CFS or motion action occurred. Do not retry until this route-check failure is
reviewed and a new installation is authorized. Native CFS remains unresolved
at P0.

## MA05 — corrected recovery v58 candidate (14 December 2026)

Source commit `6b55212397f6e4a74e231f6fd046806399c8c5ae` is published on
`development/stock-first`. Existing CI run `49231986071` passed the complete
regression workflow on Python 3.9.25 and 3.15.2. The exact candidate archive
from that commit is 6,051,840 bytes, SHA-256
`d2454156a58ff299d4c9f8f70f343aa006827d0fc2072e428b2edc61661fa02d`;
its validated component digest is
`a04e700242746d447bea9a81aa5ab60c953ce3d862af3c9c74ae50c313712c88`.
It declares Core `0.3.55-dev` / Recovery `v58`, with 17 mapped recovery
support components. Retained v57 is preserved. The candidate is offline
validated only, not physically installed. Await explicit owner approval of
this exact package before deployment or the accepted add-on isolation.
Native CFS loading remains unresolved at P0.

## Master Assignment 04 — performance recovery and menu metadata (12 December 2026)

The latest verified physical baseline remains core `0.3.54-dev` / recovery
`v57` from commit `7d16988`; the attempted `0.3.54-dev` / v57 candidate from
`462a0c3` was correctly rejected before publication. The current offline
correction advances to Core `0.3.55-dev` / Recovery `v58`. Package/recovery
tests passed 8/8, and the consolidated local suite passed 518 tests with 8
Node-dependent skips under WSL Python 3.14.4 (including all 142 bootstrap
tests). Required Python 3.9.25/3.15.2 CI, exact package identity, and publication
are pending. This candidate is not physically installed or accepted.

Main-menu information remains intact: firmware build classification is
reference-derived and labeled accordingly, printer state and CFS connection /
capacity are queried live with one bounded read-only native request, and stock
integrity remains `NOT AUDITED` until a valid scoped audit has run. The historic
5.739-second startup interval has no retained phase record. Git history
identifies why fields were omitted, but does not support attribution of that
old timing gap. The latest instrumented target startup was 2.900 seconds
through the first prompt; its phases did not form a complete additive timing
breakdown.

Core update and Mainsail lifecycle limits remain under investigation. The
latest physical core update was 123.645 seconds and Mainsail activation was
39.333 seconds, both over their respective maximums. A fresh read-only target
preflight confirmed .53/v54, matching native firmware sources, standby/Ready/
Klipper-ready state, connected CFS with four slots, no transaction journals,
and HTTP 200 on 4408/4409/7125. An existing interactive menu process remains
attached to a printer terminal; its session ownership is unresolved. The
package has not been transferred or installed. OrcaSlicer-specific HTTP 404
on 4409 remains unverified at the client request level.

## Master Assignment 04 — performance recovery and menu metadata (12 December 2026)

Core 0.3.52-dev / recovery v53 is installed and Mainsail remains active. The
latest core update took 138.333 seconds (FAIL against the 120-second maximum).
The latest Mainsail no-op update took 7.478 seconds (PASS); a controlled
disable took 24.665 seconds (FAIL against 15 seconds), and reactivation took
51.514 seconds (PASS against 60 seconds). Candidate 0.3.53-dev / recovery v54
limits registry content hashing to the affected feature only for an exact,
durably journal-bound Fluidd/Mainsail enable/disable transition. Every other
registry update keeps full validation. Five focused offline tests passed in
0.263 seconds. The consolidated offline suite passed 489 tests with 8 skips in
31.388 seconds. The candidate has not yet been deployed; target timing
improvement is unverified.

Menu metadata is restored: firmware build status is labeled as an approved
reference classification, printer state and CFS connection/capacity are read
live through one bounded native query, and stock integrity remains `NOT
AUDITED` at startup. The installed .52 menu reached its prompt in 2.705 seconds
and displayed those distinctions. Historical 5.739-second startup has no
phase-level record, so its original unaccounted portion cannot be attributed;
current startup phases are instrumented. No startup result is reused to bypass
an operation safety or integrity gate.

The supported Mainsail multipart upload proxy forwards the request once and
returns native Moonraker's response. Earlier harmless upload checks passed on
both 4408 and 4409, but the OrcaSlicer-specific 404 remains unverified because
its exact version, host mode, and failing request were not captured.

## Master Assignment 03 — camera dashboard integration in progress

Core 0.3.45-dev / recovery v47 remains installed; Fluidd 1.38.1, Mainsail
2.19.0 and Camera Support 1.9.15 remain recorded active. The 0.3.48-dev / v50
update attempt failed before publication: its new Fluidd metadata preparation
compared the Full Fluidd bind-mounted tree at `/usr/share/fluidd` to the native
reference and falsely treated the intentional overlay as a stock difference.
That phase took 188.111 seconds, so the update did not meet its 120-second
maximum. The focused correction verifies the registered read-only native view
and exact route mounts when Full Fluidd is active, uses the lightweight
reference-manifest validator during this routine transaction, and preserves
full audits for explicit integrity checks and recovery. The corrected
0.3.49-dev / recovery-v51 candidate passes nine focused Fluidd lifecycle tests
on Python 3.15.2 (0.042 s). Commit `bec068771101ba7306d8bac1d9a8792089d9ec3d`
passed Actions run `48921123789` with 478 tests on both Python 3.9.25 and
3.15.2. Core 0.3.49-dev / recovery v51 is now installed. Full Fluidd 1.38.1
and Mainsail 2.19.0 both displayed advancing 1920x1080 camera video in
separate simultaneous headless browser sessions; their camera activation
scripts and snapshot endpoints responded successfully. The core update and
Mainsail update exceeded their respective target timing limits, recorded in
the project knowledge. No native Moonraker or motion-related configuration
was changed.


## Master Assignment 02 — current physical performance checkpoint (12 December 2026)

Core **0.3.43-dev / recovery v45** is installed. The transactional update
completed in **91.814 s**; including the measured post-operation menu startup
and render, it returned to `Select an option:` in approximately **93.002 s**.
This passes the 120-second maximum but exceeds the 30-second preferred target.
The exact package came from commit `99ffac24d7b6369f1220c95add7336872e558e00`,
was 5,457,920 bytes, and had SHA-256
`cce4c6b31f6132c145e6ec979b8c8a09a189646078e4f27737ccfd3f4f710433`.
GitHub Actions run 48894329267 passed on Python 3.9.25 and 3.15.2. The update
preserved the approved reference and retained recovery v44/v45. Post-update
ownership, reference, retained recovery, scoped stock checks and add-on health
passed; no transaction journal, updater, or managed `.pyc` remained. Moonraker
and Klipper were ready, and ports 4408, 4409, and 7125 returned HTTP 200.

Measured on the printer: normal menu startup was 0.370–0.438 s, main-menu
render 0.025–0.067 s, installed-feature display 0.096 s, a Mainsail submenu
open/cancel/return path 0.063 s, and Mainsail health 1.274 s for the native and
owned-feature checks (2.432 s including return to the main prompt). These pass
the corresponding maximums. Timings and provenance are in the permanent test
register. Enable/disable, feature installation/update/removal, and first-install
timings remain unmeasured; do not remove working features just to time first
installation. This is operation-scoped evidence, not a new comprehensive ROM
audit or camera/browser acceptance. The historical motion incident hold and
all motion, heat, calibration, printing, CFS, firmware, and reboot restrictions
remain in force.

The preceding 0.3.40/v42 checkpoint below is retained as historical evidence.

## Historical checkpoint — Master Assignment 02 v39 timing profile (11 December 2026)

Core 0.3.37-dev/recovery v39 was verified as commit `888e695` (Actions
`48828518423`, both Python jobs passed; package SHA-256
`3afefb2d554a79362e115ab35701e74918e0ff60f7d5504515137a0566a9e395`). Its
physical update attempt failed after 793.458 s; this includes pending-journal
recovery and two failed rollback/recovery attempts, so it is not a clean update
benchmark. The confirmed new deadlock was that candidate procd supervisors
waited on the core-update journal while the updater waited for those same
services to become ready. Significant timing windows were 177 s before the
incoming recovery check, 67 s through preflight, 19 s for staged verification,
10 s through publication, 52 s through post-publication checks, and 243 s plus
171 s in repeated recovery-integrity windows. The operation log does not
attribute every second within those windows; do not treat them as individual
checker durations. The update ended in FAIL at 793.458 s, exceeding the
120-second limit.

The exact unregistered service bytecode path was inspected and quarantined only
after owner authorization. A root-only review copy and metadata record are
preserved outside the installation; no other unknown artifact or transaction
journal was changed. Its provenance remains unknown. The local candidate is
core 0.3.38-dev/recovery v40. It prevents bytecode generation across launchers
and dynamic imports, fixes journal/readiness recovery ordering, and removes one
redundant staged stock scan while retaining staged ownership hashing and live
pre/post stock checks. Seven focused tests pass on both Python versions. These
are offline results only; the corrected source is pushed but not CI-verified.
Actions run `48858251960` failed both Python jobs because a checker-migration
test still expected the removed staged native scan. That expectation has been
corrected locally to preserve the live checks before/after publication and
verify staged ownership separately; a new CI run is pending. The schema-2 journal
remains pending, Full Fluidd on 4408 and Mainsail on 4409 are not verified
healthy, and the 120-second limit remains FAIL. A fresh read-only native API
query reports standby/Ready. No motion, heat, CFS, firmware, or reboot action
occurred. See the test register and performance procedure for the next recovery
and measurement steps.

## Historical checkpoint — Master Assignment 02 v34 performance result (11 December 2026)

**Master Assignment 02 is active.** The owner authorized controlled core
updates; motion, homing, heating, calibration, printing, CFS actuation, firmware
changes, and reboot remain prohibited. Commit `bbb553f` passed CI on Python
3.9.25 and 3.15.2 and installed core `0.3.34-dev` / recovery `v36`. It
preserved the approved reference and passed scoped integrity checks, but the
update took 184.841 seconds and returned to the menu after 195.990 seconds,
failing the 120-second maximum. The measured registered-service management
phase was 60.889 s; stopping services took 19.865 s. Live, staged and
post-publication integrity took 24.943, 18.913 and 21.251 s. Startup took
0.505–1.360 s, menu rendering 0.014–0.031 s, and return after a health action
0.079–0.104 s. Current Fluidd, Mainsail and Camera health checks took 3.578,
4.124 and 3.623 s. A focused `0.3.35-dev` / recovery `v37` candidate runs the
independent owned add-on service actions and readiness checks concurrently and
reports each service's actual time. Its focused lifecycle/bootstrap/UI tests
pass, and its final consolidated Ubuntu WSL/Python 3.14.4 suite passes 443
tests with four existing Node-dependent skips (24.517 s). GitHub CI, package
identity, and target timing remain pending.
These are printer measurements; workstation tests do not establish target
performance.

The 0.3.35-dev/v37 attempt then failed on a Fluidd readiness timeout after
publication. It took 395.610 seconds and did not roll back because its update
journal had been cleared before add-on readiness. Later read-only checks found
the target standby/ready and all three add-ons healthy; the timeout cause is
unknown. Candidate 0.3.36-dev/recovery-v38 keeps the journal through service
readiness and history, retries recovery safely, and avoids restarting services
when their loaded runtime components are unchanged. Eleven focused offline
tests pass. The final local suite ran 447 tests: 443 passed and four existing
Node-dependent tests skipped, in 25.452 seconds on Ubuntu WSL/Python 3.14.4.
GitHub CI, package and target performance acceptance remain pending.

Earlier 0.3.33-dev candidates were safely stopped before publication after
live stock checks exceeded 120 seconds. The accepted scoped-check correction
from commit `b520d5f` was subsequently installed and measured as summarized
above. Historical attempts and their distinct outcomes remain in the project
test register; workstation timings do not establish printer performance.

The dated 9 December status below is historical; its source version and
deployment checkpoint have been superseded.

## Historical development status — 9 December 2026

**Public installation and release remain disabled.** The active branch is
`development/stock-first`. No unfinished executable code has been merged into
`main`. Do not use cached or historical installers.

The current repository source identifies itself as `0.3.23-dev`; this is not
evidence that the same package is installed on the printer. For the latest
target observation, physical acceptance, and motion-incident hold, consult
[`agent-handover.md`](agent-handover.md) and the project test register.

## Current architecture

- Original Creality Moonraker remains authoritative on **7125**.
- Full Fluidd v1.38.1 uses **4408** in the development architecture, through
  the existing native nginx listener. Disabling or removing its reversible
  route must restore access to native Fluidd on 4408.
- Full Mainsail v2.19.0 uses **4409** in the development architecture.
- Creality Print keeps its original communication paths. Native touchscreen,
  macros, CFS, calibration, camera services, and motor protection retain
  priority.
- Camera Support is a separate Option 05. Its source now includes a narrowly
  scoped, reversible native nginx route transaction for Fluidd 4408, tracked
  by the feature registry and independent recovery. This is offline source
  readiness only; the owner-authorized route has not yet been applied on the
  printer. Physical camera acceptance remains incomplete.

Full Fluidd and Full Mainsail have prior physical installation and passive
browser evidence recorded in project knowledge. They are not blanket-accepted
for every workflow. Option 05's service has been observed installed, but live
camera rendering in both frontends remains unverified. A source-level
credential-handoff defect has been corrected offline; physical/browser
verification remains pending. The Home-Z motion incident remains unresolved
and continues to block physical motion and printing acceptance. Optional
features are not prerequisites for native printing.

The development menu now provides a bounded read-only Moonraker configuration
topology audit and redacts common credentials and private network identifiers
before showing the last 50 Klipper or Moonraker log lines. Its firmware
inspector reports the detected native version separately from build validation
and keeps that version visible when reference details are unavailable. These
are source and offline fixture results only; the audit does not validate config
semantics, service runtime, or physical behavior.

The Option 05 go2rtc configuration now reuses the historical native K2 camera
source through loopback port 8000 with Creality's `format=creality` handling.
The go2rtc API remains bound to loopback. This is an offline configuration
correction; target live-camera acceptance remains pending.

The camera viewer now requests an authenticated parent handoff without relying
on referrer data and detects video stalls for bounded automatic reconnection.
The offline candidate also provides a same-host, session-protected snapshot URL
from an advancing WebRTC frame, allowing the native webcam record to advertise
a snapshot endpoint to both frontends. Focused offline tests pass. Whether the
installed frontends provide a credential in every native authorization mode,
and target streaming/snapshot rendering, remain unverified; Option 05 is not
accepted. The Fluidd 4408 nginx route has focused transaction, exact-integrity,
and independent-recovery coverage. The owner has authorized the exact route
change and nginx reload, but it remains uninstalled while camera activation
recovery is corrected; native Moonraker remains unchanged.

## Historical verification on 3 December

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
- The subsequent Home-Z investigation remains unresolved. Physical motion and
  print acceptance remain suspended; see the current handover and test register.

## Stock First rules

Preserve original Creality firmware, configuration, calibration, native
services, macros, CFS, and recovery behavior. Prefer separately owned,
reversible add-ons. A justified camera-related nginx change must be narrowly
owned, transactional, integrity-checked, recoverable, and separately approved
before physical application. Keep verified and historical evidence distinct
in the [project knowledge](docs/project-knowledge/README.md).

The separate [Web Wiki](https://sw3defy.github.io/Creality-Helper-Script-Wiki-K2-Plus/)
contains current public status and historical guidance. Historical pages may
not describe the active development architecture; check their status notices
before following any operation.
