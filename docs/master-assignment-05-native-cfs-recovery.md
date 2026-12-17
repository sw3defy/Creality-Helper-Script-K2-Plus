# MA05 — Native CFS recovery and controlled isolation

## Permanent performance acceptance

All future option work follows the mandatory limits in
[Master Assignment 01](master-assignment-01-performance-acceptance.md) and
AGENTS.md. Historical timing criteria below retain their original scope.

**Closed on owner report, 16 December 2026.** The owner found and removed
stuck white filament and reports the CFS loaded and ready without software
changes. The planned add-on isolation is cancelled. This does not establish a
software cause or independently verify every slot. The support request was
not sent. Historical diagnostics below remain evidence of the earlier incident.
The Home-Z safety hold is unchanged.

**Status (updated 14 December 2026):** Native CFS diagnosis remains **OPEN / P0**. The owner has suspended add-on isolation and directed the investigation back to the native CFS control path. Camera Support, Mainsail, and Fluidd remain installed and registered active. The most recent Option 05 disable failed safely because its exact owned process remained after the procd stop command; the operation rolled back to the active state after 60.583 seconds. Options 04/03 were not attempted. Treat the camera lifecycle defect as a separate deferred issue, not evidence of CFS causation. No CFS movement, native service restart, or reboot occurred during the current investigation.

## Phase 1 — active configuration and persistent-state assessment

### `printer.cfg` comparison

The active `/mnt/UDISK/printer_data/config/printer.cfg` was compared with its timestamped native backup, the approved working snapshot, and the ROM template. The active file is byte-identical to the latest timestamped native backup. Its bytes differ from the approved working-snapshot copy, but a line-aware comparison found only comment/formatting changes and no semantic configuration-key difference. It is not accurate to describe the two files as byte-identical.

Against the ROM template, the differences fall into two groups:

| Difference | Evidence-backed origin and relevance |
|---|---|
| Four base `[input_shaper]` parameters | Active calibrated state differs from ROM defaults. Timestamped SAVE_CONFIG-style backups and the approved working snapshot preserve the current semantic settings. These are native motion/calibration settings and must not be reset or edited during CFS diagnosis. The exact operator/event that produced the latest timestamped copy is not present in the retained log evidence. |
| Saved `[auto_addr]`, `[bed_mesh default]`, `[box]`, and `[input_shaper]` sections | These are persistent native SAVE_CONFIG data. The saved material-box address table is CFS-relevant. Official Creality Klipper source maps the material-box device type to `mb_addr_table_uniids` and saves address-table changes through `CXSAVE_CONFIG`; the value was stable across the retained timestamped configuration backups. The bed mesh and input shaper are calibration data; `[box]` contains native box state/configuration. None differs semantically from the approved working snapshot. Do not restore ROM defaults or an older snapshot over these live settings. |

The source-backed address-table behavior is described in the official [Creality K2 `auto_addr_wrapper.py`](https://github.com/CrealityOfficial/K2_Series_Klipper/blob/main/klippy/extras/auto_addr_wrapper.py). The reviewed source establishes that a material-box address table is persisted; it does not establish that the current table is correct, that all CFS controllers are online, or that a feeder is operating.

The table was already present in all retained dated backups, whose history begins after the earliest possible Helper Script work. Therefore its exact origin before the earliest retained backup is **UNKNOWN**. No reviewed Helper Script code path directly writes `printer.cfg`; that is evidence against a direct write by the reviewed code, not proof that no indirect or earlier interaction occurred.

### Persistent CFS data and live status

Read-only inspection found native JSON state under the Creality user-data box directory, including material-box configuration/status, material catalog/option data, remaining-material data, and per-slot records. No ordinary SQLite/LMDB CFS database was found in the bounded paths examined. A filename search cannot rule out differently named or opaque persistent state.

The inspected configuration has filament detection, startup checking, and automatic refill enabled. Four persisted slot records were present. The state fields exposed by the live native Klipper `box` object matched the corresponding persisted state fields. This is only a field-level consistency check: it does not prove correct mapping, the internal hub sensor state, feeder readiness, successful motor command, or actual loading.

The native status interface does not expose a verified per-slot feeder-health or complete internal-sensor diagnostic. A previously attempted read-only `boxsInfo` request had no matching response; it was not retried. The owner-reported physical facts remain: all four slots fail to load; slot 1 presence indication changes correctly, but reinsertion is silent; a retract error recurs. No cause has been established.

### Actual CFS controller firmware identity

The current native `box` status has a version-like field reporting `1.5.3` for T1 and `-1` for the other three entries. The closed native box wrapper contains a version-reporting symbol/string, but the available Python shim delegates to a compiled extension, and the field's exact semantics are not documented by the inspected source. This is therefore **PARTIAL / NOT VERIFIED as the flashed CFS controller firmware version**. ROM `.bin` files and a packaged version manifest identify available firmware assets, not what is running on the connected controller.

Creality's published K2/CFS guide describes delivery of CFS firmware through the printer's update flow and notes that the printer can prompt/update the CFS when its version is lower. The guide's version-check/download path is not a suitable read-only verification method because selecting download initiates installation and restarts the printer. See [Creality K2 Series & CFS Firmware Update & Calibration Guide](https://www.creality.com/blog/k2-series-cfs-firmware-upgrade-guide). Do not enter a firmware-update path as a diagnostic. Obtain a model/firmware-specific, non-actuating version-read procedure from Creality or a documented native status command before claiming the controller build is known.

### Remaining unverified native dependencies

- The flashed firmware/build of each connected CFS controller and the meaning of the native `version` field.
- Whether all expected controllers are online/addressed at runtime and whether the persisted address table corresponds to the physical topology.
- Internal hub/secondary filament sensors, feeder readiness, motor command/feedback, and exact native handling of the recurring retract/exit error.
- Any opaque/differently named persistent CFS state outside the bounded directories inspected.
- A complete current-vs-approved stock/configuration/calibration/ROM audit. The comparisons recorded here are scoped; they are not a full-device integrity audit.
- The exact last successful four-slot loading event and exact temporal relationship between Helper Script deployments and onset of the system-wide failure.

## Phase 2 — proposed reversible Helper Script isolation

### Preserve and keep operational

Isolation must be performed only through the installed production menu, which updates the ownership registry, feature state, routes/mount presentation, service supervision, and recovery journal together. Do not stop raw processes, edit service files, remove registry entries, unmount paths, or delete files manually.

Keep the following native resources running and unchanged throughout:

- Creality touchscreen/device manager and its native UI/API paths.
- Native MCU update and Klipper MCU services, Klipper, and native Moonraker on port 7125.
- Native nginx and the port-80 Creality API, including its native Creality WebSocket/CFS integration.
- Native CFS/Serial_485 transport, native camera service/source, and native Creality Print paths.
- The approved Stock Reference Library, core/recovery bundle, ownership registry, journals, add-on files/configuration, and the unrelated retained staging artifact.

Only the currently registered `camera`, `mainsail`, and `fluidd` features were reported active in the last read-only ownership snapshot. Their exact registered procd resources were independently listed in the private target record. No additional Helper Script process was seen in the bounded process query. Before any isolation, the production preflight must re-evaluate current registry, transaction journal, processes, mounts, and exact owned resources; stale inventory is not authority to act.

### Proposed commands and sequence — NOT EXECUTED

Launch the normal bootstrap/menu over the already pinned SSH host/key profile; do not invoke an init script directly:

```powershell
ssh -tt -o StrictHostKeyChecking=yes -i "$env:USERPROFILE\.ssh\<dedicated-printer-key>" root@<pinned-printer-host> /mnt/UDISK/stock-first-helper/bin/stock-first-start.sh
```

Replace the placeholders only with the already verified private SSH key path
and host alias/address from the local pinned SSH setup; do not put those values
in public project records.

At the menu, disable the exact active feature through its normal production action, in this order:

1. Option `05` Camera Support → `disable` → confirm `yes (y)`.
2. Reopen the normal menu. Option `04` Full Mainsail → `disable` → confirm `yes (y)`.
3. Reopen the normal menu. Option `03` Full Fluidd → `disable` → confirm `yes (y)`.

This procedure was approved for execution by the owner. The first attempted bootstrap path under `scripts/` did not exist and made no change. The corrected installed bootstrap under `bin/` launched the menu and passed its startup checks. Do not retry the feature lifecycle after the failure recorded below until it is reviewed and a correction is authorized.

Expected owned-only effects, to be verified after each menu operation:

- Camera: stop only the registered go2rtc/camera processes, remove/disable only the exact registered camera route and owned webcam record through its lifecycle, and retain package/configuration/record for reactivation.
- Mainsail: stop only its registered service and exact owned boot links; retain files and registration in disabled state.
- Fluidd: stop only its registered service, restore its documented native Fluidd presentation on 4408, and remove only its exact owned presentation mount/resources; retain files and registry in disabled state.

After each action verify the corresponding registry state, owned process absence, route/mount postcondition, transaction completion, and native listeners/services unchanged. Do not run a comprehensive stock scan unless scoped checks report inconsistent evidence. Never claim add-on isolation if any owned process, route, or mount remains.

Risks: Full Fluidd/Mainsail and the Helper Script camera view will be unavailable during isolation. Disabling Camera Support may remove its owned Moonraker webcam registration while leaving native camera/Creality Print functionality untouched. A lifecycle check may refuse due to a route conflict, changed ownership, active operation, or transaction; fail closed. Native services are not to be restarted.

## Phase 3 — proposed restoration and controlled native verification

### Restore the previous add-on state

Use the same normal bootstrap/menu and registered lifecycle. Reactivate in reverse order after the isolation period:

1. Option `03` Full Fluidd → `activate` → shared `yes (y)` confirmation.
2. Option `04` Full Mainsail → `activate` → shared confirmation.
3. Option `05` Camera Support → `activate` → shared confirmation.

Confirm each feature's registry/owned service state and frontend route, then verify native port 80, Moonraker, Creality API, CFS status reads, native camera/Creality Print path, and approved integrity state. This restoration proposal does not include reboot or service restart of any native service.

### CFS physical verification — separate explicit approval required

After isolation is verified, first observe the original Creality touchscreen's CFS status without selecting a feed/load/unload/reset action. Capture the displayed error/state privately. A physical filament-feed test moves filament and is not authorized by this assignment. If separately approved, use only the native Creality interface, one specifically identified slot, one bounded load request, and observe the native result. Do not use Fluidd/Mainsail macros, generic G-code, Orca print start, reset, or retries. Stop immediately on any unexpected retract, silence with error, grinding, abnormal movement, or native fault; preserve logs. Recheck status read-only only. Do not proceed to the next slot unless each additional physical test is separately included in the owner's authorization.

If native feed works with all three add-ons isolated, do not immediately conclude causation. Restore one feature at a time (Fluidd, then Mainsail, then Camera) and repeat only the separately authorized same bounded native check between activations. If the failure returns, disable the last reactivated feature through its menu and preserve evidence. If it persists with all isolated, that lowers the likelihood of those runtime integrations as the cause but does not exclude historical configuration, resource/timing, native persistent state, controller, or hardware causes; escalate with the captured native state to Creality.

### Restoration if an isolation step must be abandoned

Use the normal production menu to reactivate only those features shown disabled in the registry, in the order above. Do not invoke raw procd commands, manually edit nginx, alter mounts, restore old configuration, clear CFS state, or remove features. If the menu or journal reports an incomplete transaction, stop and use the accepted independent recovery workflow; retain the journal and all unknown artifacts.

## Controlled isolation attempt and observed outcome (13 December 2026)

The fresh native query reported print state `standby`, idle timeout `Ready`,
heater targets `0.0`, and toolhead homed axes `xy`. The native `box` object
reported T1 `connect`/mode `0`; T2–T4 had no connected state. It did not expose a
verified active-feed/busy flag. The owner has previously instructed that
physical idle may be assumed unless they report otherwise; the status values
above are still only a machine snapshot.

The live ownership registry showed Camera Support 1.9.15, Full Mainsail 2.19.0,
and Full Fluidd 1.38.1 active. The core registry state was committed. All
checked transaction-journal paths were absent; the persistent lock file existed
but that alone does not mean a lock is held. Before the attempt, read-only HTTP
checks returned 200 for native Creality `/info`, native Moonraker `/server/info`,
and the Full Fluidd/Mainsail Moonraker routes. Native Klipper, Moonraker, nginx,
and device-manager processes were present.

Option 05 was selected and `disable` was entered. The terminal reported an
owned procd stop command and a Camera Support disable total of 18.044 seconds,
which exceeds the 15-second disable maximum. When the menu session stopped
producing a prompt, an exit input and then Ctrl+C were sent to that SSH terminal.
The subsequent output reported Camera Support native API readiness, a procd
start command, service readiness of 23.689 seconds, Camera Support enable total
of 41.740 seconds, and `Operation cancelled. The Helper Script stopped safely.`
The precise internal trigger for this start/enable sequence is **UNKNOWN**; it
must be treated as an unexpected lifecycle result, not a successful disable.

After the session exited, a fresh read-only query showed all three features
active again, one owned Fluidd supervisor, Mainsail server, camera gateway and
go2rtc process, no checked transaction journals, native print state still
`standby`, heater targets still zero, and HTTP 200 for the four checked API
routes. No Klipper, Moonraker, nginx, or CFS operation was intentionally
restarted or actuated. The `box` status remained T1 `connect`/mode `0`, T2–T4
unconnected/unknown; this does not establish restored CFS feeding. No further
feature operation was attempted. Options 04 and 03 were **not** disabled.

**Result: FAIL / STOP.** The required isolation has not been achieved, and the
cause of the lifecycle transition is unresolved. Preserve the active add-ons
and all files. Review the bounded private diagnostic log and lifecycle source
before considering a separate corrective assignment. Do not retry or use raw
service commands to force isolation.

## Completion status

| Area | Result |
|---|---|
| Active `printer.cfg` detailed comparison | **PASS, SCOPED READ-ONLY.** All semantic differences from the approved working snapshot were accounted for; the ROM differences include native calibration and CFS address persistence. Exact earliest origin of the address table remains unknown. |
| Persistent CFS config/state | **PARTIAL.** Bounded JSON and live-state comparison complete; correctness of mapping/sensors/feed state not established. No state was changed. |
| Actual CFS controller firmware | **BLOCKED / UNKNOWN.** Existing version-like status is not proven to be flashed controller firmware. No safe verified read method was available; no update path entered. |
| Remaining dependencies | **UNKNOWN.** Internal sensors, motors/feedback, controller online state and opaque persistent state are not fully observable through verified read-only interfaces. |
| Add-on isolation | **FAIL / STOPPED after Option 05 attempt.** Disable exceeded its maximum and an unexpected start/enable/cancellation sequence followed. Fresh read-only state shows Camera, Mainsail, and Fluidd active and no transaction journal. Do not retry without review. |
| Native CFS verification | **BLOCKED pending separate physical-operation approval.** No movement or CFS actuation was performed. |
| Root cause / Helper Script causation | **UNKNOWN.** No direct CFS command path was found in reviewed add-on code; indirect influence and native CFS fault remain unresolved. |

The Home-Z safety hold remains active. MA05 cannot close until native CFS function is restored and physically verified across the required slots under a separately approved safe procedure.
# Camera lifecycle correction after failed Option 05 isolation (13 December 2026)

This supplement supersedes only the earlier conclusion that the cause of the
start/enable sequence was wholly unexplained; the original target outcome and
the CFS investigation remain unchanged.

## Root cause and timing evidence

Review of the recorded terminal outcome and the implementation at commit
6f3b3cc shows that _disable_camera deliberately restored the prior active
state when route disable raised any BaseException. The subsequent procd
start, readiness, and 41.740-second enable therefore match intended rollback.
The most likely trigger was the Ctrl+C sent when the terminal appeared stuck.
The buffered 0 was an exit/menu line and did not request feature activation.
The exact instant of the interrupt is absent from the transcript, so this is a
source-supported explanation rather than a directly timestamped event trace.

The historical stop call itself was 0.298 seconds. The other 17.746 seconds in
the reported 18.044-second disable were not separated into measured phases.
Source review at commits 6f3b3cc and c930994 found repeated full feature
validation and a comprehensive stock checker after camera route restoration.
The corrected routine path uses one
operation-scoped feature verification, metadata/tree-shape post-verification
against the registry published in that same lock, exact route receipt/nginx
validation, and no unrelated full stock audit. Procd stop is bounded to five
seconds; a timeout or failure invokes the existing journal recovery. Once the
camera disable is confirmed and journaled, Ctrl+C is deferred to the safe
boundary, the requested disable completes, and the menu reports that the
interrupt was deferred. Failure still restores the prior state. Interactive
input is byte-wise and pending type-ahead is flushed before confirmation and
before returning to the menu.

## Offline verification

Focused regression: 25/25 passed on local Windows Python 3.15.2 in 0.017 s.
Full suite: 510 passed on Python 3.9.25 in 41.469 s and Python 3.15.2 in
43.403 s, with 9 environment-dependent skips per run because the isolated test
containers lacked Linux Node.js. The push-triggered CI result is pending. No
physical deployment, target timing, or CFS isolation was performed.

## Next safe procedure (requires new owner approval)

1. Prepare and independently verify the exact package containing this
   correction; retain the existing approved reference, all recovery bundles,
   feature data, and transaction artifacts.
2. Obtain explicit owner authorization for this bounded physical deployment
   and isolation sequence. Before transfer, query read-only native print/CFS
   status and stop if active, contradictory, or unknown.
3. Use the normal production menu only: disable Option 05 Camera Support, then
   verify it reports disabled, the exact owned service process and registered
   camera listeners are gone, its boot resources and transaction journals are
   clear, and native camera routes/services remain available. Record
   end-to-end duration through the usable menu prompt; it must be at most 15
   seconds. Stop if it times out, rolls back, fails health, or affects a native
   service.
4. Only after Option 05 passes, disable Option 04 Mainsail, verify its exact
   owned service/resources are disabled and native state is preserved; then
   disable Option 03 Fluidd and perform the same verification. Do not use raw
   service commands or manually change routes.
5. Confirm all three owned features are isolated while native Creality UI,
   Creality API, Moonraker, Klipper, and native camera remain available. No
   native services are restarted and no CFS state is changed.
6. Stop and ask the owner to verify CFS status. Physical filament movement or
   a load/unload operation needs separate explicit approval. Do not
   automatically reactivate the add-ons.

The firmware/kernel safety hold remains; no motion, heat, homing, calibration,
printing, CFS actuation, native service restart, reset, or reboot is included
in the proposed isolation procedure.

## P0 update — native CFS control-path comparison and next diagnostic (14 December 2026)

### Evidence compared with the approved working baseline

- **Owner-reported current symptoms:** automatic loading fails in all four slots; the observed slot presence indication is reflected by its LED and the touchscreen; its feeder motor is silent on insertion; slot 1 retracted during printer startup; Klippy logs `RETRUDE_ERR2[0x14]`. The owner also reports that CFS worked earlier in development. Retained records do not identify the exact last successful all-four-slot loading event or its date. The earlier report that slots 2–4 tested correctly belongs to a prior startup episode and is not evidence of their current operation.
- **Native control path:** existing source review assigns CFS initialization to Creality's device-manager/Klipper integration and compiled box/Serial_485 components. Native Moonraker exposes generic `box` state; it does not expose a verified per-slot preload request/result, secondary hub sensor, or feeder motor command/feedback. The previous bounded `boxsInfo` request had no matching response after a successful WebSocket upgrade; it was not retried. The editable shims do not disclose the proprietary compiled initialization/feeder decision path.
- **Configuration and stock comparison:** the previously completed scoped comparison found active `box.cfg` and the inspected CFS/Serial_485 shim, wrapper, and service files matching their ROM/reference counterparts. The active `printer.cfg` is byte-identical to its latest native timestamped backup; against the approved working snapshot, the identified differences are comments/formatting with no semantic configuration-key difference. Native saved address/calibration state must be preserved. These are scoped prior results, not a new full integrity audit, and do not establish that opaque persistent state, controller addressing, or sensor/motor runtime state is correct.
- **Initialization and fault evidence:** previously reviewed startup logs repeatedly report `RETRUDE_ERR2[0x14]`; two events correlate with native key849 wording “retrude error, failed to exit connections” and values identifying 1A. This does not decode `[0x14]`, prove a persistent latch or all-slot inhibit, or identify which command initiated startup retraction. Historical December 1 development records reported the connected native CFS unit as T1 with version field `1.5.3`; a later native status read also showed a version-like T1 value of `1.5.3`. Neither observation verifies the currently flashed controller firmware because the field semantics remain undocumented. Treat `1.5.3` as a reference to ask Creality about, not as established firmware identity.
- **Helper Script history:** the private chained event summaries reviewed earlier do not record direct writes to CFS configuration or CFS/Serial_485 commands. Native boot links preceded the owned frontend/camera links in the inspected configuration. These observations argue against a direct add-on command but do not rule out indirect resource effects or establish when the failure began. The latest Camera Support disable failure is separately tracked and has no demonstrated causal connection to CFS behavior.

### Shortest safe practical diagnostic

1. Preserve the already supplied post-start Klippy/Moonraker logs and current read-only evidence. Do not trigger another CFS startup test, insertion/retraction, error clear, service restart, reboot, reset, or firmware-update path.
2. Ask Creality support for the exact K2 Plus / printer firmware 1.1.8.0 interpretation of `RETRUDE_ERR2[0x14]` and the correlated key849 event, including whether it is a stored latch or a newly evaluated state and whether it can inhibit preload across all slots.
3. In the same support request, ask for one documented **non-actuating** native diagnostic that reports: CFS controller online/address and actual running firmware identity; per-slot inlet and hub/secondary sensor states; preload/load request and acceptance/result; feeder motor/driver response; and current versus latched fault state. Ask support to state whether running the diagnostic can move filament or restart a service.
4. Do not run any proposed clear, retry, reset, load/unload, service restart, reboot, or firmware procedure until its exact effects are reviewed and separately authorized. If Creality cannot supply a non-actuating discriminator, request their approved technician procedure; do not infer a hardware failure from the present logs.

No new printer query, file comparison, test, or physical operation was performed for this update. Camera shutdown development and add-on isolation are suspended by the owner; retain the active installed features. The Home-Z safety hold remains in force.

The ready-to-send support request is [MA05 native CFS support request](creality-cfs-support-request.md). It distinguishes the historical `1.5.3` report from current controller firmware verification.

## Authorized deployment preflight stopped before mutation (13 December 2026)

The owner authorized a read-only preflight, Core 0.3.54-dev update from commit
`462a0c3`, then normal-menu disable of Camera Support, Mainsail, and Fluidd, with
read-only native/CFS verification. Printer/Moonraker/Klippy state was ready;
print state standby, idle timeout Ready, heater targets zero. The native CFS
object was connected but exposes no verified busy flag. No CFS action was
attempted.

The candidate archive was created from the approved commit and verified on the
target (SHA-256 `4b99652ef705cbe3eb210ef9b0ba07bb04325b51769466bea0655eecfe8a8928`,
5,990,400 bytes); the incoming component digest and syntax checks passed. The
normal updater then stopped before confirmation or publication with
`Unknown configuration addition`. The rejected entry is an existing user
G-code file under the active configuration root. A byte-identical copy exists
under the G-code root. No file was moved or deleted. Do not weaken the
configuration checker or baseline. The task-created package staging remains
preserved; installed core/recovery, registry, features and services are
unchanged, and checked transaction journals are absent.

**Current result:** core update BLOCKED at native/configuration integrity
preflight. Options 05, 04 and 03 were not disabled; CFS remains unisolated.
Before retrying, obtain explicit owner authorization to move only the
misplaced config-root duplicate into a root-only, same-filesystem quarantine
while preserving its metadata and SHA-256; the existing G-code-root copy
remains untouched. If not authorized, leave both files and do not bypass the
integrity gate. After the approved move, rerun mandatory update preflight once,
then execute the previously approved isolation in order. Never restart native
services or actuate CFS.
