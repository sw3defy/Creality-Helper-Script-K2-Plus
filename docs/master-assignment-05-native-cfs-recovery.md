# MA05 P0 — Native CFS recovery and controlled isolation

**Status:** Phase 1 read-only assessment completed from retained direct-inspection evidence. Phases 2–3 are a proposal only; no isolation, recovery, CFS operation, printer-file change, service action, or reboot was performed for this assessment. MA05 remains **OPEN / P0**.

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
ssh -tt -o StrictHostKeyChecking=yes -i "$env:USERPROFILE\.ssh\<dedicated-printer-key>" root@<pinned-printer-host> /mnt/UDISK/stock-first-helper/scripts/stock-first-start.sh
```

Replace the placeholders only with the already verified private SSH key path
and host alias/address from the local pinned SSH setup; do not put those values
in public project records.

At the menu, disable the exact active feature through its normal production action, in this order:

1. Option `05` Camera Support → `disable` → confirm `yes (y)`.
2. Reopen the normal menu. Option `04` Full Mainsail → `disable` → confirm `yes (y)`.
3. Reopen the normal menu. Option `03` Full Fluidd → `disable` → confirm `yes (y)`.

This is a proposal for owner review, not authorization to execute. The project confirmation UI must display its full standard operation text and accept the shared confirmation format. If the menu presents different actions, the registry differs, any transaction is pending, or any preflight fails, cancel and preserve all evidence; do not improvise commands.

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

## Completion status

| Area | Result |
|---|---|
| Active `printer.cfg` detailed comparison | **PASS, SCOPED READ-ONLY.** All semantic differences from the approved working snapshot were accounted for; the ROM differences include native calibration and CFS address persistence. Exact earliest origin of the address table remains unknown. |
| Persistent CFS config/state | **PARTIAL.** Bounded JSON and live-state comparison complete; correctness of mapping/sensors/feed state not established. No state was changed. |
| Actual CFS controller firmware | **BLOCKED / UNKNOWN.** Existing version-like status is not proven to be flashed controller firmware. No safe verified read method was available; no update path entered. |
| Remaining dependencies | **UNKNOWN.** Internal sensors, motors/feedback, controller online state and opaque persistent state are not fully observable through verified read-only interfaces. |
| Add-on isolation | **PREPARED, NOT EXECUTED.** Requires exact owner approval for feature state changes and a fresh current transaction/ownership preflight. |
| Native CFS verification | **BLOCKED pending separate physical-operation approval.** No movement or CFS actuation was performed. |
| Root cause / Helper Script causation | **UNKNOWN.** No direct CFS command path was found in reviewed add-on code; indirect influence and native CFS fault remain unresolved. |

The Home-Z safety hold remains active. MA05 cannot close until native CFS function is restored and physically verified across the required slots under a separately approved safe procedure.
