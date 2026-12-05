# Option 05 Camera Support — offline operation manifest

## Superseding development authorization and current implementation — 5 December 2026

The owner permanently authorized Codex to develop changes to any necessary
non-motion native components, including camera/nginx configuration, camera
services/startup, frontends, webcam registration, network routing, dependencies,
and recovery, without per-file source approval. Changes must preserve original
bytes/metadata and authentication, be transactionally reversible through
feature removal and Revert to Stock, and be documented and firmware-update
compatible. Native motion configuration, stock movement macros, motor/homing/
calibration/safety paths remain strictly protected. This grant authorizes source
work only; physical deployment remains under a separate operation authorization.

The current source reuses the historical native `webrtc_local` H.264 source and
Creality format modifier. It corrects the viewer's auth handoff, which was
blocked because `no-referrer` contradicted `document.referrer` discovery. A
nonce-only parent request now uses the existing exact-frame/origin credential
bridge. An owned media-progress watchdog reports live only after advancing
frames, enables its canvas JPEG snapshot then, and automatically recreates a
stalled peer. A snapshot URL on the native webcam record now serves a fresh,
bounded JPEG cache only to a short-lived HttpOnly session cookie established
after a native-authorized WebRTC handshake; the iframe refreshes that cache
from its decoded frames without another encoder. Exact old snapshot-less owned
records are migrated transactionally through Moonraker's public webcam API.
The existing procd service supervises the go2rtc child. Separate
native nginx routes and the legacy Vue-store patches are not part of this
candidate because the owned iframe service on 4410 and authenticated fixed WHEP
gateway do not require them; the legacy direct snapshot endpoint returned HTTP
500 in TEST 01.05. The new route and native webcam migration are offline-tested;
actual browser/target acceptance remains pending.

**Status:** camera installation and core/recovery migration are owner-authorized. The migration safely stopped before its transaction because the installed ownership guard found one unregistered stale bytecode file. No core or native state changed; owner disposition of that exact artifact is required before retry.
**Branch baseline:** `development/stock-first` at commit `5a09e1d2801da2ea83ae15a37d5ba43c3561eef4`; preserve this checkpoint's unrelated untracked directory.

## Evidence and design constraints

- TEST 01.07 is the accepted practical baseline: an external workstation go2rtc relay and the unchanged official Fluidd/Mainsail iframe camera panels displayed the native H.264 feed simultaneously; recovery, refresh, browser restart, snapshots, and Creality Print coexistence were observed. It does not prove a target-resident relay or its long-term resource use.
- Read-only `GET http://<printer>:7125/server/webcams/list` returned 200 with an empty `webcams` list. Moonraker's official webcam API describes the database as the shared frontend discovery/configuration store and exposes `server.webcams.post_item` / `delete_item`.
- go2rtc v1.9.15 is the pinned implementation candidate (official `go2rtc_linux_arm`, SHA-256 `cbffe4075a004e2015fd9d7e324800ab7968b52f49e9ce803361879d5e246028`). The v1.9.14 relay has the accepted K2 Plus live-view evidence; v1.9.15 must receive focused runtime/browser compatibility testing before physical acceptance. The v1.9.15 release updates Go/dependencies. A published report found an RTSP parser panic in v1.9.14; source review shows the same `Content-Length` parser code remains in v1.9.15, so the candidate must not accept configurable RTSP sources and must expose only the fixed native Creality WebRTC source. r2rtc v0.1.0 remains comparison-only; it has no documented snapshot route or built-in HTTP authentication, is not K2 Plus qualified, and cited performance figures describe another commit.
- Native camera processes, native nginx, native Moonraker configuration, native startup/service files, firmware, macros and official frontend distributions must remain unchanged. Preserve existing `webrtc_local` source and Creality Print behavior.
- Host network identity, bind conflicts, architecture/package digests, dependencies, native webcam registry, user authorization, stock integrity and exact existing feature ownership must be read/validated before any physical install. Unknown/occupied resources fail closed.

## Planned repository operations (offline source only)

| Operation | Exact repository paths | Purpose |
|---|---|---|
| Add | `features/camera/gateway.py`, `features/camera/webcam_registry.py`, `features/camera/viewer.html`, `features/camera/viewer.css`, `features/camera/viewer.js`, `features/camera/go2rtc.yaml.template` | Independently owned authenticated WHEP gateway, exact native webcam registry helper, self-hosted viewer, and fixed-source go2rtc config template. Official frontend assets remain unchanged. |
| Add | `scripts/stock-first-feature-payload/camera-server.py` and camera init/service payload under `scripts/stock-first-feature-payload/` | Preserve independent recovery and service startup when the active core is being updated/uninstalled. |
| Add | `tests/test_stock_first_camera_gateway.py`, `tests/test_stock_first_camera_registry.py` plus minimal fixtures only | Focused offline auth, origin/route, fixed WHEP forwarding, no-retry, exact Moonraker webcam-entry lifecycle, and bridge-session binding tests. |
| Modify | `features/fluidd/server.py`, `features/mainsail/server.py` | Extend existing derived entry-page bridge to pass the already-authenticated native session to the camera iframe securely; official distribution files remain byte-identical. |
| Modify | `scripts/stock-first-feature-service.py`, `scripts/stock-first-recovery.py`, `scripts/stock-first-bootstrap.py`, `scripts/stock-first-menu.py` | Exact `camera` feature profile, owned procd resources, dependency/health checks, active lifecycle, menu status/dispatch and independent recovery. No broad path exceptions. |
| Modify | focused service, recovery, bootstrap, menu, Fluidd/Mainsail regression tests | Verify that adding camera support does not change existing frontend routes, native macro behavior, auth semantics, or recovery. |
| Modify | `AGENTS.md`, `docs/project-knowledge/README.md`, `test-register.md`, `verified-findings.md`, `architecture-decisions.md`, `known-failures.md`, `unresolved-questions.md`, `agent-handover.md` | Record evidence provenance, permanent design, tests, limitations and exact handover. No public README/Wiki work in this assignment. |

Do not change unrelated dirty files or the untracked `/` tree.

## Offline candidate implementation (not target-installed)

- The candidate gateway is implemented in `features/camera/gateway.py` and is
  intentionally limited to `/`, `/viewer.js`, `/viewer.css`, and one `POST
  /webrtc` route on port 4410. It accepts only the configured printer host,
  exact same-origin SDP posts, and a native Bearer JWT or API key. It validates
  the credential by requesting Moonraker `/access/user`; missing/invalid user
  results fail closed. It forwards each accepted SDP offer once to the fixed
  loopback go2rtc URL `/api/webrtc?src=k2plus`. No general go2rtc API, arbitrary
  source, CORS wildcard, or credential forwarding to go2rtc is exposed.
- The Fluidd and Mainsail derived auth bridges now answer a nonce-bound
  `postMessage` challenge only from the exact camera iframe at the same host,
  port 4410, and `/` path. The viewer accepts messages only from its exact
  embedding frontend origin at port 4408 or 4409. Tokens remain in memory and
  are absent from URLs and request logs. Each signaling HTTP request is sent
  once; the viewer creates a new peer only after the prior local peer is closed
  and a bounded reconnect delay. Target stale-session cleanup has not been
  established.
- The viewer can save a JPEG snapshot from its currently decoded WebRTC frame
  using canvas. `snapshot_url` remains empty in the native webcam record, so an
  official frontend's own standalone snapshot action is not provided by this
  prototype. Browser camera snapshot/save on the target remains unverified.
- The candidate now has an exact camera service profile, procd resource
  registration, ownership checks, lifecycle hooks, native webcam API
  registration and independent cleanup hooks. The row is created disabled,
  then enabled only after the owned service activation path reports healthy.
  A root-only cross-store journal now spans each native webcam API mutation and
  ownership-registry publication. The independent recovery payload verifies
  stock/history, reconciles only the exact owner-marked record through Moonraker's
  API, and preserves unrelated webcam records. Offline fault injection covers
  interruption after native mutation and after registry publication. This is
  source/synthetic evidence: installed recovery-bundle compatibility, target API
  writes, power-loss recovery, ARMv7 execution and live browser operation remain
  unverified. Keep Option 05 unavailable pending owner authorization and
  physical acceptance.

## Planned target resources (not created here)

- Feature package under `/mnt/UDISK/stock-first-helper/features/camera/` with root-only verified files and separate owned runtime state under `/mnt/UDISK/stock-first-helper/var/camera/`.
- Exact procd resources: `/etc/init.d/stock-first-camera`, `/etc/rc.d/S97stock-first-camera`, `/etc/rc.d/K12stock-first-camera`; each must be independently registered, hash/mode/owner verified and recoverable. Existing native service/startup resources remain untouched.
- Candidate private go2rtc API bind: loopback port `1984`; camera iframe HTTP bind: port `4410`; WebRTC media bind/candidate: port `8555` TCP/UDP. These are candidate allocations only; target listeners must be checked and conflicts must block installation.
- One Helper Script-owned webcam record added via the supported native Moonraker webcam API, with the exact returned UID/content stored in the separate Helper Script ownership record. Installation must refuse a name/UID collision, must not overwrite any existing record, and must prove single-record deletion/reversion while preserving all unrelated webcam entries. If exact ownership cannot be proven, do not mutate the registry. This targeted record is the only planned Moonraker DB change.
- Browser access must require a currently authenticated Moonraker native session; no reusable token in URL/config/logs, no invented auth response, no wildcard CORS and no exposure of go2rtc's authenticated API. The camera gateway must validate native credentials and bind viewer sessions to official frontend origins. If this cannot be implemented for the actual client auth flow without weakening native controls, stop the camera feature as blocked.

## Transaction / recovery order

1. Verify native stock integrity, verified identity/architecture, ports, API readiness, frontend package ownership, current webcam registry and active feature state.
2. Download only the pinned official go2rtc v1.9.15 `go2rtc_linux_arm` asset to root-only staging; verify the publisher digest and ELF architecture before execution. Use only a fixed native WebRTC source; reject RTSP URLs and all user-supplied sources. Do not run downloaded code during staging.
3. Prepare service, config and frontend bridge. Validate syntax, content hashes, permissions, service graph, package identity and exact intended webcam entry. Ensure the independent recovery payload can stop/remove only positively owned paths and remove only its exact camera UID.
4. On separately authorized physical installation only, verify printer idle and required consent, publish code/resources transactionally, add/verify the exact webcam row disabled, start and health-check the owned service, then enable and verify that row. Any known failure reverts exact owned files and the row; preserve ambiguous cross-store state for review.
5. Disable: stop the owned service, then journal and set only its exact webcam row disabled; keep installed files disabled. Enable: journal an ensure-disabled change, start and health-check the owned service, then journal enabling that row. Update: quiesce only the owned camera service, publish the verified package, preserve/verify the webcam UID, then restart. Remove: stop, journal deletion of the exact row, then remove only registered owned files/resources after post-checks. Complete Uninstall uses independent recovery and removes only positively owned camera assets and the exact row. Any pending journal blocks normal startup/bootstrap until independent recovery reconciles it.
6. Verify native camera/Creality Print, Fluidd/Mainsail, Moonraker, Klipper, CFS status, ownership and stock integrity before/after. No motion, print, heat, calibration, CFS actuation, native restart or reboot is in scope.

## Offline verification required before physical approval

- Exact digest/architecture validation for the selected official go2rtc asset; never infer execution compatibility from cross-compilation.
- Authentication tests: missing/invalid/expired native token, wrong Origin, unauthorized viewer, non-allowlisted frontend; no token in query, logs, status, or user-facing errors.
- WHEP signaling tests: exact host/origin/route/content type, native credential acceptance/rejection, bounded SDP input/output, one fixed upstream destination and one forward per offer, no credentials forwarded to go2rtc, reconnect delay, concurrent viewers, and no token in URL/log output.
- Webcam registry lifecycle fixtures: preserve arbitrary existing rows, refuse collision/overwrite, create one unique owned row, verify response and stored identity, delete exactly that row, recover after interruption without deleting unknown data.
- Procd/service tests: delayed dependencies, one process, restart-loop bound, unexpected exit, disable persistence, update, removal, interrupted transaction, independent recovery.
- Focused Full Fluidd and Full Mainsail regressions and complete supported offline regression suite as required by the master assignment.
- Browser/physical acceptance remains separate. No offline test qualifies camera service performance or target ARMv7 runtime.
- The package builder writes an ownership UUID in camera.json; the service
  loader previously rejected that exact field. The schema check is corrected
  and now has a focused offline test. This verifies the settings validator,
  not execution of the pinned ARM binary.
- Focused offline lifecycle regressions currently pass 34 Windows Python 3.15.2
  tests (2 skipped) and 191 Ubuntu WSL Python 3.9.25 tests (3 skipped) from a
  root-owned ext4 scratch checkout. The cross-store interruption protocol and
  target checks remain unverified.

## Explicit out-of-scope operations

The original offline-only scope was superseded when the owner authorized this camera assignment and its read-only preflight. That preflight is complete. Still excluded are file transfer, service start/stop, database write, installation, camera activation, reboot, native file/config/service changes, movement, homing, heat, CFS action, printing, and live upload until their exact required authorization. The current unresolved motion incident continues to suspend all hardware-affecting actions.

## Current offline verification checkpoint (4 December 2026)

- Focused Windows Python 3.15.2 regressions: 35 tests, 2 platform-specific skips; Ubuntu WSL Python 3.9.25 regressions: 193 tests, 3 skips in a root-owned ext4 scratch checkout. BusyBox `ash -n` and `node --check` passed. No target operation was performed.
ode --check passed. No target operation was performed.
- Camera gateway settings identity, exact webcam registration, install/activation ordering, and the Windows synthetic HTTP error-body fixture received focused fixes and tests.
- **Offline blocker resolved:** a durable cross-store journal and injected interruption recovery now cover the implementation path. Target ARMv7 runtime, native API behavior, actual browser streaming/snapshot/reconnect, and resource consumption remain outstanding. Separate core/recovery migration approval remains outstanding.
- Camera viewer snapshot_url is empty; canvas JPEG download is only an offline browser-source feature and does not provide the official frontend's configured webcam snapshot action.

## Owner-authorized bounded physical camera installation procedure

The owner approved Option 05 Camera Support installation and passive camera
verification. Read-only preflight has been completed. Do not begin mutation
until the newly identified core/recovery prerequisite described below has been
separately approved and successfully verified. The authorized camera operation
still stops before mutation if any camera-specific predicate fails:

1. Confirm printer idle and no active print, pause, manual operation,
   calibration, CFS operation, or hardware activity. The existing motion hold
   remains: no movement, homing, heat, calibration, printing, CFS actuation or
   reboot at any point in this procedure.
2. Verify installed core and independent recovery versions, recovery payload
   hashes/permissions, transaction journals absent, ownership registry,
   approved schema-3 stock reference/digest, permanent reference history and
   current stock-integrity result. Verify native Moonraker/Klipper and both
   frontend dependencies are healthy without restarting them.
3. Verify model/firmware/ARMv7 identity from approved native sources; check
   storage, native camera availability, current webcam rows and the exact native
   Moonraker API trust/auth path. Check TCP/UDP conflicts on 4410, 1984, and
   8555. Unknown, contradictory or occupied prerequisites block installation.
4. Stage the official go2rtc v1.9.15 ARM asset in root-only temporary storage;
   verify pinned SHA-256
   `cbffe4075a004e2015fd9d7e324800ab7968b52f49e9ce803361879d5e246028`, ELF
   architecture and package inputs before executing it. No arbitrary source or
   RTSP configuration is accepted.
5. Install only the registered camera package/config/viewer/gateway files and
   exact owned procd definition/boot links transactionally. Add exactly one
   owner-marked Moonraker webcam row via its supported API, with that database
   mutation journaled against ownership-registry publication. No Moonraker DB
   file editing, native service/config/script/nginx changes, frontend asset
   changes, package installation, or unrelated dependency repair.
6. Verify owned process identity, service health, exact registry/webcam record,
   official Fluidd on 4408 and Mainsail on 4409, live advancing video in both,
   refresh/reconnect behavior, the candidate viewer's JPEG snapshot action,
   and native Creality Print camera coexistence. Observe CPU/RSS/process/network
   use during a bounded simultaneous-view session. Stop camera viewing and
   rollback if native services or clients degrade. Do not claim touchscreen
   camera support; this printer has no separate touchscreen camera preview.
7. Verify stock integrity, native service health, CFS read-only status,
   ownership/resource hashes, history chain, and absence of pending journals.
   On failure, stop/disable only the owned camera service, remove only the exact
   owner-marked webcam row through the API, and rollback only positively
   registered camera paths. If any identity or API result is ambiguous, preserve
   the recovery journal and stop; never broaden cleanup or touch native state.

No printer reboot or native service restart is part of this bounded procedure.

## Current target result and separate migration gate — 4 December 2026

The authorized read-only preflight verified target ARMv7, installed core
`0.3.8-dev`, the matching independent recovery v14, approved reference/history
and native integrity, no pending transaction journal, healthy native
Moonraker/Klipper and Fluidd/Mainsail, and available camera ports. The recovery
verifier passed. The conservative CFS activity predicate returned `UNKNOWN`;
this is not evidence that the CFS mechanism is idle. No installed Helper Script
component, native file/service, database record, or hardware state was changed.
The approved update archive was staged root-only on UDISK and its digest was
verified.

The installed core and recovery v14 do not contain the new cross-store webcam
transaction journal/recovery implementation. Installing Option 05 now would
leave an interruption window without the required independent recovery. The
source package was prepared at commit
`99117fed8b3f37a6845b5349d4ddb6ea9027e8b5` as core `0.3.9-dev` with retained
recovery v15. Actions run 47373689477 passed the complete 334-test suite on
Python 3.15.2 and 3.9.25, with zero skips. This migration must preserve
approved reference/history, existing owned features and the v14 recovery tree
byte-for-byte. The owner approved the core update, but it stopped before core
transaction staging/publication on the installed ownership guard described
below. After that exact artifact receives a safe disposition, retry the
approved update and verify independent recovery v15, then resume the already-
authorized camera procedure without recapturing the stock reference. Keep
Option 05 locked until recovery v15 is verified.

### Safely stopped core update — 4 December 2026

The approved update reached the initial installed-layout check and stopped
before core transaction staging or publication. The registry parsed and validated, but the
exact layout comparison found 477 expected files and 478 actual files. There
were no missing registered files or directories; the sole extra was
`/mnt/UDISK/stock-first-helper/bin/stock-first-bootstrap.pyc`. It is root-owned,
mode 0600, 83,041 bytes, and is not registered. Its Python bytecode magic and
embedded source filename are valid, but its source timestamp/size and compiled
code do not match the currently installed `bin/stock-first-bootstrap.py`.
These observations identify it as stale bytecode for that source path but do
not establish who created it or prove its contents safe to discard. It was not
deleted, moved, adopted, or included in the registry.

The core update journal is absent; the update did not reach service stop,
directory exchange, or rollback. The printer remains on core `0.3.8-dev` and
recovery v14. Post-checks returned HTTP 200 on native Moonraker 7125, Full
Fluidd 4408 and Full Mainsail 4409. No native service or hardware operation was
performed. The approved archive remains staged in a root-only temporary UDISK
directory with its SHA-256 verified. A separate pre-existing
`.stock-first-update-xkekmxus` directory was observed without a core-update
journal; it was not inspected further or modified.

Do not bypass the exact ownership guard, delete the bytecode, or adopt it into
ownership automatically. Resume only after the owner reviews and authorizes a
disposition for this exact unregistered artifact; then repeat the exact core
update preflight and stop if any additional mismatch appears.

### Prepared core/recovery update package and bounded operation

- Owner-controlled source commit: `99117fed8b3f37a6845b5349d4ddb6ea9027e8b5`
  (`development/stock-first`; verified on the GitHub remote).
- Prepared archive: `stock-first-helper-0.3.9-dev` from that exact Git commit;
  SHA-256 `cabcc2b93d495d35af685bb4964b006458c76467e15657809af902396eb2e76c`.
  The archive digest detects transfer/content changes; the verified commit
  supplies source identity, not a publisher signature.
- The approved archive has been copied to `/mnt/UDISK/.stock-first-package-99117fe/`
  and its digest verified. The extracted source is root-accessible only.
  Invocation of the existing development bootstrap with `--update` was
  attempted and safely stopped at the installed ownership guard. Do not run any
  camera install or activation command during this operation.
- The core transaction atomically exchanges only the Helper Script-owned
  installation tree. It preserves approved reference/inventory bytes, private
  history, registered Fluidd/Mainsail packages and ownership records, and
  existing recovery v14. It publishes the versioned independent recovery v15
  bundle without overwriting v14. Registered active Helper Script-owned
  frontend services may be stopped briefly by the existing updater and are
  automatically restarted and health-checked; no native Creality service is
  stopped or restarted.
- Before reporting success, verify core `0.3.9-dev`, complete ownership and
  source hashes, byte-identical approved reference/inventory, unchanged
  recovery v14, valid recovery v15, native stock integrity, native Moonraker
  and Klipper health, and Fluidd 4408/Mainsail 4409 health. On transaction
  failure, require automatic rollback and independent recovery verification.
  No reboot, movement, heating, homing, calibration, printing, CFS actuation,
  native file/configuration/service change, or camera activation is included.

## 0.3.9-dev update result and corrected blocker — 4 December 2026

The owner-authorized exact bytecode disposition was completed. The unregistered
bytecode was copied to root-only review storage with its recorded SHA-256, and
only the original extra file was removed. The approved package archive remained
at the verified SHA-256 and its extracted source permissions were normalized
without changing archive contents.

The authorized 0.3.9-dev update then published core/recovery v15 and passed the
post-publication stock integrity check, but exited **FAIL** because Full Fluidd
did not return healthy. Read-only diagnosis established that recovery v15's
embedded browser bridge differs from the v14 bridge used to create the active
Fluidd registry digest. The exact feature-owned bridge still matches the
registered tree; v15's regenerated tree does not. On failed recovery, the
rollback helper also required a temporary `/tmp` source that no longer existed,
so the updater could not verify rollback. The current core remains 0.3.9-dev;
this is not a successful or rolled-back core update.

Independent v15 `--verify` passed after the failed update, and the approved
native integrity scan passed. Native Moonraker 7125 and Mainsail 4409 health
responded successfully. Native Fluidd content is present on the 4408 path, but
the Full Fluidd supervisor is absent; Full Fluidd must be treated as **not
operational**. No printer reboot, movement, heating, homing, calibration,
printing, CFS actuation, native service/configuration change, camera installation
or Moonraker webcam mutation occurred.

Confirmed offline corrections are present in the working tree:

- Activation uses the exact registry-verified `features/fluidd/server.py`
  bridge associated with the registered tree digest.
- Native-route recovery validates the temporary public source only when an
  exact Full Fluidd target mount exists.
- Two focused regression tests cover bridge preservation and recovery with a
  missing temporary source.

`test_stock_first_mounts` passed 16 tests (1 pre-existing skip) and
`FluiddPackageBindingTests` passed 4 tests on both Python 3.15.2 and 3.9.25.
These are offline results only. The recovery-v16 migration regression also
passed on both versions. The full feature-service test file was attempted from
`/mnt/c`; POSIX permission-sensitive fixtures failed because the Windows-mounted
worktree does not expose the expected Linux metadata. The new bridge test also
initially had an assertion missing the destination argument; the test was
corrected and its class passed. That broad attempt is not counted as a pass.
The printer has not received these source corrections.

**Option 05 remains blocked.** A corrected core `0.3.10-dev` package with
recovery v16 must contain these fixes, pass focused regression and ownership
checks, and receive separate owner approval before another target update. Do
not install go2rtc or alter Moonraker webcam
records while Full Fluidd is unhealthy. A separate interactive bootstrap
process from the staged `mainsail-fix-v1` source was observed on another TTY,
reading approved reference files and without holding the transaction lock. It
was not given approval input. An interrupt signal did not stop it; its exact
prompt/scan state remains unknown. Resolve its state before another printer
mutation. Retain the unrelated untracked worktree path.

## Prepared corrected core package — awaiting separate owner approval

- Local development commit: `11927149d0131cdb489807bb2957a7053e8f04b9`
  (`development/stock-first`). It has not been pushed; public GitHub work is
  assigned elsewhere.
- Tracked-source archive: `stock-first-helper-0.3.10-dev-1192714.tar`;
  SHA-256 `600a28efef70039999f7f284a7b15d9b1a514b5906ae3572b136af812b06c2d8`.
  It contains only the committed source tree and declares core 0.3.10-dev with
  recovery store v16.
- The package adds the exact registered Fluidd-bridge fix, missing-temporary-
  source recovery fix, and v16 migration coverage preserving the approved
  reference plus distinct v14/v15 recovery bundles. Focused affected tests pass
  on Python 3.15.2 and 3.9.25.
- Another target update is a new transaction and is **not authorized** by the
  previous 0.3.9-dev approval. It would only migrate the independently owned
  Helper Script core/recovery, preserving reference/history, Fluidd/Mainsail
  files and native Creality services; it includes no camera install, native
  service restart, reboot, movement, heating, homing, calibration, printing or
  CFS actuation. It will stop/restart only registered Helper Script Fluidd and
  Mainsail services and then require stock/recovery/4408/4409/7125 checks.
- The separate process `mainsail-fix-v1` is still scanning the reference on an
  inaccessible SSH TTY and has no transaction lock. Do not stage or run the new
  package on the target until that process ends or its owner-approved scope is
  established.

### Checkpoint correction — 4 December 2026

A read-only SSH query using the existing enrolled key confirmed that the exact
`mainsail-fix-v1` bootstrap process (PID 5547) has exited. The process blocker
is resolved. The corrected 0.3.10-dev/recovery-v16 package remains unapplied
and requires separate owner authorization before a new target update.

## Current corrective checkpoint — 4 December 2026

The owner has since authorized all work necessary to finish the task; the
earlier request for separate approval of the corrected package is superseded.
The second update failure has a confirmed root cause: legacy Fluidd route
metadata was hashed with the core recovery bridge while route activation used
the exact registered feature bridge. The 0.3.11-dev/recovery-v17 source now
uses the registry-verified feature bridge for both steps. Four focused tests
pass on CPython 3.15.2 and 3.9.25.

After the failed 0.3.10-dev attempt, independent recovery v15 and retained
recovery v16 both completed --verify successfully, including approved native
stock integrity. The installed core remains 0.3.9-dev. The owned Fluidd
supervisor was stopped to contain its crash loop; its registry entry and
registered boot links remain. Native Moonraker 7125 and Mainsail 4409 were
responsive, while HTTP 200 on 4408 alone does not establish Full Fluidd health.
No native service/configuration or printer hardware was operated.

Next: locally commit and package the focused v0.3.11-dev/recovery-v17 fix,
verify the package digest and staged contents, then perform the already
authorized bounded core update without reboot or hardware commands. Require
the updater to recover the registered Fluidd service and verify core,
ownership, baseline, reference, history, independent recovery, native stock,
Moonraker 7125, Fluidd 4408, and Mainsail 4409 before resuming the separately
authorized Option 05 camera installation. Do not manually enable Fluidd or
activate the camera outside the transaction.

## 0.3.11-dev update failure and follow-up diagnostics — 4 December 2026

The corrected 0.3.11-dev/recovery-v17 package was transferred over the verified
SSH channel and checked against local archive SHA-256
cff347c0ca422dab15965366c69d1306b96a7a5b3bbaedda56a87a4ff4d27e46. Its package
directories/files were normalized only in the private staging tree to remove
group/other write bits; the updater then passed package checks, preflight live
stock checks, staged stock checks, and retained-recovery verification. The
update failed during publication/service recovery with
MountError("A bind path component is unavailable"). The target core rolled
back to 0.3.9-dev, no core-update journal remains, and independent recovery v17
--verify passed, including approved stock integrity.

Full Fluidd again entered a procd crash loop; its init resource was reverified
against the ownership registry and stopped. The registry still records Fluidd
active and boot resources intact. Native Moonraker 7125 and Mainsail 4409
remained separate; no native service/configuration or hardware was operated.
Old procd messages saying the staged tree digest differs were emitted after
rollback by the restored 0.3.9 implementation. They do not prove that the
0.3.11 activation failed for the same digest cause. The actual missing bind
path component cannot be reconstructed: the rollback removed the transient
paths, and the 0.3.11 diagnostic omitted the component name.

A minimal diagnostic correction now includes the exact missing component in
MountError while preserving fail-closed behavior, with a POSIX regression test.
Core source advances to 0.3.12-dev and recovery v18 because the mount helper is
retained recovery support. Focused offline mount and recovery-migration tests
pass on Linux CPython 3.9.25 and 3.15.2 (17/17 mount tests plus the targeted
migration test on each). These tests do not resolve target route recovery.

Next: package/verify 0.3.12-dev and repeat the already-authorized core update
only after preserving the current stopped-service safety state. The updated
diagnostic must reveal the missing path if it recurs. Keep camera activation
blocked until Full Fluidd automatically recovers, the route is verified, and
core/recovery/reference/history/native checks pass. No reboot, motion, heating,
homing, calibration, printing, CFS actuation, or native service/config changes.

## Current Option 05 status — native authorization gate (4 December 2026)

The core/Fluidd recovery issue is resolved and verified. Core 0.3.12-dev with
recovery v18 is installed; independent verification and approved stock
integrity passed. Full Fluidd 1.38.1 is active on 4408 and Full Mainsail 2.19.0
on 4409. Both actual browser dashboards display live temperatures after a
Mainsail Retry control was used once following the core update. Automatic
reconnect after update/restart remains unverified.

The camera installation preflight is **BLOCKED** because local native Moonraker
`/access/info` reports `trusted=false`. The native webcam list is valid and
empty, the printer reports standby/ready and the native box object is connected.
Ports 4410, 1984, and 8555 have no observed listeners. No camera files, service,
webcam row, or native configuration were modified. The new read-only
preflight guard rejects this state before camera file publication; its focused
Windows Python 3.15.2 regressions pass (16 registry tests, 2 lifecycle-ordering
unit tests). WSL was not available for a Linux rerun.

Do not broaden native trusted clients. Resume Option 05 only after implementing
and verifying a secure native-authenticated webcam-registration flow, or after
the project owner explicitly approves a narrowly scoped native change with its
exact path, diff, risk, metadata preservation, transaction, verification, and
rollback. The Home-Z/motion safety hold remains; no motion, heat, calibration,
printing, CFS actuation, reboot, or native service/configuration change is
allowed.

## Latest authorization correction — 4 December 2026

The prior `/access/info trusted=false` blocker was a misread: installed Creality
Moonraker omits that field. A read-only request to local `/access/user` returned
the native trusted-system identity. Reuse this native authorization path; do
not retrieve API keys, JWTs, or browser-session credentials, and do not change
trusted-client configuration. The registry helper now validates the native
identity and keeps its preflight before owned file publication.

The correction is in core 0.3.13-dev and recovery-v19 source because the helper
is included in independent recovery. Focused Windows Python 3.15.2 tests passed
(16 registry, 2 lifecycle ordering); Linux recovery migration will be exercised
by GitHub Actions. Core 0.3.12-dev/recovery-v18 remains installed; no target
camera file, service, webcam row, or native configuration was changed. Exact
new-package authorization remains pending after CI and package verification.

## Menu integration and latest read-only target check — 5 December 2026

The 0.3.13-dev/recovery-v19 source passed GitHub Actions run `47442740354` on
both Python versions. Read-only root SSH reconfirmed target core `0.3.12-dev`,
the Fluidd and Mainsail owned service scripts reporting `running`, local native
Moonraker `/access/user` trusted identity, an empty webcam list, and Klipper
`ready`. No printer mutation occurred.

Source review found that the camera lifecycle had no production menu dispatcher.
The current focused correction adds Option 05 install, activation, update/repair,
disable, remove, health, and status refresh paths while delegating mutations to
the existing transactional `CameraLifecycle`. The package version is now
`0.3.14-dev` with recovery-v19. Commit `702215508dc501aa8580073c68cbab9312b8e72c`
is pushed; GitHub Actions run `47445374087` passed both Python jobs. The exact
24-source archive is 675,840 bytes with SHA-256
`79bf84af62b8296e6b242dd028b5b77814c9eee29466b4c90078856283e989e1`; it has no
unsafe members. The official
go2rtc v1.9.15 ARM binary was downloaded from the official GitHub release to
private Windows temp storage and matched the recorded SHA-256
`cbffe4075a004e2015fd9d7e324800ab7968b52f49e9ce803361879d5e246028` (5,092,480
bytes). Its ELF header is 32-bit, little-endian, `e_machine=40` (ARM); no
`PT_INTERP` segment is present. This verifies artifact identity and static ELF
layout only, not execution on the printer. Neither package nor binary has been
transferred to the target. Exact package-specific approval is pending before
the core update. No native file or service changes are proposed.
