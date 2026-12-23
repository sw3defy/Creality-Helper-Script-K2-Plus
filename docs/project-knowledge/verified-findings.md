## Native startup activation review

Read-only installed-source inspection showed that native startup reads the
registered configuration and constructs the compiled CFS wrapper. Its
mechanical behavior is unverified. A bounded live native query found Klipper
ready, print complete and the three expected macro/module pairs absent.
No native control command or mutation was issued. See the
[conditional verification procedure](../native-startup-activation.md).

## Core 0.3.109-dev physical update — 23 December 2026

The selected Git revision was verified after the single guarded update.
Scoped native checks passed, and the final read-only status showed Klipper
ready, print complete, no pause or manual probe, and no known pending journal.
CFS mechanical activity remained unknown. Selection-to-menu time was 32.963 s.
No native reload or hardware operation was performed.
[Acceptance record](../v110-physical-acceptance.md#core-03109-dev-guarded-update).

## Installed Klipper reload source and scoped maintenance — 23 December 2026

Read-only inspection of installed native source found `RESTART` calls
`request_restart`, emits `gcode:request_restart`, waits on queued toolhead
moves, and exits the Klipper run loop. Klipper reads configuration again;
the native `box` module constructs its CFS wrapper. This does not establish
whether the wrapper actuates on this particular reload. Historical startup
retraction and the unknown CFS interlock prevent treating it as non-actuating.
The inspected Moonraker init controls Moonraker; the legacy Timelapse path
also verifies its retained init identity before service control.

The new source separates static maintenance from native reload. One focused
synthetic gate check and one journal sequencing check passed on Linux. No
printer changes, reload, motion or physical acceptance were performed.

## CFS interlock documentation follow-up — 23 December 2026

Creality describes a steady white slot light as normal idle, but also
describes buffer-driven feed independently of a print task. A third-party
operation-engine idle state does not establish that steady feed is disarmed.
No supported whole-unit native mechanical interlock was established.
[Evidence and support request](../cfs-inactivity-evidence.md).

## v110 scoped observations

The two managed companion services are active on Core 0.3.108-dev / v99.
Scoped native checks and native Moonraker communication passed. Account
pairing and notification delivery remain unverified. The final state reported
CFS activity unknown and no pending direct or recovery transaction.
[Register](../v110-physical-acceptance.md).

## v109 scoped physical observations

Core 0.3.108-dev / v99 and the approved camera registration passed scoped
native protection checks. Both frontends displayed live video and snapshots.
Timelapse reported enabled automatic capture and rendering; its panels were
reachable. Independent HelixScreen displayed live status. Registered macros
are not yet loaded by Klipper. See the [register](../v109-physical-acceptance.md)
for limits and timing provenance.

## Fresh installation and scoped readiness

The previous installation was removed with registered Git cleanup. Fresh
0.3.106-dev / v99 installation and direct Git setup passed. Fluidd and Mainsail
were installed and responded, as did native Moonraker. The final read-only
Klipper check reported ready, print standby and idle-timeout ready. No pending
transaction was found. Private Entware and a configuration backup passed.
The owner reports several successful prints without recurring homing errors.
This does not clear the Home-Z hold. [Current register](../v106-physical-acceptance.md).

## Timelapse shutdown evidence — 22 December 2026

A targeted physical trace identified the installed v99 immediate process-exit check after a successful procd stop. Rollback restored the prior active state. A focused offline test covers delayed exit and deadline failure in v105. No hardware command was issued. [Acceptance register](../v105-physical-acceptance.md).

# Final acceptance observations — 22 December 2026

The owner reports successful prints without recurring homing faults. This is
owner-reported evidence and the Home-Z hold remains. Live read-only checks found
no pending transaction, with standalone Timelapse and Camera/Fluidd active and
Mainsail disabled after its successful menu operation. Timelapse disable did not
return to the menu within the observation limit. No native modification, motion,
calibration or fresh installation was performed. See the [register](../v104-physical-acceptance.md).

# Advanced macro source review — 21 December 2026

## Consolidated offline implementation — 22 December 2026

Source reuses the calibration journal for independent graph and mesh
registrations, and validates native mesh shape and coordinates before comparison.
Focused synthetic Linux checks passed for graph output, exact registration,
mesh comparison, response-only restoration, native source planning and rollback.
Upstream Klipper source informed the expected data shape; installed K2 runtime
compatibility was not checked in this assignment. No printer operation occurred.

The pinned public K2 definitions show input shaper, belt-tension and, on one
variant, maintenance macros. Guilouz's graph and vibration macros can move
or home the printer, and its installer edits native macros. These source facts
do not establish the installed build's behavior. The historical inventory and
Option 06 review were reused. See the [bounded comparison](../advanced-klipper-macros-review.md).
No printer contact or physical testing occurred.

## Scoped calibration — offline implementation

Source implements independent native X/Y measurement and fitting, a four-field
save, history, restoration and exact registration removal. Focused root-owned
Linux fixtures cover persistence, conflicts, interruption, registration metadata
and stock-checker parsing. No native runtime or physical operation was verified.
See the [design](../input-calibration-design.md) and test register.

## Installed calibration source — read-only

The reviewed on-disk native command measures and fits X/Y independently by
default, applies each axis, then calls CXSAVE_CONFIG without a restart.
[Source review](../installed-input-calibration-review.md) records limits of
the evidence, including shared autosave and possible included-file rewrites.
No calibration or native modification was performed.

## Final functional review — source evidence

The [pinned public Creality K2 source](https://github.com/CrealityOfficial/K2_Series_Klipper/tree/bc0a52078ace1e4d82995e396b38457b9f441024)
calls CXSAVE_CONFIG inside SHAPER_CALIBRATE and copies Y to X for Y-only
calibration. This is source evidence, not proof of the installed firmware.
The menu can compare the relevant on-disk files read-only, on request.
[Functional review](../final-functional-review.md) and [design](../input-calibration-design.md).

## Core 0.3.95-dev — direct Git update

The approved commit and component digest matched. The guarded native boundary
passed; read-only post-checks observed Klipper ready/standby and Moonraker
HTTP 200. No direct transaction or feature refresh remained. The complete
update took 51.075 s. [Result](../v95-direct-git-update.md).

## Core 0.3.95-dev — source findings

Source review identified separate header retrieval, repeated bootstrap parsing
and duplicate selected-module reads. The candidate combines these within the
existing pinned transaction and retains live native and recovery checks.
The focused Linux direct-checkout fixture passed three tests in 0.375 s before
the timer handoff change. Exact final-source checks are covered by essential CI.
No physical improvement has been measured.

## Core 0.3.94-dev — direct Git physical update, 21 December 2026

Directly observed in the authorized Option 27 operation: the active core
advanced from 0.3.93-dev to the pinned 0.3.94-dev commit
`9750466d20c2225b1b41155273eb178106fb13e6`; the component digest matched the
owner-approved value and Recovery v96 was unchanged. Selection to the next
usable main-menu prompt took 47.751 s, above the 30 s maximum. Native Klipper
reported ready/standby, Moonraker returned HTTP 200 on port 7125, the guarded
native file boundary passed, and no direct Git transaction or feature refresh
remained. No hardware commands or feature tests ran.

The observed 7.347 s selection/release-resolution segment and 40.404 s from
final confirmation through ready menu are elapsed partitions, not detailed
phase instrumentation. Existing evidence does not isolate a responsible inner
phase or justify a specific performance code change. See the [v94 update
record](../v94-installation.md). HFR remains 2/3.

## v96 direct migration — 21 December 2026

Directly observed: one guarded v95-to-v96 migration selected direct Git. The
authorized identity, scoped native protection and readiness passed; no direct
transaction remained. Controller start to ready menu was 205.331 s. The
subsequent Git update duration is unmeasured. No hardware commands or feature
cycles ran. [Result](../v96-migration.md).

Offline source and a focused Linux fixture verify the new owned Git cleanup
path, interruption and unknown-file preservation. Physical uninstall remains
unverified. The candidate retains the v96 recovery bundle.

## v95 physical update - 21 December 2026

Directly observed: one guarded v94-to-v95 Git update returned to the menu in 132.205 s. Installed version and component metadata matched the approved identity. Scoped native protection and readiness passed, retained recovery remained present, and no transaction was pending. No feature or hardware cycles ran. [Result](../v95-installation.md).

## v94 - guarded repair and Git update

The private zlib repair completed in 38.018 s. One pinned Option 27 Git update installed Core 0.3.91-dev / Recovery v94 in 97.723 s from selection to ready menu. Native readiness, scoped guards, component metadata, retained recovery and absence of pending journals were confirmed. Checkout open took 12.776 s; the 70.260 s core transaction included 21.067 s of publication. No hardware commands or feature cycles ran.

## Git runtime failure — isolated ARMv7 evidence

The pinned Git 2.50.1 runtime reproduced the `index-pack` crash under ARMv7 emulation. Shallow, filter and thread changes did not resolve it. Replacing the private zlib-ng 2.3.3 library with the pinned Debian ARM soft-float zlib 1.2.13 allowed the v93/v94 fetch, ancestry and manifest blob checks to pass with object checking enabled. This isolates a library compatibility issue in emulation; the precise fault on the printer remains unconfirmed. See the [repair procedure](../git-runtime-zlib-repair.md).

## v94 authorized Git update — stopped before publication

The installed v93 runtime initialized the private checkout but its first filtered shallow fetch failed. The guarded menu returned without publishing v94. Read-only follow-up confirmed Core 0.3.90-dev / Recovery v93, native service readiness and no pending transaction. A narrowly scoped diagnostic fetch reproduced Git's `--shallow-file died of signal 11` and `index-pack failed` error. Remote reference lookup succeeded. Native hardware behavior was not tested.

Checkout opening took 1.833 s, including 0.316 s for initialization and 0.914 s for the failed fetch. These nested timings do not establish a successful complete update duration.

## v94 — Option 17 source review

The existing implementation verifies private repository access and retains local history on remote failure. First-time setup previously stopped before selection and upload; the offline candidate now guides those steps and displays numbered actions and bounded history labels. Focused UI and recovery-migration fixtures passed. This is source and offline evidence only. No live credentials, repository upload or printer changes occurred.

## v93 authorized migration — physical result

One direct v91-to-v93 guarded migration installed Core `0.3.90-dev` / Recovery v93. The approved source, archive and component identities matched. The scoped updater checks passed, native Klipper/Moonraker readiness was confirmed, existing feature versions and states were preserved, and no transaction journals remained. The separately owned Git runtime reported version 2.50.1. No physical feature cycles or hardware operations were performed.

The observed time from staging start to the ready menu was 144.736 s, including runtime setup and essential verification. Staging took 12.508 s; the updater returned at 86.133 s from staging start. The 30 s limit was exceeded for this migration. No subsequent Git update was performed or timed.

## Git checkout migration — offline evidence

An isolated Linux fixture passed pinned Git fast-forward, reuse of verified
installed objects, unchanged-file preservation and tamper rejection. The
v91-to-v93 retained-recovery fixture and scoped publication fixture passed.
The pinned ARMv7 Git runtime completed a local HTTPS Git request under QEMU.
A read-only GitHub filtered fetch verified the published commit, manifest and
one selected blob. No printer connection or deployment occurred.

## v91 guarded installation

One authorized v90-to-v91 update reached the ready menu in 96.258 s from
selection and 92.497 s from final confirmation. The 30 s limit failed. The
updater reported success. A read-only follow-up confirmed Core 0.3.88-dev,
standby, native service readiness, matching changed-component identities,
retained v90/v91 recovery and no pending core journal. The scoped native guards
passed. No comprehensive audit or feature lifecycle test was repeated.

The recorded pre-check took 17.757 s, including 10.001 s for registered native
routes and presentation. The corresponding post-check route phase took 2.318 s.
Core/recovery preparation took 14.010 s and scoped publication and verification
21.610 s. Some phases overlap and must not be added as independent elapsed time.
The route phase has no finer breakdown, so its underlying cause is unconfirmed.

## v90 guarded installation

The authorized update reached the ready menu in 97.937 s. The guarded native
checks passed; a read-only follow-up confirmed native readiness, standby,
component identities, retained recovery and no journal. This was not a full
stock audit. The v91 bounded downloader is an offline source correction.

## v90 detached attempt — 20 December 2026

The menu was killed by the kernel's out-of-memory handler during staging.
Read-only checks reported v89, native services ready, standby and no pending
journal. Verified partial staging was preserved. The new bounded-read launcher
passed a focused offline check and has no physical acceptance evidence.

## v90 interrupted update — 20 December 2026

The live read-only check after the interrupted staging reported Core
0.3.86-dev / recovery v89, Klipper and Moonraker ready, standby and no pending
transaction journal. No native service or hardware action was issued. Native
file integrity was not established by this check. No complete update timing
or v90 functional acceptance is available.

## v88 physical installation

## v89 physical installation evidence

The [authorized update](../v89-installation.md) installed Core 0.3.86-dev /
recovery v89. Installed component identity, native readiness, registered feature
and reference preservation, retained recovery and journal completion passed.
The complete local duration was 99.285 s; the 30 s limit was not met.

The [guarded update](../v88-installation.md) installed Core 0.3.85-dev /
recovery v88. Installed component identity, native readiness, registered
feature state, reference preservation, retained recovery and journal
completion passed. The refreshed menu populated its observed metadata and
approved recovery labels. Complete local time was 130.521 s.

## v87 guarded update evidence

The installed component digest matched, native readiness passed, registered
feature states and the approved reference were unchanged, recovery v85/v87
was retained and no journal remained. [Timing evidence](../v87-installation.md)
records the measured phases. No independent hardware or browser acceptance ran.

## v87 source findings

The v85 controller separately validated the extracted component set and
recovery metadata before the updater repeated those checks. The new optional
digest binding lets the guarded updater perform them once. The native Fluidd
copy and live view were also traversed during core updates. The verified ROM
manifest can supply the reference tree identity while the live view is checked.
These are source findings; physical savings are unmeasured.

## v85 core-only source review

The v84 trace recorded 44.535 s of whole-installation ownership processing,
9.434 s of feature relocation and 10.935 s of relocated registry verification.
The new source stages changed core paths only. Focused isolated Linux tests
passed for publication, rollback and unknown-file protection. See the
[architecture record](../core-only-transactions-v85.md). No printer contact.

## v84 installation — observed result

The guarded update installed 0.3.81-dev / v84. The installed registry component digest matched, native readiness passed, registered feature states were preserved and no transaction journal remained. See [the installation record](../v84-installation.md).

## v84 source findings

Core staging and recovery previously reread and synchronized identical data. The consolidated implementation binds reuse to live identities and verifies staged content. Focused offline fixtures cover snapshot invalidation and clone fallback. Physical savings remain unmeasured.

## v83 offline performance architecture — 19 December 2026

Source changes eliminate a second companion payload copy and reuse verified
transaction inventories. Focused Linux tests passed for the new paths. No
physical performance, service boot or printer acceptance is claimed. See the
[performance record](../project-wide-performance-v83.md).

## v82 target evidence — 19 December 2026

The single guarded update installed 0.3.79-dev / v82 with the authorized component digest. Scoped stock checks and native readiness passed; the reference and retained v80/v82 recovery directories remained present. Both companion payloads were installed disabled, with the target interpreter and direct native API readiness verified. Synthetic sanitized Git history creation and readback passed. No cloud pairing, notification or live repository upload was performed. See the [bounded report](../v82-physical-acceptance.md).

## v82 companion implementation

Source review confirms separate procd identities, pinned input digests,
private native API-key state and shared transaction recovery. Focused offline
tests passed. The previous ARMv7 import/JPEG evidence is historical and does not
establish service boot, cloud pairing or notifications on the printer.

## v80 direct physical evidence — 19 December 2026

One guarded v76-to-v80 update installed 0.3.77-dev / v80. Native readiness,
both frontend routes, JPEG snapshots, Timelapse panels and settings passed.
The reference and retained recovery manifests were preserved. Git and age
executed in the isolated Entware environment. Synthetic age recovery passed
independent decryption and selective review. Full Git history failed because
the chroot lacked a random device. See the [acceptance report](../v80-physical-acceptance.md).

The offline v81 correction uses a private child mount namespace. A target
synthetic diagnostic demonstrated Git fast-import with a read-only random
device. The installed v80 code was not changed. ARMv7 emulation passed JPEG
round trips and imports for both materialized companion dependency sets.

## v80 offline evidence

The pinned official HelixScreen desktop archive and pinned companion source and
runtime archives extracted successfully in an isolated Linux fixture. The
HelixScreen desktop tool preserves native screen state. Source review confirms
OctoEverywhere must use companion mode to avoid native configuration handling.
Age v1.4.0 interoperability passed with a synthetic X25519 identity on Linux.
The pinned ARM executable also passed synthetic encryption and decryption under
QEMU 10.2.1, including AMD64 cross-decryption.
These results do not establish printer or desktop runtime acceptance.

## v79 publication verification — 18 December 2026

[CI 50333023097](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/50333023097)
passed on both Python versions. The documentation-only [README PR 26](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/pull/26)
and [Web Wiki PR 9](https://github.com/sw3defy/Creality-Helper-Script-Wiki-K2-Plus/pull/9)
were merged. [Deploy Wiki 50333667879](https://github.com/sw3defy/Creality-Helper-Script-Wiki-K2-Plus/actions/runs/50333667879)
passed. The rendered homepage, announcement, changelog and affected feature
pages returned HTTP 200 and displayed the current scope. GitHub Wiki commit
`702f75952a68f304841eb73a6ba05ac15faa1035` matches its remote.
The public README and GitHub Wiki pages were also checked. Issue 20 and historical
PR 23 received the current status. No public installer or executable release
was enabled.

## v79 offline functional findings — 18 December 2026

Source review and synthetic tests support read-only PSD analysis, isolated
pinned Entware package preparation, and private GitHub backup handling. The
Entware base and Git archives were fetched from the public upstream feed and
matched their pinned hashes on the development computer. This does not prove
ARMv7 execution on the printer. GitHub tests used simulated responses and a
local Git repository; no live credentials or printer configuration were sent.
See the [functional review](../v79-functional-review.md) for scope.

## v78 source findings — 18 December 2026

Option 20 now prepares bounded private diffs and supports a journaled,
independently recoverable exact-policy transaction in synthetic fixtures.
The native allowlist is empty and verified CFS idle is unavailable. The
upstream reviews for Options 13–16 are documented in the
[consolidated review](../v78-functional-completion.md). No live integration
or resource measurements were made.

## Public documentation verification — 18 December 2026

The public README and GitHub Wiki were updated through their respective
publication paths. The Web Wiki deployment [50311986136](https://github.com/sw3defy/Creality-Helper-Script-Wiki-K2-Plus/actions/runs/50311986136)
passed. The rendered homepage, announcement, changelog and affected feature
pages returned HTTP 200 with the new status. Public installation remains
disabled. The earlier documentation PR is marked historical.

## v76 physical acceptance — 18 December 2026

The exact installed digest, native readiness, both dashboards, JPEG routes,
Timelapse panels and settings, and Option 17 lock passed within the observed
scope. Update took 88.707 s and standalone SSH launch 1.265 s, both failures
against their limits. See the [physical report](../v76-physical-acceptance.md)
for measurement boundaries. Changed-bridge physical updates remain unverified.

The new Option 20 source prepares a private review of selected backup files and
their current versions. It does not write native configuration.

## v75 physical verification - 18 December 2026

The exact authorized v75 package and installed digest matched. Normal Fluidd
and Mainsail updates completed. Both actual Timelapse panels opened and a
Mainsail settings change was visible in Fluidd, then restored. Capture and
rendering remained enabled. Native readiness, both JPEG routes, invalid-auth
rejection, reference and recovery preservation and no pending transaction
passed within the observed scope. See the [physical report](../v75-physical-acceptance.md).
No print, motion or CFS actuation was initiated.

## v74 pre-publication guard — 18 December 2026

The live incoming checker rejected the registered Timelapse 2.1.0 service
because its owner and exact resource paths were absent from the checker
allowlist. Registry inspection confirmed the expected three resources.
The updater stopped before confirmation; native readiness and the v73
baseline were unchanged. The v75 source correction is tested offline.

## v73 physical observations — 18 December 2026

The [acceptance report](../v73-physical-acceptance.md) records the exact
installed identity, native readiness, snapshots, encoder detection, rejected
unauthorized requests and same-value settings persistence through the service
API. Direct panel routes loaded, but normal navigation and projected settings
failed. An isolated browser test of the proposed listener ordering restored
both navigation entries. Recording and export await a normal authorized print.

## Automatic timelapse correction — 18 December 2026

Source review confirmed v72 defaults disabled capture and rendering and rejects
startup without FFmpeg. The new standalone version enables both on first use,
preserves saved choices, and checks for libx264 without blocking capture when
unavailable. Focused offline tests cover new-print capture, completion, persistence,
missing encoder and retained recovery migration. No printer contact occurred.

## Standalone timelapse — 18 December 2026

Source review and offline fixtures support a separate passive service using the
existing fixed camera snapshot and read-only native print status. Both owned
frontend bridges project only the timelapse capability and route its settings,
events, files and exports to that service. Other native requests remain on the
existing path. Native frontend releases and Moonraker are unchanged.

Focused offline checks passed for the new authorization, private file, preview
and frontend routing behavior and the retained-v70 recovery migration.
The actual frontend panels, target encoder and native authorization behavior
remain unverified on the printer. See the [design](../option12-standalone.md).

## v70 physical acceptance and Option 27 - 18 December 2026

One guarded v70 update installed the expected 27-component identity. Live
native readiness, frontend responses, JPEG snapshots, reference identity and
checked journal absence passed. One Option 19 backup verified 22 file hashes
and root-only permissions. The [report](../v70-physical-acceptance.md) records
the timing boundaries and controller limitation.

Option 27 is implemented offline for explicitly confirmed, read-only release
comparisons. It uses recorded versions, fixed official repositories and
strict stable tags. Five focused synthetic tests passed without network access.
Printer network and certificate compatibility remain unverified.

## Option 10 consolidation - 17 December 2026

The historical KAMP installer adds third-party configuration includes and can edit Moonraker configuration. Its removal from the menu does not change native meshing or purging. The owner approved retirement of Option 10. Native KAMP equivalence is not established.

## Owner option decision - 17 December 2026

The historical Z-offset installer adds SAVE_Z_OFFSET, SET_Z_OFFSET and RESET_Z_OFFSET wrappers. Creality’s published probe implementation registers Z_OFFSET_APPLY_PROBE when configured. An aftermarket probe’s compatibility depends on its own configuration. The guarded updater implements core publication and recovery. The owner chose to retain the separate HelixScreen option.

## Remaining options source review - 17 December 2026

The historical scripts and existing Moonraker/frontend comparison support the
[option-by-option review](../remaining-options-value-review.md). Native parity
for untested controls remains unknown. No menu entry was retired without owner
consent. Option 19 is the first distinct non-native-writing workflow selected
for implementation. It creates a new snapshot of current configuration rather
than overwriting the fixed stock reference.

## Option 06 and 07 value review - 17 December 2026

The previously reviewed public F008 source defines native M106/M107 with Qmode
and minimum-speed handling. The offline fan planner added proposed presets and
save/restore planning, but no demonstrated missing native control. The prior
frontend comparison leaves exact slider command mapping unresolved. No new
physical equivalence is claimed. The planner and tests remain in Git at
`4225c93487aeb8c690c8a1e78932faf88f8e7c34`.

The historical Useful Macros script explicitly leaves native START_PRINT and
END_PRINT in place. Its other entries wrap calibration, motion and chamber
operations. The native START_PRINT caller is also recorded in prior source
analysis. No distinct need for those wrappers has been established.

## Option 06 - offline source review

The public Creality F008 reference defines native M106/M107 with per-channel
minimums and Qmode behavior. The historical helper fan script directly writes
pins and modifies the native include list. The new offline planner delegates to
the native commands and refuses unsupported Qmode or ambiguous values. Live
firmware equivalence remains unverified. [Development record](../option06-fans-control-development.md)

## v69 physical acceptance - 17 December 2026

One guarded update installed 0.3.66-dev / recovery v69 with the approved digest.
Native readiness, both frontends, camera health and both JPEG routes passed.
The reference and retained recovery identities were preserved and no checked
journal remained. Performance failed at 90.448 s complete and 1.221 s startup.
[Scoped physical report](../v69-physical-acceptance.md) includes the two complete
structured stock timing records. No hardware operations or feature cycles ran.

## Critical-path source review — 17 December 2026

The v68 route verifier can reuse unchanged descriptor identities within the
update, while ROM verification can fall back to a full ROM collection if its
read-only mount identity is unavailable. The retained trace does not establish
which path or resource caused the post-publication delay. Three independent
health workers previously loaded the same bootstrap. The corrected path shares
that import while retaining separate feature profiles and live probes.
See the [source review and fixture measurements](../v69-critical-path-correction.md).

## v68 physical acceptance — 17 December 2026

Direct guarded update and read-only post-checks confirmed Core 0.3.65-dev /
recovery v68, the approved component digest, native readiness, active add-ons,
valid JPEGs on both normal routes, unchanged reference and retained recovery
manifest identities, and no checked pending journals. The v67 and v68
recovery bundles verified. This is scoped functional evidence. See the
[physical report](../v68-physical-acceptance.md) for measured boundaries.

# Verified findings

## Shared progress display — offline

Three focused Linux checks passed for stage reporting, nested operations,
failure/cancellation and prevention of premature completion. These are source
checks and do not establish physical acceptance.

## Final acceptance read-only preflight

The selected installed core was 0.3.99-dev / v96. Native status was ready and
standby, all reported heater targets were zero, and one four-slot CFS was
connected. The CFS activity indicator remains unknown. Retained recovery verified
and no pending transaction was found. Timelapse and the three frontend/camera
add-ons were active. No physical mutation or stock audit occurred. See the
[acceptance register](../v104-physical-acceptance.md).

## Verification efficiency — offline evidence

The optimized Python walker retained the same inventory and reusable identity
evidence on three synthetic Linux fixtures. Its first and second passes were
faster on the mixed-file fixtures. The compiled prototype did not consistently
outperform it and requires an unverified target crypto library. Focused
mutation, scope and synthetic v67-to-v68 recovery tests passed. See the
[benchmark report](../v68-verification-efficiency.md). No target measurement
or physical acceptance is claimed.


## v67 performance evidence review — 17 December 2026

The retained v67 log contains stock-check totals but no subphase timings after
stdout truncation. Source review confirms live inventory, presentation and
configuration checks remain in the first pass, with identity-bound reuse in
the second. The new source-only logging change preserves bounded numeric
phase fields independently of stdout. Focused offline logger tests passed.
The recovery validator is structurally unchanged from v66 and warm Linux
fixture timings do not reproduce the target regression. The 0.663 s outside
the v67 menu's internal timer is not solely interpreter launch time. See the
[evidence review](../v67-performance-evidence.md).


## v67 controlled physical acceptance — 17 December 2026

Core 0.3.64-dev / recovery v67 was installed once from source
`959cff35b1ec9a13d5ac5f617a1979add96cc6fa`. The installed digest matched the
approved component digest. Native readiness, both frontend endpoints, both
normal-route JPEG snapshots, active add-on records, the approved reference
identity, retained recovery manifests and checked journal absence passed.
The owner standing idle report and live native state were used for the gate.

The complete update took 96.199 s excluding transfer, with 72.107 s internal.
Standalone target startup took 1.310 s. The two scoped stock checks took
19.946 s and 17.947 s. The trace shows no repeated service check after the
parallel branch. Stock subphase times were not retained. See the
[physical report](../v67-physical-acceptance.md). No hardware actions or
feature cycles were performed.

## v67 critical-path correction — source and offline findings

The v66 duplicate service verification is removed when unchanged services
were checked alongside the post-publication stock scan. Transaction-bound
metadata and mount checks remain in place. The scoped checker records separate
stock subphases, reuses only verified unchanged files, and retains live hashing
for mutable configuration. The reference manifest is read and hashed live
before its parsed validation can be reused. Focused Linux tests passed.
[CI 50033741016](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/50033741016)
passed 555 tests on each supported Python version. The 26-component candidate
archive passed isolated syntax, digest and recovery-metadata validation.
The [timing budget](../v67-critical-path-performance.md) distinguishes synthetic
measurements from physical evidence. No v67 printer measurements exist.

## v66 controlled deployment — physical result

One guarded update installed 0.3.63-dev / v66 with the approved component
digest. Native readiness, both frontend endpoints, both JPEG snapshot routes,
the approved reference manifest and retained v65/v66 bundles verified. All
three add-ons remained active and checked journals were absent. This scope
does not establish browser playback, physical CFS behavior or a full audit.
The update took 101.875 s from SSH launch to ready menu and standalone target
startup took 1.101 s. Both missed their limits. See the test register for
the complete timing boundaries and the corrected loopback snapshot probe.

## Core 0.3.63-dev / v66 — source and offline findings

The v65 trace records 47.297 s across scoped stock checks and 18.372 s stopping
and starting services. The candidate separates immutable ROM reference handling
from live native checks, reuses only identity-bound code hashes within an update,
and checks staged bytes against the original incoming hashes. Unchanged service
readiness can overlap the post-check. The menu renders before background status
collection. Physical timing and compatibility remained unverified at that
offline checkpoint. The subsequent v66 result is recorded above. The detailed
budget is in [the architecture record](../fundamental-performance-architecture.md).

## v65 controlled deployment — physical result

The installed component digest matched the approved package. Retained v63 and
v65, approved reference manifest, native Klipper/Moonraker readiness, active
Fluidd/Mainsail/Camera state and basic HTTP health were verified. No checked
transaction journal remained. Native CFS activity has no verified electronic
signal; the owner supplied the standing idle report. No CFS or motion action
was issued. Scoped stock checks passed before and after publication.

## Shared-engine v65 source review and offline evidence

The v64 camera webcam transition fell back to full registry validation, including
unrelated frontend payloads. The corrected journal-bound path verifies the camera
identity and affected resources; recovery still verifies the full registry.
An isolated Linux fixture with 1,200 unrelated frontend files measured median
registry publication at 0.1047 s before and 0.0211 s after. A 501-record history
fixture measured 0.0039 s and 0.0021 s. These are workstation measurements and
do not establish target timings. The installed v63 baseline is unchanged.

## MA05 — v64 offline performance correction

The v63 private trace recorded 21.503 s and 22.313 s for the two scoped stock
checks, 9.642 s for incoming recovery consistency, and 12.918 s for Camera
readiness. The v64 source traverses package metadata assignments once and
avoids a second hash of protected config entries already in the inventory walk.
A local Linux comparison measured recovery-package validation at 0.0885 s
versus 0.0450 s and bootstrap process/import at 0.0660 s versus 0.0466 s.
These workstation medians do not establish printer timings. The installed
baseline remains 0.3.60-dev / v63.

## MA05 - v63 physical result - 17 December 2026

The approved 0.3.60-dev / v63 update completed and the installed component
digest matched. The reference library and retained v61/v62/v63 were present.
After one Camera disable/activate cycle, all three add-ons were active and
native readiness and both frontend Moonraker routes passed. Both LAN snapshot
routes returned JPEG. Browser playback and upload behavior were not retested.


## MA05 - 0.3.60-dev offline correction

Retained v62 timings establish Camera disable at 42.481 s and activation at
96.479 s through the ready menu. The trace attributed 14.311 s to 59 activation
readiness checks and 15.927 s to base disable. Other outer time was not fully
attributed. The correction avoids repeated full-registry and stock scans on
routine activation, probes the listener before scanning processes, and avoids
duplicate source hashing and firmware detection within a core update. The
prepared v63 recovery package was checked against the retained v62 package
offline. No target performance or new hardware behavior was verified.

## MA05 - v62 physical checkpoint - 16 December 2026

The approved 0.3.59-dev / v62 update completed and the installed component
digest matched the candidate. Direct read-only checks found native readiness,
standby, all three add-ons active, no checked transaction journals, and valid
JPEG responses from both frontend ports. The updater preserved the approved
reference and retained v61; v62 was present. The Camera disable and activation
completed once through the normal menu, restoring the active state.

The private timing trace records 3.154 s standalone startup, 42.481 s Camera
disable and 96.479 s Camera activation through the ready menu. These are
physical observations. No live browser playback or hardware behavior was tested.


## Core 0.3.58 physical performance — 16 December 2026

The authorized 0.3.58-dev / v61 package installed and its 26 component hashes
matched. The ready prompt appeared after 107.948 s. All three add-ons were
disabled and reactivated in order, and the final read-only checks found native
readiness, active feature state, valid JPEG snapshots on both frontend ports,
and no pending journal. These checks do not establish new live browser playback.

Source review found that camera route activation used a comprehensive stock
check after publishing the route. A later comprehensive PASS record was at
least approximately 188 s after the route file's publication timestamp. The
offline correction uses the existing operation-scoped checker, which still
checks the exact registered native route. Initial receipt capture retains its
comprehensive check. The service supervisor also validated all installed
files and loaded the distribution again during dependency waiting. The offline
correction verifies the enabled feature and recovery support before use, with
distribution validation retained at the server or route publisher. The exact
contribution of each duplicate check to Fluidd/Mainsail readiness was not measured.

The startup trace showed 0.702 s in validated history and 1.574 s in bootstrap
initialization. Unused startup imports were deferred in the offline candidate.
The actual printer startup and lifecycle limits remain unverified for that
candidate. Recovery menu labels were incorrectly reset after a feature action
and now retain their existing availability check.

## Core 0.3.57 physical update and Fluidd stop — 16 December 2026

The authorized 0.3.57-dev / v60 update installed successfully. Installed bootstrap
and feature-service hashes matched the approved archive. The updater reported
106.433 s and the ready prompt appeared at 112.895 s including SSH startup.
Native readiness and scoped endpoint checks passed. The first Fluidd disable
timed out in the registered stop command and rolled back to the active mount;
the menu reported 92.147 s. No transaction journal remained.

Source review shows the init stop hook restores the route and the lifecycle
also restores it explicitly. The exact share of rollback time attributable to
each step was not measured. The offline correction reuses the verified procd
stop path and performs route restoration once in the transaction.

## CFS recovery and lifecycle source review — 16 December 2026

**Owner report:** stuck white filament was removed and the CFS returned to
loaded/ready without a software change. This supports a mechanical
obstruction as the observed recovery, not an independently proven cause for
every earlier symptom or a new four-slot test. No add-on isolation was run.

**Source review:** the old Fluidd stop invokes a route-restoration callback
before the core updater prepares the route again. The candidate stops only
the exact registered, live procd instance during the verified core journal,
then verifies the unchanged mount and HTTP response. Normal stops retain the
restoration hook. Camera disable previously checked the process immediately
after procd returned; the candidate waits up to the existing 10-second
termination timeout and verifies the process and listener absence. The
historical log does not prove whether the process would have exited later.

## MASTER ASSIGNMENT 05 — log and CFS incident evidence boundary (13 December 2026)

**Directly reviewed supplied artifacts:** `moonraker.log` records an OrcaSlicer
WebSocket identification, a successful HTTP 201 file upload, then HTTP 400
from `/printer/print/start`. Klippy logs the case-insensitive virtual-SD
file-list lookup failing for `Christmas Star - Center Pin_PLA_21m16s.gcode`;
the error handler then dereferences `current_file` while it is `None`, raises
an internal `SDCARD_PRINT_FILE` error, and shuts Klipper down. The pre-request
print status was standby with an empty filename. A second upload/start attempt
is logged after Klippy had already shut down. The upload access log does not
include multipart `root`/`path` or the upload response body, so the exact
published root and reason the indexed file was missing are not established.

**Owner-reported post-restart event:** after restarting Klipper and Moonraker,
the native CFS initialization test retracted slot-1 white filament completely
out of the CFS; slots 2–4 tested correctly. The supplied Klippy log ends at
04:13:55 on 13 December, before that restart, and cannot corroborate the event
or identify its command source. Pre-incident `GET_BOX_STATE` lines are periodic
status polls and contain no CFS actuation command. The source-reviewed Helper
Script CFS metadata integration queries native Moonraker's `box` object
read-only; this is evidence against a direct add-on CFS command, not proof
excluding every indirect contribution.

**Conclusion:** the upload/start logs support a failed file lookup and Klipper
error-path defect before print start. They do not support successful execution
of print-start G-code or its CFS selection logic, and do not establish that the
failed request caused the later restart-time retraction. Native initialization,
stale CFS state, service recovery, and a slot-specific sensor/mechanical issue
remain unclassified without the post-restart logs/state. No physical test or
printer operation was performed.

The previously reviewed stock implementation assigns CFS initialization to
Creality's native device-manager/Klipper integration and compiled box wrapper;
Moonraker exposes the generic Klipper `box` status object rather than a
Moonraker CFS initializer. The collected editable shim and compiled symbol
strings do not disclose the slot initialization order or restart-time
mapping lifecycle. This historical source finding cannot establish whether
native restart caused the owner's slot-1 retraction.

## MA04 continuation — integrity metadata and Orca agent review (12 December 2026)

The accepted physical baseline is Core 0.3.54-dev / Recovery v57. The
previously measured update took 112.989 seconds through the interactive menu:
under the 120-second maximum, over the 30-second preferred goal. Its retained
trace shows the mandatory operation-scoped pre- and post-publication stock
checks took 27.364 s and 26.542 s respectively. No phase was removed or
retested physically in this continuation.

The latest menu startup records are 3.415 s and 2.603 s. They were consecutive
launches, but no cache-state controls or cold/warm markers were recorded. The
first exceeds the 3-second maximum; the second is within it. Phase timings vary
non-uniformly, so the pair does not establish that cache warming caused the
difference. The historical 5.739-second report remains untraceable.

Operation-scoped pre/post checks passed on the target, but they are not a
comprehensive audit. The menu’s `Stock integrity: NOT AUDITED` remains correct
for current comprehensive status. This source update reads and validates the
private chained history, verifies the exact owned reference-history module
before loading it, then displays the latest recorded result, scope, and UTC
time in a second line explicitly marked historical and not current. A legacy
entry with only `returncode` can show the derived result but its scope is
`UNKNOWN`. The update writes explicit `PASS`/`FAIL` and
`operation-scoped`/`comprehensive` metadata for future integrity history
events. It never uses a historical result as a current stock verification or
operation guard. Focused offline tests pass 43 UI tests and the specific
history-scope writer test; physical deployment and startup timing impact are
not verified. Published commit `56b672464299a45a3b97e4a63231d2402ed8f1f8`
passed Actions run `49036984200`: 498 tests on Python 3.9.25 (34.378 s) and
498 on Python 3.15.2 (51.372 s).

Read-only inspection of installed OrcaSlicer reports `02.00.00.31`; the
installed OrcaSlicer DLL contains `moonraker`, `crealityprint`,
`printer_agent`, and `use_printer_agents` identifiers. The saved 4409 connection
is assigned `crealityprint`, and retained application logs show Creality-only
upload/server-info calls receiving 404. Official OrcaSlicer documentation
describes built-in Moonraker agent ID `moonraker`, the optional printer-agent
mode toggle, and the Printer Agent preset dropdown. The correct API pairing is
the Moonraker agent with the standard native Moonraker API on 4409 (or direct
native port 7125); existing target evidence already verified standard uploads
on both frontend proxies. This is a client configuration correction, not a
reason for Creality API emulation. The installed UI’s selectable entry and a
new Orca upload are not verified; no Orca settings or owner desktop were
changed. See [OrcaSlicer Printer Agent documentation](https://github.com/orcaslicer/orcaslicer/wiki/printer_agent)
and the [Moonraker agent source](https://github.com/OrcaSlicer/OrcaSlicer/blob/main/src/slic3r/Utils/MoonrakerPrinterAgent.cpp).

## Master Assignment 04 — physical .54/v56 update and metadata (12 December 2026)

The authorized archive from commit `24f12e47b311c23f5094285154f4d14bf1f42685`
installed Core 0.3.54-dev and recovery v56. The update completed and returned
to the menu; operation-scoped native integrity checks passed before and after,
and the approved reference remained unchanged. The installation then reported
Fluidd 1.38.1, Mainsail 2.19.0, Camera/go2rtc 1.9.15 active; native Moonraker
and Klipper ready; printer standby/idle Ready; HTTP 200 on 4408, 4409, and
7125; no known transaction journal.

The interactive menu showed all requested metadata: firmware build status
`PHYSICALLY VERIFIED` from the approved reference, printer `STANDBY`, CFS
`1 CONNECTED`, capacity `4`, and stock integrity `NOT AUDITED`. The `NOT
AUDITED` label is not an integrity pass. Live video was not freshly observed
after this update; prior simultaneous browser acceptance remains historical
evidence. The complete update exceeded the performance limit (see known
failures and the test register); it is not an accepted performance result.

## Master Assignment 04 — .54/v55 rollback and readiness correction (12 December 2026)

The owner-authorized .54-dev/v55 physical update safely rolled back after
Fluidd scoped readiness timed out. The actual defect was a missing transaction
context: `manage_registered_addon_services()` called the scoped
`procd_health()` path with `verified_transaction=True` but omitted the already
verified ownership-registry and mount-identity snapshot. That path correctly
failed closed and reported unhealthy until its 45-second bound; it was not a
Fluidd runtime defect. The correction securely reloads/validates the live
registry, requires equality with the transaction snapshot, checks selected
feature state, verifies mount identity, and passes the snapshot into each live
health probe. The previous RecoveryManager-only condition was unnecessary when
those validated transaction values are present.

Nine focused tests pass in 0.321 seconds on Ubuntu WSL/Python 3.14.4 in a
root-owned ext4 Git-archive checkout. The tests cover affected/unaffected
service handling, required transaction context, shared scoped health, bounded
Fluidd readiness, and restart after recovery. An initial run from `/mnt/c`
failed the package ownership guard as expected; that invalid test environment
was not used for results. The correction was committed as `184ffdd` and passed
Actions run `49001351835` on Python 3.9.25 and 3.15.2. The corrected .54/v55
package safely stopped before publication because its recovery-support bytes
did not match the already retained immutable v55 bundle. This verifies that
the guard rejects a version collision; the exact candidate has not installed.

Recovery version v56 is required for the changed support bytes while preserving
v55. This is a version identity change, not authorization to overwrite or
remove any retained recovery bundle.

The focused `test_core_update_uses_incoming_recovery_store_and_preserves_old_bundle`
passes 1/1 in 0.272 seconds on Ubuntu WSL/Python 3.14.4 in a root-owned ext4
Git-archive checkout. It exercises publishing the incoming recovery version
while retaining the previous bundle byte-for-byte. The v56 target package and
CI run are pending.

After target rollback, read-only status showed the prior .53-dev/v54 core,
standby/Ready/Klipper-ready, CFS connected with four slots, and HTTP 200 on
4408/4409/7125. Both frontend snapshot routes returned valid JPEG images. This
did not newly verify advancing video in a browser. The prior accepted
simultaneous live-video result remains historical evidence.

## Master Assignment 04 — performance continuation (12 December 2026)

Current source candidate core `0.3.54-dev` / recovery `v55` passes the focused
service, Fluidd presentation/update, and menu metadata regressions 87/87 in
0.321 s on Ubuntu WSL/Python 3.14.4 from a root-owned ext4 Git-archive fixture.
Readiness reuse occurs only after complete affected-feature verification while
the operation lock is held, and the fast path checks the current UDISK mount
identity before reusing the snapshot. Core update presentation consumes the
already verified registry only after unchanged install-tree and mount checks;
its exact Fluidd asset, route, native-reference, and derived public-tree
validation remains in place. These are source/test findings, not measured
target savings.

The consolidated local suite also passed 493 tests with eight existing
Node.js-dependent skips in 30.814 seconds on Ubuntu WSL/Python 3.14.4 from a
root-owned ext4 archive fixture. The skips are environment-dependent; they are
not reported as passes. Commit `573c3d5` passed GitHub Actions on Python
3.9.25 and 3.15.2. Its exact 3,289,973-byte source archive has SHA-256
`149521a5b63bee7077cec2b20e37f4e2a028cfd50bca5b04f82de02faa427b07` and its
included bootstrap, service helper, and handover bytes were compared with the
reviewed source.

Fresh read-only target preflight confirmed .53/v54, matching native firmware
values, standby/Ready/Klipper-ready, connected CFS with four slot entries, no
known transaction journals, and HTTP 200 on 4408/4409/7125. An existing
interactive menu process is attached to a target terminal; its session owner is
not established. The candidate was not transferred or installed.

The source-history review confirms: `f7ce0f8` separated menu presentation
from startup integrity scans and removed live state probes; `8266cc0` restored
device facts but explicitly set firmware build validation to `NOT AUDITED`
and left printer/CFS runtime facts absent; `269058b` reintroduced approved-
reference build classification, a single bounded live Moonraker query, and
explicitly unaudited stock status. `7cdca2e` routed an existing installed
launch directly to the read-only menu path. The historical 5.739-second
startup has no raw invocation or phase trace, so the exact unaccounted interval
cannot be attributed. A separate .53/v54 target observation reached the first
prompt in 2.900 s and emitted registry, identity, live-query, and render phase
timings; they were not a complete additive decomposition.

Menu fields retain distinct provenance: reference-derived build class is
labeled cached; printer/CFS status is live and becomes `UNKNOWN` on failed or
malformed native responses; stock integrity remains `NOT AUDITED` because the
available historical records lack reliable scope/freshness/invalidation
metadata. None of these display values satisfy or bypass transaction guards.

## Master Assignment 04 — scoped procd registry transition (12 December 2026)

Source review of the .52 production disable path found that `atomic_registry_update`
performed full ownership-content validation on the current registry, proposed
registry, staged JSON, and published registry. Fluidd/Mainsail lifecycle code
already holds the operation lock, writes a durable journal bound to the prior
registry digest and exact prior feature record, and performs affected-feature
verification before and after the lifecycle operation.

Candidate .53 adds a narrow fast path only for one exact Fluidd or Mainsail
active/disabled transition, with no legacy process record and unchanged feature
payload/metadata. It requires the matching `prepared` procd journal, exact
resource allowlist and prior-registry binding; it structurally validates all
registry metadata, verifies the affected feature's owned contents and exact
registered service resources, and confirms the journal still matches before
publication. Any absent/malformed/mismatched journal, other feature, or other
registry delta retains full content verification. Focused offline tests pass
5/5 in 0.263 seconds under Ubuntu WSL Python 3.14.4/root from an ext4 archive
fixture. This is source/test evidence, not a measured physical performance
gain.

The installed .52 menu metadata was observed at a 2.705-second first prompt:
firmware build classification was labeled as from the approved reference,
printer standby and CFS connection/capacity came from a live bounded native
query, and stock integrity remained `NOT AUDITED`. The earlier 5.739-second
startup has no retained phase trace; no original phase can be inferred.

## Master Assignment 04 — Mainsail lifecycle timing (12 December 2026)

During a controlled non-motion target test, the production Mainsail disable
operation returned to the menu in 24.753 seconds and reactivation in 53.274
seconds. Disable exceeded its 15-second maximum; activation met the 60-second
maximum. Mainsail was left active. A separately measured update took 95.119
seconds, including a 13.782-second static transaction. The 78.027-second sum
of separately measured disable and activation is close to, but does not exactly
partition, the update's 81.337 seconds outside its inner timer.

Read-only checks on the target measured native state/API probes below 0.2
seconds, feature-scope verification at 1.734 seconds, Mainsail distribution
validation at 1.517 seconds for 193 files, and the Mainsail process probe at
0.183 seconds. Registry content validation was 4.117 seconds; metadata-only
validation was 0.565 seconds. These timings show that the named probes do not
individually account for the operation duration. The procd stop command is
bounded to 20 seconds in source and post-start readiness to 45 seconds; exact
target consumption was not captured in the preceding run.

Candidate .52-dev/v53 adds operation-level procd stop/start and readiness timing
with attempt counts, and uses the selected feature name in the disable prompt.
72 focused offline procd, lifecycle, and Mainsail tests passed on Ubuntu WSL
Python 3.14.4 in 0.717 seconds on a root-owned ext4 scratch checkout. This is
source/test evidence only; the candidate is not yet installed and no target
performance gain is established.

The candidate additionally skips Mainsail lifecycle mutation only when its
verified pinned incoming payload exactly equals the active ownership record by
version, complete path set, digest, and mode. It repeats relevant ownership
validation while holding the operation lock and refuses to skip with a pending
transaction. The consolidated focused run passed 75 tests in 0.945 seconds.
Read-only target evidence reports Mainsail 2.19.0 active, the installed
manifest's package digest equal to the pinned official digest, 193 assets, and
the installed server source hash equal to both its ownership entry and the
candidate source. These observations support applying the exact no-op guard;
the actual no-op menu timing has not yet been measured.

## Master Assignment 04 — restore truthful menu metadata (12 December 2026)

Source history shows that commit `f7ce0f8` deliberately separated menu
presentation from operation integrity checks: it replaced the startup full
checker and dynamic state probes with registry metadata and `NOT AUDITED`.
Commit `8266cc0` restored detected device facts, but then explicitly replaced
the detector's firmware build classification with `NOT AUDITED` and left
printer state/CFS absent. The removal was motivated by startup responsiveness;
the expensive startup stock scan must stay removed.

The corrected menu displays the validated firmware build classification from
the approved reference as a **cached reference** and retains the native
firmware conflict/untested behavior. It makes one bounded read-only native
Moonraker query for `print_stats.state` and `box`, then displays live printer
state, CFS status, and capacity using the existing CFS validator. It does not
use these presentation values for an operation's safety gate. If the query is
unavailable, oversized, malformed, or missing a field, that value remains
`UNKNOWN`.

Stock integrity remains `NOT AUDITED (no live scan at startup)`. The older
chained history stores an integrity-check return code but does not reliably
store its scope or a cache freshness/invalidation key. Therefore no historical
result is presented as current and no cache participates in any mandatory
integrity guard.

A read-only query against the printer accepted the combined `print_stats.state`
and `box` request in 372 ms and returned `standby`; it confirmed the `box`
object was available. This query did not independently verify the parsed slot
capacity. Synthetic parser/UI coverage passed separately as recorded in the
test register.

The first 0.3.50-dev / recovery-v51 physical update attempt was rejected before
publication because the incoming bootstrap changed bytes included in the
retained recovery-support manifest. Core 0.3.51-dev / recovery v52 is the
corrected source candidate. During the failed attempt, the updater's preflight
had already verified the existing ownership tree and live stock. Since no
publication occurred, a matching tree/mount identity is sufficient to preserve
that transaction-scoped evidence; a mismatch escalates to full verification.
The 3-test focused rollback suite passes in 0.690 s on Ubuntu WSL/Python 3.15.2.
CI and target timing for .51/v52 remain pending.

## Master Assignment 03 — active Fluidd overlay caused a false stock mismatch (12 December 2026)

The target attempt of Core 0.3.48-dev / recovery v50 stopped before
publication after the Fluidd presentation phase took 188.111 s. The error
“Active and ROM native Fluidd differ from the approved reference” came from
comparing `/usr/share/fluidd` while Full Fluidd was intentionally bind-mounted
there. The ROM tree and the registered read-only native-view mount are the
valid native evidence while that presentation is active. This identifies a
verifier defect; it does not establish a native Fluidd file change.

The correction verifies the active Full Fluidd source/target pair and the
registered native-view digest; partial mount pairs fail closed. When no route
mount is active, it compares the visible native tree and ROM to the same
reference digest. Routine metadata preparation now calls
`validate_reference_manifest()` rather than rehashing all reference trees;
the update's operation-scoped incoming stock check and retained recovery
verification remain mandatory, while explicit integrity audits and recovery
retain full content hashing. Nine focused Fluidd lifecycle/presentation tests
passed on workstation Python 3.15.2 in 0.042 s. Commit
`bec068771101ba7306d8bac1d9a8792089d9ec3d` passed Actions run `48921123789`
with 478 tests on both Python 3.9.25 and 3.15.2. The correction was then
installed as core 0.3.49-dev / recovery v51; both frontend servers delivered
the activation script, and independent simultaneous headless desktop browser
contexts displayed advancing 1920x1080 live video. Snapshot routes on 4408 and
4409 returned JPEGs. See the latest test-register entry for exact samples,
scope, and the two update timing failures.

Source review of legacy `scripts/camera.sh` at commit
`2cc1e1b9bc72bb9a4caa7a11ca7867df3c5f1cb7` confirmed that its dashboard
activation method was to set the client-only `enabled` flag in each frontend's
Vuex webcam array after the app initialized. It also modified official frontend
index files and native startup/nginx resources. The current target uses the
same frontend-state concept narrowly for the exact registered camera, delivered
by the owned servers; it does not rely on the legacy official-file edits or
startup hooks. This is a source comparison, not a new execution of legacy code.

## Master Assignment 03 — Fluidd presentation digest refresh defect (12 December 2026)

The 0.3.47-dev / recovery-v49 target update failed closed with the updater's
exact staged-tree guard: the derived Fluidd tree's digest differed from its
registered presentation manifest. Source review confirms the updater helper
returned early whenever an active Fluidd registry record already contained a
presentation. The candidate mount publisher added the owned dashboard script
and correctly changed the derived tree, but the staged registry retained the
old `public_tree_sha256`. The updater verified rollback to the prior core.
This was an updater metadata-refresh defect; it is not evidence that the mount
digest check is wrong. The available record does not preserve the complete
elapsed time for this failed attempt.

Candidate 0.3.48-dev / recovery-v50 recalculates the presentation during core
update. It accepts a change only to `public_tree_sha256` when every other
presentation identity field matches; otherwise it fails closed. An identical
presentation remains a no-op. Four focused Linux tests passed in a root-owned
WSL scratch archive: the core-update transaction/registry fixture (0.232 s,
including a 0.149 s synthetic updater transaction), digest-refresh/no-op test
(0.003 s), legacy migration metadata (0.002 s), and the Mainsail lifecycle
legacy metadata fixture (0.001 s). These workstation fixture times are not
printer performance evidence. Initial Actions run `48916885270` failed on both
Python jobs only because the latter fixture still returned incomplete
presentation metadata; that fixture now models the complete validated shape.
Corrective commit `4cfd2592087220cf25d60843fe9d8d324f4eee40` passed Actions run
`48917334017` with 475 tests on both configured Python versions. No new
physical update has run for this correction. Installed dashboard delivery and
live camera playback remain unverified.

## Master Assignment 03 — installed dashboard delivery and correction

Direct read-only HTTP checks on the target found that port 4408 served a Fluidd
index referencing only the authentication bridge; requesting the camera
activation script returned that same HTML fallback. Port 4409 returned 404 for
the activation script. These responses show the candidate dashboard script was
not being delivered by the installed services, despite earlier browser tests
that had manually injected it.

Source review found `_activate_fluidd_route()` published the derived static
tree with only `AUTH_BRIDGE_PATH` and `AUTH_BRIDGE_JS`; the owned server module
also defines the camera dashboard script, but the mount helper had no way to
publish additional fixed helper scripts. The pending correction passes that
specific script as an additional owned file, inserts its same-origin script
tag into the derived index, and includes the bytes in the precomputed tree
digest and exact publisher verification. It does not modify official Fluidd,
native nginx, Moonraker, the webcam record, or camera transport.

The recorded .45 Fluidd feature transaction took 14.887 s; complete operation
through the menu prompt took 424.201 s and failed the 60 s maximum. The logs do
not isolate the excess. The service activation source change removes a repeated
full Moonraker source classification in favor of bounded API readiness after
native process/state and feature-scope checks, but this is not yet measured on
the target. Eight focused offline tests passed in 0.014 s on Ubuntu WSL/Python
3.14.4. At that checkpoint, .47/v49 was pending; it later passed CI and its
target update rolled back on the stale presentation digest (see the current
finding above).

## Master Assignment 03 — dashboard activation and readiness correction (12 December 2026)

The dashboard activation correction is published in commit
`145257446a664239072442f1a0e7cd6ed085e70f`; Actions run `48905249763` passed
470 tests on Python 3.9.25 and 3.15.2. The target runs core 0.3.44-dev / recovery
v46 after a 90.839-second transactional update that preserved the approved
reference.

The subsequent Fluidd update preflight took 171.946 seconds through the
confirmation prompt and was cancelled before mutation. Source review found a
duplicate full Moonraker source-tree inspection in the menu preflight. The
local 0.3.45-dev / recovery-v47 correction uses a bounded native API readiness
probe after retaining idle, native-service, and feature-scope ownership checks.
Five focused tests passed locally in 0.029 seconds. Correction CI and target
installation are pending; no claim is made that the feature preflight now
meets its physical time limit.

## Master Assignment 03 — dashboard activation root cause and target-browser evidence (11 December 2026)

Read-only inspection of the installed target showed that the Fluidd dashboard's
camera card and Mainsail's webcam dashboard panel were already visible in their
respective saved layouts. Both frontends received the same native Moonraker
`Stock First Camera` webcam row. The row did not include the frontend-only
`enabled` field because Creality Moonraker normalizes its webcam responses; the
frontend therefore did not instantiate the dashboard player by default.

Fluidd v1.38.1 had an additional URL-shape incompatibility. With the row's
`/go2rtc/api/webrtc?src=k2plus`, the browser requested
`/go2rtc/api/api/ws?src=k2plus` and the target returned 404. In a headless
browser against the live target, the client-side base
`/go2rtc/?src=k2plus` generated `/go2rtc/api/ws?src=k2plus`, upgraded with HTTP
101, and played advancing 1920x1080 video. Mainsail v2.19.0 retained the
registered `/go2rtc/api/webrtc?src=k2plus` URL, generated
`/go2rtc/api/ws?src=k2plus&media=video`, upgraded with HTTP 101, and played
advancing 1920x1080 video.

The candidate activates only the unique reserved `Stock First Camera` row with
the exact `webrtc-go2rtc` service and fixed `k2plus` snapshot/source. It sets
the missing `enabled` flag in frontend memory. It applies the base-URL change
only to Fluidd's client-side copy; it does not change Moonraker's record, any
official Fluidd/Mainsail file, camera transport, or authentication. When the
two dashboards ran in separate active headless Chrome processes, both streams
continued advancing simultaneously over the same six-second sample (6.012 s
and 6.014 s at 1920x1080). The first same-process multi-tab probe left Fluidd
backgrounded and it did not create its WebRTC socket; separate active headless
contexts removed that test artifact. The UI-only browser test does not yet
verify the candidate HTTP script served by the printer; that remains pending
after transactional frontend updates.

The correction is served as a small same-origin script from the independently
owned frontend response server, injected into a derived entry document before
the official application bundle. The official assets remain byte-identical.
This depends on the tested Vuex store paths in Fluidd 1.38.1 and Mainsail
2.19.0; a future frontend release must retest the store shape and fail closed
if it changes. Source and focused offline tests are candidate evidence; target
installation and native camera coexistence remain pending.


## Master Assignment 02 — v43 physical timing and targeted service correction (11 December 2026)

The directly recorded update of core 0.3.41-dev / recovery v43 completed
atomically, but failed the performance limit: update transaction 156.791 s and
ready-menu return 158.204 s. It is not described as an interrupted or failed
installation. The measured distribution included Fluidd stop 17.957 s, the
Fluidd route transaction 32.132 s, service-readiness aggregate 52.851 s
(Camera 17.428 s, Fluidd 15.183 s, Mainsail 13.904 s), and operation-scoped
live stock checks 23.062 s before publication and 17.604 s after it. Aggregate
and per-service timers overlap.

Other measured transaction phases were incoming component hashing 0.122 s,
syntax validation 5.150 s, preflight 1.852 s, ownership verification 4.813 s,
tree identity 1.088 s, recovery identity 0.004 s, service comparison 0.018 s,
transaction identity 0.794 s, route preparation 0.001 s, protected-reference
check 0.017 s, core staging 0.496 s, reference staging 0.268 s, prepublication
recheck 0.164 s, staged verification 0.192 s, reference identity 5.697 s,
recovery publication 1.708 s, prepublication root identity 0.459 s, feature
tree check 0.374 s, stage durability 0.066 s, relocated-feature verification
2.792 s, registry metadata 1.066 s, incoming transaction identity 0.733 s,
root exchange 0.006 s, postpublication transaction verification 1.358 s,
reference comparison 0.020 s, service start calls Camera/Fluidd/Mainsail
0.570/0.511/0.730 s, history append 1.192 s, journal work 0.009 s, and
cleanup 0.316 s. These component timers are not guaranteed to be disjoint from
aggregate stop/route/readiness timers; the updater's 156.791 s total is the
authoritative elapsed transaction measurement.

Source tracing found avoidable add-on work: the feature-service helper was
declared a runtime dependency of Camera and Mainsail even though their procd
supervisors exec into separate server programs; only Fluidd's persistent route
supervisor depends on that helper. Also, the core transaction already prepares
and verifies the registered Fluidd route before service startup, but the
Fluidd supervisor republished it unconditionally. Candidate 0.3.42-dev / v44
narrows the service-impact mapping to Fluidd and makes the supervisor skip
publication only when the exact registered route passes its health predicate.
If the route is absent or unhealthy, normal activation remains in place.

Focused offline checks passed 5/5 on Python 3.9.25 (0.439 s) and Python 3.15.2
(0.422 s). The checks cover changed service selection, the healthy/unhealthy
Fluidd route startup branches, and existing bytecode suppression. This is not
physical performance evidence for v44.

The final consolidated local suite passed 463 tests on both supported Python
versions: 459 passed, with four existing Node-dependent cases skipped because
Node.js is unavailable in this local WSL session. Test-run times were 23.821 s
on Python 3.9.25 and 25.784 s on Python 3.15.2 (wall times 24.248 s and
26.241 s). The suite ran from a root-owned isolated scratch archive with a
temporary Git index, so the tracked-source archive/line-ending test was
included. CI remains necessary to run those Node cases.

The earlier unregistered service `.pyc` report is not present at this
checkpoint: both exact candidate paths are absent/unregistered and a managed
tree read-only search found no `.pyc`. No artifact was changed in this
checkpoint; its provenance cannot be independently established from current
absence. Existing launchers and Python entry points set `-B`,
`PYTHONDONTWRITEBYTECODE`, and/or `sys.dont_write_bytecode` before executing
managed code. Do not claim a historical causal origin without the original
artifact and execution trace.

## Master Assignment 02 — v42 physical result and scoped-health timing defect (11 December 2026)

Commit `8680fc3e906a76899d7ddc6003a5ecb1e7de8784` passed GitHub Actions run
`48877557236`: all 459 tests passed on Python 3.9.25 and 3.15.2, with no
skips. Its exact source archive was 5,406,720 bytes with SHA-256
`bb223c53e82d3fb8c43e55c4ed32a6977184996a6276e431042234cd745ab40a`.

The target update to core 0.3.40-dev / recovery v42 completed in 89.957 s;
the ready menu was available approximately 91.147 s after operation start,
under the 120 s maximum. The approved stock reference passed its transaction-
scoped pre/post checks and byte-identity comparison. v41/v42 recovery bundles
remain retained. Read-only postchecks found native Moonraker/Klipper ready,
standby/Ready print state, active registered Fluidd/Mainsail/Camera, HTTP 200
on 4408/4409, no core/feature journal, and no `.pyc` in the checked managed
tree. These observations are not a fresh comprehensive stock audit or
physical motion, print, reboot, or camera-viewing acceptance.

Update phases included input hashes 0.161 s, syntax validation 4.676 s,
preflight 1.888 s, ownership verification 5.254 s, live native stock checks
22.142 s pre-publication and 20.052 s post-publication, stage 0.411 s,
recovery publication 1.521 s, feature relocation/verification 3.798 s,
post-publication transaction verification 2.133 s, registered Camera
readiness 8.319 s, Fluidd readiness 7.532 s, Mainsail readiness 7.653 s,
permanent history 0.495 s, and cleanup 0.303 s. The aggregate add-on start
timer was 8.525 s and overlaps per-service timing; these values must not be
summed.

Normal menu startup/render measured 0.497/0.038 s. Mainsail health completed
through the ready menu in 4.638 s. Fluidd health took 5.552 s, exceeding the
5 s maximum by 0.552 s; its native-readiness and owned-feature subphases were
0.169 s and 2.638 s. Source review found redundant whole-registry metadata
validation: the menu revalidated before the health action, scoped health
revalidated the same snapshot, and post-action menu refresh loaded it again.
The current offline candidate reuses the already validated registry snapshot
within a single scoped health call and skips refresh after a read-only health
or cancel action. It retains the full structural validation before scoped
ownership checks, exact feature metadata/path checks, live route/process
checks, and native Moonraker/Klipper readiness. Focused offline tests pass 6/6
on Python 3.9.25 (0.010 s) and 3.15.2 (0.008 s). The final offline suite
passes 461 tests, 457 passed and four existing environment-dependent skips on
each version (24.219 s / 25.649 s). These runs used a root-owned Linux scratch
copy; the Python/shell source line-ending check also passed. The correction's
CI, package, and physical timing are not yet verified. Submenu-open and first-
install performance remain unknown; the final camera health output was not
reliably captured and is not reported as passed.

## Master Assignment 02 — v41 target update and confirmed service-impact defect (11 December 2026)

The v41 update installed core 0.3.39-dev / recovery v41 on the physical
target. The operation completed but took 123.603 s, a performance FAIL against
the 120 s maximum. Phase logs measured input component hashes 0.169 s, syntax
4.793 s, preflight 1.664 s, initial ownership check 5.911 s, tree identity
0.589 s, repeated metadata identity 1.093 s, live stock check before
publication 20.532 s, staged components 0.348 s, reference staging 0.161 s,
staged verification 0.237 s, reference identity 5.769 s, recovery publication
1.395 s, feature relocation/metadata approximately 3.6 s, prepublication
identity 0.699 s, staging durability 0.056 s, post-publication transaction
verification 1.003 s, post-publication live stock check 16.896 s, reference
comparison 0.012 s, permanent history 0.725 s, journal work 0.014 s, and
cleanup 0.314 s. Service timers measured Fluidd stop 17.267 s, Fluidd route
publication 16.262 s, Fluidd readiness 4.230 s, aggregate service start
22.203 s, Mainsail readiness 5.240 s, and Camera readiness 6.002 s; aggregate
and per-service timers overlap and must not be summed. The Fluidd work was
unnecessary: the source-to-installed component mapping in
`CORE_SERVICE_RUNTIME_IMPACTS` was keyed by the destination path, while its
resolver expects source-relative keys from `SOURCE_COMPONENTS`.

The correction uses `scripts/stock-first-mounts.py` as the map key and adds a
focused test proving the mapping resolves and unchanged Fluidd/Mainsail/Camera
runtime components produce an empty affected-service set. That test passed on
Python 3.9.25 (0.023 s) and 3.15.2 (0.022 s). A separate read-only target
check found core 0.3.39-dev / recovery v41, Moonraker print state `standby`,
idle timeout `Ready`, and no core-update journal. This does not constitute a
comprehensive stock audit or physical frontend/motion acceptance.

## Master Assignment 02 — v40 target outcome and v41 focused verification (11 December 2026)

The v40 target update completed and left core `0.3.38-dev` installed. It
recovered the existing schema-2 journal in 210.760 s, then spent 196.612 s in
the update itself; combined invocation time was 407.372 s. The update therefore
failed the 120-second performance limit. Afterward the target reported idle
`standby`/`Ready`, native Klipper ready, HTTP 200 on Full Fluidd 4408 and
Mainsail 4409, and successful scoped health checks for Fluidd (4.068 s through
menu return), Mainsail (4.451 s), and Camera (3.429 s). No `.pyc` was present
under the managed installation at the checked paths; native camera, nginx,
Moonraker and Klipper processes remained present. These are direct observations
from that update window, not a new verification of motion or printing.

The timing breakdown attributes the main avoidable update costs to registered
service stop/restart and Fluidd-route restoration/readiness (17.426 s to stop,
30.315 s route activation, and 53.820 s aggregate readiness), duplicated
ownership checking (6.233 s initial, 3.518 s before publication, plus an
ownership pass inside live-check handling), and post-publication verification
(19.689 s). Operation-scoped live-stock integrity took 23.025 s; stock
reference identity 5.380 s; package component digests about 0.5 s combined;
core staging 0.367 s; approved-reference staging 0.151 s; independent recovery
publication 0.974 s; feature relocation/verification 3.066 s; history append
1.157 s; atomic root exchange 0.008 s. Other measured phases were syntax
3.711 s, preflight 1.791 s, staged verification 0.175 s, prepublication
ownership 3.518 s, registry metadata validation 1.102 s, core-stage durability
0.059 s, service stop action 17.426 s, post-publication check 19.689 s, and
journal/cleanup below 0.5 s each. Some service phase totals include concurrent
per-service subphases and should not be added together. The authoritative timer
remains 196.612 s excluding the distinct recovery invocation.

Candidate `9767eb1` (core 0.3.38-dev/recovery-v40) CI passed, and the package
was installed. Source now advances to core `0.3.39-dev` / recovery `v41`:
metadata/mount identity is checked under the operation lock to reuse the
initially verified ownership hashes, staged content and moved features remain
hashed, the protected reference is compared byte-for-byte, and post-publication
verifies exact staged tree/root/registry identity while retaining the
operation-scoped native stock check before and after publication. A bootstrap-only change leaves feature runtime
dependencies unchanged, so their daemons remain running with readiness checked
after the exchange. Ten focused offline tests pass on Python 3.9.25 (2.320 s)
and Python 3.15.2 (2.198 s), including tamper, mount identity, exact post-exchange
proof, interrupted-readiness rollback, recovery migration and service-impact
coverage. Consolidated offline regression discovered 458 tests on Python
3.9.25 (35.866 s) and 3.15.2 (36.843 s); 453 passed and five were skipped in
each local run (four require Node.js; one requires an isolated mount namespace,
unavailable under container privileges). GitHub Actions run `48871389612`
passed all 458 tests with no skips on both Python versions. The exact source
archive was 5,396,480 bytes, SHA-256
`c40ed699d6a9da4b54008e837fc1d642d903a0eef5240a1c8edbf834d279601e`; the
remote staged copy matched and extracted source identified core 0.3.39-dev /
recovery v41. A final fresh pre-install check timed out over SSH, so the update
was not invoked. Target state is now unknown; performance acceptance remains
pending and v40's 196.612-second update remains a performance FAIL.

## Master Assignment 02 — bytecode quarantine and restartable service recovery correction — 11 December 2026

The owner authorized preservation and quarantine of only
`scripts/stock-first-feature-service.pyc` after exact type, owner, mode, size,
link count, timestamps, digest, registry absence, process absence, and recovery
manifest checks. The original path is absent; root-only review and quarantine
copies both match SHA-256
`db669059093f18277eb3224ce4226f8834b87d5b015725ffdc59aed5fd40f91a`. The
unknown artifact's provenance remains unverified. A fresh read-only native
Moonraker query reports print state `standby` and idle timeout `Ready`; no
updater process is active. The schema-2 transaction journal remains intact.

Source review and target failure evidence show a circular wait: services
blocked on a pending core-update journal while the updater/recovery path waited
for registered service readiness before retiring that journal. Corrected
source verifies the exact old installation, ownership registry, root identities,
and feature-tree digest before clearing the journal; it then starts registered
services. The incoming supervisor permits startup only when root identities and
the feature-tree digest match the durable journal, while rejecting ambiguous
states. An interruption after journal clearance leaves the fully restored old
installation in place and the next recovery attempt sees no pending exchange.

Focused offline checks passed 7/7 on Python 3.15.2 and Python 3.9.25. They
cover exact journal/root checks, mismatch
rejection, other-journal gating, bytecode suppression in launchers/importers,
recovery ordering, and a second recovery call after interruption at the durable
clearance boundary. They also verify that staged package ownership remains
checked without rerunning the native stock audit against the unchanged staged
copy. These checks are synthetic; target recovery, service health, and corrected
physical performance remain pending.

Candidate identity in commit `bdda2d7` is core 0.3.38-dev / recovery v40.
The v39 target failure measured the staged verification scan at 18.432 seconds;
the candidate removes that duplicate scan while retaining full staged
ownership/file hashes and the operation-scoped live-stock checks both before
and after publication.

The first CI run for commit `bdda2d74f18ac3e61790b14df69633d04d0eb8d9`
(Actions run `48858251960`) failed both Python jobs at the checker-migration
test because its assertions still expected the removed staged native scan.
That expectation is corrected locally to one post-publication installed
checker call, with the incoming live check and staged ownership verification
remaining. The focused test is blocked locally by the Windows-mounted source
ownership guard; a new Linux CI result is pending. The archive produced from
`bdda2d7` predates this test correction and must not be used as the deployment
package.

The measured v39 target attempt was **FAIL** at 793.458 s, including pending
journal recovery and two failed recovery/rollback attempts. Event intervals
recorded 177 s before the incoming recovery check, 67 s through preflight, 19 s
for staged verification, 10 s through publication, 52 s through post-publication
checks, and 243 s plus 171 s in recovery-integrity windows. The operation log
does not attribute every second in those windows to one checker. The 120-second
core-update maximum remains unmet; a clean corrected update is pending.

## Master Assignment 02 — corrected candidate accepted by CI; target update blocked by unknown file — 11 December 2026

Commit `888e695458cf3533a4b27be64edf298dd5d5622f` passed Actions run
`48828518423` on Python 3.9.25 and 3.15.2. Its exact source ZIP is 3,187,443
bytes with SHA-256
`3afefb2d554a79362e115ab35701e74918e0ff60f7d5504515137a0566a9e395`; target
transfer SHA matched. The candidate declares 0.3.37-dev / recovery v39.

The subsequent target attempt stopped at the installed ownership/layout guard,
before beginning a new core transaction, because
`scripts/stock-first-feature-service.pyc` is present but unregistered. Read-only
state still reported native standby/ready, the installed core remained
0.3.35-dev/v37, and the previous schema-2 core journal's root inode pair and
inactive Full Fluidd route remained unchanged. This is a genuine integrity
block, not a package failure. The unknown bytecode was neither executed nor
modified. The complete local consolidated suite passed 450 tests on Python
3.9.25 (25.089 s) and 3.15.2 (25.547 s), with four existing Node-dependent
skips per local run; CI supplies Node and passed both jobs.

## Master Assignment 02 — Fluidd core-update readiness cycle — 11 December 2026

**Physical failure, direct transaction record and read-only target evidence:**
the 0.3.36-dev/recovery-v38 update spent 570.219 seconds and failed when
registered Full Fluidd did not become healthy within 45 seconds. The update
left a durable schema-2 journal; the installed tree and incoming stage inode
identities matched its recorded previous/incoming values. Native Moonraker and
Klipper remained standby/ready, while port 4408 served the native Fluidd tree
because the owned Full Fluidd presentation was inactive. Recovery was not
verified. No motion or protected native configuration was touched.

**Root cause confirmed from implementation and live state:** the Fluidd procd
supervisor waits while the core-update journal exists, while the updater waits
for Fluidd readiness before clearing that same journal. This is a circular
readiness dependency. The source correction prepares only the exact registered
Fluidd route after verifying the journal's inode pair; it does not relax the
supervisor gate. Eight focused offline Ubuntu WSL/Python 3.14.4 tests passed in
0.589 seconds. Target recovery and corrected update remain unverified.

## Master Assignment 02 — update rollback boundary (11 December 2026)

The failed 0.3.35-dev/v37 physical update cleared its durable core-update
journal before registered add-on readiness completed. When Fluidd readiness
failed, the old core could therefore not be restored; the candidate remained
installed. This is confirmed by the updater record and later read-only target
state, not inferred from the error message. The root cause of the one-off
Fluidd timeout is still unknown. The 0.3.36-dev/v38 source now keeps that
journal through affected service readiness and private history, and recovery
verifies or starts the prior registered services before clearing the journal.
Offline failure-injection tests verify the prior core and entire feature tree
are restored and a failed recovery can be retried. Physical verification is
pending.

The corrected update compares changed, registered core components against an
explicit service-runtime impact map. Menu/transaction-engine-only changes do
not restart Fluidd, Mainsail or Camera; the service supervisor affects all
three, while Fluidd mount code affects Fluidd. Unknown/missing mapped ownership
fails conservatively by marking declared services affected. This comparison
does not claim runtime health; bounded live checks still run for current
services and after publication.

## Master Assignment 02 — second controlled target update — direct target evidence — 11 December 2026

Commit `bbb553f1b74028ddba151ddb98ccdfc1548f6ca1` installed core
`0.3.34-dev` / recovery v36 after target-side package digest and Python 3.9
syntax validation. Actions 48802194011 passed both configured Python jobs.
The update preserved the approved reference, passed scoped live/staged/post
integrity checks, completed without an active journal, and did not modify native
files. Direct read-only state afterward: Moonraker/Klipper ready, print state
standby, idle timeout Ready, Fluidd 4408 and Mainsail 4409 HTTP 200.

Target update time was 184.841 s and menu exit time 195.990 s. The largest timed
subphase was add-on service start/readiness at 60.889 s, with stop at 19.865 s;
the previous code combined service timings and did not identify one slow
feature. Live/staged/post integrity checks were 24.943/18.913/21.251 s. Current
read-only feature health was Fluidd/Mainsail/Camera 3.578/4.124/3.623 s. A
`0.3.35-dev` / v37 candidate now dispatches independent registered add-on
service operations and readiness probes concurrently and emits each feature's
duration. Focused offline results are Mainsail lifecycle 28/28, bootstrap
118/118, and UI 34/34. The consolidated suite passed 443 tests in 24.517 s
with four existing Node-dependent skips. This is offline evidence only; CI and
target timing remain pending.

## Master Assignment 02 — first controlled target update — direct target evidence — 11 December 2026

The exact package built from CI-passing commit `b520d5fe33129abd2a50e365a844a88f314f05f2` installed core `0.3.33-dev` and recovery v35 on the authorized K2 Plus. The updater reported success, the approved reference comparison passed, and the incoming live, staged, and post-publication operation-scoped integrity checks passed. The post-update read-only query reported native Moonraker `standby`, idle timeout `Ready`, and Klipper `ready`; Full Fluidd 4408 and Mainsail 4409 returned HTTP 200. No transaction journal or updater remained. These scoped checks are not a comprehensive stock audit and do not establish camera playback.

The update took 198.346 seconds (208.803 seconds through the ready menu), exceeding the 120-second core-update maximum. Timed checks were live integrity 27.431 s, staged verification 22.165 s, and post-publication verification 20.453 s; incoming hashes 0.214 s, syntax validation 4.225 s, preflight 1.543 s, and post-preflight hashes 0.241 s. The remaining update phases were not individually timed in this run, so a specific root cause for the remainder is not asserted. A source change now adds bounded subphase measurements for staging durability, feature relocation, add-on service stop/start/readiness, journal completion, history, and cleanup.

Target menu measurements were startup/metadata 0.891 s, render 0.035 s, Fluidd submenu/return 0.192/0.022 s, and installed-feature display 0.008 s. Mainsail and Camera health actions took 4.182 s and 4.324 s through menu readiness; Fluidd took 5.101 s, exceeding the 5-second maximum by 0.101 s. The focused health correction removes a second Klipper readiness query because the required native Moonraker `/server/info` probe already requires `klippy_connected`, `klippy_state == ready`, and all required native components. Offline UI tests pass 34/34; corrected target timing remains pending.

The focused `0.3.34-dev` / recovery-v36 source candidate passed the final
consolidated offline Ubuntu WSL/Python 3.14.4 suite: 442 passed, four existing
Node-dependent cases skipped, 24.199 s. The suite caught a keyword-name
collision in the timing wrapper when staging functions received their existing
`ui` and `operation` keywords. The wrapper now uses distinct neutral parameter
names; the suite passed after that correction. This is offline evidence only;
CI and target deployment remain pending.

## Master Assignment 02 — incoming checker helper permissions — 11 December 2026

## Master Assignment 02 — incoming checker helper permissions — 11 December 2026

**Direct target diagnosis (read-only):** the checker loaded the retained Fluidd
mount helper at mode 0700 successfully, then rejected the incoming paired
reference helper at mode 0644 with the retained-component security error. The
incoming package tree is staged root-owned with protected directory modes; the
helper's Git archive mode is non-writable by group/others. This identifies the
precise failed predicate without weakening the installed helper requirement.

**Source correction, focused offline result:** `_load_owned_module()` can accept
0644 only when explicitly asked to load the adjacent operation-scoped incoming
package component; it continues to require a root-owned regular file, one link,
and no group/world-write bits. All other use retains 0600/0700. Three focused
Mainsail tests plus six bootstrap recovery/update tests pass in a root-owned
Ubuntu WSL scratch. Target verification of this correction remains pending.

## Master Assignment 02 — restart-safe retained-stage fast path — 11 December 2026

- **Source correction:** journal-less recovery first attempts the exact
  installed ownership/layout validation. If that passes, the current tree is
  already safe to continue with and all old update-stage folders remain
  untouched; no full integrity check is run against each folder. If ownership
  fails, the existing comprehensive validation of the current tree and all
  possible backups remains mandatory before any restoration.
- **Focused offline results:** six bootstrap update/recovery tests plus two
  incoming-checker/Fluidd scope tests passed in a root-owned Ubuntu WSL scratch.
  This includes healthy-install old-stage preservation, damaged-install backup
  recovery, no-stage behavior, candidate migration, post-publication recovery,
  incoming reference-helper pairing, and operation-scoped verification.
- This establishes the source behavior and regression coverage only. It does
  not establish that this was the sole cause of the earlier 311-second failed
  physical attempt; precise elapsed time per recovery-stage candidate was not
  captured then. A new physical update measurement is still required.

## Master Assignment 02 — incoming operation checker pairing — 11 December 2026

**Direct target result:** the 0.3.33-dev/v35 update's operation-scoped checker
failed before transaction creation with
`module 'stock_first_integrity_reference' has no attribute
'validate_reference_manifest'`. A direct read-only run of the exact staged
checker reproduced the failure. The target's retained independent recovery v33
then separately passed its comprehensive stock/reference audit in 252 seconds.
This evidence distinguishes the false scoped-check failure from native stock
integrity.

**Source correction, focused offline result:** when operation-scoped Fluidd
verification runs from an incoming package, the checker now loads the
`stock-first-reference.py` next to that checker instead of importing the older
helper from the installed app root. Two focused Ubuntu WSL/Python 3.14.4 tests
passed, and the source was published in `b57087f`. Its target read-only check
then revealed the separate incoming-helper archive-mode issue recorded above;
the 0.3.33-dev/v35 update remains unapplied.

## Master Assignment 02 — live update-check timing attribution — physical diagnostic/source review — 11 December 2026

- The incoming 0.3.33-dev/v35 update attempt measured its live stock check at
  255.010 s and was declined before the transaction journal. A separate
  instrumented read-only checker passed in 239.352 s. This physical diagnostic
  scan counted 865 firmware references and six config references; measured
  native ROM/active root inventory calls totaled about 7.3 s.
- Source review found `registered_procd_additions()` calls the Fluidd
  presentation verifier, which calls `validate_reference()` across the full
  ROM and working-snapshot trees, then hashes Fluidd presentation trees. The
  subcalls were not individually timed; the attribution is supported by the
  main scan timing and per-root measurements but remains a source-based
  localization rather than a subcall benchmark.
- The checker now has an explicit routine-operation scope. It retains live
  protected-root and exact relevant Fluidd tree verification, and verifies
  the private reference manifest identity without rehashing unrelated captured
  tree contents. The default explicit integrity path and recovery still
  perform full reference-tree validation. Offline tests passed; the target has
  not yet run this correction.

## Master Assignment 01B — bounded service readiness — offline source/test evidence — 11 December 2026

- Main-menu feature status now reads registry metadata only; it reports active
  entries as `INSTALLED` without implying runtime health or triggering service
  checks. The explicit Fluidd/Mainsail/Camera health actions use one shared
  helper that no longer invokes the comprehensive native Moonraker source-tree
  classifier. The helper performs a one-second live `/server/info` readiness probe, bounded
  native Klipper readiness, and the affected frontend lifecycle health check.
- Fluidd, Mainsail, and Camera Support share the lightweight metadata-only
  affected-feature health path. Camera health reads its webcam ownership record
  structurally and verifies the exact native Moonraker webcam row with bounded
  requests; it does not hash the retained helper or unrelated feature tree.
  The exact registered procd resources are also checked for safe parent
  directories, type, owner, mode, link count, and symlink target without hashing
  regular-file contents.
  Process identity checks use the exact command line, effective owner, and
  resolved executable path; routine health scans no longer hash each process's
  executable image.
  Fluidd watchdog/readiness uses live route/mount identity and HTTP checks without
  repeated mounted-tree content hashes. Core-update/recovery post-start polling
  uses scoped metadata/live checks only after the installation tree and ownership
  passed full transaction verification; legacy service modules retain the strict
  fallback. Transaction and explicit integrity paths retain full verification.
- **PASS (offline, Ubuntu WSL root scratch, Python 3.14.4):** UI/menu module
  34/34 (0.006 s); service-health-focused feature module 12/12 (0.503 s);
  lightweight Moonraker probe cases 3/3 (0.001 s); post-transaction readiness
  integration 2/2 (0.000 s), plus 7/7 service-health assertions (0.003 s).
  Absolute Klipper query deadline tests passed 2/2 (0.163 s).
  This is not a physical K2 Plus latency measurement; the 2-second preferred
  and 5-second maximum target remains unverified on hardware.

- Recovery progress review found no active phase output during Revert to Stock
  audits or Complete Uninstall. The recovery path now announces preflight and
  stock/native verification stages; Complete Uninstall emits a measured count
  for its journal-bound files and resumes from the durable cursor. The focused
  recovery lifecycle module passed 17/17 in 0.180 s on Ubuntu WSL/Python 3.14.4.
  This verifies offline output semantics only, not target recovery time.

## Master Assignment 01A — focused source and Linux fixture findings — 11 December 2026

- The core schema-2 recovery retry now handles the post-feature-relocation,
  pre-root-exchange state and the post-root-exchange state. Exact duplicate
  feature-tree locations are rejected. Scoped recovery retries after prior-tree
  restoration and candidate quarantine pass their focused synthetic tests.
- Metadata-only ownership validation no longer imports the camera nginx helper.
  The helper still checks original/routed nginx content when camera receipt
  verification is explicitly required.
- Core updates now make three measured source-package digest passes (initial,
  after preflight, and after staging); the post-publication pass was removed
  after the staged copy's verification. In the focused Linux fixture the three
  digest passes each measured approximately 0.001 s. These workstation values
  are not K2 Plus performance evidence.
- Journal-less legacy update recovery still checks for a matching stage
  directory so an interrupted older update remains recoverable. The directory
  scan now uses one scandir pass and filters non-symlink directories directly;
  when no matching directory exists it does not run installation-tree audits.
- Feature transaction tree identity construction reuses exact file SHA-256
  values produced by the ownership checks instead of hashing the same payloads
  again. The recovery retry tests and affected feature lifecycle tests passed
  in an 8-test focused run (0.655 s, Ubuntu WSL, root-owned Linux scratch).

See `test-register.md` for test names, scope and limitations. No printer,
desktop, native files, or physical services were contacted.

## Master Assignment 01 timing correction — offline source/test evidence, 11 December 2026

`TerminalUI` reports measured menu-render duration and time returning from a
completed operation. Its shared operation timer excludes tracked user-input
wait and emits the operation total after the next main menu is rendered, so
cleanup and return-to-menu are included. Complete Uninstall reports its final
duration at exit when no menu remains. Scoped feature transactions report
cleanup after removing their exact stage and synchronizing the affected
directory, followed by total transaction elapsed time. Focused UI and bootstrap
fixtures passed on WSL Linux/Python 3.14; see `test-register.md` for exact runs.
No target performance is independently verified.

## Master Assignment 01 offline findings — 11 December 2026

- Source inspection confirms metadata-only startup/menu parsing that reports
  stock integrity as not audited; feature guards verify the selected owned tree,
  exact retained recovery components and relevant native prerequisites.
- Source inspection confirms ordinary optional file transactions stage one
  feature tree with a durable schema-2 journal. Core update relocates the
  verified installed features/ directory without copying its payload and binds
  recovery to old/new root identities plus a feature-tree digest.
- Core component and approved-reference staging emit measured file/byte
  progress and elapsed throughput when data is available. Stock-reference
  capture continues to reuse an identity-matched existing reference and emits
  phase progress; no capture was repeated here.
- The final local suite is recorded in test-register.md. It ran under root-owned
  WSL/Linux scratch with Python 3.14 only; it does not verify physical behavior
  or supported CI runtimes Python 3.9/3.15.
- These are source and offline synthetic results only. The installed printer
  core/recovery version is not independently confirmed in this assignment.
  No printer contact, file changes or service actions occurred.

## Option 05 interrupted activation recovery — 5 December 2026

Physical Option 05 activation registered the exact camera procd init and boot
links, then failed its post-publication stock check before starting go2rtc.
Source review confirmed the checker recognized only Fluidd and Mainsail service
owners, so the registered camera service was rejected. This explains the
activation failure recorded as integrity exit 1.
Independent recovery v20 removed those exact resources before publishing the
prior disabled registry. The registry writer validates the current active
registry's registered resources, so publication failed with `ENOENT`; the
pending journal and active registry remained. A second recovery reproduced the
same failure. No camera process started and no native Creality service or file
was changed. Source inspection confirms the defect was recovery ordering.

The 0.3.17-dev correction adds only the three exact camera paths to the
integrity checker's registered-service allowlist. The included 0.3.16-dev
recovery correction reconstructs only exact service resources named by
the active registry, publishes the prior disabled state while those resources
are present, then removes the verified paths. Fourteen focused Linux lifecycle
and recovery tests pass, including the reproduced case. The physical transaction still
requires recovery with the corrected bundle before camera activation can be
retried; no camera functionality is claimed as accepted.

## Fluidd recovery and update rollback checkpoint — 4 December 2026

The last verified target update attempt returned the Helper Script core to
0.3.9-dev and recovery v17 verification passed, but Full Fluidd service/route
recovery did not. The failure was `MountError("A bind path component is
unavailable")`; the earlier diagnostic omitted the component, so the exact
missing path and underlying target condition remain unknown. Core 0.3.12-dev
and recovery v18 are only prepared locally/staged, not installed. The `.pyc`
artifact previously authorized for quarantine is absent; do not repeat that
operation. The target's Full Fluidd service remains stopped as crash-loop
containment; native Fluidd answers on 4408, but this is not Full Fluidd health.

Source review confirms update staging copies each non-core registered owned
file and retains each complete feature record. On failed post-publication
verification, rollback exchanges back to the prior tree and verifies ownership
and stock integrity before attempting to restart active add-on services. If
the previous service does not become healthy, the result is correctly marked
unverified. A new focused offline regression proved exact active add-on file
and registry-state restoration after a synthetic failed core publication;
the entire bootstrap module passed 102/102 in Linux ext4 scratch. Neither
result establishes the target's missing Fluidd bind path or service health.

The missing path is now identified from read-only target evidence. The active
registry points to `/tmp/stock-first-fluidd-<registered package digest>`, which is absent. The native root `/usr/share/fluidd` exists; the registered native view is absent; mountinfo shows no route mount. The target's installed recovery-v17 `fluidd-mounts.py` runs `_validate_path(full_source)` before testing whether target/view mounts exist. This conclusively explains the observed unavailable-component failure during route restoration when no Full Fluidd mount exists. Update pre-stop was using that installed legacy helper before publication; rollback reused it. The offline source correction loads the validated incoming Fluidd route service and mount helper for pre-stop only. Physical update/recovery has not yet been attempted with this correction.

Read-only evidence collection queried only the ownership-registry presentation
path fields, checked the fixed native/view/feature/temp paths with `ls -ldn`,
filtered `/proc/self/mountinfo` for the Fluidd route, and read the installed
mount-helper SHA-256 plus `restore_fluidd` source lines. No files, services,
databases, permissions, or ownership were changed.

GitHub Actions initially exposed one stale synthetic migration fixture at
commit `47e681c`; it omitted the feature-owned bridge resolver introduced by
the registered-source migration. The fixture was corrected to provide the
owned bridge and verify that the exact source is supplied to digest generation.
Actions run `47425802230` for commit `397147c` then passed 339/339 tests on each
of Python 3.15.2 and 3.9.25. This resolves the CI regression only, not the
printer's Fluidd recovery blocker.

## Practical frontend installation preparation — Option 04 menu correction (3 December 2026)

Source review found that menu option 04 was rendered as “Install / Update Full
Mainsail,” but `scripts/stock-first-menu.py` handled only option 03 (Fluidd)
and options 24–29. Option 04 therefore fell through to the generic locked
message even though the Mainsail lifecycle was present. The development source
now routes option 04 to `MainsailLifecycle`, checks Mainsail's registered
service health on 4409, and uses the shared native-stock preflight. The next
core package is versioned `0.3.8-dev` to distinguish it from the previously
installed `0.3.7-dev` target package. The focused UI file passed 20/20 under
root-owned Ubuntu WSL Python 3.9.25, including status and dispatch regressions.
Windows Python 3.15.2 ran the same file but exposed platform-only TTY/color and
root-ownership limitations; the new focused tests themselves passed. Actions
run 47186300940 on source commit
`50ecb786515ed5976c28965dbae75fd75fb9b473` then passed the full 293-test suite
on both Python 3.9.25 and 3.15.2 with no skips. This is offline CI evidence,
not printer acceptance.

The current source expects retained recovery store v9. The last physical
report records target core `0.3.7-dev` and recovery v8. Those are historical
values until read-only preflight confirms them. A required migration is a
separate safety/approval gate. The private verified Mainsail archive remains
identified by the recorded SHA-256 and must be found in target staging and
revalidated before installation.

Updated 2026-12-03. This document distinguishes historical physical reports,
source review, offline evidence, and direct read-only inspection. Printer access
remains limited to the project owner's current explicit assignment.

## Option 05 live preflight and recovery prerequisite — 4 December 2026

**PASS (read-only target checks):** the authorized preflight observed installed
core `0.3.8-dev`, no pending transaction journal, the approved stock reference
and matching independent recovery v14. The integrity and recovery verifier
passed. Native Moonraker/Klipper and Fluidd/Mainsail were healthy, the required
camera ports were available, and target architecture was ARMv7. No writes or
hardware-affecting actions occurred. Printer state read ready/standby; the
conservative CFS activity predicate remained `UNKNOWN`, not proof of mechanical
idleness.

**BLOCKED (Option 05 dependency):** installed core 0.3.8-dev and recovery v14
do not contain the new cross-store webcam transaction journal/recovery code.
Camera installation on that pair would omit the required recovery guarantee.
The owner separately approved core/recovery update package 0.3.9-dev/recovery
v15. The physical transaction safely stopped before mutation because the
installed ownership guard found one unregistered stale bytecode artifact;
details and the required owner disposition are in the operation manifest. No
core or native state changed.

**PASS (offline migration regression):** two focused Linux Python 3.9.25 tests
verified versioned bundle publication/retry after interruption, unchanged
approved-reference bytes, and byte-for-byte preservation of an existing v14
bundle while v15 receives updated recovery support. Windows Python 3.15.2
cannot load POSIX `fcntl`; that attempted run did not execute the tests. CI
verification passed in Actions run 47373689477 on commit
`99117fed8b3f37a6845b5349d4ddb6ea9027e8b5`: 334/334 tests on Python 3.15.2
and 334/334 on Python 3.9.25, zero skips. The failed Windows attempt did not
execute the tests.

## Shared agent instruction discovery (2026-12-03)

- **PASS (Codex session):** root `AGENTS.md` was supplied to the current Codex
  session and its Stock First and handover requirements were followed.
- **PASS (documented configuration):** the root `CLAUDE.md` uses Claude Code's
  documented `@AGENTS.md` import. Anthropic documents this as the shared-file
  approach when a `CLAUDE.md` is present or direct AGENTS loading is unavailable
  ([Claude Code memory and instruction files](https://code.claude.com/docs/en/memory)).
- **PASS (documented discovery):** Antigravity's official rules documentation
  lists workspace `AGENTS.md` as an always-on instruction source
  ([Antigravity Rules](https://antigravity.google/docs/rules/)); no duplicate
  `GEMINI.md` project policy was added.
- **BLOCKED (runtime acknowledgement):** Claude Code and Antigravity were
  running locally, but their minimized windows could not be inspected with the
  available documented app interface and neither provider command was
  available in PATH. Their actual loaded-instruction views and comprehension
  were therefore not observed. The receiving session must verify these in each
  provider before it takes the writer slot; see `agent-handover.md`.

## Native Moonraker and Creality integration

- The reviewed firmware 1.1.8.0 stock archive contains Creality Moonraker based
  most closely on the sampled upstream v0.8.0 source. The exact fork point is
  unknown. Python file/AST comparison is a source inventory, not vendor
  attribution.
- The stock configuration and service records reviewed show the native
  Moonraker service loads its original configuration, which includes the
  UDISK-side extension configuration. An earlier Helper Script replacement of
  the canonical startup entry launched duplicate Moonraker processes and
  caused address-in-use errors; that was recovered in a historical printer
  test. Never run an extension-only configuration as a second Moonraker.
- The archived source has no Creality CFS-specific Moonraker component or
  endpoint. Native Klipper provides the `box` object; generic
  `printer.objects.query` and subscription methods carry it through Moonraker.
  The supervisor supplied MR55.08D.4/.5 summaries agree, but are not new
  runtime checks.
- The permanent source requirements designate `fw_printenv version` as the
  primary native firmware source and top-level `sys_version` as a secondary
  cross-check. A detected valid primary value is displayed even if untested or
  in disagreement; a pending OTA target is not an installed version.
- CFS connection count, slot capacity and filament presence are separate facts.
  Only verified unit state/type/version patterns count as connected; unknown or
  contradictory state remains unknown/contradictory. Never infer loaded
  filament from color/material metadata, or emit serial, UUID, RFID or raw
  `box` payloads.

## Source-level compatibility

- The checked-in [Moonraker comparison](../moonraker-comparison.md) and
  [symbol delta](../moonraker-v080-symbol-delta.md) identify missing optional
  methods used by some current Fluidd/Mainsail pages. Basic printer-object,
  G-code and print lifecycle APIs are shared in the compared sources; this is
  not proof that every panel or action is compatible.
- Native file-watcher/upload timing, metadata and path handling, machine
  provider behavior, update routes and DB schema differ from upstream. Native
  LMDB/schema 1 must not be shared with a newer SQLite/schema 2 runtime.
- Moonraker's optional component loader imports modules from its
  `moonraker.components` package and optional components are enabled via a
  Moonraker configuration section. Its separate external Agent API supports
  independent processes over WebSocket or local Unix socket; clients call an
  agent through `server.extensions.request`. This API does not silently add
  arbitrary top-level native Moonraker endpoints.
- Stock configuration has object processing disabled, machine provider `none`
  and queueing disabled in the archived build. Preserve those values unless a
  separately approved change analysis proves need and safety. Do not implement
  machine/update/config-write/database mutation proxies to make UI pages look
  available.

## Pinned Moonraker candidate findings

- The pinned upstream v0.11.0 tag declares Python `>=3.10`, while the
  recorded native Moonraker environment is Python 3.9.25. An isolated uv
  compatibility dry-run confirms Python 3.9.25 is rejected. This is a source
  metadata finding, not target-device execution evidence.
- Upstream v0.11.0 `KlippyAPI.start_print` defaults `wait_klippy_started` to
  false. The native implementation waits for Klippy readiness before sending
  `SDCARD_PRINT_FILE`. The offline candidate patch restores a true default while
  retaining explicit false for internal lifecycle callers; two synthetic tests
  verify the call order and opt-out. This does not establish native integration
  or target acceptance.
- Moonraker v0.11.0 uses SQLite schema 2; the compared native/v0.8 database is
  LMDB schema 1. Candidate state must be independent; native database reuse or
  migration is prohibited.
- Upstream v0.11.0 registers host reboot, shutdown, service-mutation, and
  sudo-password endpoints even when its machine provider is `none`; its base
  reboot/shutdown implementation invokes host commands. The offline candidate
  patch gates those registrations and remote methods behind a default-false
  option. The candidate profile also disables writes to its config root. Static
  AST/profile tests verify these settings; no Moonraker server was started.

## TEST 01.03 access and archive precheck

- The private stock-reference library contains four local firmware filesystems
  (ROM, active OS, writable overlay, and UDISK). Their SHA-256 values match their
  adjacent private sidecars. This confirms those local archive bytes only; it is
  not a current-printer comparison.
- Direct read-only TEST 01.03 inspection confirms the target is ARMv7l/OpenWrt
  with Python 3.9.12 and native Fluidd v1.30.0-f3e4ac3. The detailed runtime,
  service, routing, and dependency findings below are live observations, with
  the stated limits.
- The authorized printer endpoint matched a pre-existing local ED25519
  known-host pin. The dedicated local keypair matches. Key-only SSH initially
  failed even though root's `/root/.ssh/authorized_keys` contained one
  unrestricted Ed25519 line with root-only file/directory permissions. A
  password-authenticated read-only diagnostic established root UID 0, home
  `/root`, shell `/bin/ash`, and Dropbear v2020.81. The private ROM's Dropbear
  binary contains `/etc/dropbear/authorized_keys`; OpenWrt v21.02 package source
  lists this global file as a Dropbear conffile. After the same public key was
  added to `/etc/dropbear/authorized_keys`, key-only SSH succeeded. This
  confirms the Creality/OpenWrt service uses the global key path for this setup;
  the initial per-user file alone was ineffective. The archived package's own
  conffile inventory omits the global file, so the archived package metadata and
  binary strings are not identical in implication; the live success is the
  decisive evidence. Password remained in owner's terminal. Host pin was not
  verified out of band.
- Direct live inventory reports ARMv7l, OpenWrt 21.02-SNAPSHOT, kernel 5.4.61,
  libc 2.29 (`libc-2.29.so`) and hard-float linker symlink
  `/lib/ld-linux-armhf.so.3` to `/lib/ld-2.29.so`. System Python and both
  Moonraker/Klipper venvs report CPython 3.9.12. `ldd`, `readelf`, and `opkg`
  were unavailable/not useful on target. Static ELF32/EM_ARM parsing of selected private-ROM
  binaries, each hash-confirmed against live active-OS, shows all use
  `/lib/ld-linux-armhf.so.3`. `device_manager` needs `libubox`, `libubus`,
  `libblobmsg_json`, `libjson-c`, `libCrLog`, pthread, rt and libc; the
  Creality `web-server` additionally needs fmt/fmtlog, protobuf-c, hv,
  inotifytools, OpenSSL, JPEG/PNG, C++ runtime, atomic and math libraries;
  nginx needs ubus/ubox, json-c, PCRE, OpenSSL, zlib, crypt, dl, pthread, rt and
  libc. The Python launcher dynamically links Python 3.9, crypt, dl, util, math,
  zlib, pthread, rt and libc. Processes include native device manager, mDNS,
  web-server, nginx, Moonraker and Klipper. These are direct DT_NEEDED
  dependencies; full transitive resolution/runtime loader validation remains
  incomplete. Device identifiers are excluded.
- The owner physically verified the browser footer as
  `© 2026 fluidd: v1.30.0-f3e4ac3`. Independent static inspection found the
  same embedded build ID. Official upstream release comparison is complete:
  all 153/153 files are identical, with no missing or extra files. This is a
  completed source-comparison test; do not repeat it.
- Native Fluidd lives in `/usr/share/fluidd`; `.version` and
  `release_info.json` report the base version `v1.30.0`. The owner separately
  reports physically observing the browser footer `© 2026 fluidd:
  v1.30.0-f3e4ac3`. Read-only inspection of the deployed minified JavaScript
  found `version/setVersion` = `1.30.0` and `version/setHash` = `f3e4ac3 `;
  the footer template joins those values. The official Fluidd GitHub tag and
  release identify `f3e4ac3` as the upstream 1.30.0 release commit, whose full
  commit is `f3e4ac3c5c795051af26c6d195b6fd768c1e8906`.
- The official `fluidd.zip` asset for v1.30.0 was downloaded from the upstream
  release and SHA-256 hashed as
  `fa73d59cab99b58185b6a0b8f173484928dacb7943018477979d24ab4dba1f74`.
  Its 153 files were compared by SHA-256 with all 153 files under the live
  `/usr/share/fluidd`: 153 identical, 0 different, 0 missing and 0 extra.
  The live tree contains no symlinks.
  Therefore no Creality-specific modification or feature-disable patch was
  found inside the deployed Fluidd tree. This establishes bundle identity, not
  runtime compatibility or provenance beyond the official artifact and the
  measured file hashes.
- Native integration is outside that UI bundle: read-only nginx inspection
  showed port 4408 serving `/usr/share/fluidd`, WebSocket and API proxying to
  native Moonraker at `127.0.0.1:7125`, and four `/webcam*` routes to local
  MJPEG backends. Port 80/443 belong to a separate Creality `web-server`;
  earlier port-80 404 checks did not reach Fluidd. Live HTTP reads returned
  the UI and both version files (200), `/server/info` through the proxy (API
  1.0.5, Klippy ready, zero failed components/warnings), and a WebSocket
  upgrade returned 101. Port 80 belongs to the separate Creality `web-server`;
  its 404 responses did not reach Fluidd. This routing/configuration is
  native-owned and must be preserved.
- The exact v1.30.0 upstream source at the commit above contains calls for
  update-manager actions (`machine.update.*`), device power, peripheral
  discovery, Timelapse, job queue, file metadata scan/zip, logs rollover,
  sensors, webcams, Spoolman, connection identification, generic printer
  objects, G-code, print lifecycle, file operations and database namespaces.
  Source presence establishes client call sites only. No Creality-specific
  UI guard list was found in the byte-identical bundle. Unsupported optional
  providers may make some panels unavailable, but the live rendered state of
  every panel was not inspected. A Stock First adapted UI must explicitly
  suppress unsupported service/update/power/configuration controls and
  individually review generic motion and G-code surfaces; do not infer that
  the native installation already disables them.
- A read-only remote SHA-256 inventory compared 1,244 live files across native
  Moonraker, Klipper, Fluidd, selected native binaries and service/web configs
  with private archives. All 1,244 matched the active-OS archive; 1,243 matched
  ROM. The only ROM-absent file, `/usr/share/moonraker/.moonraker.conf.bkp`,
  matched active-OS. All 153 live Fluidd files matched both ROM and active-OS.
  This confirms byte identity with the local references for these selected
  paths; it is not an independent proof of stock provenance.
- Both native virtualenvs use CPython 3.9.12. Moonraker's environment metadata
  lists Jinja2 3.1.2, Markdown 3.6, PyYAML 6.0.1, apprise 1.2.0, dbus-next
  0.2.3, inotify-simple 1.3.5, ldap3 2.9.1, libnacl 1.7.2, requests 2.32.3,
  zeroconf 0.37.0, and the recorded Python packaging/HTTP dependencies. Klipper's
  separate environment lists aenum 3.1.0 and wrapt 1.12.1 plus its packaging
  tools. This is an observed native inventory, not an upstream compatibility
  certification.
- Fresh read-only Moonraker HTTP and WebSocket requests from the workstation
  succeeded. `/server/info` reported API version 1.0.5, Klippy `ready`, zero
  failed components and zero warnings; Moonraker's version field was `?`.
  Object listing included `box` and `filament_rack`; file roots and webcam
  metadata endpoints also responded. A WebSocket subscription returned
  sanitized `box` status with a connected top-level state and one connected
  CFS-typed unit. Exact unit classification was not asserted because its
  sentinel tuple was not checked against the approved classifier. The webcam
  endpoint returned no configured Moonraker webcam metadata; this does not prove
  camera absence. Fluidd routing is verified on port 4408 as described above.
  No G-code, hardware, or mutation API was called.

- Live init descriptors confirm `device_manager` starts at 15, Klipper MCU at
  54, Klipper at 55, Moonraker at 56, and Creality `app`/mDNS services at 99.
  The `app` service launches native `master-server`, `audio-server`,
  `wifi-server`, `app-server`, `display-server`, `upgrade-server`,
  `web-server`, and `Monitor` binaries. This establishes the native service
  stack and order, not each proprietary IPC caller path. The mDNS init script
  constructs a Creality service label from the native serial helper and
  hostname and invokes `/usr/bin/mdns` on port 5353; the identifier is omitted.
- Static inspection of active binaries (hash-matched to private ROM) shows
  `app-server` depends on `libcrealitycloud.so`, OpenSSL, protobuf-C, JSON-C,
  APR, and other native libraries; `master-server` and `display-server` also
  depend on native media/UI libraries. `app-server` has an established outbound
  TCP connection to port 1883 and contains MQTT-related status strings. This
  does not establish that the connection is Creality Print traffic. A local
  mDNS PTR query timed out, so no DNS-SD packet payload or client discovery
  exchange was captured. No current Creality Print session was correlated with
  observed connections; its exact request paths and caller expectations remain
  unknown.
- The active Moonraker config points at Klipper's `/tmp/klippy_uds`. A read-only
  `/proc` socket snapshot shows a listening and connected Klipper UDS and
  `master-server` holding connected `/tmp/klippy_client` plus `/tmp/sys_sock`
  sockets. This establishes native Moonraker-to-Klipper and master-server
  socket endpoints, but not the complete message semantics or touchscreen
  request graph. Static `web-server` strings include a route-like
  `/hitf/v2p/rest/invoke/receivePrintData`; it was not called because it may
  receive print data, and no active route registration/client request was
  verified.

## Offline project findings

- The current Stock First bootstrap already contains tested read-only firmware
  and CFS summarization logic. Reuse its classifier instead of introducing a
  second CFS interpretation.
- The current core installer writes only exact Helper Script-owned paths into
  its schema-1 registry and uses transaction staging, integrity preflight and
  post-publication verification. Optional features remain locked pending
  individual validation.
- The development UI now reserves option 01 for the external Stock Reference
  Library, shifts historical options 01–29 to 02–30, and routes options 31/32
  to Revert/Complete Uninstall. The module checks
  native status through Klipper's local read-only socket and has exact-owned-path
  journaled removal logic. It remains an offline implementation. Live TEST 01.03
  did not establish CFS mechanical idle, so Revert to Stock and hardware/service
  operations stay fail-closed on the inspected printer. SR.02 separately tests a
  static Complete Uninstall predicate that permits CFS UNKNOWN only after all
  features are disabled and native, stock, print, pause, timeout and probe gates
  pass. This does not establish physical recovery or power-loss durability.
- The Stock Reference Library code stores ROM and active files separately under
  an identity-keyed external root, records metadata/hashes, refuses reference
  overwrite, uses a journaled stage and records chained history. It preserves
  exact owned-path uninstall scope. This is source/offline evidence, not proof
  that any printer reference has been captured.
- A direct read-only follow-up on 2026-12-02 found native `box.py` only imports
  the compiled wrapper. The `device_manager` procd service starts the binary;
  `refresh_device_status` depends on that service and refreshes unrelated device
  status. Neither service script exposes a CFS busy/idle interlock. Klipper's
  `box` state still lacks a verified mechanical-operation state; recovery stays
  blocked while CFS activity is UNKNOWN.
- A read-only native Python check reported py-lmdb 0.97 with
  `Environment.copy()` available. Official py-lmdb documentation describes the
  method as a consistent environment copy and warns that read-only opens still
  modify the LMDB lock file. SR.02's archive excludes transient `lock.mdb` and
  source-change comparison ignores only that file; database data remains hashed
  and archived. SR.02 performed no target database copy. SR.03 completed and
  validated the live LMDB archive on the printer.
- The existing private macro inventory has 94 definitions, five with leading
  underscores. Fluidd's official macro documentation says underscore-prefixed
  macros are hidden automatically; 94 minus five equals the historical 89
  uncategorized native Fluidd macros. This explains the prior count without
  indicating missing macros. The exact upstream Fluidd asset comparison is
  already accepted and was not repeated.
- Historical option-1 lifecycle code in the original Helper Script development
  branch has substantial offline transaction/recovery coverage. It does not
  become Stock First-compatible automatically: earlier behavior modified
  Moonraker configuration/runtime paths and startup/service state. Reuse only
  components that pass the current stock-preservation rules.
- The current compatibility recommendation is to preserve one native
  Moonraker, adapt Fluidd/Mainsail separately, and expose narrowly scoped
  optional read-only data only where a supported interface exists.
- TEST SR.02 extended the active snapshot to bounded persistent Creality roots:
  userdata configuration, box/material state, print history, fault-code data,
  cloud account state, GUI config, production info, and printer-data certs.
  Read-only source review found the device-manager service/binary in selected OS
  roots and no separate device-manager/camera/CFS/box file under inspected
  `/etc/config`. Logs, delay media, G-code, OTA, point clouds, caches, generic
  user media, and recursive old-reference copies remain excluded. Sensitive
  state is private comparison evidence and is never automatically restored.
- The reference implementation now rejects nested device/mount crossings,
  preserves/verifies selected hard links, rescans selected path membership and
  content before publication, reserves inode/metadata headroom, and stages the
  LMDB environment copy beside the archive. SR.02 tested these changes with
  synthetic trees. SR.03 subsequently validated the committed device reference
  and its database archive on the printer.
- TEST SR.03 directly verified the first-capture ROM edge case: `/rom/mnt/UDISK`
  is an empty mountpoint placeholder. The initial authorized capture stopped
  before copying. The reviewed correction skips only this exact ROM path and
  records it in the manifest; synthetic regression coverage verifies adjacent
  `/rom/mnt` content remains included. SR.03 also verified the exclusion in
  the committed manifest.
- The first corrected target retry verified that merged `/bin` has overlay
  directory metadata while its lower-layer ROM files report the squashfs
  `st_dev`; `/bin/adb_shell` also exists under `/rom/bin` and is not a mountpoint.
  The reference walker now compares mount IDs from `/proc/self/mountinfo` so
  genuine nested mounts still fail closed. Offline tests cover both conditions;
  target capture has not yet passed.
- A scoped read-only scan of the selected active snapshot paths found two native
  AF_UNIX `wpa_supplicant` control sockets and no FIFO, character, or block
  devices. They are runtime endpoints and must not be archived as files. The
  implementation omits sockets from the tree and records their relative paths
  in the private manifest; final rescan must confirm the set is stable. A
  synthetic test covers socket omission and recording.
- The socket-parent correction ignores only size and mtime of a directory whose
  excluded runtime socket endpoints are separately recorded and compared across
  capture. It still checks directory type, owner, group, permissions, selected
  child membership, regular-file content, and socket set. This is offline test
  evidence; the target's previous changed path was not retained.
- A later private diagnostic compared target source-state snapshots around the
  failed long capture and identified native mutable CFS and GUI state JSON
  files. A short read-only sample confirmed continuous updates to the two CFS
  files. The code permits content/size/mtime variance only for the two exact CFS
  paths, one exact GUI upload-offset path, and date-shaped GUI pipe JSON names;
  file type, uid, gid, mode, path membership, and per-copy digest verification
  remain required. Changed paths are listed only in the root-only private
  capture manifest. The accepted target capture recorded two changed paths and
  passed independent committed-reference validation over 11,885 ROM entries,
  11,728 working entries and one LMDB archive. The captured files are an
  immutable point-in-time copy, not a transactional CFS snapshot and not stock
  restore material. Complete offline suites passed 205/205 on Python 3.9.25 and
  3.15.2; target Python 3.9.12 package syntax checks passed.
- The first authorized physical Stock Reference Library entry is now committed
  on the device. It preserves ROM and active native trees separately, records
  the exact ROM UDISK mount exclusion, scoped active differences, runtime socket
  omissions and volatile-file changes, and includes the target LMDB copy.
  Validation returned 11,885 ROM entries, 11,728 working entries and 386
  scoped ROM/active differences. This does not establish target-wide software
  compatibility or prove simultaneous consistency of live CFS state files.
- After the accepted physical update confirmation, the existing transactional
  updater installed core `0.3.0-dev` from the exact package commit, reported the
  approved reference preserved, and passed incoming/post-publication stock
  checks. The final ownership registry and exact layout validate with 18 owned
  paths; all 11 source components byte-match the accepted package. The
  installed production reference path returned reuse rather than recapture and
  appended a valid history event. The read-only menu reports options 02–30
  locked; stock integrity is VERIFIED, Moonraker/Klippy is ready, native Fluidd
  is HTTP 200, and print state is standby. No optional feature was activated.
- SR.04A physically updated the core to `0.3.1-dev`, removed it through
  production option 32, and reinstalled it with separate owner consent. The
  independent checker verified stock with the installation absent. The
  approved schema-3 bundle and committed capture manifest matched their
  original digests after both operations. The owner reported the native
  touchscreen, Creality Print connection, and camera preview working while
  the core was absent. The final menu kept optional actions locked.
- Chained history is wired for reference capture/difference/reuse, firmware
  identity changes detected during startup/bootstrap, core installation/update,
  routine integrity, recovery attempts/failures, and Complete Uninstall. Feature
  lifecycle paths do not exist; their menu entries remain locked. The complete offline suite
  passed 199/199 on each Linux Python 3.9.25 and 3.15.2 runtime.

## TEST 01.04 — Live native API and browser findings

- Official Fluidd v1.38.1 and Mainsail v2.19.0 displayed state and temperatures
  using native API 1.0.5. Both received the native macro inventory and history.
- Both official frontends decoded the live camera simultaneously and after
  refresh through one workstation go2rtc source and two consumers. Both
  decoded 1920 × 1080 JPEG snapshots in the diagnostic fixture. The native
  MJPEG routes failed independently of that fixture.
- Post-test target checks passed for core ownership, captured reference and
  history, the original installed approval bundle, and independent stock
  integrity. Native Fluidd and Moonraker responded, Klipper reported ready,
  and the CFS status object remained readable.

See the [compatibility matrix](../native-moonraker-frontend-compatibility.md)
for exact outcome boundaries and camera resource measurements.

## TEST 01.05 — Native transport and camera

- The target's authorization source explicitly declares the two user reads
  HTTP-only. Directory reads of `config_examples` and `docs` returned native
  reserved-path 403 from both transports. G-code, config and logs were
  readable.
- No local nginx MJPEG backend was listening on any of ports 8080–8083.
  The existing native WebRTC service supplied the video.
- Both official frontends decoded the same live source for 60 seconds,
  rendered a shared JPEG, and resumed on refresh. Native process counts
  stayed constant. Browser decode latency and resource limits are described
  in the [TEST 01.05 report](../native-frontend-integration-0105.md).

## TEST 01.06 — Core transaction and live camera coexistence

- After a synthetic updater exited immediately after the atomic exchange,
  the next update invocation restored the exact prior tree, its optional
  feature and the verified ownership record. Separate offline recovery
  coverage exercised removal of registered disabled feature paths.
- Both unchanged official frontends displayed the same live native source
  during the owner-observed window. The owner reported live Creality Print
  preview and normal touchscreen operation. Separate touchscreen live
  video was not explicitly reported.

See the [readiness report](../native-frontend-readiness-0106.md) for what the
camera and application workflows still require.

## TEST 01.07 — WebRTC recovery and dormant feature exchange

The old WebRTC failure stalled before RTP delivery. Keeping healthy media
through signaling-only loss and reinitializing the owned iframe on media
failure restored video for both clients during bounded tests. Creality Print
preview coexistence was owner-observed.

Linux fixtures restored the prior ownership tree after interrupted dormant
feature install, update and removal and preserved the existing stock
reference. This does not qualify active feature lifecycle or target migration.

## TEST 01.08 — Stock Moonraker detection

- **Direct target reads (current assignment):** native Moonraker `/server/info`
  reported API 1.0.5, Klippy connected/ready, no failed components, and no
  warnings. Exactly one process ran from the original native Moonraker
  entrypoint. The complete active `/usr/share/moonraker` inventory had 106
  original-ROM entries and one additional backup entry; all expected source
  entries matched the read-only `/rom` tree. The main init script, configuration,
  and entrypoint matched ROM. No restart, file change, database access, or
  hardware command occurred.
- The no-operation path is **PASS** for this printer: native Moonraker was
  already healthy. Its software version field is `?`, so software version is
  **UNKNOWN**; native API 1.0.5 is reported separately. The extra backup file
  was preserved and not adopted as original stock.
- **Source/archive finding:** the trusted upstream v0.11.0 release archive in
  the repository has source SHA-256
  `5b3dc7b2957fde037334bd50e04220219b35808b5d63e8d7e978364e46ac0593` and
  official tag commit `985c1d0bbeb90bc057d34a232c9dc3b05e0c6c8d`. A generated
  hash-only manifest indexes 75 official source files for exact recognition.
  It adds no Moonraker code and does not prove service compatibility.
- **Offline targeted tests:** 15 source-classification tests passed under both
  Linux Python 3.9.25 and 3.15.2; the 16-test menu module passed under both
  runtimes when run with the root-owned temporary-file permissions its logger
  test requires. These fixtures do not establish physical restoration safety.
- **Retained recovery migration (offline):** the new package publishes
  feature-aware support under `approved-recovery-v2/<identity>/` while keeping
  every v1 file unchanged. Fixtures injected interruption before and after the
  v2 atomic publication and verified original schema-3 files and the committed
  stock-reference manifest remained byte-identical. The physical update and
  post-update recovery verification are recorded below.
- **Complete regression (offline):** 226/226 tests passed on Linux Python
  3.9.25 and 226/226 on Linux Python 3.15.2. Python source compilation and
  BusyBox shell parsing passed. The first run from the Windows-mounted checkout
  was invalid for tests that require root-owned package sources; final results
  come from the disposable root-owned ext4 copy.

- **Physical core update (direct target):** after separate owner approval,
  package commit `f1fb7d8b58229c6da75542488de03c1c8f7ed14b` installed core
  `0.3.2-dev` over actual installed version `0.3.1-dev`. The update completed
  transactionally and reported success. The registry verifies 20 owned paths;
  permanent history validates at 25 chained records, ending in `core_update`.
- The approved reference manifest validates at SHA-256
  `5beae24bdb0352fb4a809ef76d30c4bed1c3aa1e4213ed8034f39b72f07e8e73`. The
  retained v1 and v2 bundles each validate 12 files; every approved reference
  file is byte-identical between versions. The independent v2 recovery
  `--verify` completed successfully and reported approved stock integrity
  verified. Moonraker API 1.0.5 and Klippy `ready` remained available with no
  failed components. No native service restart or optional feature activation
  occurred.
- After publication, the installed read-only classifier was directly invoked
  against the target. It returned `ORIGINAL STOCK AND VERIFIED`, software
  version `UNKNOWN`, API 1.0.5, and one extra Moonraker backup path. That
  additional path remained untouched. The interactive menu was not separately
  exercised.

## Evidence references

- TEST 01.03B compared selected live code with the committed device reference:
  49 Moonraker code files, 174 Klipper code files, and eight service and
  executable files matched both stored trees. The pinned independent ARMv7
  Python 3.11.18 probe passed on the printer, including parsing 92 candidate
  files. These are native reference and interpreter results. Service startup,
  candidate client compatibility, and the full ARMv7 wheel set remain open.

See the test register for historical K2-MR reports, supervisor-supplied
acceptance summaries and offline results. Original detailed records are in the
historical validation repository; private reference archives stay outside this
public repository.

## TEST 01.09 — Read-only service and frontend preparation

- **Direct target read-only:** the K2 Plus uses OpenWrt `procd`; `/sbin/procd`,
  `/bin/ubus`, `/etc/rc.common`, `/etc/init.d`, and `/etc/rc.d` are present.
  `/etc/inittab` invokes `/etc/init.d/rcS` for boot and shutdown. Existing
  service scripts and start links include the original Creality app,
  device-manager, Klipper, Moonraker, nginx, WebRTC, and related services. No
  separate `/mnt/UDISK` `init.d`, `rc.d`, or `services` directory was found.
  No files or services were changed.
- **Direct target read-only HTTP check:** an unauthenticated `OPTIONS` request
  to native Moonraker's `/server/info` endpoint with the candidate Fluidd UI
  origin on port 8088 received HTTP 204 and `Access-Control-Allow-Origin` for
  that origin, with GET/POST/PUT/DELETE/OPTIONS and the standard auth headers
  allowed. This establishes that this origin's preflight is accepted; it does
  not verify authentication, API workflows, or the real browser application.
- **Official release source:** GitHub's official `fluidd-core/fluidd` v1.38.1
  release lists `fluidd.zip` (4,425,434 bytes). The asset was downloaded from
  its official release URL to the external workstation package cache and
  locally hashed `eea2b7e95dbe4b1ddec4fc97547a36fd8aeac411070ad86f6cd77d67ddb57bc6`.
  The local hash matches GitHub's release API asset digest. GitHub reports the
  tag/release signature as verified, with an expired key. The ZIP lists 259
  entries and expands to 255 files. No package is committed or installed on
  the printer.
- **Historical native macro evidence reused:** the accepted inventory reports
  94 native definitions, five underscore-prefixed (hidden) entries, and 89
  visible entries. TEST 01.09 did not repeat macro discovery or invoke a macro.

## TEST 01.09A — Offline lifecycle evidence

- The pinned official Fluidd v1.38.1 ZIP in the workstation cache is
  4,425,434 bytes and has SHA-256
  `eea2b7e95dbe4b1ddec4fc97547a36fd8aeac411070ad86f6cd77d67ddb57bc6`.
  Package preparation verified the digest and produced 257 registered paths
  totaling 13,045,499 bytes on Linux Python 3.9.25 and 3.15.2.
- The new static server serves only manifest-verified assets, supports an SPA
  fallback and `/healthz`, and rejects write verbs. It does not proxy Moonraker
  or synthesize Moonraker responses.
- Disposable Linux process tests verified exact start identity, ready/health,
  stop/restart, cross-port duplicate refusal, occupied-port refusal, PID reuse
  refusal, unexpected exit and read-only HTTP behavior. Mocked retained-recovery
  fixtures verified interrupted activation and shutdown without the frontend.
- After the recovery-directory migration correction, full regression passed
  240/240 on Linux Python 3.9.25, including 97/97 bootstrap tests. The later
  source-binding fix brought the current full Linux Python 3.9.25 suite to
  242/242. The two new source-binding tests pass on Windows Python 3.15.2; the
  Linux Python 3.15.2 full suite has not been rerun. BusyBox 1.37 syntax and
  ShellCheck previously passed for the unchanged start and recovery shell entry
  points.
- An active-feature fixture remained byte-identical with its runtime registry
  state through an offline core update. Recovery v3 publication retained v1/v2
  fixture directories and approved reference bytes. Physical migration from
  installed recovery v2 has not occurred.
- Docker Desktop reported `linux/x86_64`; attempts to execute the cached
  `linux/arm/v7` Python image and ARMv7 Alpine returned `exec format error`.
  This is a current-session execution limitation, not evidence that the source
  is incompatible with ARM. ARMv7 runtime behavior remains unverified.
- No printer files, native services, firmware, macros, configuration,
  calibration or CFS data were changed in TEST 01.09A. The exact pinned Fluidd
  ZIP and a `staged-only` manifest are staged at
  `/mnt/UDISK/.stock-first-staging/fluidd-v1.38.1/`, root-owned and mode 0600;
  parent directories are root-owned and mode 0700. Post-stage package digest,
  core/registry, no-optional-features, approved reference manifest, history,
  retained recovery-v2, stock integrity and native-service checks passed. The
  ZIP was not expanded, installed, activated or served. The first core update
  attempt stopped before publication when the incoming checker rejected the
  absent recovery-payload directory in the prior 0.3.2 layout. The validator
  now derives exact directories from the ownership registry, and a synthetic
  0.3.2-layout regression passes. No target installation files were changed.

- **Physical core update, direct target:** the corrected package from commit
  `3612949` installed core `0.3.3-dev` and published independent recovery v3,
  retaining recovery v1/v2. All 15 core source components matched the staged
  package, the ownership registry and installed layout validated, and stock
  integrity passed. The approved reference manifest remained byte-identical
  at `5beae24bdb0352fb4a809ef76d30c4bed1c3aa1e4213ed8034f39b72f07e8e73`;
  the private history chain validated and included the core-update event.
  Native Moonraker/Klipper state and native Fluidd availability passed
  read-only checks; no native service was changed or restarted.
- **First Fluidd installation attempt, direct target:** Option 03 completed
  startup verification and the native preflight, then stopped because package
  preparation tried to read the not-yet-installed
  `features/fluidd/server.py`. It stopped before the feature transaction; no
  feature files, registry entries, process or journal were created. Read-only
  post-failure checks confirmed no optional features and no journals. The fix
  resolves the server source only from the core ownership registry's exact
  `scripts/stock-first-feature-payload/fluidd-server.py` path before package
  preparation. The two targeted source-binding tests and full Linux Python
  3.9.25 suite pass; the corrected authorized physical retry is pending.
- **Second Fluidd installation attempt, direct target:** package preparation
  passed its preflight, but the transaction stopped because retained recovery
  v3 lacked the current `scripts/stock-first-feature-service.py` digest. This
  mismatch resulted from the same-version update changing recovery support
  while the publisher reused v3 after checking only approved-reference files.
  The independent-recovery gate correctly blocked the operation. Read-only
  post-failure checks confirmed no Fluidd files, ownership entry, runtime or
  journal; native services remained healthy. The new offline correction
  publishes recovery v4, retains v1/v2/v3, and fails closed if any support hash
  changes under an already-existing version. Focused and complete Linux Python
  3.9.25 tests pass; physical v4 publication remains pending.

## TEST 01.09A correction — procd implementation (offline source finding)

The revised Fluidd lifecycle generates an independently owned OpenWrt `rc.common`
definition at `/etc/init.d/stock-first-fluidd` and exact enable/disable links
under `/etc/rc.d`. It records the service file digest, root ownership/mode and
both link targets in the feature registry. The stock integrity checker recognizes
only these exact paths when the current registry or a validated transaction
journal owns them. The service runner waits for an integrity-verified Fluidd
tree; native Moonraker is not a process dependency of the static asset server.
procd supervises one instance with a configured bounded respawn policy. Core
updates stop and restart registered active services; feature disablement removes
the init definition and boot links. Synthetic recovery fixtures exercise
interrupted enable and disable. These are source/offline results, not evidence
of target procd behavior or reboot acceptance.

The boot wrapper waits until the exact UDISK-owned service-manager file is
readable before invoking Python. The runner also waits for pending core,
feature, recovery, lifecycle, and procd transactions, with an exponential
readiness retry capped at 30 seconds. A new fixture verifies that a procd
transaction journal delays startup. Revert-to-Stock now delegates to the exact
registered procd cleanup handler and has an offline routing test. Generated
init syntax passed BusyBox `sh -n` and ShellCheck. The full offline suite passed
251/251 on Python 3.9.25 and 251/251 on Python 3.15.2. These results do not
verify native procd execution, target boot order, or physical reboot behavior.

## TEST 01.10 — Starting target state

Read-only inspection verified an installed 0.3.3-dev core with no optional
feature entries. The installed core selects retained recovery v4. Its read-only
verification passed stock integrity. The reference manifest's canonical digest
matched the previously accepted digest and the current validated history chain.
Private byte digests for the approved baseline files and the reference manifest
were captured separately for post-update comparison.

The approved 0.3.4-dev update from `558f254` passed on the target. All 15
source components matched the verified package. The approved baseline files
and library manifest matched their pre-update byte digests. The 52-entry
history chain validated, independent recovery v5 verified stock integrity,
and recovery v1–v4 remained present. The optional feature registry was empty
after the update.

TEST 01.10 subsequently verified core 0.3.5-dev/recovery v6 and preserved all
257 registered Fluidd paths across the core update. Production activation
started one matching procd process with the three exact startup resources.
A duplicate start kept the same process, and termination of the owned
process triggered automatic replacement. Both actual browser dashboards
rendered the same 89 visible native macro names. The installed browser
received ready state, live temperatures and print history from native
Moonraker. Upload acceptance remains blocked by native JSON-RPC method
availability. See the [test register](test-register.md).

On core 0.3.6-dev, the core update automatically restarted exactly one
registered Fluidd instance. Production disable stopped it and removed its
three startup resources while preserving the installation. Independent
recovery v7 verified stock integrity with Fluidd stopped. Production
activation restored the exact startup resources and one healthy owned
instance, with native services ready, the history chain valid, and no
pending journal. The native browser authorization gap still blocks full
acceptance and the controlled reboot.

## TEST 01.10A — Native authentication transport evidence

**Source findings:** the installed native
`/usr/share/moonraker/components/authorization.py` registers `/access/info`,
`/access/user`, `/access/users/list`, `/access/oneshot_token`, `/access/login`,
`/access/logout`, `/access/refresh_jwt`, `/access/user/password`, and
`/access/api_key` as HTTP routes. The WebSocket transport does not register
the frontend's `access.get_user`, `access.users.list`, or
`access.oneshot_token` methods. The native one-shot token is associated with
the request source IP and current user, expires, and is consumed once.

**Direct target, read-only:** local loopback `/access/user` did not return
`_TRUSTED_USER_`; the native config has no `trusted_proxies` option. This
confirmed that a printer-side HTTP/WebSocket reverse proxy would alter native
trust identity. From the authorized development workstation, HTTP GET
`/access/user` with the current Fluidd HTTP origin returned status 200 and an
allowed-origin response header. An OPTIONS preflight for POST with JSON and
authorization headers returned 204 and allowed the tested origin, methods,
and headers. No credentials or response identity were recorded.

**Design consequence:** the offline candidate now injects an independently
owned browser bridge into the served HTML, without changing official Fluidd
assets. It calls native Moonraker HTTP directly from the browser, so native
authorization, source-IP trust, and token binding remain authoritative.
Only the actual installed browser can validate the bridge under the device's
real CORS, upload, and reconnect behavior; those physical workflows remain
unverified.

### TEST 01.10A physical acceptance update (2026-12-03)

The approved 0.3.7-dev package with retained recovery v8 is installed. On the
target, the existing independent stock checker and recovery verification
passed; the permanent history chain validated; the registered Fluidd service
was healthy with one owned process and three exact startup resources; no
transaction remained. The approved stock baseline SHA-256 remained
`717391f41c077f9ac58df4c839eca865d9a13ddef0df56579c099ce0e34120b3`, and the
reference manifest digest remained
`5beae24bdb0352fb4a809ef76d30c4bed1c3aa1e4213ed8034f39b72f07e8e73`.

The real installed Fluidd v1.38.1 browser showed native `READY`, live
temperature/state data, and 89 visible native macros. A macro detail expansion
showed `A_G28_TEST` parameter defaults `G28_COUNT=3000` and `COUNT=1000`; no
macro was run. A reversible local Dark mode setting survived refresh and was
restored to its original state. Refresh restored the existing authenticated
session and native readiness.

**Owner-assisted upload evidence, 2026-12-03:** the first uploaded file was an
STL. The second was a G-code file uploaded through the installed Full Fluidd
v1.38.1 UI (`© 2026 fluidd: v1.38.1-8823798`, port 8088). The G-code appeared
in the visible file list without an agent-issued page reload. Fluidd parsed
and displayed Cura metadata (0.2 mm layer height, 14.1 cm height, 40.64 m
filament, estimated time 16 h 19 m 2 s; some optional fields were blank) and
rendered a 703-layer toolpath preview. This verifies the current authenticated
upload path at application level; browser protocol frames were not captured,
so this is not a trace of each bridge RPC. The live file-list update is
consistent with event-driven refresh, but no raw Moonraker notification frame
was recorded. The toolpath preview does not prove that an embedded bitmap
thumbnail rendered. No print, hardware command, rename, or deletion occurred.

The unavailable local chooser blocked only the earlier synthetic fixture
attempt. It is superseded by the owner's successful real-file upload for the
upload and metadata checks. A subsequent read-only scan of the active
Moonraker G-code directory found four other existing G-code files with two
valid PNG thumbnail blocks each; the uploaded G-code had no thumbnail block.
For all eight thumbnails, the declared marker size matched the encoded
base64 character count, decoded bytes formed a PNG whose IHDR dimensions
matched the marker, every PNG chunk CRC passed, and a valid IEND ended the
image.

One of the existing thumbnail-bearing files was opened in the actual Full
Fluidd v1.38.1 Jobs and G-code Preview views. The Jobs table showed a generic
file icon rather than a thumbnail; Preview rendered parsed toolpaths, not the
embedded bitmap. This is a physical UI thumbnail-rendering **FAIL** with a
valid fixture, and a real acceptance gap rather than missing test data. The
root cause (client behavior, native Moonraker thumbnail endpoint, or bridge
compatibility) remains undetermined. This independent thumbnail failure does
not prevent a separately approved reboot test. No files were altered.

The offline targeted bridge suite passed four Python cases on Linux Python
3.15.2; its Node-only case was skipped in WSL. Full regression discovery passed
261 tests on Linux Python 3.15.2 and 261 on Python 3.9.25, each with the same
Node-only skip. The standalone JavaScript mapping test had previously passed
with Node 26.13.1. Following separate owner approval, one controlled reboot
completed. Post-boot Moonraker responded, Klipper reported `ready`, printer
state was `standby`, idle timeout was `Ready`, CFS status was available, the
retained recovery v8 verifier and approved stock integrity passed, and the
private history validated with 93 records. The owned Fluidd procd query
reported one instance and its HTTP endpoint returned 200. The official
Fluidd v1.38.1 browser reconnected without manual refresh, returned to Home
and `READY`, and showed live values and 89 visible macros. Creality Print 7.3
remained connected and displayed a live camera image. The owner then confirmed
the touchscreen responded and the native CFS self-test ran. During the owner's
touchscreen Home-Z check, the head moved toward the far rear with grinding and
`[CM2728-x]` abnormal X-axis resistance / motor released; the owner reports
subsequent X-Y then Z homing. Review of the user-provided Klipper log found
`key789` (X position-tracking error too large) at 11:51:26.888 and `key22`
(Y did not trigger after full movement) during `G28` at 11:51:29.060. Repeated
Serial_485 buffer/parser errors also occur around the interval; relation to
the axis fault is unknown. The exact hardware cause and post-event mechanical
safety are not established. No further motion test, Fluidd removal, or
reinstall was performed; physical acceptance is on hold pending native fault
resolution. These results do not establish raw notification protocol behavior.
Upload and metadata passed at observed application level; embedded thumbnail
rendering failed in the tested UI.

### TEST 01.10B — Read-only native configuration and source audit

- **PASS (read-only target paths and metadata):** Moonraker's `root=config`
  file-list API exposed the five support files as config-root entries;
  Moonraker's data path resolves that root to
  `/mnt/UDISK/printer_data/config/`. Klippy's live process command line names
  `/mnt/UDISK//printer_data/config/printer.cfg` (canonical path
  `/mnt/UDISK/printer_data/config/printer.cfg`), and that file includes
  `sensorless.cfg`, `gcode_macro.cfg`, `printer_params.cfg`, `box.cfg`, and
  `motor_control.cfg` from the same directory. Thus the five files shown by
  Full Fluidd are the exact support files loaded by Klippy, not parallel copies.
  The API's five `modified` epochs correspond to 2026-06-23 05:52:34 +0300.
- **PASS (ROM hash and timestamp provenance):** the five support files have
  the same SHA-256 as their counterparts in
  `/rom/usr/share/klipper/config/F008_CR0CN240319C13/`. Their active and ROM
  mtimes are all 2026-06-23 05:52:34 +0300 (2026-06-23 02:52:34 UTC). That UTC
  instant exactly matches the embedded build timestamp printed by the ROM's
  BusyBox 1.33.2 binary. This strongly identifies the June time as preserved
  firmware-image/build metadata, not a June edit performed through Fluidd.
  The active config directory contains one current copy of each support file,
  `printer.cfg`, and six timestamped `printer-*.cfg` backups. Those backups
  are Moonraker-visible but are not named by Klippy's process or the current
  include graph. The ROM has multiple model/template alternatives with the
  same basenames; the active set matches the F008 template above. These are
  stock alternatives, not extra active copies.
- **PASS (active `printer.cfg` write chronology):** active `printer.cfg` has
  mtime 2026-12-03 11:46:48 +0200, whereas its ROM template has the June image
  timestamp. The Klippy log records native `SAVE_CONFIG` at 11:46:48 and names
  `printer-20261203_114648.cfg` as its backup. The active main configuration
  body matches the approved working snapshot and that backup; its ROM delta is
  confined to documented native `SAVE_CONFIG` serialization, with no detected
  homing, movement, or motor-protection setting change. The previously passing
  approved integrity check remains supporting evidence, not proof of runtime
  state. The live clock observed on Dec 3 agreed with the host date, printer
  uptime/log chronology, and a running `ntpd`; available evidence does not show
  that the clock was wrong during prior operations. Historical clock accuracy
  outside the captured log/uptime interval cannot be independently established.
- **PASS (targeted native homing-source and log review; cause unresolved):**
  the owner clarifies that all axes were unhomed after reboot, Home-Z was the
  first manual movement request, and the rearward movement was an additional
  wrong-way movement before the subsequent normal XY/Z sequence. Do not
  classify it as the normal Y-first homing move. Read-only comparison shows
  active `stepper_x` and `stepper_y` values match both the approved snapshot
  and ROM. Neither section sets `homing_positive_dir`: native Klipper infers
  X positive (endstop 352.5 equals its max) and Y negative (endstop -6.2
  equals its min). The owner confirms the normal physical XY homing direction
  is toward the printer front; the reported rearward movement contradicts
  that expected behavior. The active `[prtouch_v3] speed: 5` and
  `[bed_mesh] mesh_min: 5,5` also match the approved snapshot and ROM; the
  November report of speed 300 and mesh minimum 20,20 describes an older
  configuration state, not the current captured settings.
- Klipper logged `x_axes is NULL` at 11:51:20.755, confirming an unhomed state
  at the beginning of the first observed native homing-override invocation.
  Homing callbacks began at 11:51:20.916 and again at 11:51:23.920; Y then
  failed to trigger after full movement at 11:51:25.847. The X position-tracking
  error was logged at 11:51:26.888, followed by the Y no-trigger error at
  11:51:29.060. Native `master-server` records show the touchscreen selected
  return-home `Z` at 11:51:20.647 and sent `gcode/script` `G28 Z` at
  11:51:20.744. It dispatched the same `G28 Z` again at 11:51:29.180 with the
  same request ID, followed by the second override at 11:51:29.186. This
  identifies the native touchscreen/master-server dispatch as the source of
  the second invocation; the retry trigger/reason remains unknown. The second
  homing rail sequence completed by 11:51:40.120.
- The loaded, ROM-identical `sensorless.cfg` sets `xyz_ready` flags to zero at
  startup. `_IF_HOME_Z` has its candidate `G1`/`FORCE_MOVE` operations
  commented out; on an unhomed axis it only updates the bookkeeping flag.
  `_HOME_Y` runs `G28 Y`, then—only after success—moves `Y10` away from the
  front endstop before `_HOME_X` begins. That normal retreat could explain a
  rearward move after a successful Y home, but the first logged Y attempt
  failed and should not reach this line.
- **Native source finding — conditional pre-homing individual-stepper move:** the
  installed `homing_override.py` delegates recursive G28 calls to the original
  G28 handler. The installed `homing.py` checks `box.has_flushing_sign()` at
  the very start of that original handler, before axis parsing, before its
  homing `try` block, and before any endstop homing; when true it calls
  `LEAVE_FLUSH_AREA`. The ROM-identical macro in `sensorless.cfg` executes
  `FORCE_MOVE STEPPER=stepper_y DISTANCE=100 VELOCITY=50`. This is a positive
  movement of one CoreXY motor, not a +100 logical Y move. Active `corexy.py`
  is byte-identical to its ROM copy; its rails are ordered `stepper_x`,
  `stepper_y`, and `calc_position()` maps motor coordinates to
  `X=(stepper_x+stepper_y)/2`, `Y=(stepper_x-stepper_y)/2`. Under that
  configured transform, `stepper_y` +100 corresponds to logical X +50 and Y
  -50 (frontward), assuming the motors follow their commands. It is not a
  source-supported rearward logical-Y explanation for the owner's observed
  rearward move. The macro remains unguarded by successful XY homing and is
  reachable during Home-Z with X/Y unhomed: `_HOME_Y` invokes recursive
  `G28 Y`, which can reach this preamble before Y has homed. The installed
  `homing.py`, `homing_override.py`, `gcode.py`, `corexy.py`, and `force_move.py`
  match their ROM copies, confirming the path is present in stock firmware.
- The source's `run_gcmd()` emits an INFO log `run_gcmd:LEAVE_FLUSH_AREA`
  before executing the macro. No such marker was found in the retained
  incident interval, which contains other INFO records. This weighs against
  execution, but does not definitively exclude it because completeness and
  effective logging configuration for the whole interval are not established.
  The event-time flushing-sign value is unavailable; the current marker path
  was absent during read-only inspection and cannot establish its past value.
  Accordingly this path is **possible but not confirmed as the incident
  cause**. No
  `SET_KINEMATIC_POSITION` invocation is present in the available incident
  log or active macros. Compiled PRTouch v3 help strings reference that
  command as a `SAFE_MOVE_Z` prerequisite, so an opaque internal operation
  cannot be ruled out.
- **Flushing-sign lifecycle and current state:** the installed
  `box_wrapper.cpython-39.so` string table contains the relative storage path
  `creality/userdata/config/flushing_sign` and the compiled APIs
  `set_flushing_sign`, `reset_flushing_sign`, and `has_flushing_sign`. The
  active Python `box.py` only loads the compiled wrapper; no editable Klipper
  source or configuration call site for set/reset was found. The read-only
  Moonraker `box` status object does not expose a `flushing_sign` field, and
  the configured marker path under `/mnt/UDISK` was absent at inspection. The
  current stored marker is therefore absent; the runtime method's boolean
  cannot be independently read through the exposed object query.
- The marker path is on the persistent `/mnt/UDISK` userdata area. If the
  compiled setter writes that path and startup does not reset it, the marker
  can persist across reboot and become stale. The compiled extension contains
  both CFS initialization and flag APIs, but available strings do not show
  call order or prove whether CFS initialization sets, clears, or leaves the
  marker unchanged. It is unknown whether a failed CFS/flush operation or
  interrupted motion can leave a stale indication.
- The native `homing.py` comment labels the preamble “leave flush area”; the
  visible Python gate is `has_flushing_sign()` and it has no current-position,
  homed-axis, or sensor check. `FORCE_MOVE STEPPER=stepper_y DISTANCE=100`
  addresses one motor coordinate. ROM-matching `corexy.py` orders rails X,Y
  and maps stepper coordinates to `X=(Xmotor+Ymotor)/2`,
  `Y=(Xmotor-Ymotor)/2`; therefore `stepper_y` +100 maps to X +50/Y -50
  (front-right) if the motors follow commands. ROM-matching `force_move.py`
  temporarily replaces that motor's CoreXY kinematics/trap queue with a direct
  stepper move, bypassing Cartesian homing/range checks and invalidating
  kinematics. It does not set a logical Y coordinate. The macro does not
  visibly reset the flag or verify physical clearance after moving.
- **Purpose and clearance limit:** Creality's public K2 `homing.py` repeats the
  comment `# leave flush area`, checks `has_flushing_sign()` before parsing G28
  axes, and calls `run_gcmd('LEAVE_FLUSH_AREA')` if true. This establishes the
  intended purpose at the code-comment level: a conditional pre-home move
  associated with a flushing-area state. It does not document what physical
  condition the flag means, why this particular motor direction/distance is
  required, or where the head is expected to start. Neither the Python path nor
  the macro independently verifies area clearance. The physical-area meaning
  and operational necessity of the +100 motor move remain unknown.
- Before the nested `G28 Y`, the ROM-matching homing override issues
  `MOTOR_STALL_MODE DATA=1` and `MOTOR_SYS_PARAM ... ID=70 ... 300`. Active
  `motor_control.switch` is 1, and `FORCE_MOVE` checks the native controller's
  `is_ready` state before moving; it does not visibly disable the controller.
  The stall-mode value and ID 70 parameter semantics are in the compiled
  motor-control wrapper, so the exact motor-protection guarantees during this
  forced move cannot be established. The incident's later X CM2789 event
  confirms a protection error was reported on X, not which protections were
  active on Y during any earlier move.
- **Historical comparison limit:** accepted supervisor-supplied MR54.01
  records 9/9 homing passes, but raw startup/homing traces are unavailable.
  Retained master-server history includes repeated G28 dispatches but no flag
  value or successful-homing result tied to a flag transition. Available
  startup/homing records therefore do not establish whether the marker is
  initialized, set, or cleared during a known-good cycle.
- **Failure and homing-state semantics:** the native `home_rails()` calls
  `toolhead.set_position(..., homing_axes=...)` before movement, but a failed
  Y home propagates through native `G28`; its error handler calls
  `stepper_enable.motor_off()` and re-raises. The installed Cartesian
  kinematics motor-off handler clears all three homed-axis limits. The
  G-code macro runner re-raises command errors when running a nested script,
  so the incident's logged Y no-trigger error cannot continue to `_HOME_Y`'s
  `y_ready=1` assignment or Y10 retreat, and the outer override cannot proceed
  to `_HOME_X` or its BOX/PRES block on that failed invocation. The same-ID
  resend is a new execution; the failed first invocation does not establish a
  successful XY state for it.
- **Native homing exception requiring clarification:** in `HomingMove`, the
  no-trigger error is created only when `get_suspended_det_status()` is not
  `True`. If PRTouch returns `True`, the code does not raise the no-trigger
  error; the homing call can proceed through `home_rails_end()` and return to
  the macro as successful even without a recorded endstop trigger (subject to
  any later branch-specific checks). Since `home_rails()` sets the requested
  axes' kinematic ranges before the move, that branch can leave an axis
  reported as homed without a recorded endstop trigger. The status producer
  is inside the compiled PRTouch wrapper, so its semantics and valid-use
  conditions cannot be established from available source. This is a potential
  native homed-state acceptance gap, not proof of a defect. The incident's
  first Y attempt did log the no-trigger error, so it did not take this
  suppression branch.
- **Historical retry evidence:** retained native `master-server` logs also
  contain the same `G28 X Y` request ID twice, at 2026-11-30 16:55:58.947 and
  2026-11-30 16:56:09.501, about 10.55 seconds apart. This proves native
  repeated-G28 dispatch predates the incident. Available records do not
  securely join that specific retry to a successful homing result, so it is
  not counted as a verified successful retry.
- Read-only `printer/gcode/help` lists `ACCURATE_G28` and `SAFE_MOVE_Z` but
  not `ACCURATE_HOME_Z`; the ROM-identical `ACCURATE_G28` macro calls that
  currently unregistered name. The touchscreen log identifies the Home-Z
  request as `G28 Z` and records its same-ID resend after the first error; the
  exact retry trigger is unknown. PRTouch v3 binary
  strings include a “G28 XYZ FAIL, Need to Retry G28” diagnostic, consistent
  with—but not proof of—the second immediate homing invocation being a native
  retry. Static source supplies the conditional flushing-sign preamble above,
  but the missing invocation marker and unavailable event-time flag prevent
  attributing the first observed rearward movement to it.
- **Historical, limited:** supervisor-supplied MR54.01 reports native homing
  9/9 PASS, but the raw sequence logs are unavailable, so no successful event
  trace can be compared. A separate 2026-11-24 operator report says the then
  active `ACCURATE_G28` had been changed to `NEXT_HOMEZ_NACCU` then `G28 Z`.
  The current active `gcode_macro.cfg` matches the approved snapshot and ROM;
  the November report is a different historical state and does not establish
  which code ran in the December incident or how that earlier change was
  reversed. The unexplained rearward movement and the reason for the immediate
  second invocation remain unresolved; no native file or parameter was
  modified.
- **PASS (targeted socket and error correlation):** Klippy's 11:51:27.580
  `EAGAIN` originates in `_respond_raw` while writing a response/event to
  `/tmp/klippy_uds`; the same-time Moonraker log has no matching error and
  reports a connected/ready Klippy. This supports a response/event write
  failure, not a demonstrated loss or replay of an inbound command. It cannot
  prove whether all command-side effects had completed before the response
  failed. Moonraker separately logged failure to bind its configured optional
  extension UDS because `/mnt/UDISK/printer_data/comms/` did not exist, then
  continued to serve HTTP and connect to Klippy. Source identifies that socket
  as Moonraker's external Agent/extension API; no stock component dependency
  was found in the reviewed source. Fluidd clients communicate through
  Moonraker rather than connecting directly to Klippy's UDS, so any Fluidd
  contribution would be indirect through Moonraker load. No incident-time
  client count, queue-depth, or CPU evidence attributes the EAGAIN to Fluidd.
  Do not create the directory or infer that this optional socket caused the
  motion event.
- **UNRESOLVED (proprietary Serial_485 implementation):** host Klipper maps
  IDs 7, 9, and 17 to `#unknown` because they are not registered in its message
  parser. Its stream parser can return “need more data” for incomplete frames;
  that alone does not establish a transport fault. The Creality
  `Serial_485_Wrapper` is a proprietary compiled extension with no matching
  parser source on the target. Its callback logs zero/incomplete buffers at
  ERROR and the decoded unregistered messages at WARNING. Their paired timing
  suggests related parser-path records; available evidence cannot determine
  whether these IDs are routine polling responses, unsupported replies, or
  actual communication faults. Frequency around the incident did not show a
  unique spike or establish causation.
- **PASS (targeted native fault-label and Home-Z call-path review):** the
  incident log reports Creality `key789` with `values:["x"]` and a native
  position-tracking-error message at 11:51:26.888. `master-server` maps
  `key789` to numeric code 2789; the display log records title `CM2789`,
  subtype `CM2789-x`, and “Abnormal resistance in the x-axis movement
  direction, motor released.” This confirms the native `key789` to CM2789-X
  mapping. The owner's earlier `[CM2728-x]` recollection conflicts with the
  captured display log; no CM2728 event appears in the reviewed incident
  records. Creality's official [CM2789 entry](https://wiki.creality.com/en/printers-general-documents/CM2789)
  describes generic movement-direction resistance, not an extruder-specific
  fault. The owner's Creality Print extruder/blockage wording is inconsistent
  with the official entry and native X-specific display record; its exact UI
  translation source is unavailable.
- Active ROM-matching `box.cfg` sets `extrude_pos_x=133`,
  `extrude_pos_y=378`; Y spans -6.2 (front home) to 400 (rear). Thus
  `BOX_GO_TO_EXTRUDE_POS` targets a point near the rear and moves rearward when
  starting from a smaller Y. The nozzle-wipe fields are X=160..170 at Y=374;
  the separate post-purge sweep fields are X=135..160 at Y=378. Exact travel
  interpolation and E-axis behavior are inside compiled native extensions.
  The homing override calls `BOX_GO_TO_EXTRUDE_POS`, `PRES_CHECK RUN=1`,
  `BOX_NOZZLE_CLEAN`, and `PRES_CHECK RUN=0` only after the sequential Y and X
  G28 calls return without an error. The first Y attempt raised a logged
  no-trigger error, so this block cannot explain its pre-error movement
  through the visible macro path. Native source suppresses a no-trigger error
  if compiled PRTouch reports detection suspended; whether that is a valid
  homing completion condition is unresolved.
- The touchscreen dispatch log contains `G28 Z` for Home-Z and its same-ID
  resend after the first error; it contains no separate pre-homing `BOX_*` or
  `PRES_CHECK` script dispatch. Klippy logs the later `PRES_CHECK`
  strain-gauge success at 11:51:53.970. Native app telemetry records Y=3.79
  after XY homing, then Y=345 at 11:51:47/53, and XY=175/175 when Z is homed at
  11:51:59. This supports rearward travel during the successful retry's
  pre-Z routine sequence, but does not log the exact `BOX_*` command execution
  or a Y=378 waypoint. No explicit E-axis G-code, extruder tracking error, or
  extruder motor-release entry occurs in the incident interval. The compiled
  extension and incomplete command trace mean internal E motion cannot be
  excluded. The owner confirms no filament was loaded and Home-Z was the only
  manual request. No printer files, services, or hardware were changed.
- Identifiable active callers from ROM-identical configuration are:
  `BOX_GO_TO_EXTRUDE_POS` from `LOAD_MATERIAL_HEATING`,
  `QUIT_MATERIAL_HEATING`, `START_PRINT`, `PAUSE_EXTERNAL`,
  `RESUME_EXTERNAL`, `EXTRUDE_TEST`, and the four BOX load/quit heating or
  retrude macros in `box.cfg`; it is also called by `[homing_override]`.
  `BOX_NOZZLE_CLEAN` is called by `START_PRINT`, `PAUSE_EXTERNAL`,
  `RESUME_EXTERNAL`, `EXTRUDE_TEST`, the homing override, and native Python
  `load_ai.py`'s `cmd_LOAD_AI_T_CMD_TEST` (the AI waste-management call is
  commented out). `PRES_CHECK` is called by the homing override and registered
  by the compiled PRTouch v3 wrapper. Native `load_ai.py` also invokes the
  position operation from `execute_toolhead_ai_waste_management` and its test
  command. Static `master-server` strings identify a separate
  `FlushAndCleanNozzle` UI routine that contains BOX commands, but do not reveal
  its complete call graph or connect it to the Home-Z handler. The recorded
  Home-Z dispatch itself is only `G28 Z` and its same-ID resend.
- **PASS (read-only target comparison):** one read-only SSH script compared
  SHA-256 values for six active Klipper config files against the target's ROM
  directory. `gcode_macro.cfg`, `sensorless.cfg`, `motor_control.cfg`,
  `printer_params.cfg`, and `box.cfg` matched ROM. `printer.cfg` differed.
  Existing post-reboot approved stock-integrity verification passed, but this
  focused comparison did not classify every allowed/live `printer.cfg` delta
  and does not prove runtime state. No file was read back into public records,
  modified, or restored.
- **HFR-002 (historical review):** current project knowledge and branch
  histories, the accessible legacy Helper Script and hardware-validation
  records, accepted native Fluidd comparison, and available TEST 01.03–01.10A
  results were reviewed. Raw records for TEST02.14, TEST02.15, TEST02.30,
  TEST03.06, TEST03.08, MR46H, and MR46L were unavailable in accessible local
  material; their existing summaries were not promoted to independent
  verification. A legacy source snapshot contains a disabled wrapper and a
  separate dormant patch function that, if invoked, could rewrite native
  macros/configuration and copy ROM `motor_control.cfg`; it is not part of the
  current Stock First package or its registered Fluidd service. This is a
  source/history finding, not evidence that the legacy action ran during the
  December incident.
- **PASS (sanitized owner log attachment analysis):** the supplied file
  contains 333,325 lines (59,114,034 bytes) spanning 00:00:00 to 12:03:10.
  `Serial_485` appears 32,910 times (about 45.52 marked lines per active
  minute across 723 active minutes); the 11:51 incident minute has 61 such
  lines, adjacent minutes have 43–52, and an earlier 11:46 minute has 103.
  Literal buffer/parser patterns occur frequently, including 32,908
  zero-buffer strings, 250 buffer/message-length records and 18 `Socket
  Closed` strings. These are log-text counts, not independent faults or packet
  loss. The source log corroborates X tracking (`key789`) and Y homing no
  trigger (`key22`); it does not establish a causal Serial_485 relationship.
- **PASS (offline simulated bridge audit):** the bridge only translates its
  explicit native authorization route table. Other JSON-RPC is passed
  unchanged to the original WebSocket `send`; source contains no retry or
  hardware-command replay path. The synthetic fixture confirmed one dispatch
  each for simulated G28/print calls, response-ID correlation when two auth
  calls finish in reverse order, and separate tokens across two fake WebSocket
  clients. Windows Python 3.15.2 with Node passed all 6 targeted bridge tests.
  Linux WSL Python 3.14.4 passed 4 and skipped the two Node-only fixtures
  because Node is unavailable there.
- **Source audit (service):** the independent procd feature service launches
  the owned Fluidd static server; no Klippy/G-code channel, native macro/state
  mutation, motor setting change, or native service ordering change was found
  in the reviewed service source. No incident-time CPU/memory or Serial_485
  load sample exists.
- **Assessment:** a native X/Y motion fault is corroborated. The command
  origin, exact homing state/order, event-time runtime configuration, target
  communication integrity, mechanical condition, and root cause remain
  unknown. No production code change was justified. Physical motion tests
  remain blocked.

## TEST 01.10B external firmware and homing research (read-only)

- The third-party F008 configuration transcription at [usegnu.net's K2 Plus
  reference](https://usegnu.net/2026/05/25/creality-k2-plus/) states that its
  files came from firmware identifying as F008 and warns that headers/builds
  must be matched. Its published `sensorless.cfg` includes the same
  `LEAVE_FLUSH_AREA` macro as the independently inspected active/ROM source:
  `FORCE_MOVE STEPPER=stepper_y DISTANCE=100 VELOCITY=50`. Its visible
  homing override calls the native Y and X homing helpers before the BOX/PRES
  sequence on the Z path. The page contains no `flushing_sign` lifecycle
  implementation; it cannot establish when the compiled flag is set, cleared,
  or persisted. It is a secondary transcription, not a versioned firmware
  archive or independent evidence of the December incident.
- The archived [Guilouz extracted-firmware repository](https://github.com/Guilouz/Creality-K2Plus-Extracted-Firmwares)
  advertises version-to-version extraction diffs from 1.1.0.57 through 1.1.4.8
  and is explicitly archived. The inspected 1.1.0.65 diff does not expose
  `sensorless.cfg`, `homing.py`, `LEAVE_FLUSH_AREA`, or `flushing_sign`; it
  therefore does not establish historical presence/absence or lifecycle
  changes for this path. No code-level firmware-version comparison can be
  claimed from that artifact alone.
- The [official Creality K2 Klipper source repository](https://github.com/CrealityOfficial/K2_Series_Klipper)
  describes itself as a Klipper clone with K2-relevant changes. Its visible
  releases page currently exposes V1.1.3.13 with broad, non-specific update
  notes; these do not identify a motor-direction fix. The official K2 Plus
  download page displayed V1.1.4.11 when checked. Neither source identifies
  the beta build mentioned in the 2025 community thread or establishes which
  retail firmware versions contain or fix the reported direction issue.
- The [K2-OpenKlipper project](https://github.com/grant0013/K2-OpenKlipper)
  is an independent open-source K2 stack, not Creality's stock firmware. Its
  repository describes work on open Klipper, motor/CFS and related systems;
  it may inform future independent research but cannot prove stock-version
  behavior or an official fix.
- Community reports are evidence of user-reported symptoms only. In the
  [2025 K2 Plus thrashing thread](https://forum.creality.com/t/creality-k2-plus-thrashing/45217),
  one owner reported a not-yet-official beta said to address an axis motor
  direction bug; the owner described wrong-way homing more often when the
  toolhead began in the rear half, and reduced—but not eliminated—thrashing
  on that unspecified beta. In the [K2 Pro 1.1.7.0 thread](https://forum.creality.com/t/k2-pro-cy2577-y-axis-failure-y-movement-motor-tracking-error-firmware-1-1-7-0/54592),
  a different owner reports Y tracking/homing faults, but discusses hardware
  and firmware only as possibilities. Neither report supplies verified
  firmware binaries, controlled comparisons, or an official fix notice.
- A separate [K2 Plus 1.1.4.11 forum report](https://forum.creality.com/t/k2plus-issues-since-last-firmeware-upgrade/48424)
  describes normal printing only after the user swapped X/Y motor pins in
  `motor_control.cfg` and mentions reducing stall sensitivity. This is an
  unverified community workaround and must not be copied or treated as a
  safe fix; it also does not isolate a firmware defect from hardware,
  configuration, or setup differences.
- **Interpretation boundary:** `FORCE_MOVE STEPPER=stepper_y DISTANCE=100` is
  a positive individual-motor move, not a +100 logical Y command. The stock
  CoreXY transform predicts X +50/Y -50 for this motor-coordinate delta,
  assuming correct physical response. Thus this macro does not, by itself,
  command rearward logical-Y motion. It runs before homing if the opaque flag
  predicate is true, but execution during the incident remains unconfirmed:
  the expected INFO marker is absent and event-time flag state is unknown.
  The reported rearward motion alone cannot distinguish an unobserved native
  command from a motor direction/response fault. No incident-time motor
  command/encoder trace is available.
- No authoritative evidence located in these sources identifies the affected
  retail firmware range or an official fixed release for the direction bug.
  Preserve that question as unresolved; do not infer a fix from a beta
  anecdote, release chronology, later build number, or unrelated motor
  firmware update.

## TEST 01.10B continuation — first homing command and motor-state evidence

- The visible Z-home override calls `_HOME_Y` first; `_HOME_Y` dispatches
  `G28 Y`. The active and approved-reference Y endstop is at its minimum, so
  the intended logical homing direction is Y-negative toward the printer
  front. Under the ROM-matching CoreXY transform
  `X=(stepper_x+stepper_y)/2`, `Y=(stepper_x-stepper_y)/2`, a pure Y-negative
  move at constant X requires opposite motor-coordinate deltas:
  `stepper_x` negative and `stepper_y` positive. This derives the kinematic
  command expectation only; it does not establish electrical direction or
  physical motor response.
- The incident log begins with X unhomed and later records the first Y
  no-trigger failure and an X position-tracking (`key789`) error. On the
  explicit homing-error path, native G28 calls `motor_off()` and propagates the
  error; the Cartesian motor-off handler clears homed-axis tracking before the
  touchscreen/master-server's same-ID G28 Z retry. Therefore the first failed
  request changes Klipper's motor-enable and homed-state tracking. Available
  records do not show controller/encoder reset, synchronization, or the
  physical state left by those operations.
- Klipper reaching host-side `ready` after reboot is not proof of per-motor
  driver readiness or encoder synchronization. The inspected `FORCE_MOVE`
  readiness guard applies to its direct-stepper command path and is not
  evidence of the standard G28 motor-initialization state. No synchronized
  step/dir, encoder, or per-motor readiness trace was retained. The later X
  tracking error reports an X position discrepancy but cannot prove a motor
  physically reversed or identify the cause of the earlier rearward movement.
- Historical supervisor-supplied MR54.01 reports 9/9 successful homing checks,
  but its raw traces are unavailable. The same-incident retry completed the
  logged subsequent homing sequence, but no detailed per-motor trace permits a
  reliable comparison between the failed first invocation and successful
  retry. The exact incident cause remains UNKNOWN; no speculative correction
  is justified.
- **Historical Mainsail offline implementation result (initial port 8090, now
  superseded):** official Mainsail v2.19.0
  release archive hash `c4d9d96f89851c6ae0709c2f20725447f3fe8c57cf193869b0083441bd93378a`
  and 3,137,812-byte size match the previously verified official release API
  result. Offline implementation adds its own static server and manifest,
  authenticated browser bridge, port 8090, exact procd resources, ownership
  allowlist, recovery routing, and transaction lifecycle. The authentication
  bridge source matches Fluidd's verified bridge exactly. No official frontend
  release files are rewritten on disk, no native service is replaced, and
  Moonraker remains the command path. Synthetic Linux tests verify server,
  process identity/shutdown, package layout, registry/integrity-checker
  constraints, and profile isolation from Fluidd.
  Physical Mainsail UI/service/reboot/native-parity acceptance is outstanding;
  option 04 remains locked. No production service was installed or activated.

## TEST 01.11A — Mainsail listener port correction

The active Mainsail v2.19.0 service profile and server default now select port
4409, with bootstrap health checks and recovery journals using the same port.
The initial offline implementation's 8090 assignment is superseded; its prior
test-register row remains as an accurate historical result. No native service
port was changed. The master assignment requires Full Fluidd to be presented
through native nginx on 4408, with native Fluidd restored at that same route
after disable/removal; native Fluidd no longer has a separate port assignment.
This was a project requirement at that checkpoint. Later master-assignment work implemented the mount-aware ownership, stock-integrity, transaction, and recovery path offline. The route remains unverified on target nginx/OpenWrt and is not physically accepted; see the later Fluidd 4408 presentation lifecycle and test-register entries.

## Fluidd 4408 presentation lifecycle — offline evidence (3 December 2026)

The development implementation binds its Full Fluidd presentation descriptor to the pinned official package digest, the approved Stock Reference Library identity/manifest, and matching active/ROM native Fluidd trees. Installation/update publish this metadata with the feature transaction; the owned procd supervisor waits for native Moonraker/nginx readiness and checks route/service identity. Disable, update, removal, core update and independent recovery restore and verify the native route before unregistering owned resources. The checker rejects a disabled feature that still covers native Fluidd.

Offline verification: 154/154 focused route/lifecycle/bootstrap/recovery tests passed on Ubuntu WSL Python 3.15.2; the full 291-test suite ran with 289 passed and 2 Node-dependent skips on Ubuntu WSL Python 3.9.25 and 3.15.2. Tests used a disposable root-owned scratch copy and actual bind mounts in a private Linux namespace. These results do not establish target OpenWrt, nginx worker access, procd, ARMv7, BusyBox or physical behavior. The implementation is not physically accepted.

## Option 04 frontend coexistence — synthetic offline evidence (3 December 2026)

A Linux WSL integration test bound the independently served synthetic Fluidd and Mainsail distributions on 127.0.0.1:4408 and :4409 while a synthetic native Moonraker API was listening on :7125. Parallel requests retrieved both SPA entry documents, assets, bridge scripts, and Moonraker /server/info. Result: 1/1 PASS for simultaneous listener operation; a second 1/1 test confirms the Fluidd helper has no default port. This proves only simultaneous local listener and HTTP behavior with synthetic assets; it is not official frontend UI acceptance, Creality Print/native-client coexistence, or physical target evidence.
## Development-branch regression workflow permission correction (3 December 2026)

GitHub Actions run 47174532445 on commit 57f54d7 failed both Python matrix jobs before any tests. The workflow correctly changed its scratch tree to root:root with mode 0700, but then attempted `cd` from the unprivileged runner shell. The correction runs directory entry and regression execution inside a root shell, passes the configured Python executable and scratch path explicitly, and prepends the setup-node tool directory to PATH. It preserves POSIX ownership semantics; no integrity checker or production code was changed.

Verified follow-up: run 47176621643 on `bd4ed72dd608536b2715593acd12f72396cf3022` passed all 291 tests under both Python 3.9.25 and 3.15.2. Node.js v26.13.1 was available in both jobs; each ran 291 tests with no skips. The result is CI evidence for the current offline suite only.
## GitHub Pages artifact discovery failure and verified recovery (3 December 2026)

Pages workflow run 47177686032 for source commit 1b3810665f5b386ed6876b928eab14c4cdb7164e completed the MkDocs build and artifact upload. The deploy step reported zero matching artifacts; the reason for that first-attempt lookup failure is not established by the available logs. Rerunning that workflow (attempt 2) found two artifacts named `github-pages` and rejected the ambiguity, consistent with reusing the default artifact name across attempts. The evidence localizes both failures to Pages artifact discovery/metadata; the MkDocs build and upload steps succeeded. A fresh push produced successful deployment 47178422203, which recovered publication but did not prevent the same-name rerun collision.

An intermediate change using custom names (`github-pages-${{ github.run_id }}-${{ github.run_attempt }}`) succeeded in run 47189585927 but failed in run 47191089902: upload completed, then deploy found zero artifacts under that custom name. The official `upload-pages-artifact` documentation requires the deployed artifact name `github-pages`; the custom-name approach was therefore removed.

Final correction: commit `35892a5` retains the exact required name `github-pages` and the official tar archive layout, using `actions/upload-artifact@v4` with `overwrite: true` to replace the same-name artifact on reruns. The workflow adds narrowly scoped `actions: write` for that replacement and leaves deploy checks enabled. Pages run 47191668883 passed package, upload, and deploy. Live HTTP 200 checks confirmed the current homepage/banner, changelog, Helper overview, install menu, stock reference, integrity, recovery, Moonraker, Fluidd, Mainsail, camera, and web-interface pages. The initial “zero matching artifacts” on attempt 1 of 47177686032 remains unexplained; the attempt-2 duplicate-name failure and later custom-name failure are addressed by the final supported workflow.

## MASTER ASSIGNMENT — camera support source findings (4 December 2026)

**Source finding; no target mutation and no new camera feature test.** Reused
TEST 01.07 evidence remains the strongest practical camera evidence: the
workstation go2rtc relay and both unchanged official frontend iframe clients
showed simultaneous live target video, automatic media recovery, refresh,
browser restart and snapshot behavior. It did not qualify an ARMv7 target
service, production authentication, or sustained add-on load.

A read-only target `GET /server/webcams/list` returned HTTP 200 with an empty
list. Moonraker's [official webcam API](https://moonraker.readthedocs.io/en/latest/external_api/webcams/)
defines a shared webcam configuration record in its database and provides
`server.webcams.post_item`/`delete_item`; it does not capture video. The
record is therefore shared metadata for the supported frontends, not camera
runtime state. Any future add-on must create/update only one exact
Helper Script-owned record through the supported API, prove identity and
content before removal, refuse collisions, and preserve all other records.
The target's exact API write behavior has not been exercised; do not treat the
upstream current documentation as target proof.

The current package candidate is official go2rtc v1.9.15 with native Creality
H.264 passthrough, informed by (but not yet target-tested at that version
against) the prior workstation relay evidence from v1.9.14. The candidate
selection remains provisional until target ARMv7 execution, authenticated
signaling, media path, snapshot behavior, resource use, and transaction are
validated. It is preferred over r2rtc v0.1.0 because the K2 Plus has actual
bounded live/reconnect evidence with go2rtc, whereas r2rtc's cited performance
measurement was made from another commit and its documented v0.1.0 has neither
a snapshot endpoint nor built-in HTTP authentication. Neither is physically
qualified as an installed add-on. The tofuliang and bbraeu installer
modifications to native nginx, native startup/service files, Moonraker
configuration, or official frontend files are not adopted.

Official Mainsail v2.19.0 supports an iframe camera service (added upstream in
v2.17); official Fluidd supports the same Moonraker service value. Moonraker's
webcam API stores records in its database and accepts exact record management
through `post_item`/`delete_item`; relative stream URLs resolve against the
Moonraker host, not the frontend origin. See the [Moonraker webcam API](https://github.com/Arksine/moonraker/blob/master/docs/external_api/webcams.md)
and the [Mainsail v2.19.0 release record](https://github.com/mainsail-crew/mainsail/releases/tag/v2.19.0). The target
read-only webcam list was empty. No target database write was performed.

Upstream source review additionally confirms Mainsail's relative go2rtc URL
resolution was fixed in merged PR [#2581](https://github.com/mainsail-crew/mainsail/pull/2581)
and listed in the [v2.18.1 release](https://github.com/mainsail-crew/mainsail/releases/tag/v2.18.1),
before the selected v2.19.0 release. The upstream issue documents the required
relative stream shape as `/go2rtc/api/webrtc?src=<stream>` and the derived
signaling route as `/go2rtc/api/ws?src=<stream>&media=video`. The previous
Stock First record omitted `/api`; that assertion was incorrect and is
superseded by the 9 December physical finding below. The 4408/4409 services
already allow the derived `/go2rtc/api/ws` path, but the wrong record shape
prevented the official frontend from reaching it. The source correction now
uses the documented URL and migrates only this exact registry-owned prior
record. This upstream evidence does not establish live media until retested.

An offline authentication prototype passes a nonce-bound current frontend
credential only to the unique same-host `:4410/` camera iframe. The gateway
calls native `GET /access/user` to validate the Bearer JWT/API key before it
forwards one SDP request to the fixed loopback go2rtc source. Target API
authorization, real browser handoff, ARMv7 service behavior and media-session
cleanup are unverified. Exact webcam-record cleanup after interruption remains
unimplemented: if Moonraker is unavailable, independent recovery needs a
verifiable pending-cleanup journal and must report completion as pending/failed
until the supported API confirms deletion. Option 05 is not production-ready.

No Option 05 physical installation/activation was authorized or performed.
The Home-Z motion safety hold remains; no motion, heat, print, calibration,
CFS operation, reboot, or native service/configuration change occurred.

### Offline gateway implementation checkpoint — 4 December 2026

The repository now has a source-only camera gateway, browser viewer/style,
fixed go2rtc configuration template, exact webhook-registry helper, and
nonce-bound handoff added to the derived Fluidd/Mainsail auth bridges. The
gateway is intentionally restricted to same-host port 4410 and a fixed WHEP
source. It validates user identity with native `/access/user`; it rejects
unauthorized or ambiguous credentials, doesn't send credentials to go2rtc,
doesn't expose go2rtc's API, and doesn't retry an individual offer. The browser
viewer can save a JPEG of the decoded frame and retries a failed session after
closing its local peer with bounded backoff.

Offline selected regression: Windows Python 3.15.2, 29 selected tests passed,
2 skipped; Ubuntu WSL Python 3.9.25, 29 passed, 5 skipped because WSL lacks
Node.js. The Node credential bridge fixture passed on Windows. The HTTP and
upstream behaviors were synthetic. `snapshot_url` is empty, the service is not
integrated with the production feature/procd/recovery/menu transaction, and no
target or actual browser media execution occurred. Therefore this is an
implementation prototype, not an available or accepted Option 05 feature.

### go2rtc release security review

The official go2rtc v1.9.15 release (commit `7c05066`) publishes the ARM32 Linux
binary `go2rtc_linux_arm` with SHA-256
`cbffe4075a004e2015fd9d7e324800ab7968b52f49e9ce803361879d5e246028`.
Version 1.9.15 updates its Go toolchain and dependencies. A public Frigate
advisory describes a v1.9.14 RTSP negative-Content-Length panic; its stated
attack requires a configured malicious RTSP source. Source inspection of the
v1.9.15 parser still shows `strconv.Atoi` used directly before allocation, so
the parser issue must be treated as unresolved for v1.9.15 too. The Stock First
candidate will not configure or expose any RTSP input; it will allow only the
fixed native Creality WebRTC source and keep go2rtc's API private. This reduces
that reported attack surface but is not a general go2rtc security fix.

This source finding is not target execution evidence. v1.9.14 is the version
used in the prior accepted workstation camera relay tests; v1.9.15 remains to
be tested for the same K2 Plus stream and automatic recovery before deployment.
Sources: [official v1.9.15 release](https://github.com/AlexxIT/go2rtc/releases/tag/v1.9.15),
[official tagged parser](https://github.com/AlexxIT/go2rtc/blob/v1.9.15/pkg/tcp/textproto.go),
[Frigate advisory GHSA-4xp7-86rr-9758](https://github.com/blakeblackshear/frigate/security/advisories/GHSA-4xp7-86rr-9758).

## Future K2-series compatibility research — source-only

This research does not add K2 Base or K2 Pro support. The bbraeu contribution
uses configuration-derived model detection and describes manual restoration of
stock-specific state; tofuliang's `get_sn_mac.sh model` uses a Creality helper
mapping from device/board identity. Both are third-party source approaches and
neither is authoritative proof of a retail model/build identity. The reviewed
K2 Pro reports are contributor claims and do not establish Base or K2 Plus
compatibility. The related implementation also modifies native printer
configuration, Moonraker webcam metadata, nginx/startup resources, and/or
official frontend entry files; those changes are not adopted.

For this project, future compatibility requires a separate verified registry
entry for each model and build, based on native Creality model identity plus
corroborating board/build data, that model's own approved ROM/native references,
model-specific configuration and tested behavior. Build volume must come from
that verified profile/native source; a shared SoC or board identifier alone is
not sufficient. KAMP-K2 or model-specific macros are not enabled by these
reports and must not be added without an independently verified need and a
recovery procedure. Base and Pro remain unsupported until separate source and
physical acceptance are complete.

Historical source references: [bbraeu implementation](https://github.com/bbraeu/Creality-Helper-Script-K2),
[tofuliang K2 Plus fork](https://github.com/tofuliang/Creality-Helper-Script-K2-Plus),
[original project contribution](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/issues/3#issuecomment-7372685670).


### Option 05 lifecycle integration continuation — offline only (4 December 2026)

A runtime schema defect was found during source review: the camera package
builder wrote schema 1 with owner_id and printer_host, while gateway runtime
loading accepted only schema and printer_host. The service would have rejected
its own package settings at startup. The loader now validates the exact
owner_id UUID and printer host; focused synthetic tests cover valid and malformed
identities. This is a confirmed source defect and offline correction, not target
execution evidence.

The install and activation order now keeps the shared Moonraker webcam row
disabled until the owned camera service has reported healthy. A focused lifecycle
fixture verified that order. The row is then enabled through the native API and
its UID/content are published to the ownership registry. This avoids exposing a
broken camera entry before the service starts, but no durable journal spans the
external Moonraker database mutation and local registry publication; interruption
between those changes remains a production blocker. Disable, removal, procd and
independent recovery hooks are present but the cross-store interruption protocol
is not fully fault-injection-tested.

Focused offline results after these changes: Windows Python 3.15.2, 35 tests
passed and 2 skipped; Ubuntu WSL Python 3.9.25, 193 tests passed and 3 skipped
in a root-owned ext4 scratch checkout; the generated camera procd definition
passed BusyBox ash -n; Node viewer syntax, modified Python AST parsing and
git diff --check passed. These tests are synthetic and do not qualify target
ARMv7 execution, Moonraker authorization/write behavior, browser video or
snapshot, reconnect, target load, or native-camera coexistence. No target access
or mutation occurred during this checkpoint. Keep Option 05 locked.
### CI fixture correction after camera integration push (4 December 2026)

The first post-push regression run, 47333215841, failed in both Python jobs at `test_core_update_verifies_mainsail_on_port_4409`. The test's fake service module did not expose `RUNTIME_PORT`; production setup calls `configure_feature` before validating the port, but the fixture stub did not configure a profile. Added the expected `RUNTIME_PORT=4409` to the fake module. The focused test passed on WSL Python 3.9.25. Await the full post-correction CI result before treating the push as fully verified.
### Corrected camera-integration regression CI

Commit `841a1701278b5dc0c15c6bfa5882079b4a742f53` supplies the Mainsail fake service's configured 4409 port. GitHub Actions run 47333616774 passed all 333 tests on Python 3.9.25 and all 333 on Python 3.15.2 with zero skips. Earlier run 47333215841 failed on the stale fixture and remains recorded historically.

### Option 05 cross-store recovery protection — offline source finding (4 December 2026)

The interruption window between Moonraker's webcam database and the Helper
Script ownership registry now has an exact root-only transaction journal.
Webcam ensure/enable/disable/remove changes serialize under the shared
operation lock, refuse overlapping core/feature/lifecycle/procd/recovery
transactions, and leave the journal for independent recovery after interruption.
Recovery verifies the approved checker, reference and history; it uses only the
independent recovery payload and native webcam API, rolls ensure/activation
back to disabled, finishes exact removal, and preserves unrelated rows. Review
also removed two journal bypasses: missing-row disable cleanup and a lifecycle
exception. Focused Python 3.15.2 tests cover interrupted enable and remove
reconciliation plus registry semantics (16 passed, 0 skipped); AST parsing and
`git diff --check` pass. This is offline synthetic evidence only. Python 3.9 CI,
actual target API writes/recovery, ARMv7 execution and browser/resource tests
remain pending. No printer contact or mutation occurred.

The first pushed version, commit `f50bde4b7f733d8d4b38f92bf223c149ac85ee45`,
triggered Actions run 47367082010 and failed both Python 3.15.2 and 3.9.25.
Failure logs traced later Fluidd test failures to camera service-profile globals
left selected by the new recovery helper. The helper now scopes camera profile
selection with the shared save/restore context; the focused 16-test Windows
Python 3.15.2 set passes after that change. Corrective Actions run 47367800928
passed 334 tests on Python 3.15.2 and 334 on Python 3.9.25, with zero skips.

## Physical Fluidd recovery-v15 failure evidence — 4 December 2026

The registered Full Fluidd public-tree digest equals the output computed with
recovery v14's embedded bridge and differs from the output computed with
recovery v15's bridge. The exact bridge hashes are `bb9ddbdc…f02f3ae8` (v14)
and `1c90d684…da452a3` (v15). The installed feature-owned
`features/fluidd/server.py` contains the bridge matching the recorded digest.
This directly explains the service's reported staged-tree mismatch.

The updater then failed recovery with `MountError('A bind path component is
unavailable')`. The Full Fluidd target had no bind mount, native
`/usr/share/fluidd` was present, and the temporary `/tmp/stock-first-fluidd-*`
source was absent. The old recovery helper required that temporary source even
when no Full Fluidd mount remained. Independent recovery v15 `--verify` passed;
native Moonraker `/server/info` and Mainsail `/healthz` returned HTTP 200; stock
integrity passed. Full Fluidd's supervisor was absent. This separates bundle
integrity from active optional-feature health.

Offline corrections make route activation use the exact registered
feature-owned server/bridge and make native-route recovery independent of an
absent temporary source. Mount tests (16, one existing skip) and Fluidd package
binding tests (4) passed on Python 3.15.2 and 3.9.25. No corrected package has
been installed or physically accepted.

## Recovery v16 migration fixture — 4 December 2026

After the production v15 update failure, the development core version is
advanced to `0.3.10-dev` and the retained recovery store to v16. The targeted
`test_recovery_version_migration_preserves_prior_bundles_and_approved_bytes`
passes under Python 3.15.2 and Python 3.9.25 as root in WSL. It uses synthetic
v14 and v15 recovery bundles with distinct bytes, injects interruption before
and after atomic publication, verifies both older bundles remain unchanged,
and confirms the approved reference bytes remain identical. This is offline
fixture evidence; the v16 package is not deployed.

## Full Fluidd bridge-manifest failure — direct target and source finding

The owner-authorized 0.3.10-dev/recovery-v16 update failed to restore Full
Fluidd. Its procd log recorded repeated “The staged public Fluidd tree differs
from its manifest” errors. Source review confirmed an incomplete first fix:
route activation selected the hash-verified `features/fluidd/server.py`, while
legacy presentation generation still selected the core recovery server at
`RECOVERY_SERVER_REL`. Because those bridges can differ, the generated
`public_tree_sha256` could not match the bridge used to create the public tree.

The confirmed offline correction passes the exact registry-verified
feature-owned server path into `fluidd_presentation_metadata` during legacy
migration. Initial Fluidd installation retains its core-owned recovery-server
default. Focused source-selection and recovery-v17 migration tests pass under
Python 3.15.2 and 3.9.25. These are offline tests, not target acceptance.

After the failed update, core registry remained 0.3.9-dev, no core transaction
journal remained, independent recovery v15 verification passed, and read-only
HTTP checks returned 200 for native Moonraker 7125, port 4408, and Mainsail
4409. The exact registered Helper Script Fluidd procd service was stopped to
contain its crash loop; its registry remains active and boot links remain
registered. Native services/configuration and physical hardware were not
operated. Full Fluidd is unavailable; camera installation remains blocked.

Subsequent read-only verification confirmed both retained independent recovery
v15 and v16 return exit 0 and report approved stock integrity verified. This
confirms a valid v16 fallback is present despite the 0.3.10 core update
failure; it does not mean the core update or Full Fluidd is healthy.

## 0.3.11-dev update failure and follow-up diagnostics — 4 December 2026

Target package/preflight checks and staged live-stock checks passed, and the
0.3.11 update reached publication. Fluidd service recovery then failed with
`MountError("A bind path component is unavailable")`; rollback returned the
core registry to 0.3.9-dev. The exact path was not included in the old error.
Retained recovery v17 independently verified successfully after the failure,
including approved stock integrity. The exact owned Fluidd procd service was
stopped after its crash loop. No native service/configuration or hardware
operation occurred. 17 mount tests and one recovery migration test pass under
Linux CPython 3.9.25 and 3.15.2 with a diagnostic-only component path addition.
The root cause of the target bind failure remains unconfirmed.

## Core 0.3.12-dev recovery and current frontend check — 4 December 2026

The owner-approved package from commit `342888fb8837234cade55cc6798d0653b3cc0f81`
(archive SHA-256
`310A997B2617A785EFECE3058AA1C125376C07CDA3657973366A6BBAEB2580ED`)
completed its target transaction. The update reported preservation of the
approved stock reference. Independent recovery v18 verification then passed,
including approved stock integrity. A read-only installed-state check reported
core 0.3.12-dev, active owned Full Fluidd and Mainsail services, one Fluidd
supervisor, and no camera installation. The Full Fluidd registered presentation
mount was active.

Read-only HTTP/API and WebSocket checks succeeded for Full Fluidd on 4408,
Mainsail on 4409, and native Moonraker on 7125. Klipper `/printer/info` was
available and reported ready. In the actual separate Codex browser, Mainsail
first displayed a stale connection failure after the update; its Retry control
restored the dashboard. Later browser snapshots showed both Mainsail and
Fluidd dashboards with live temperature values. This does not establish
automatic reconnection without UI interaction. No hardware control was
activated, and native files/services/configuration were not changed.

## Native authorization finding and recovery-v19 correction — 4 December 2026

The installed Creality Moonraker `/access/info` result exposes only its
available sources and default source; it does not include upstream's `trusted`
boolean. The prior check incorrectly treated the absent field as false. A
read-only request from the printer to `/access/user` returned the reserved
native `_TRUSTED_USER_` identity. Installed authorization source confirms
native trusted-IP checks are active, so the existing local service authorization
can be reused without API-key/JWT handling, credential extraction, or trust
network changes.

The webcam registry now verifies that exact identity before listing or writing,
and the install preflight still runs before camera file publication. Recovery
support includes the same registry helper, so the source advances from core
0.3.12-dev/recovery-v18 to 0.3.13-dev/recovery-v19. Focused Python 3.15.2
results: camera registry 16/16 and camera lifecycle ordering 2/2. The recovery
migration test needs Linux; Windows Python cannot import `fcntl`, and WSL bash
is unavailable in this session. No target camera write/install has occurred.

### Option 05 production-menu entry — 5 December 2026

Read-only SSH independently reconfirmed the installed core at 0.3.12-dev, the
registered Fluidd and Mainsail services running, native Moonraker returning the
reserved `_TRUSTED_USER_` identity on local `/access/user`, an empty webcam
list, and Klipper ready. The authorization correction has a passing Linux
Actions run `47442740354` for Python 3.9.25 and 3.15.2.

Source review then found Option 05 was displayed but not dispatched by the
installed production menu, despite a complete `CameraLifecycle` implementation.
The focused follow-up adds the menu dispatcher and status refresh for install,
activate, update/repair, disable, remove, and health. It preserves the native
Moonraker trust gate, idle/native checks, ownership transaction, and rollback.
The prior unauthorized `/access/info.trusted` assumption was also corrected in
the helper documentation. Core 0.3.14-dev/recovery-v19 is packaged from the
pushed commit with a locally verified fixed set of 24 source members; Actions
run `47445374087` passed both regression jobs. The official go2rtc ARM binary
matches its official v1.9.15 digest and ARM ELF header. Neither asset has been
transferred or installed. No target camera write or native change occurred.

Target update and camera installation remain pending package review, Linux CI,
and exact package approval. Keep the existing motion hold. No native config,
service, database, or hardware state was changed.

### Native Creality Moonraker webcam API behavior — 5 December 2026

Read-only inspection of `/usr/share/moonraker/components/webcam.py` verified
that `WebCam.from_web_request()` consumes `name`, `location`, `service`,
`target_fps`, `stream_url`, `snapshot_url`, `flip_horizontal`,
`flip_vertical`, and `rotation`. `_save_cam()` stores the database record keyed
by name; `_list_webcams()` returns `WebCam.as_dict()` with `source`, but no
database UID, `enabled`, `extra_data`, `target_fps_idle`, `icon`, or
`aspect_ratio`. Native DELETE selects by `name`, not UID.

The failed installation's root-only transaction journal and exact sole
Moonraker row matched the attempted Stock First Camera record. The row was
removed through native Moonraker's DELETE API after verifying trusted local
identity and exact fields. The old v19 recovery routine then reproduced the
same incompatibility by attempting to re-create an "enabled=false" row. No
native service or configuration file was changed. The printer currently has a
pending camera webcam transaction that must be resolved by updated independent
recovery before any retry.

The corrective source uses only native fields, stores ownership as an exact
root-owned name/field record, removes the row on feature disable, deletes by
name, and has a narrowly matched legacy-journal cleanup path. Core 0.3.15-dev
and recovery-v20 are being prepared. Target execution of the correction,
camera process startup, browser streaming, snapshot, reconnection, and resource
measurements remain pending.


### Option 05 frontend update and camera UI follow-up ? 5 December 2026

The target camera feature is installed and its independently owned service is
active. The core-owned Fluidd and Mainsail wrappers were refreshed through the
normal feature lifecycle to include the nonce-bound camera authorization
listener. Both served bridge endpoints returned HTTP 200 and contained that
listener. Full Mainsail reconnected to native Moonraker and the browser showed
live native standby, temperature, file-list and macro information. Native
Creality camera services were left unchanged.

Actual camera UI acceptance remains blocked. Fluidd shows the owned camera row,
but its browser profile is disabled and requires a usable snapshot URL and
aspect ratio. The owned WebRTC viewer provides authenticated in-frame JPEG
download but no separate snapshot URL. Mainsail lists the Moonraker webcam row,
but the inspected settings preview did not display live video. A standalone
camera page correctly refuses unauthenticated access. These observations do
not establish a broken native camera source or relay. Reuse the original Helper
Script's proven frontend camera integration and adapt only its necessary routing
and configuration to ownership, native authentication and reversibility. Do
not introduce another transport or weaken authentication.

A separate Fluidd lifecycle defect was fixed in source: update metadata was
evaluated while the active owned presentation obscured native
`/usr/share/fluidd`. Updates now restore the native route before metadata
validation and re-enable the previous route if preparation fails. Two targeted
Python 3.15.2 regressions passed. Physical disable/update/enable succeeded and
Full Fluidd health passed. No movement, heat, homing, calibration, CFS
operation, printing, reboot, or native modification occurred.

### Option 05 frontend credential handoff — 5 December 2026

Direct browser inspection of installed Fluidd v1.38.1 and Mainsail v2.19.0
confirmed that their owned Moonraker webcam row uses the same camera iframe
URL. Fluidd's local profile remained disabled and its editor showed empty
snapshot/aspect-ratio fields. Mainsail's embedded preview loaded the owned
camera page, which displayed “Waiting for native authorization…”. Neither
frontend showed advancing video. These are direct UI observations; they do not
prove a failure of the native camera source.

Source review of the independently owned Fluidd and Mainsail bridges confirms
that camera credentials are relayed only when the native WebSocket identify
parameters contain a bearer access token or API key. The bridge requires the
exact camera iframe origin, path, source window, and nonce. A trusted-client
session without a bearer/API credential cannot satisfy this handoff. The
browser's identify payload was not captured, so this is a source-supported
leading cause of the observed wait state, not a fully isolated runtime cause;
iframe origin/frame-match rejection also remains possible. The camera gateway
intentionally fails closed when it receives no valid credential.

Official Moonraker documentation states that oneshot tokens expire after five
seconds, are single-use, and are intended to be supplied in a `token` query
argument. The inspected upstream authorization implementation also binds the
token to the issuing client IP. These are official upstream semantics; exact
installed Moonraker 1.0.5 oneshot behavior was not directly exercised. This is
not a safe fit for the current gateway handshake: project rules forbid
credentials in URLs/logs, and the gateway's local Moonraker request does not
originate from the browser IP. Do not extract
the global API key or substitute an unverified frontend assertion. A compliant
identity handoff remains unresolved.

### Target-side Home-Z incident log recheck — 5 December 2026

Using the existing pinned root SSH identity, a read-only targeted review of the
printer's incident-date Klippy log reconfirmed the first Y-home no-trigger and
X `key789` tracking error. It also exposed a post-error sequence: at
11:51:26.983 Klippy logged `FORCE_MOVE stepper_y distance=0.010`; at
11:51:26.994 it logged `motor_check_protection_after_home
MOTOR_CLEAR_ERR_WARN_CODE NUM=0 DATA=5`; the failed G28 response followed at
11:51:29.060, before the same-ID retry. This is post-fault handling, not the
earlier rearward movement. The command's exact effect on the motor controller
is not established by the available source/logs. No per-motor step/direction,
encoder, or controller-readiness trace was found. The expected first logical
homing leg remains Y-negative/frontward, so the owner-reported rearward motion
remains unexplained. No cause or corrective change is justified; physical
motion remains on hold. This was read-only inspection, not a test or a new
physical verification.

## Read-only menu diagnostic boundaries — 5 December 2026

The Klipper and Moonraker log menu now streams at most the last 50 lines and
redacts common credential fields, authorization schemes, cookie/session values,
token query values, private IPv4 addresses, and MAC addresses before display.
The focused Python 3.15.2 redaction regression was rerun after adding cookie and
session-token coverage and passed. This is a bounded presentation safeguard;
it does not sanitize every possible proprietary identifier in arbitrary log
text.

The Moonraker configuration menu performs a topology-only check of the
documented stock config, active config, native init script, and boot-link path.
It displays presence/status and counts uninspected include targets without
printing their names or following them. Reads are limited to regular files at
the fixed paths; opening uses no-follow where available and verifies the opened
file identity against the prior metadata check. It can detect a direct mutual
include between the two known config files. It does not parse the full include graph,
validate configuration semantics, or establish which configuration the live
process has loaded.

Option 29 uses the existing native firmware detector and displays the primary
detected firmware version/source independently from build validation. If the
approved-reference read fails, the menu still attempts the native version
sources and does not replace a detected version with `UNKNOWN`. This was
verified with offline fixtures only; no target query occurred in this change.

## Recovered camera source and minimal adaptation — 5 December 2026

The original Helper Script history contains `scripts/camera.sh`; commit
`7ad47eaca7212222e832a51c0ecea570b4038172` added Mainsail support, and commit
`2cc1e1b9bc72bb9a4caa7a11ca7867df3c5f1cb7` changed the source to
`webrtc:http://127.0.0.1:8000/call/webrtc_local#format=creality` and removed the
older Python signaling relay. Historical TEST 01.05–01.07 records report the
native H.264 source relayed once through go2rtc v1.9.14 and consumed by both
unmodified official frontends, with snapshots and later bounded media recovery.
Those historical results do not prove the old `camera.sh` installer was safe,
nor do they verify the current target candidate.

The current source-generated go2rtc config and template now use the same fixed
native loopback endpoint and Creality format modifier. The current candidate
still pins go2rtc v1.9.15, binds its general API to loopback, and keeps its
credential-checking gateway/viewer. Two focused Python 3.15.2 tests passed for
the generated package config and template/config parity. No target execution,
browser media, snapshot, reconnection, or resource test occurred here.

The legacy script's presentation used one Moonraker `webrtc-go2rtc` webcam
record for both frontends, with its stream proxied through port 4409 and a
snapshot URL to go2rtc's `api/frame.jpeg?src=k2plus`. It also inserted native
Vue-store changes into Fluidd and Mainsail indices to force the record enabled.
The separate legacy watchdog polled go2rtc producer presence/received-byte
counters and called its stream API when it saw an absent or stale producer;
commit `420eabab0693a284a9c32792fc9317af13baafff` had additionally introduced
iframe keepalive/session-storage reload logic, later removed by the
`#format=creality` correction. These are source-history findings, not proof
that each legacy behavior worked reliably. In the accepted TEST 01.05 relay,
the direct go2rtc JPEG route returned HTTP 500; successful workstation
snapshots used bounded FFmpeg decoding. TEST 01.07 later verified the existing
diagnostic viewer's automatic peer recovery and canvas snapshot path. The
current authenticated iframe candidate has not yet passed those browser tests.

## Camera auth handoff and playback watchdog correction — 5 December 2026

Source review found that the current viewer's HTML and HTTP response both set
`no-referrer`, while the viewer required a valid `document.referrer` before it
would request credentials from the parent. Thus it could never initiate the
message handoff in the intended privacy configuration. The viewer now sends a
random nonce-only request to its parent; the already-owned frontend bridge
checks the exact iframe window and origin, and the viewer accepts credentials
only from that parent at same-host ports 4408/4409. Credentials remain in a
message and request header, never a URL or log.

After WebRTC negotiation, a 2.5-second progress watchdog requires advancing
video frames within 15 seconds. Only then does the page report live and enable
the canvas JPEG download. A later stall disables the snapshot control and
closes the old peer before bounded exponential reconnect. The independent procd
service continues to own go2rtc process recovery. These source-level findings
were exercised with Node fixtures, not a physical browser session.

The current offline candidate additionally publishes bounded JPEG frames from
the authenticated viewer to an in-memory cache and exposes the exact
`/snapshot.jpg` URL registered with Moonraker. Retrieval requires a short-lived
HttpOnly session cookie issued only after native authorization; the cookie is
path-scoped, snapshots expire after 15 seconds, and publishing requires a live
viewer session plus valid native credentials. A synthetic HTTP fixture verifies
unauthorized rejection, authorized JPEG publication, the cookie attributes,
and authorized retrieval. This is offline evidence only, not a browser or
target result.

## Option 05 resumed live browser check — 8 December 2026

Direct read-only Moonraker queries at the current checkpoint reported Klipper
`ready`, print state `standby`, idle timeout `Ready`, and a ready webhooks
state. The only native Moonraker webcam row was the owned `Stock First Camera`
entry with service `iframe`, the camera gateway stream and snapshot routes, and
15 FPS. Both official frontend pages loaded in the hidden Codex browser and
rendered current native printer status, temperatures, and file/macro data. No
printer control was activated.

The Mainsail webcam settings preview loaded the owned iframe, but it remained
at “Waiting for native authorization…” and its snapshot control was disabled;
no advancing video or snapshot was observed. In Fluidd, the camera editor was
changed to enabled with a 16:9 aspect ratio and submitted once. Reopening the
same editor showed the profile disabled with no aspect ratio. A read-only
Moonraker database query also found the Fluidd `webcams` value remained empty.
This establishes that the attempted Fluidd profile did not persist; it does
not identify whether the UI save action, native database API, or interaction
method caused the result.

The native `/access/user` endpoint returned the trusted-system identity, and a
read-only `/access/users/list` summary found no non-trusted user. Source review
shows the camera parent bridge relays only a bearer token or API key captured
from the frontend WebSocket identify request. The browser identify payload was
not captured, so missing credentials are a source-supported explanation for
the iframe wait, not a fully isolated cause. No safe credential-free path was
identified; do not infer that the viewer can trust the local Moonraker service
identity as proof of the browser session.

No live camera stream, snapshot, automatic reconnect/stall recovery,
simultaneous viewer, native Creality camera coexistence, or resource test
passed in this check. No Moonraker webcam row, native file, service, or
configuration was changed. No motion, heat, CFS actuation, print, or reboot
occurred. Option 05 remains unaccepted.

## Option 05 secure go2rtc source correction — 8 December 2026

Current source changes retain official go2rtc v1.9.15 and the verified native
Creality source `webrtc:http://127.0.0.1:8000/call/webrtc_local#format=creality`.
The management API remains loopback-only, and configuration limits enabled
modules and API paths to the go2rtc WebSocket signaling and JPEG frame routes.
The webcam candidate uses the official `webrtc-go2rtc` frontend service with
relative stream and snapshot URLs for the fixed `k2plus` source. The pinned
Fluidd and Mainsail releases support this service; Mainsail v2.19.0 includes
its relative URL resolution fix.

The Mainsail-owned server overwrites the forwarded client-IP header from its
actual socket peer before proxying to the loopback camera gateway. The gateway
accepts a trusted-client path only after its local `/access/user` identity is
the native trusted service, the reported Moonraker trusted-client list matches
that exact IP/CIDR, and `force_logins` is false. Otherwise it accepts a
short-lived session only after Moonraker validates the actual bearer/API-key
credential; it does not retain the credential. Wrong-IP use of a session no
longer invalidates the rightful client's session. These are source and offline
fixture findings; target configuration and browser behavior remain unverified.

The Mainsail server has exact fixed-source WebSocket and JPEG routes and denies
management paths. The 4408 camera route is not yet installed in native nginx.
Existing feature ownership, integrity, and independent recovery schemas do
not yet register or restore a native nginx configuration change. Do not treat
the Fluidd route, native nginx modification, or camera support as ready for
physical acceptance until that route is transactionally tracked,
integrity-checked, and recoverable. Native Moonraker source/configuration were
not modified.

## Option 05 native nginx route lifecycle — source/offline finding, 8 December 2026

The source now integrates the Fluidd 4408 route into Camera Support ownership,
stock integrity, feature lifecycle, Revert to Stock, and independent recovery.
Before a new receipt is captured, the installed stock checker must pass. The
route helper binds the exact `/etc/nginx/nginx.conf` original bytes and
metadata to a core-owned recovery helper; it accepts only a regular singly
linked file, one direct 4408 server, a `/webcam/` anchor, and successful
`nginx -t`.

The helper journals an atomic route replacement, preserves owner/group/mode,
xattrs, and original metadata for restoration, validates nginx before reload,
and removes only the byte-identical managed block. Pending `enable` journals
finish the exact registered route intent; pending `disable` journals restore
the original route state. Independent recovery runs the approved stock checker
before it clears the journal. The camera procd launcher waits while this route
journal is pending, then follows the registry's active/disabled state.

The 8 December focused Linux WSL tests exercised route transformation,
transaction rollback/interruption, receipt binding, exact integrity
recognition and tamper rejection, lifecycle ordering, and independent
recovery. They did not read or change the printer's nginx file and did not run
the target's nginx executable. Native Moonraker source/configuration and
trusted-client policy remain outside this change. Target nginx shape, live
media, browser authorization, snapshots, reconnection, coexistence, and
resource use remain unknown.

## Option 05 update preflight — incoming checker scope mismatch

On 8 December 2026, direct source/checker review found that candidate core
0.3.22-dev added `/etc/nginx` to the stock integrity checker's roots while the
device's existing approved schema-3 reference had been captured before that
root was included. Running the incoming checker against the current approved
reference produced `Saved firmware reference differs from ROM`. The retained
reference itself was not changed. The target's native `nginx.conf` matched its
ROM copy; the only observed active-tree additions were the exact empty nginx
worker temporary directories described in the private target record.

The core updater's interrupted-update recovery validates the installed tree
and candidate staging trees with the incoming checker before publication. If
the current tree fails and there is not exactly one verifiable backup, it
stops with an ambiguous-recovery error and preserves the candidates. Source
review of that control flow plus the independent checker result identifies why
this update did not publish. This conclusion is source/checker evidence from
the current assignment, not a claim that the camera route or update was
installed. The narrow compatibility correction was published in commit
`9b78c9616289567bc0d373a500a71762084e98a0` and passed the full regression
workflow on Python 3.9.25 and 3.15.2. The resulting package remains physically
unapproved; no camera route or core update has been installed from it.

During the 9 December 2026 authorized deployment attempt, the corrected
incoming checker reached the live target but rejected `/etc/nginx/scgi_temp`.
Read-only inspection found nginx worker uid/gid `65534:65534` and both exact
empty runtime directories at uid/gid `65534:0`, mode `0700`. This is direct
target metadata evidence; it does not establish a successful update. The
checker was narrowly adjusted to bind directory UID to the live worker UID and
require the exact root group/mode/allowlisted empty path. A focused offline
lifecycle regression passed; the correction was published in commit
`f054324230073cd8666dfdcb9578e1c3a48c8b12` and CI run 48261939996 passed on
both Python 3.9.25 and 3.15.2. The new package still requires exact owner
approval; no target installation occurred.

Later on 9 December 2026 the owner-authorized f054324 package installed core
0.3.22-dev while retaining recovery v24 and the approved reference. The live
menu reported Full Fluidd and Full Mainsail healthy; Moonraker reported
standby. The camera repair did not complete: direct API inspection found one
uniquely reserved camera row with legacy `iframe` service, saved URLs on 4410,
and live URLs on 4409. Only those two URL fields differed. The guard preserved
the row; camera feature state is disabled. Read-only nginx validation passed
and the original approved config digest was unchanged. These are direct
physical observations; they do not prove video or snapshots.

Offline Linux WSL tests for the exact 4409 legacy-row correction pass: camera
registry 18/18, feature lifecycle 37/37, Python 3.14.4 under root for POSIX
ownership fixtures. The source change is not yet published or physically
installed at this checkpoint.

## Recovery migration must use the verified incoming core version — 9 December 2026

**Physical/pre-publication evidence:** the authorized 0.3.23-dev/recovery-v25
update reached and passed incoming stock verification, then stopped while
retaining recovery. Its rollback was reported verified. Read-only inspection
showed the target remained on core 0.3.22-dev/recovery v24, with the approved
reference unchanged and the existing camera-webcam journal still present.

**Source finding:** `update_installation` had invoked the running bootstrap's
`_publish_retained_recovery`; that module therefore selected the installed
v24 directory for incoming v25 support. The exact fail-closed refusal is
correct when a same-version bundle has changed. The source correction instead
loads the incoming bootstrap from the already validated stage and uses its
publisher, which creates a distinct incoming-version directory. This finding
does not establish that the corrected package has been installed or that the
camera works.

## Option 05 camera rollback ordering — source finding, 9 December 2026

The activation handler's original rollback tried to remove the exact owned
Moonraker webcam row while the camera feature registry still said `active`.
Registry validation correctly refuses an active camera with a missing owned
webcam entry. This left an exact remove journal and an active camera service,
and the rollback exception obscured the original route activation error.
Source now stops the camera's exact registered procd service before route
restoration and webcam-row removal. Independent recovery validates the
camera-removal journal against the installed identity and ownership registry,
then stops the service before native API reconciliation. Focused offline tests
passed in Ubuntu WSL on ext4 under root: service lifecycle 39/39, recovery
15/15, and incoming recovery-store migration 1/1. This does not resolve the
original route activation error or demonstrate camera playback.

## Option 05 pending-webcam recovery path — offline source/test evidence, 9 December 2026

The exact camera-removal journal is allowed through a core update only after
owner/host/operation flags, approved firmware identity, and the currently
installed retained recovery bundle validate. Fluidd and Mainsail can start
while the camera service remains deferred on its webcam journal. After core
commit, the incoming versioned independent recovery resumes the journal,
disables the exact registered camera service resources, and reconciles the
native webcam row. If this post-commit recovery fails, the new core is retained
and the journal remains for independent recovery; the updater does not claim
rollback. Focused WSL ext4 tests passed: service/recovery combined 55/55 and
bootstrap recovery migration/resume tests 2/2 on both Python 3.15.2 and 3.9.25. No physical
update or camera playback is verified by this source finding.
## Option 05 live camera diagnosis — 9 December 2026

The current target was checked read-only during the resumed camera assignment.
Moonraker reported print state `standby`, idle timeout `Ready`, and Klipper
`ready`. The camera service, go2rtc, Full Fluidd 4408, Full Mainsail 4409, and
native Moonraker 7125 listeners were present. The native nginx configuration
matched the previously approved camera-route digest, and Moonraker listed one
camera row. This is a point-in-time state check, not camera acceptance.

The installed go2rtc configuration enabled `api`, `ws`, and `webrtc`, allowed
the exact `/api/frame.jpeg` path, but omitted the `mjpeg` module. A direct
loopback snapshot request returned HTTP 404. Official go2rtc documentation
identifies `/api/frame.jpeg` as an MJPEG-module endpoint. The source correction
adds that module while retaining the allowlist and loopback management bind.
See [go2rtc module documentation](https://go2rtc.org/internal/) and the
[official API schema](https://github.com/AlexxIT/go2rtc/blob/master/website/api/openapi.yaml).

The installed Mainsail HTTP server digest did not match the current repository
server source and lacked its camera HTTP proxy routes. In the actual headless
frontend checks, Fluidd's camera snapshot request returned 503 and Mainsail's
route returned 404. The source already contains exact camera route handling;
the next transactional core/Mainsail update must publish that version. No
native Moonraker source, configuration, or authentication policy was changed.

### Follow-up: generated go2rtc config blocked camera startup — 9 December 2026

During the authorized 0.3.26-dev/recovery-v28 repair, the target camera
transaction rolled back to disabled after its shared procd health check failed.
The target config lacked `mjpeg`. Source comparison confirmed that
`prepare_camera_files()` emitted a separate hard-coded module list without
`mjpeg`, while `gateway.make_go2rtc_config()` requires it and the checked-in
template already contains it. `gateway.load_distribution()` checks exact
configuration equality before the server starts, which explains the failed
health check and the earlier snapshot 404. The health-timeout text incorrectly
called the shared service Fluidd during camera activation; source now reports
the selected feature name.

Focused Linux Python 3.15.2 tests passed after adding `mjpeg` to the generated
module list and correcting the timeout label: feature-service tests 41/41; recovery migration and exact
pending-webcam resume tests 2/2. The Windows bind-mount migration attempt
failed its POSIX ownership precondition and passed when rerun from root-owned
Linux scratch. The correction is not yet installed and no camera playback
result is claimed.



## Master Assignment 02 — v44 update observation — 11 December 2026

Direct read-only observations after the v44 transaction: native API reported
`print_stats=standby`, `idle_timeout=Ready`, and `webhooks=ready`; HTTP probes
returned 200 from Full Fluidd 4408, Full Mainsail 4409, and native Moonraker
7125. Core and camera-webcam transaction journals were absent. The managed
installation had no `.pyc` files and the exact reported
`scripts/stock-first-feature-service.pyc` was absent. The menu's `UNKNOWN` /
`NOT AUDITED` labels are not evidence of failure or health and were not used.

The updater reported 134.508 seconds total, which fails the 120-second maximum.
Its own timers attribute 17.811 seconds to Fluidd stop and 20.607 seconds to
starting/checking affected services, including a 16.285-second route operation;
6.759 seconds were spent checking unaffected Camera/Mainsail. Phase timers are
nested. See `test-register.md` for the recorded breakdown and provenance.


## Master Assignment 02 — v45 physical update and menu timing (12 December 2026)

Direct target results after the CI-verified 0.3.43-dev / recovery-v45 update:
transaction completion 91.814 seconds; menu-ready total approximately 93.002
seconds; startup 0.370–0.438 seconds; main render 0.025–0.067 seconds;
installed-feature display 0.096 seconds; Mainsail submenu open/cancel/return
0.063 seconds; scoped Mainsail health 1.274 seconds (2.432 seconds through
return to the main prompt). Each measured path met its stated maximum. The core
update passed the 120-second maximum but missed the preferred 30-second target.

The 5,457,920-byte package from commit
`99ffac24d7b6369f1220c95add7336872e558e00` had SHA-256
`cce4c6b31f6132c145e6ec979b8c8a09a189646078e4f27737ccfd3f4f710433`; Actions
run `48894329267` passed both configured Python versions. The target's approved
reference manifest remained unchanged, retained v44/v45 recovery verified,
operation-scoped stock checks passed before and after publication, add-on health
passed, all expected ports returned HTTP 200, and no transaction/updater or
managed bytecode remained. These are point-in-time physical and scoped results;
they do not establish comprehensive ROM audit, video/browser acceptance,
reboot persistence, motion safety, or unmeasured lifecycle timings.
# Master Assignment 04 — menu metadata and upload routing (12 December 2026)

A read-only invocation of the installed `bin/stock-first-start.sh` on the K2
Plus reached its first prompt in 2.543 seconds; the first-render phase was
2.527 seconds. The menu displayed the approved
reference's cached firmware build classification, live `STANDBY`, live CFS
connection and four-slot capacity, and `Stock integrity: NOT AUDITED`. No
startup stock scan was performed. The wrapper's full wall clock was 3.69 s
through normal exit; this includes process exit and is not the first-prompt
measurement. The older 5.739 s report has no retained phase record.

Focused offline regression: the Mainsail server forwards a multipart
`POST /server/files/upload?root=gcodes` to native Moonraker exactly once,
preserving path, content type, body, returned status, and response body. Test
`test_native_moonraker_upload_route_forwards_multipart_request_once` passed
under the Ubuntu WSL Python runtime. Earlier authorized physical standard API
uploads through both 4408 and 4409 returned 201 without queuing or starting a
print; these were not OrcaSlicer application UI tests.

## Master Assignment 04 — v57 target and Orca client configuration (12 December 2026)

The exact package built from `7d16988c7731ec9bf528bbb753a27a4bcccebc9d`
installed Core 0.3.54-dev and recovery v57. GitHub Actions run `49024132359`
passed Python 3.9.25 and 3.15.2. Core update measured 107.716 seconds
internally and 112.989 seconds through the ready menu prompt. Full phase
timings are in the private transcript recorded in `test-register.md`.

The menu showed the five requested metadata fields: approved-reference build
classification `PHYSICALLY VERIFIED`; live printer `STANDBY`; live CFS
`1 CONNECTED`; capacity 4; stock integrity `NOT AUDITED`. First standalone
startup was 3.415 seconds (over the 3-second maximum); the immediate warm
repeat was 2.603 seconds. Both were retained. No full startup audit ran.
Operation-scoped stock checks passed before and after the core update; the
approved reference remained preserved. Registered Fluidd, Mainsail and camera
were active, native Moonraker/Klipper ready, print standby, idle timeout Ready,
and ports 4408/4409/7125 returned HTTP 200. Both frontend snapshot endpoints
returned valid JPEG responses. Advancing video and Creality Print were not
re-observed during this core-only update.

Read-only inspection of the local OrcaSlicer settings found the printer entry
for Mainsail 4409 configured with `printer_agent_id=crealityprint`. Its
retained application log records Creality-specific upload `/upload/...` and
server-info calls returning 404 from the Moonraker endpoint. This directly
identifies an API-dialect mismatch: Mainsail exposes the standard Moonraker
upload route `/server/files/upload`, not the Creality Print `/upload/...` API.
Prior physical uploads through the standard Moonraker API on both 4408 and
4409 returned HTTP 201; the focused Mainsail proxy regression confirms
single forwarding and response preservation. No Orca UI session or config
change was made. An actual Orca upload using a Moonraker/Klipper host agent
remains unverified until the owner selects that mode in the client.

## Master Assignment 05 — Orca agent protocol and CFS source review (13 December 2026)

**Source review, not target verification:** official OrcaSlicer v2.5.1's
Creality agent uses the native `/info` REST route, Creality `boxsInfo` WebSocket
query, `/upload/<filename>`, and native `colorMatch` plus `multiColorPrint`
WebSocket preparation. Its Device UI setting is separate and can point to
Full Fluidd 4408 or Full Mainsail 4409. With no explicit port, the HTTP URL
formed from the bare printer address defaults to port 80.

Official OrcaSlicer v2.5.1's Moonraker agent queries
`/printer/objects/query?box` and translates returned slot/material/color fields
into its filament-system payload. Its inspected print path performs Moonraker
upload and a generic `SDCARD_PRINT_FILE`; no native Creality CFS mapping or
preparation request was found in that agent. Upstream issue #14191 describes
Moonraker CFS send-dialog slot mapping as a separate feature and marks its
requested implementation not planned. Inventory sync therefore does not
establish end-to-end K2 CFS mapping support.

Current Helper Script Mainsail source proxies only the explicit Moonraker
HTTP prefixes and WebSocket to port 7125. It does not expose Creality `/info`,
`/upload/...`, or the Creality printer WebSocket. The Fluidd 4408 route and
camera route change do not alter native port 80 by design. The two frontend
ports can remain presentation-only without emulating the Creality API. No
printer or installed Orca UI was contacted for this review.

Official OrcaSlicer PR #13291's Plater wiring uses a dedicated Creality Print
send dialog for that host type. The dialog collects selected G-code-filament
to CFS-slot mapping and calibration selection before upload, serializes
`colorMatch` details, and the Creality host performs `/upload` followed by
native port-9999 WebSocket `colorMatch` and `multiColorPrint` preparation. An
external spool-holder selection uses the separate `opGcodeFile` route. These
are upstream source findings, not a physical or installed-build verification.

## MA05 continuation — native API routing and virtual-SD evidence (13 December 2026)

The owner-reported historical Orca field layout (bare printer address for the
Creality API host, `192.168.50.247:4409` for Device UI) is consistent with
Orca's separate API-host and Device-UI settings; the raw old profile is not
retained in this repository. Previously reviewed local evidence for the 4409
entry instead showed `printer_agent_id=crealityprint` pointed through 4409,
with Creality-specific requests returning 404. Supplied screenshots show
Moonraker mode with `:4408`/`:4409` in the API-host field and Device UI blank,
with a successful standard Moonraker connection test at that historical time.
The new reported 404 has no retained exact URL/path. Do not treat these as the
same profile or proof of a routing regression.

Official Orca PR #13752 is merged; it describes K-series CFS sync/mapping
gated on `host_type=crealityprint`, with the Creality agent querying native
`boxsInfo` over WebSocket port 9999. The v2.5.1 Moonraker agent can query the
Moonraker `box` object for filament inventory; its inspected print path is
generic Moonraker upload followed by `SDCARD_PRINT_FILE`, not the same native
Creality preparation path. Issue #14191's requested Moonraker-host send dialog
was closed by stale automation; that closure is not an engineering decision
against the separate Creality-host workflow. The installed build
`02.00.00.31` remains unmapped to an upstream revision.

The supplied Klippy log gives the active virtual-SD directory as
`/mnt/UDISK/printer_data/gcodes`. On the first attempt, the requested filename
is absent from Klipper's case-insensitive virtual-SD file index. The subsequent
error handler accesses `current_file.name` with `current_file=None`, raises
`AttributeError`, and shuts Klipper down. Moonraker logs first upload HTTP
201 and print-start HTTP 400, but not the first upload's multipart root/path,
response body, or file-list state. A later upload runs metadata processing on
the same G-codes path and returns HTTP 201 only after Klipper is already
shutdown. This confirms the later upload path matches the active virtual-SD
directory; the first upload's destination/visibility remains unresolved.

Source/history inspection found no Full Fluidd, Full Mainsail, or Camera
Support change redirecting native Creality port 80. Mainsail 4409 forwards
Moonraker HTTP prefixes and `/websocket` to 7125. Fluidd presentation and the
fixed camera routes are scoped to the 4408 nginx server. No Creality API
replacement or route expansion is warranted by current evidence.

## MA05 — live Orca profile and native route diagnosis (13 December 2026)

Read-only local Orca configuration shows the current machine profile as
`host_type=moonraker`, `print_host` set to the bare printer address with no
explicit Moonraker port, and `print_host_webui` set to port 4409. Its app
configuration header says OrcaSlicer 2.5.3; the executable's file version was
not verified. A separate local device-agent map retains the native Creality
agent for the bare address and identifies that agent as the last selected
device. The app log independently records the Moonraker agent's server-info
404, then a successful Creality `/info` request, model F008, and four CFS slots.
It does not include the Moonraker request URL/path/body.

Official Orca v2.5.3 Moonraker source constructs `/server/info` from the saved
host and optional port; an empty port uses ordinary HTTP's port 80. The
source-derived request matches the live target response: `GET :80/server/info`
returned 404 HTML (140 bytes), while `GET :80/info` returned JSON 200 for F008.
`GET /server/info` returned JSON 200 on native 7125 and on Full Fluidd 4408 and
Full Mainsail 4409; `GET :4409/info` returned frontend HTML, not Creality API
JSON. This confirms the direct cause of the current Moonraker-agent 404 is its
bare-host/default-port profile routing to native Creality port 80, rather than
a Helper Script change to port 80. Because the Orca log omits its effective
URL, this is a source-derived diagnosis corroborated by the matching live
response, not an instrumented client-request capture. Orca v2.5.3's generic
Moonraker source also queries `printer.objects.query?box` and builds a CFS tray
inventory. Its generic print path uploads through Moonraker and starts with
`SDCARD_PRINT_FILE`; the separate Creality host source queries native Creality
endpoints and constructs native `colorMatch`/`multiColorPrint` or `opGcodeFile`
messages. The installed build's mapping dialog and native print-preparation
parity remain unverified; source review cannot substitute for that acceptance.
Sources: [OrcaSlicer v2.5.3 Moonraker agent](https://github.com/OrcaSlicer/OrcaSlicer/blob/v2.5.3/src/slic3r/Utils/MoonrakerPrinterAgent.cpp)
and [Creality host](https://github.com/OrcaSlicer/OrcaSlicer/blob/v2.5.3/src/slic3r/Utils/CrealityPrint.cpp).

On the same read-only target check, `print_stats=standby` and
`idle_timeout=Ready`. Moonraker `box` returned HTTP 200 with a connected,
enabled object and T1–T4 records. Port 9999 accepted TCP. `nginx -t` passed;
nginx, Moonraker, Klippy, and go2rtc processes were present. These were targeted
runtime/route checks; no full native-file hash scan or configuration mutation
was performed.

The target Moonraker log at 04:17:45 recorded a Klippy connection removal and
at 04:17:47 a reconnect; its next `/printer/objects/list` request briefly
returned 503 during reconnection. Klippy's bounded 04:17:53–04:18:00 window
contains CFS state/remaining-length polling and slot-data updates, but no
explicit load/retract command was captured. This does not explain the
owner-reported slot-1 retraction or rule out a compiled native initialization
routine. No CFS actuation, service restart, or machine-control request was
performed.

## MA05 — targeted read-only CFS evidence after the latest full reboot (13 December 2026)

The owner reports that after a complete printer reboot the CFS initialization
again pulled the white filament in slot 1 (1A) fully out, and normal insertion
no longer triggered automatic loading in that slot; the owner reports slots
2–4 tested correctly. This is owner-observed physical evidence, not an action
performed by Codex.

In a targeted read-only query after the reboot, Moonraker reported standby and
idle timeout `Ready`; the CFS `box` object reported connected/enabled. T1 was
the only slot with a populated connection/material record in the separate
native filament-state endpoint. The Moonraker `box` projection reported T1
connected but gave no `filament_detected` value; T2–T4 also had no presence
value in that projection. The generic toolhead filament switch was disabled
and false. No exposed field identified individual CFS feeder-motor readiness.
The general `motor_control.motor_ready` field describes printer motion, not
the CFS feeder. Empty native motor-error detail objects therefore do not prove
the CFS feeder is healthy.

The latest captured Klippy log records Klippy ready around 17:30:38 local
target time and repeatedly logs the native state label `RETRUDE_ERR2[0x14]`
during/after startup. The label is evidence that the native CFS path reported
that state; its cause is not decoded by the available source. Unofficial
reverse-engineered notes for a different K1C CFS/firmware variant use a
different numeric code, so they are not used to interpret this target's suffix
([reference](https://github.com/tomaspakosta/k1c-cfs-klipper)). No direct
slot-1 physical sensor or motor diagnostic was exposed, and the logs do not
establish the exact movement command that led to the owner's observation.

Targeted active-versus-ROM file hashes matched for `box.cfg`,
`gcode_macro.cfg`, `motor_control.cfg`, and `printer_params.cfg`.
`printer.cfg` remained different, consistent with the previously documented
unresolved approved native delta; this comparison is not a comprehensive
stock-integrity audit. No file, setting, service, or hardware state was
changed. This evidence narrows the symptom to a repeatable, slot-1-specific
native report/behavior but cannot distinguish sensor, feeder/connection
hardware, firmware, persistent state, or an indirect integration influence.

### MA05 — targeted K2 Plus native CFS error-source review (13 December 2026)

Read-only inspection of the installed firmware 1.1.8.0 Creality Klipper
`box_wrapper` found the `RETRUDE_ERR2` state string. That same binary contains
native message-table entries key865 and key849, both phrased as a retract error
that “failed to exit connections.” This supports a retract/exit-path error
category, not a decoded sensor, motor, or root-cause diagnosis. The target's
bracketed argument and one-to-one mapping from this state to either message key
are not established.

Creality's [general error-code list](https://wiki.creality.com/en/printers-general-documents) defines FR2865 as filament failing to exit
the extruder. Treat this as consistent user-facing context, not a proven direct
translation of the exact logged state. Do not apply a different K1C CFS
protocol's numeric table to this K2 Plus firmware.

The owner-reported repeated slot-1 pull-out and failure to auto-take-up remains
unresolved. Prior native Moonraker reads did not expose per-slot inlet sensor
transitions or feeder-motor readiness. Creality's published LED semantics and
regional distributor support guidance provide a passive next discriminator:
compare the present 1A LED/display with slots 2–4 without inserting or moving
filament. The distributor's empty-indication/no-auto-take-up symptom matches
an inlet sensor worn/jammed diagnosis, but its physical confirmation and repair
steps require movement/disassembly and are not authorized here.

Observed target boot links place native Klipper/Moonraker before the owned
Fluidd/Mainsail/Camera services. Reviewed add-on runtime paths have no direct
CFS or Serial_485 command. Indirect resource effects are not excluded; no
causal Helper Script contribution is demonstrated.

### MA05 — slot-1 presence transition with silent feeder (13 December 2026)

**Owner-reported:** manual removal extinguished the slot-1 CFS indicator and
the touchscreen reported no filament; reinsertion illuminated the indicator
and the touchscreen reported filament present. The feeder motor was silent on
reinsertion. This supports that slot-presence/status detection and reporting
worked for the observed transitions; it makes a completely dead presence input
less likely. It does not prove the full inlet circuit, hub/secondary sensor,
automatic preload trigger, or feeder drive is healthy.

Creality's K2-series CFS instructions describe automatic loading after the
filament is inserted until the system pulls it. The silent feeder is a real
failure against that expected behavior. Earlier owner-reported startup
retraction establishes only that reverse-direction movement happened then, not
that forward drive works now.

The compiled K2 Plus wrapper and logs do not establish that
`RETRUDE_ERR2[0x14]` is a persistent fault latch or inhibits preload. Its
reappearance after reboot could be persistent or newly reported during
initialization; no retained evidence separates these. The native status paths
previously reviewed do not expose per-slot hub state, preload request, or
feeder command/result. Creality's public FR2835/FR2836/FR2865 descriptions
identify broad filament-path stages but do not decode this native state.
Diagnosis remains unresolved between native gating/initialization, secondary
sensor state, feeder command/drive, persistent/runtime state, or an indirect
integration effect. No direct Helper Script CFS/Serial_485 command path was
found; indirect resource effects remain unmeasured.

### P0 update — system-wide CFS load failure and native integrity scope (13 December 2026)

The owner now reports that none of the four CFS slots loads filament. This is
owner-supplied physical evidence; Codex did not reproduce it. Read-only target
comparison found the inspected native Klipper box shim/wrapper, serial-485
components, packaged CFS images/version manifest, native Klipper and Moonraker
service definitions, and active profile `box.cfg` matching their ROM
counterparts. Of 14 selected CFS files, the nine represented in the installed
approved schema-3 reference also matched that reference; four CFS images and
`version.json` were not listed in the reference but matched ROM. Native
device-manager, MCU-update, Klipper, Moonraker, and status-refresh service
definitions matched ROM. Firmware source checks agree on printer firmware
1.1.8.0. These are scoped file comparisons, not a complete
stock/configuration/calibration audit. Packaged CFS image files do not
establish the version flashed on the controller. The previously known active
`printer.cfg` delta was not reclassified; no file was changed.

Two current native Klippy log records connect `RETRUDE_ERR2[0x14]` with
`key849`, “retrude error, failed to exit connections,” and values identifying
1A. This supersedes uncertainty about the message attached to those two
records only. It does not decode `[0x14]`, establish a global lockout, or
explain failure on all four slots. Existing add-on source review found no
direct CFS/Serial_485 command path and observed boot ordering places native
Klipper/Moonraker before owned web/camera services. Indirect resource influence
is not measured and remains unresolved. See the [MA05 P0 incident record](../master-assignment-05-orca-cfs-incident.md).
# MA05 P0 — detailed configuration and persistent state (13 December 2026)

The active `printer.cfg` is byte-identical to its latest timestamped native
backup. It differs bytewise from the approved working-snapshot copy, but the
comparison found only comment/formatting changes and no semantic key
difference. Against the ROM template, differences are native input-shaper
calibration plus SAVE_CONFIG sections for CFS address persistence, bed mesh,
box state/configuration, and input shaping. None has a semantic difference
from the approved working snapshot. Never restore ROM/default or old snapshot
values over current calibration or CFS address state. The exact event creating
the latest backup is not established by retained logs.

The saved material-box address table is CFS-relevant and remained unchanged in
all retained timestamped configuration backups. Official Creality source maps
the material-box device type to that table and persists table changes through
`CXSAVE_CONFIG`; see the MA05 report for the source link. The retained backup
history begins too late to establish the table's origin before the earliest
copy. This is not proof of correct current hardware mapping or online state.

Read-only inspection of bounded native box JSON state found enabled filament
detection/start checks/refill configuration. Corresponding persisted and live
box state fields matched, but no verified native API exposed internal hub
sensors, feeder motor/feedback, or a full load-path diagnostic. The native
version-like field (`1.5.3` on T1, `-1` on other entries) is not verified as
the flashed CFS controller build because its compiled-wrapper field semantics
are undocumented in inspected source. Packaged ROM images are not evidence of
the flashed version. No persistent data was modified.

These are scoped read-only findings, not a comprehensive device audit or a
physical CFS test. See [MA05 P0 procedure](../master-assignment-05-native-cfs-recovery.md).

### MA05 P0 — controlled isolation attempt (13 December 2026)

After the owner authorized the proposed isolation, a fresh read-only machine
snapshot reported standby, idle timeout Ready, zero heater targets, and a
connected T1 box state. No CFS busy signal was exposed by the queried native
object. The ownership registry showed Camera, Mainsail, and Fluidd active; the
checked transaction journals were absent. Native Creality `/info`, Moonraker,
and the two frontend API routes returned HTTP 200.

The Camera Support disable reported 18.044 seconds. The terminal then emitted
native API readiness, a procd start, 23.689-second service readiness, a
41.740-second enable total, and safe cancellation. The run stopped before
Mainsail or Fluidd disable. A fresh read-only query showed all three features
active again, no checked transaction journals, and the same API routes
available. This is a failed isolation lifecycle and unexplained state
transition; its root cause is not inferred. No native service restart, CFS
movement, heat, print, calibration, or reboot occurred. No local tests were
run. MA05 remains open/P0.
# P0 camera disable lifecycle correction — offline evidence (13 December 2026)

**Historical target report (not independently re-measured here):** the
owner-authorized isolation attempt recorded Camera Support disable at 18.044 s,
procd stop at 0.298 s, then procd start/service readiness (23.689 s), enable
total (41.740 s), and safe cancellation. The subsequent read-only snapshot
reported Camera, Mainsail, and Fluidd active, with no checked journals. Options
04/03 and CFS actuation were not attempted.

**Source/history finding:** commit `6f3b3cc`'s `_disable_camera` stopped the
previously active service, then caught any `BaseException` in route disable and
explicitly called `activate()` to restore the previous active state before
re-raising. This makes the observed start/enable sequence intended rollback
behavior, most likely following the Ctrl+C sent when the route step stopped
producing a prompt. The source and transcript chronology support that
explanation; the exact interruption instant is not timestamped. A buffered
`0` was an exit/menu input and cannot itself choose `activate`; it could remain
queued for later prompt handling when the menu returned. The old global
cancellation handler then terminated the menu after rollback.

The recorded `.298 s` stop duration leaves `17.746 s` in the historical
18.044-second aggregate for other work. Source review finds pre-operation
feature-content validation and a post-route comprehensive stock checker in
that path; the historical transcript does not separately time/hash those
components, so their individual shares are unknown. Current source removes the
unrelated full stock scan from this routine route restoration and skips repeat
hashing only inside the same locked disable transaction after affected content
was verified. The exact route transaction still validates its receipt and
nginx before reload.

**Offline result:** focused lifecycle/UI regression tests passed 25/25 on local
Windows Python 3.15.2 (0.017 s). Full suite passed 510 tests on Linux Python
3.9.25 (41.469 s) and Python 3.15.2 (43.403 s); 9 environment-dependent tests
were skipped in each no-Node container run. These are source/test results, not
printer performance or physical disable acceptance. No printer connection or
operation occurred.

**Subsequent authorized target preflight (13 December 2026):** direct read-only
Moonraker queries showed printer ready, print standby, idle timeout Ready, and
both heater targets zero; Klippy and Moonraker were ready. The current native
`box` object had no verified busy indicator. The target still reported Core
0.3.54-dev, retained recovery v57, and Camera/Mainsail/Fluidd active. The
retained v57 recovery manifest and approved reference files were present; all
checked core/feature transaction journals were absent.

The approved source commit `462a0c3de48ecd3ceb981bb7368aff31065c87fd` was
archived, SHA-256 verified locally and on the target, and its incoming component
digest/syntax passed. The normal updater stopped before confirmation or
publication with `Unknown configuration addition`. The live configuration
root contains an existing G-code file; an identical size and SHA-256 file is
also present in the G-code root. The strict `config_snapshot()` guard only
accepts the six approved native configuration entries and timestamped printer
backups, so this unrelated G-code entry is rejected. This is an integrity
precondition failure, not evidence that the file or native configuration was
modified by the update attempt. Neither G-code copy was moved/deleted; the
package staging was retained. No service state changed and no transaction
journal was created. Isolation and CFS operation remain unperformed.

## MA05 — G-code duplicate and updater preflight (13 December 2026)

Direct target inspection found two regular copies of the G-code implicated by the owner-supplied OrcaSlicer failure: one under the active configuration directory and one under the G-code directory. Their size and SHA-256 matched, a streaming byte comparison returned equal, and both were root-owned mode 0644 on one filesystem. The name occurs once in the supplied Moonraker log and twice in the supplied Klippy log. This confirms correspondence to the earlier upload/print-start incident artifact, but does not establish that it caused the current CFS loading failure.

After explicit authorization, only the configuration-directory copy was renamed into a root-only (0700) quarantine directory in the task staging area. Its inode, bytes, owner/group, mode, size, atime, and mtime remained unchanged. The destination directory and file hash were verified; the legitimate G-code-directory copy retained its prior hash and metadata. Rename necessarily changed inode ctime, recorded as a before/after difference. The stock-integrity checker and approved baseline were not changed.

The single rerun of the normal core updater preflight passed package, syntax, ownership/reference and operation-scoped live-stock checks, then safely canceled at the explicit confirmation because no approval input was supplied. No core update, add-on disable, service operation, or CFS actuation occurred. This is a preflight result only and is not CFS recovery evidence.

## MA05 — recovery payload gate on corrected-core deployment (14 December 2026)

The exact owner-authorized candidate archive for source commit `462a0c3de48ecd3ceb981bb7368aff31065c87fd` matched SHA-256 `4b99652ef705cbe3eb210ef9b0ba07bb04325b51769466bea0655eecfe8a8928`; its staged component digest was also verified. The update failed before core publication after 48.414 seconds.

The updater's error text refers to “Installed recovery support,” but targeted comparison of the 17 recovery-support paths shows the existing installed files match the retained recovery-v57 manifest. Fourteen incoming candidate files differ from retained v57 content while the candidate still declares `approved-recovery-v57`; the prepublication gate correctly refused replacing the retained support under the same version. The current installed core remains the previous 0.3.54-dev build recorded as commit `7d16988` (archive SHA-256 `bb01094ee881bacff095f0c3ad6d598ab5956c27378192fbae21cc574ae5d617`). Candidate `462a0c3` was not published. No retained reference or recovery content was modified.

The failure record verifies previous installation unchanged. Post-failure read-only checks showed Moonraker/Klippy ready, printer standby, heater targets zero, and HTTP 200 for Full Fluidd and Mainsail. Mainsail, camera gateway, go2rtc and Fluidd-supervisor processes remained present. This does not constitute a fresh browser live-video test. The preserved quarantined user G-code and legitimate G-code copy remain as recorded previously; no add-on isolation or CFS operation occurred.

## MA05 — corrected recovery-support mapping and v58 candidate (14 December 2026)

The reported 14/17 mismatch was a comparison artifact. Applying the actual
`SOURCE_COMPONENTS` source-to-installed mapping shows 3/17 differences:
bootstrap → `bin/stock-first-bootstrap.py`, UI → `scripts/stock-first-ui.py`,
and feature service → `scripts/stock-first-feature-service.py`. Independent
diff review attributes them to integrity-result history, safe terminal input,
and bounded journaled feature-disable recovery. The installed v57 manifest
matches its existing support. The candidate must use Core 0.3.55-dev / recovery
v58 and leave v57 byte-identical. The earlier updater preflight did not compare
mapped recovery content against retained v57; that comparison was previously
deferred until publication. The update now validates package/store metadata
before live stock integrity, reads the installed store label from the verified
installed bootstrap without executing it, and rejects an existing v58 bundle
whose core version differs from the package.

Focused package/recovery regression passed 8/8 in 0.830 s; all 142 bootstrap
tests passed in the consolidated run. The local suite passed 518 tests with 8
Node-dependent skips in 32.497 s under WSL Python 3.14.4. This does not
substitute for the required Python 3.9.25/3.15.2 matrix.
Final package hash, publication, and GitHub Actions remain pending. No new
printer operation occurred; CFS remains unresolved.


# MA05 P0 — Full Fluidd route guard diagnosis (14 December 2026)

Read-only review of the retained target `operations.log` and the generated
procd/source implementation identifies the v58 failure. The updater's
pre-stop exact route check passed. The owned Fluidd init definition's
`service_stopped()` hook then invoked `--restore-fluidd-route`; that routine
removes the exact Full Fluidd bind mount and read-only native verification mount,
and removes the owned public tree after verifying the native tree. The stop
returned successfully, so the subsequent `fluidd_mount_active()` predicate
returned false. The route genuinely changed to the verified native presentation
as designed for ordinary disable; it was not a false-positive mount parser
result. The original core-update path raised before its already-existing
transaction route preparation could reactivate the registered Full Fluidd
route. The operation log does not retain numeric mount IDs, so only the exact
registered pre-stop active and post-stop inactive states are established.

The focused source correction now validates the durable schema-2 core journal
and root identities for this stop path, allows the existing transaction route
preparation to restore Full Fluidd, then checks the exact registered mounts and
HTTP 4408 before continuing. An absent/invalid journal, an unknown/ambiguous
mount, or failed reactivation remains a hard failure. Ordinary disable behavior
is unchanged. No printer installation was retried.

The updater's 306.355-second failure elapsed value starts at entry to
`update_installation()`, before package/preflight checks and the confirmation
prompt; it is not a rollback-only duration and does not stop at menu return.
The target log timestamps show update staging/publication at 09:26:31, recovery
integrity completion at 09:29:32, and failure recording at 09:30:11. The
registered-service stop phase was separately timed at 18.672 s. Journaled
recovery then invoked the incoming checker without `operation_scoped=True`,
therefore performing the full checker, followed by journal clearing and service
restart/verification. The timestamp intervals place most of the excess in this
deliberate recovery verification path; the retained log does not provide an
isolated duration for each recovery subphase or confirmation wait. No fixed
shutdown sleep was identified, so no recovery verification or timeout was
reduced.

After the first push's workflow (run `49240862914`) exposed incomplete test
fixtures, only the transaction-start and legacy-route mocks were corrected.
Run `49241454305` on commit `26f656faa2f3373bc5f3ff9fb02114720b5b6d2e`
passed the complete 518-test offline suite on both Python 3.9.25 (41.402 s)
and Python 3.15.2 (61.435 s). The focused route set also passed 3/3 on each
interpreter locally. These results validate source fixtures and the offline
transaction path; they do not establish another physical update or CFS recovery.


# MA05 — published and validated recovery-v58 package (14 December 2026)

Commit `6b55212397f6e4a74e231f6fd046806399c8c5ae` is on
`development/stock-first`; Actions run `49231986071` passed on Python 3.9.25
and 3.15.2. The exact archive is 6,051,840 bytes with SHA-256
`d2454156a58ff299d4c9f8f70f343aa006827d0fc2072e428b2edc61661fa02d`.
Using the normal package validator, it reports Core `0.3.55-dev`, Recovery
`approved-recovery-v58`, 17 recovery support entries, syntax PASS, and component
digest `a04e700242746d447bea9a81aa5ab60c953ce3d862af3c9c74ae50c313712c88`.
Focused package/recovery tests were 8/8 (0.830 s); the final local suite was
518 passed, 8 skipped (32.497 s; WSL Python 3.14.4). These are source/package
and CI results, not physical target verification. At that package-only
checkpoint, no printer connection or operation occurred; the later authorized
attempt is recorded below.

# MA05 — owner-authorized v58 update attempt and verified rollback (14 December 2026)

The printer owner confirmed idle and authorized one update using the exact
Core `0.3.55-dev` / Recovery v58 archive. Its SHA-256 matched the approved
`D2454156A58FF299D4C9F8F70F343AA006827D0FC2072E428B2EDC61661FA02D` both
locally and after transfer to root-only task staging. The normal updater passed
package consistency, retained-recovery compatibility, installed ownership and
operation-scoped live-stock checks. It then failed closed with the exact error
`The verified Full Fluidd route changed while stopping its supervisor`.
Journaled recovery reported the previous installation verified. Recorded end-
to-end updater elapsed time was 306.355 seconds; it exited on failure before
returning to the menu.

Direct read-only post-checks in this assignment found installed Core
`0.3.54-dev` / Recovery v57, registry states `active` for Fluidd, Mainsail and
Camera Support, HTTP 200 on 4408, 4409 and 7125, Klipper `ready`, Moonraker
reachable, print state `standby`, idle timeout `Ready`, and no core, feature, or
webcam transaction journal. Processes for native nginx, Moonraker, Klipper,
Fluidd supervision, Mainsail, Camera Support and go2rtc were present. These
checks do not prove live browser video. No CFS actuation, motion, heat, native
service restart or reboot occurred. The authorized one attempt did not install
v58; this finding is not acceptance of that package.

# MA05 — corrected package prepared after Fluidd route-ordering fix (14 December 2026)

From published source commit `3a3274ba847c1ae69dc227de8e2cec7c2e9369c3`, the
existing Git-archive ZIP process produced
`core-0.3.55-dev-3a3274ba.zip` (3,402,577 bytes; SHA-256
`23b23c8ad187cae971b71896042a27e3e81f45dd9e3abe9556780df8295f6c56`). The
normal validator accepted Core `0.3.55-dev`, Recovery `approved-recovery-v58`,
all 17 mapped recovery-support entries, and source syntax. The exact extracted
archive's component digest is
`700bde770193eb83813507d5c0b7d7f324b9b07b18c68aa14bffc4715db42220`.
The focused existing v58-advances-from-v57 fixture passed 1/1 in 0.621 s.
GitHub Actions run `49241935804` passed on the source checkpoint. The
compatibility fixture is offline and synthetic; no fresh target query or package
transfer occurred. The previous v58 archive from commit `6b55212397f6e4a74e231f6fd046806399c8c5ae`
is stale because it omits the route correction and is superseded. The last
verified target state remains `.54-dev` / v57; the ordinary updater must verify
the exact retained manifest and transaction predicates before any future
publication. No v57 reference or user data was changed.

# MA05 — corrected package rejected by retained-v58 integrity guard (14 December 2026)

After the owner authorized transfer and one normal-updater attempt, read-only
preflight confirmed Klipper `ready`, print state `standby`, idle timeout
`Ready`, and bed/nozzle targets zero. Installed core metadata was
`0.3.54-dev` / `approved-recovery-v57`; the feature registry versions remained
Fluidd 1.38.1, Mainsail 2.19.0, and Camera 1.9.15. The corrected archive was
transferred to a new root-only task staging path; its target SHA-256 matched
`23b23c8ad187cae971b71896042a27e3e81f45dd9e3abe9556780df8295f6c56`.

The normal updater passed incoming component hashing, recovery metadata,
syntax, automatic preflight, installed ownership, transaction identity/mount,
and prior-journal checks. It then refused before user confirmation or
publication with `Existing recovery version conflicts with the incoming
package digests.` A focused read-only comparison found one existing schema-2
retained v58 manifest declaring core `0.3.55-dev`; its only conflict with the
incoming recovery support is `bin/stock-first-bootstrap.py`. The exact origin of
that retained bundle was not independently established. The route correction
changes this file, so replacing or overwriting the existing v58 content would
violate the version-bound integrity rule.

Post-failure read-only checks confirmed core `.54-dev` / v57, unchanged feature
registry versions, the same staged archive digest, and no core, feature, procd,
camera-webcam, camera-nginx, or recovery transaction journal. The updater did
not reach service stop or CFS operations. Preserve the staged package and both
retained recovery versions. Another package must not be attempted until a safe
sequential migration path is established; do not bypass the v58 conflict guard.

# MA05 P0 — retained recovery identities and v59 bridge (14 December 2026)

Direct read-only inspection found two retained bundles under the same approved
firmware identity: `approved-recovery-v57` (schema 1, 24 files, manifest
SHA-256 `df8f1671824de28119749c98081f03b1b43dd206bbb132b2e803b7fecf525e36`)
and `approved-recovery-v58` (schema 2, core `0.3.55-dev`, 24 files, manifest
SHA-256 `2841fc0784d140293db7db4f5d092a3b95fc1b7e89da554efca36061177ed3f4`).
The v58 build fingerprint matches the approved build. The prior normal updater
verified the v57 current bundle and the existing v58 candidate before it
rejected the conflicting incoming v58 bootstrap digest. Neither retained
bundle was changed. The installed core remains `0.3.54-dev` / v57.

Source review confirmed the updater cannot advance from v57 directly to v59.
The narrow correction accepts only a two-number candidate gap when the exact
intermediate v58 directory exists and passes the existing full retained-bundle
verification for the same identity/build, has schema-2 version-bound metadata,
and preserves every approved reference digest from v57. Larger gaps and
missing/invalid bridges remain rejected. No existing recovery bundle is
replaced or deleted. The candidate is Core `0.3.56-dev` / v59 and includes
the previously reviewed Full Fluidd route-ordering correction. No physical
installation or printer mutation occurred.

# MA05 — published Core 0.3.56-dev / Recovery v59 package (14 December 2026)

Source commit `857e3aafd0cdecf0c9dcef4b07364ff9e76d5bc5` passed existing GitHub
Actions run `49252522630` (519 tests on Python 3.9.25 and 3.15.2). The existing
Git-archive ZIP process produced the 3,411,813-byte package
`core-0.3.56-dev-857e3aa.zip`, SHA-256
`33d3b6de9f1b94b0a8b450f9b5fca9fb9e98a77963c5a01b01fc6b116afb9c2a`.
The exact extracted package validator accepted Core `0.3.56-dev`, recovery
`approved-recovery-v59`, all 17 mapped support files, and source syntax; its
component digest is
`c31f5359ec84c0d69802a90493cd254a66a681a17d3bda45357af22f5200afc7`.
Focused recovery/update tests passed 6/6 in 1.159 seconds on Ubuntu WSL/Python
3.14.4 in a root-owned ext4 fixture. The archive is local only; it was not
transferred or installed. The target remains Core `0.3.54-dev` / v57 with
retained v57/v58 untouched. Physical installation requires separate owner
approval; MA05 CFS recovery and add-on isolation remain open.

# MA05 — Owner-authorized Core 0.3.56-dev / Recovery v59 installation (14 December 2026)

The owner confirmed physical idle before access. The normal guarded updater
installed the package from source commit
`857e3aafd0cdecf0c9dcef4b07364ff9e76d5bc5`: 3,411,813-byte archive
`core-0.3.56-dev-857e3aa.zip`, SHA-256
`33d3b6de9f1b94b0a8b450f9b5fca9fb9e98a77963c5a01b01fc6b116afb9c2a`.
Installed Core is `0.3.56-dev`, Recovery v59; the digest of installed mapped
core components is `c31f5359ec84c0d69802a90493cd254a66a681a17d3bda45357af22f5200afc7`.
The existing v57/v58 bundles were retained with manifest digests unchanged:
`df8f1671824de28119749c98081f03b1b43dd206bbb132b2e803b7fecf525e36` and
`2841fc0784d140293db7db4f5d092a3b95fc1b7e89da554efca36061177ed3f4`.

The updater reported 129.979 s total; startup through the ready `Select an
option:` prompt took 135.602 s. This **fails** the 120-second maximum. Reported
costly phases included registered add-on shutdown (31.251 s), Fluidd stop
(16.101 s), Fluidd route preparation (12.616 s), and operation-scoped live
stock checks (20.612 s before and 19.307 s after). The transaction completed
and no journal remained; it was not rolled back merely for exceeding the time
limit.

Read-only postchecks found Klipper ready, Moonraker connected/ready with no
failed components, print state standby, idle timeout Ready, and heater targets
zero. HTTP returned 200 on 4408, 4409, and 7125. Camera `/healthz` returned
200/ok for 1.9.15 and the native webcam list contained one record. Scoped
pre/post stock checks passed; these are not a comprehensive stock audit. No
motion, heat, CFS operation, print, native-service restart, or reboot occurred.
Option isolation was not started; native CFS recovery remains P0/open.

# MA05 — Update timing and route lifecycle source review (14 December 2026)

Existing records report v45 update completion at 91.814 s (approximately
93.002 s through the ready menu), v57 at 107.716 s internally (112.989 s
through the menu), and v59 at 129.979 s internally (135.602 s through the
menu). The first two met the 120 s maximum but not the 30 s preferred goal; v59
failed the maximum. These timings were reused, not recollected. The v45 source
avoided restarting unaffected add-ons; the v57 path restarted affected services
and retained the verified Fluidd presentation. These historical update paths
are not otherwise identical.

The v57 trace records pre/post scoped stock checks of 27.364 s and 26.542 s
(53.906 s combined). The v59 trace records 20.612 s and 19.307 s (39.919 s
combined). The current update's required checks were faster, not the cause of
its regression. V59 additionally records package consistency 6.237 s, syntax
validation 4.459 s, Fluidd stop 16.101 s, route preparation 12.616 s, an
overlapping registered-service stop aggregate of 31.251 s, and startup/check
of registered services 7.174 s. Nested and concurrent timers overlap, so the
listed values cannot be added to assign the full 22.263 s increase over v57.
Incoming component hashing and the two transaction rechecks total only 0.359 s
in the retained trace (0.157 + 0.124 + 0.078 s). This small cost is not a
reasonable target for removing transaction consistency checks. No retained
phase evidence shows journal-less stage scans or repeated ownership checks to
be a material part of this update; those safeguards remain in place.

Source review of the published core and feature-service code confirms that the
bootstrap validates the core-update journal and requests route preservation,
while the Fluidd procd `service_stopped()` callback still runs
`--restore-fluidd-route` without a core-update exception. The updater then calls
the registered route-preparation path after stopping the services. This
identifies duplicate route work as a confirmed avoidable path consistent with
the recorded stop/preparation phases. Its exact elapsed share and the resulting
next-update duration are not isolated.

The narrow correction is to make that exact registered callback preserve the
route only for the already validated schema-2 core transaction; keep the
existing route/mount/HTTP checks and keep ordinary feature disable/removal
restoring native Fluidd. Deployment sequencing matters: during the first update,
the currently installed callback runs before candidate core files are
published. A core-only source edit would therefore not change that first stop
callback. The owned procd resource needs a separately reviewed transactional
migration or equivalent sequencing before the optimization can be claimed.
This checkpoint makes no source change, physical change, or performance claim.

## MA05 P0 — Read-only outcome of Camera Support isolation attempt (14 December 2026)

During the owner-authorized normal-menu disable, the exact owned Camera Support process remained after the procd stop command returned (measured 0.409 s). The existing process-identity guard rejected the disable, and the menu reported failure. The transaction returned to the prior registered active state and no checked transaction journal remained. The operation took 60.583 s through the ready menu, exceeding the 15-second disable limit. Afterward, read-only status showed Core 0.3.56-dev, all three add-ons registered active, printer standby, native Moonraker/Klippy ready, CFS connected with four slots, and HTTP 200 on 7125/4408/4409. This does not establish camera stream health or whether add-ons caused the CFS failure. No native service, CFS, motion, heat, print, or reboot action occurred.

## MA05 P0 — Historical CFS controller reference and support request (14 December 2026)

The owner identifies December 1 development records reporting the connected native CFS unit as T1 with version field `1.5.3`. This is a historical comparison reference, not proof of the currently flashed controller firmware. A later native status record also displayed a version-like T1 value of `1.5.3`; inspected source does not establish the field's semantics. The exact meaning of `RETRUDE_ERR2[0x14]`, its relationship to key849 / slot 1A, and whether it can inhibit all-slot loading remain unknown. A concise Creality support request asks for exact code interpretation, a non-actuating diagnostic, and a documented recovery procedure. No support contact or printer action was performed.
## Performance trace review - 16 December 2026

The retained v62 trace contains 8.979 s incoming recovery consistency, 5.580 s
syntax validation, 22.804/20.003 s pre/post scoped stock checks and 5.022 s
reference-manifest verification. Nested timings overlap. Camera activation
included 14.311 s of readiness polling and a routine route activation repeated
a broad stock scan. Source review also found whole-installation registry reads
during camera webcam/route operations. Startup reported 1.126 s for validated
history metadata and 0.340 s for the live printer/CFS query. The candidate
retains pre/post core stock checks and historical-chain validation, while
overlapping the display-only query with local startup work. Savings on the
physical printer have not been measured.

## Option 12 and Option 13 source findings - 18 December 2026

The upstream Moonraker Timelapse component registers the frontend endpoints and
can issue setup and hyperlapse G-code. The offline implementation instead
reads print state and captures from the fixed existing camera endpoint. The
focused synthetic tests cover its settings, capture state, exports and file
rollback. They do not establish native compatibility. See the
[development record](../option12-timelapse-development.md).

The [upstream HelixScreen K2 guide](https://helixscreen.org/guide/install-k2/)
reports that on-printer installation replaces the Creality screen and its AI
failure detection and affects cloud camera access. This is upstream evidence,
not a result observed on the owner's printer.

## Option 12 shared integration — 18 December 2026

Source review establishes an exact receipt-bound configuration suffix and
component link, ownership checks, a guarded native restart, and independent
rollback. The shared Revert path disables timelapse first; Complete Uninstall
requires disabled features and preserves recordings. Focused synthetic tests
passed as recorded in the test register. The existing native CFS state interface
does not provide a verified operation-idle predicate. Target loader, bytecode
policy, native reload and real frontend behavior remain unverified. No physical
operation occurred. See the [candidate boundary](../v71-timelapse-candidate.md).

## Native loader review - 18 December 2026

The [bounded live review](../option12-native-compatibility-review.md) observed
the native component import mechanism and a reference-matching active native
configuration. The v71 expected configuration and separate loader file were
absent. Native readiness indicators were healthy at observation, but no
verified CFS operation-idle predicate was available. No activation was run.


## v85 physical installation — 19 December 2026

The directly observed guarded update installed 0.3.82-dev / v85 with matching
component identity, native readiness, preserved feature registry states and no
pending journal. Update-to-ready was 75.811 s; preparation-to-ready excluding
transfer was 95.992 s. [Timing evidence](../v85-installation.md) records the
scoped stock phases without adding overlapping timings. The performance limit
failed; no repeated physical testing was performed.


## v87 critical-path source correction

The [offline design](../v87-critical-path-correction.md) overlaps read-only
preparation with live stock verification, batches directory synchronization,
and reuses only identity-bound snapshots and immutable Fluidd views. No new
physical measurements were taken.

## Modular release source review — 19 December 2026

The source binds release tags to commit manifests, validates exact archives and
paths, and uses the existing recovery transaction for feature-code publication.
The offline builder reproduces the canonical stock-zlib archive. No printer
contact or physical validation occurred. See [the architecture](../modular-git-architecture.md).

## Fast modular update source correction — v89 candidate

The retained v88 report records 130.521 s total and 66.374 s in core
publication/verification, compared with 84.084 s and 20.755 s for v87.
Source review found full-tree preparation followed by the traditional incoming
update path, with concurrent read-only core preparation during the native
pre-check. Storage contention is plausible but unproven from aggregate timings.
The [new path](../modular-git-architecture.md) stages changed blobs and uses the
existing scoped transaction without overlapping those reads. No target timing
or physical installation was performed.

## Modular release publication — 19 December 2026

The tagged [development candidate](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/releases/tag/core-v0.3.85-dev)
binds the core and feature archives to source commit
`02351fdf6043a6887f4558a1e2f35d87d2194f8f`. Published asset identities
and [source CI](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/50543391821)
were verified. Core 0.3.84-dev / recovery v87 remains the reported installed
baseline. No physical migration or target performance acceptance was performed.

## v90 offline source correction

Source review found repeated hashing of staged components, installed recovery
sources and approved references. The candidate reuses transaction-bound
evidence with live identity checks. No target timing was measured. See
[the correction](../modular-update-overhead-v90.md).
## v95 offline performance correction

Source review confirms the former Git path hashed selected blobs before reading
them again. The candidate verifies consumed bytes at use and reuses live native
file identities across the locked pre/post checks. Focused Linux Git checkout,
native identity invalidation and retained-recovery migration checks passed.
No printer contact or v95 performance measurement occurred.
## Direct checkout — offline source and fixture evidence

The focused Linux fixture passed fast-forward, rollback, interrupted recovery
with a stale Git lock, and first feature baseline/rollback. This verifies the
synthetic checkout path only. No printer operation or performance benchmark ran.
## Core 0.3.96-dev — offline source correction

Source review found that the safety gate parsed the approved baseline separately
for firmware identity and for the checksum-verified native boundary. The
candidate uses the latter verified baseline for both. The native boundary is
still checked live before and after the update. The duplicate read's elapsed
cost is unknown. The [release proposal](../final-release-proposal.md) records
the remaining physical acceptance boundary.

## Core 0.3.96-dev — physical update

The authorized direct Git update installed the pinned revision and component
digest. The guarded native boundary passed; read-only post-checks found Klipper
safe and Moonraker ready. No pending transaction remained.
[Update record](../v96-direct-git-update.md).

## Core 0.3.97-dev — source finding

Core discovery fetched the manifest over HTTPS before the direct updater read
it from the same Git commit. The candidate removes the duplicate request and
checks the Git blob identity and release tag. The relaunch now uses the same
deferred site initialization as normal startup. Printer time savings remain
unmeasured. [Source correction](../v97-final-performance.md).

## Core 0.3.98-dev — deferred site initialization

Source review found that the fast menu could receive an existing bootstrap
and skip the helper that initializes site. The candidate invokes that helper
before dispatch and initializes site once per menu process. The v97 prerelease
was withdrawn. [Correction](../v98-final-performance.md).

## Core 0.3.98-dev — physical update

The authorized pinned update installed 0.3.98-dev / Recovery v96 with the
approved digest. Scoped native pre/post checks passed; read-only post-checks
found Klipper and Moonraker ready and no pending transaction. The native
status did not establish CFS activity. The v96 updater recorded 36.205 s
through the ready menu excluding confirmation waits. [Phase evidence](../v98-direct-git-update.md).

## Core 0.3.99-dev — source and focused fixtures

Source review found repeated native hashing, selected-module reads and bootstrap
digest processing. The correction retains live identity checks, release digest
validation and rollback. Linux focused fixtures passed for identity invalidation,
module loading, digest rejection, native guards and Git rollback. No physical
verification or benchmark ran. [Scope](../protection-by-design.md).

## Core 0.3.99-dev — physical update

The approved source and component digest matched after one guarded update.
Scoped native protection passed; read-only checks found Klipper and Moonraker
ready, print standby and no pending transaction. CFS mechanical activity was
unknown. The v98 updater took 34.465 s excluding confirmation waits; standalone
startup took 3.306 s. [Evidence](../v99-direct-git-update.md).

## v1.0.0 staged identity

The release asset was built from the pinned v99 source and every included
source file matched the core manifest. The component digest remains
`333cb0418fdbdaa78e86f8ce8a3c5c0bb29fc532d3370547a65fd4c4a1eda4db`.
The GitHub draft asset is 377845 bytes with SHA-256
`cf3ab1c7645241d5a33bc4876113ac906f60ab15167d9c738f5d9d4a0620d42c`.
This is release packaging evidence, with no new printer operation.

## Interface finalization — offline review

Focused offline interface checks covered visible dispatch, confirmation, color and state rendering. The rendered previews use illustrative data. No native or physical checks occurred.

## Native source and restore findings — v107

Read-only review of the installed Klipper source confirmed the native macro
response action is available without the optional RESPOND command. The native
gcode status does not expose a commands field; command help and object listing
provide the supported read-only evidence. Help does not enumerate every
undocumented command. The published restore feature and frozen core fallback
have different identities. The pinned historical fallback matches the owned
core bytes and is an ancestor of the published restore revision. No native
files were changed.

## v107 guarded update and scoped restore review

Core 0.3.107-dev / v99 reached the ready menu in 19.922 s for the guarded
transaction. The earlier release-list timeout occurred before the transaction.
Input Shapers 2.2.0, Advanced Macros 1.1.0 and Config Restore 1.1.1 were selected
independently. A private comparison succeeded without applying a native restore.
Klipper and Moonraker readiness passed and no transaction remained. Native macro
registration, reload and calibration remain separately gated. See the
[v107 register](../v107-remaining-acceptance.md).
## Native integration gate — 23 December 2026

The current live read-only status reported printing. No printer mutation
followed. The cancellation correction passed focused offline checks only.
See the [v108 register](../v108-native-integration-acceptance.md).
