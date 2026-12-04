# Option 05 Camera Support — offline operation manifest

**Status:** partial offline lifecycle integration; Option 05 remains locked. No target operation is authorized by this document.
**Branch baseline:** `development/stock-first` at checkpoint `eea17c61758491e3a79953e8065b1c62da0faeaa`; pre-existing dirty changes listed in `agent-handover.md` are preserved.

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
  This is partial offline integration, not an accepted or target-installable
  feature. Durable recovery across interruption between Moonraker's database
  and the Helper Script ownership registry remains unverified. Keep Option 05
  unavailable.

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
5. Disable: stop the owned service, set only its exact webcam row disabled, and keep installed files disabled. Enable: ensure that row is disabled, start and health-check the owned service, then enable it. Update: quiesce only the owned camera service, publish the verified package, preserve/verify the webcam UID, then restart. Remove: stop, delete the exact row, then remove only registered owned files/resources after post-checks. Complete Uninstall uses independent recovery and removes only positively owned camera assets and the exact row.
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

No printer connection, file transfer, service start/stop, database write, installation, camera activation, reboot, native file/config/service change, movement, homing, heat, CFS action, print, or live upload. The current unresolved motion incident continues to suspend all hardware-affecting actions.

## Current offline verification checkpoint (4 December 2026)

- Focused Windows Python 3.15.2 regressions: 35 tests, 2 platform-specific skips; Ubuntu WSL Python 3.9.25 regressions: 193 tests, 3 skips in a root-owned ext4 scratch checkout. BusyBox `ash -n` and `node --check` passed. No target operation was performed.
ode --check passed. No target operation was performed.
- Camera gateway settings identity, exact webcam registration, install/activation ordering, and the Windows synthetic HTTP error-body fixture received focused fixes and tests.
- **Production blocker:** no durable journal currently reconciles Moonraker's webcam database and the Helper Script ownership registry across every interruption boundary. Target ARMv7 runtime, native API behavior, actual browser streaming/snapshot/reconnect, resource consumption and separate bounded installation approval also remain outstanding.
- Camera viewer snapshot_url is empty; canvas JPEG download is only an offline browser-source feature and does not provide the official frontend's configured webcam snapshot action.
