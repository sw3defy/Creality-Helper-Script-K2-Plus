# MASTER ASSIGNMENT — Frontend Acceptance and Option 05 Camera Support

> **Historical checkpoint note — 4 December 2026:** the older live-state
> paragraphs later in this file are historical. The latest status is in the
> final section, “Latest live checkpoint — core recovery and frontend health.”
> Core 0.3.12-dev/recovery-v18 is now installed and independently verified;
> both Full Fluidd and Full Mainsail are active. The previous camera preflight
> misread a missing `/access/info.trusted` field as denial; local `/access/user`
> returned the native trusted-system identity. The corrected helper is pending
> commit, CI, and package-specific update approval. The Home-Z/motion hold
> remains active.

**Date:** 4 December 2026
**Branch:** `development/stock-first`

## 1. Working principles

STOCK FIRST. NATIVE FIRST. ADD-ONS SECOND. ALWAYS REVERSIBLE.

## Live checkpoint — 4 December 2026

The exact owner-approved bytecode quarantine was completed, and core 0.3.9-dev
with recovery v15 was published. The updater then failed because active Full
Fluidd did not recover. Recovery v15 changed the embedded authentication bridge
used to build the route while the installed registry still pins the v14 tree
digest. Its rollback also failed when it required an absent temporary public
source despite no Full Fluidd mount being present. Independent recovery v15
verification and stock integrity passed; native Moonraker and Mainsail remain
available. Full Fluidd is currently absent as an active service, although
native Fluidd content answers on 4408. Camera installation has not occurred.

Offline corrections now bind route generation to the registry-verified
feature-owned Fluidd server and allow native-route recovery when the temporary
source is absent. Focused mount and Fluidd binding tests pass on Python 3.15.2
and 3.9.25. These changes are not installed on the target. Corrected core
`0.3.10-dev`/recovery v16 package preparation and separate owner approval are
required before another target update. A
separate staged Mainsail bootstrap remains active during a stock scan; do not
start another printer mutation until its state is resolved.

## Offline transaction checkpoint — 4 December 2026

The cross-store transaction gap is now implemented and covered by focused
offline interruption fixtures: every exact Moonraker webcam API change and
ownership-registry publication is journaled; normal startup/bootstrap fails
closed with a pending journal; independent recovery verifies the approved
reference/history and reconciles only the exact owned record. The current
Python 3.15.2 focused set passes 16/16 with zero skips. Corrective push CI
passes the full 334-test suite on Python 3.15.2 and 3.9.25, zero skips. This
does not establish target ARMv7, native API authorization, actual streaming,
snapshot/reconnect or resource behavior.

Option 05 remains locked. The bounded installation/preflight and rollback
procedure is in `docs/camera-option05-operation-manifest.md`; wait for explicit
owner authorization before printer contact or mutation. Retain the unresolved
motion hold and do not move, home, heat, calibrate, print, actuate CFS, restart
native services, or reboot. HFR cadence remains 0/3 after HFR-002.

## Offline transaction checkpoint — 4 December 2026

The cross-store transaction gap is now implemented and covered by focused
offline interruption fixtures: every exact Moonraker webcam API change and
ownership-registry publication is journaled; normal startup/bootstrap fails
closed with a pending journal; independent recovery verifies the approved
reference/history and reconciles only the exact owned record. The current
Python 3.15.2 focused set passes 16/16 with zero skips. Corrective push CI
passes the full 334-test suite on Python 3.15.2 and 3.9.25, zero skips. This
does not establish target ARMv7, native API authorization, actual streaming,
snapshot/reconnect or resource behavior.

Option 05 remains locked. The bounded installation/preflight and rollback
procedure is in `docs/camera-option05-operation-manifest.md`; wait for explicit
owner authorization before printer contact or mutation. Retain the unresolved
motion hold and do not move, home, heat, calibrate, print, actuate CFS, restart
native services, or reboot. HFR cadence remains 0/3 after HFR-002.

Continue autonomously through this entire assignment. Do not stop after each completed task to request permission to continue.

Prioritize actual installation, practical functionality and real-world verification over extensive synthetic testing. Perform focused regression tests when correcting defects and maintain passing GitHub Actions.

Stop only when genuine owner interaction, additional authorization or an unresolved safety-critical blocker is required.

## 2. Accept the completed milestones

Reuse the existing verified results:

- Core 0.3.8-dev installed.
- Recovery v13 installed.
- Full Fluidd operational on port 4408.
- Official Full Mainsail v2.19.0 installed on port 4409.
- Native Moonraker operational on port 7125.
- Mainsail HTTP and WebSocket proxy correction committed as `d22d201`.
- Regression fixture corrections committed as `eea17c61758491e3a79953e8065b1c62da0faeaa`.
- GitHub Actions run 47309036951 passed.
- Actual Mainsail browser dashboard verified.
- Native printer objects, temperatures, files and macros accessible.

Do not unnecessarily repeat completed tests.

## 3. Complete frontend acceptance

Use the separate Codex browser environment to verify actual functionality in both Full Fluidd and Full Mainsail.

Do not interact with the owner's desktop browser.

Verify:

- Initial connection and automatic reconnection.
- Native Moonraker authentication.
- HTTP API and WebSocket communication.
- Printer status and live temperature information.
- Native macro visibility and parameter presentation.
- G-code file listing.
- File metadata and thumbnails.
- Print history.
- Console display without executing hardware-control commands.
- Frontend navigation.
- Browser refresh behavior.
- Frontend settings persistence.
- Error handling.
- Simultaneous Fluidd and Mainsail operation.
- Passive coexistence with Creality Print.
- Preservation of native Creality touchscreen and CFS services.

Inspect hardware-control interface compatibility without activating hardware.

Identify and correct actual defects rather than simply documenting them.

## 4. File upload functionality

Investigate and verify the complete file upload workflow in both frontends.

Before performing a live upload, inspect the native Moonraker upload behavior, including automatic print initiation, metadata processing and queue handling.

Prepare a uniquely named, harmless test file that cannot initiate heating, motion or printing.

Do not perform a live upload until the owner has explicitly authorized this bounded operation. Continue other independent tasks while awaiting authorization.

Once authorized:

- Verify upload without automatic printing.
- Verify metadata processing.
- Verify file listing and visibility across both frontends.
- Verify thumbnail processing using an appropriate safe test fixture.
- Verify that native Creality file handling remains unaffected.
- Remove only the uniquely identified test files created during verification.

Never delete existing user files.

## 5. Correct menu and registry status

Investigate the previously observed stale AVAILABLE status after Mainsail installation.

Ensure the menu accurately distinguishes:

- Available.
- Installed.
- Active.
- Disabled.
- Update available.
- Repair required.
- Unsupported.
- Blocked.

The displayed state must reflect verified installation ownership, registered resources and actual service status.

Do not report an add-on as operational merely because its frontend returns HTTP 200.

Correct the underlying state reconciliation rather than introducing cosmetic workarounds.

## 6. Frontend lifecycle review

Verify that both frontend implementations support the intended lifecycle:

- Installation.
- Update.
- Repair.
- Enable.
- Disable.
- Removal.
- Recovery.
- Rollback.

Reuse previously accepted lifecycle evidence.

Only repeat physical lifecycle operations when justified by implementation changes and covered by the owner's authorization.

Ensure Full Fluidd removal restores native Fluidd on its original port 4408.

Ensure Full Mainsail removal affects only its independently owned resources.

Never modify native nginx configuration or replace native Moonraker.

Reboot persistence must remain explicitly unverified until separately authorized.

## 7. Begin Option 05 — Camera Support

Once the remaining non-camera frontend defects are resolved, proceed directly to Camera Support.

Do not assume the previous go2rtc implementation is automatically the best permanent solution.

Investigate the current Creality native camera architecture and compare available solutions.

At minimum, evaluate:

- Native Creality camera services.
- go2rtc.
- r2rtc.
- Native WebRTC integration.
- Other maintained, technically relevant camera solutions discovered during research.

Review upstream source code, releases, issues, documentation, licensing and known Creality compatibility problems.

## 8. Review community contributions

Read the complete discussion in:

https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/issues/3

Pay particular attention to:

**bbraeu**

https://github.com/bbraeu/Creality-Helper-Script-K2

https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/issues/3#issuecomment-7336139892

**tofuliang**

https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/issues/3#issuecomment-7372685670

Review the actual repositories, commits and implementations rather than relying solely on their comments.

Investigate tofuliang's reported r2rtc v0.1.0 camera implementation, including commits `378f9af` and `2ad3600` in the relevant fork.

Review:

- Camera architecture.
- Protocol handling.
- ARMv7 compatibility.
- OpenWrt compatibility.
- Binary dependencies.
- Resource consumption.
- Stream latency.
- Multiple simultaneous viewers.
- Authentication.
- Native camera coexistence.
- Installation and removal.
- Legacy go2rtc cleanup.
- Recovery and rollback.
- Release integrity and checksums.
- Licensing and redistribution requirements.

Give appropriate attribution to community contributors.

Do not merge entire forks or reintroduce automatic stock configuration modifications.


## 9. Select the best camera architecture

Compare the existing camera implementation against the researched alternatives.

The selection must be based on technical evidence, not simply familiarity with an existing solution.

Prioritize:

1. Native camera functionality preservation.
2. Reliable video streaming.
3. Independent simultaneous Fluidd and Mainsail camera access.
4. Low CPU and memory consumption.
5. Low latency.
6. Reliable reconnection.
7. Minimal additional services.
8. Security and authentication.
9. Maintainability.
10. Complete reversibility.

Investigate whether the previously identified Creality WebRTC RTP payload-type mismatch remains relevant to the installed firmware.

Preserve previously working camera fixes until a replacement has demonstrated equivalent or better functionality.

## 10. Implement Option 05

Implement the selected camera architecture as an independently managed optional feature.

Camera Support must remain separate from Options 03 and 04.

Requirements:

- Model and firmware compatibility checks.
- Verified release sources.
- Pinned versions and checksums.
- Resource ownership tracking.
- Transactional installation.
- Automatic rollback on failure.
- Accurate menu status.
- Independent enable and disable operations.
- Safe removal.
- Recovery integration.
- No unnecessary native configuration changes.
- No dependency on an open Fluidd browser to make Mainsail video work.
- No dependency on an open Mainsail browser to make Fluidd video work.

Prepare the implementation for physical installation and obtain bounded owner authorization if the existing authorization does not cover Option 05.

## 11. Practical camera acceptance

After authorized installation, use the separate Codex browser to verify:

- Live camera image in Fluidd.
- Live camera image in Mainsail.
- Simultaneous video in both frontends.
- Native Creality camera availability.
- Browser refresh.
- Reconnection after closing and reopening a frontend.
- Multiple browser sessions.
- Sustained streaming.
- CPU and memory consumption.
- Service stability.
- Correct camera configuration.
- Absence of black screens.
- Absence of stale or frozen streams.
- Correct menu and registry status.

Verify that disabling or removing Option 05 does not break either frontend or the native camera.

Do not activate printing or timelapse capture requiring physical printer operation.

## 12. Future K2 series compatibility research

During the community source review, record relevant findings for future support of:

- K2 Base.
- K2 Pro.
- K2 Plus.

Investigate:

- Runtime model detection.
- Native hardware identifiers.
- Firmware and board revisions.
- Model-specific stock reference directories.
- Native build-volume detection.
- Compatibility registry requirements.
- KAMP-K2.
- Model-specific camera implementations.

Compare bbraeu's configuration-based detection with tofuliang's `get_sn_mac.sh model` approach.

Do not assume that hardware identifiers alone establish compatibility.

The longer-term objective is one Helper Script supporting multiple K2 models through verified model-specific compatibility profiles.

Do not enable official K2 Base or K2 Pro support during this assignment. Separate physical acceptance is mandatory.

Record findings for later implementation without delaying current K2 Plus development.

## 13. Testing requirements

Do not return to extensive repetitive synthetic testing.

Use:

- Actual browser verification.
- Actual installed service verification.
- Focused tests for corrected defects.
- Relevant integration tests.
- Existing GitHub Actions regression coverage.

Clearly distinguish:

- Offline test results.
- Physical installation results.
- Browser functionality results.
- Unverified behavior.
- Blocked hardware acceptance.

Never declare an entire feature fully accepted based solely on installation success, HTTP 200 or synthetic tests.

## 14. GitHub responsibilities

Commit and push verified implementation changes to `development/stock-first`.

Preserve unrelated uncommitted work.

Use meaningful commit messages and record:

- Root cause.
- Implementation correction.
- Test evidence.
- Physical verification.
- Remaining limitations.
- Community attribution.
- Relevant upstream references.

ChatGPT is responsible for:

- Public README.
- GitHub Wiki.
- Web Wiki.
- Public changelogs.
- GitHub Discussions and community communication.
- Documentation deployment.
- GitHub Actions infrastructure troubleshooting.

Codex remains responsible for implementation, technical investigation, installation and practical testing.

Do not duplicate ChatGPT's public documentation work.

Do not merge unfinished executable code into main or re-enable the public installer.

## 15. Mandatory safety boundaries

The previous Home-Z abnormal motion incident remains unresolved.

Without separate explicit owner authorization, do not perform:

- Homing.
- Motor movement.
- Heating.
- Calibration.
- Printing.
- Reboot.
- Firmware modification.
- Motor configuration modification.
- Hardware-control macro execution.
- Physical CFS operation.
- Live G-code uploads.

Never bypass native safety protections.

Do not modify native nginx, native Moonraker, native Klipper, motor configuration or stock motion macros to accommodate an optional frontend or camera feature.

If an operation requires authorization, isolate that operation and continue other independent work.

## 16. Continue development

Complete all authorized work in this assignment.

After Option 05 has passed its available practical acceptance checks, continue with the remaining Helper Script options in numerical order, following the same Stock First principles and authorization boundaries.

Do not stop merely because an individual milestone has been completed.

Report genuine blockers clearly, including the exact owner action required.

The objective is a fully functional, reliable and reversible Helper Script that improves the Creality K2 Plus without compromising its native functionality.

**END OF MASTER ASSIGNMENT — ALL 16 SECTIONS COMPLETE.**

Confirm that sections 1–16 are now available in full. Preserve the complete assignment in the local project task records to prevent context loss. Continue executing the assignment immediately without requesting further general confirmation.

STOCK FIRST. NATIVE FIRST. ADD-ONS SECOND. ALWAYS REVERSIBLE.

## Latest live checkpoint — core recovery and frontend health (4 December 2026)

The exact owner-approved core `0.3.12-dev` / recovery-v18 package from commit
`342888fb8837234cade55cc6798d0653b3cc0f81` was installed transactionally
(archive SHA-256
`310A997B2617A785EFECE3058AA1C125376C07CDA3657973366A6BBAEB2580ED`). The
update reported preservation of the approved stock reference. Independent
recovery-v18 verification and approved stock integrity passed. The installed
state reports Full Fluidd 1.38.1 active on 4408, Full Mainsail 2.19.0 active on
4409, native Moonraker on 7125, and exactly one Fluidd supervisor. The
registered Full Fluidd route/mount is active; camera is not installed.

Read-only HTTP, WebSocket and API checks passed for the frontends and native
Moonraker; Klipper reported ready. In the separate Codex browser, both actual
dashboards showed live temperatures. Mainsail required its Retry control once
after the update, so automatic reconnect after service restart remains
unverified. No hardware controls or native changes were made.

Next: continue the existing Option 05 assignment with only its remaining
read-only installation gates. If any safety/activity, identity, port,
ownership, native camera/API, or transaction-recovery predicate is unknown or
fails, do not install. Otherwise continue the already-authorized bounded
camera installation and passive viewing checks. Keep the Home-Z/motion hold:
no movement, homing, heating, calibration, printing, CFS actuation, reboot, or
native service/configuration change. Preserve unrelated untracked `/` and
all pre-existing staging/recovery artifacts.

### Option 05 authorization handoff — 4 December 2026

The owner-approved 0.3.12-dev/recovery-v18 update and independent stock/recovery
verification passed. Both official frontends are live; Mainsail needed one
Retry action after the update. Current API state: print standby, Klipper ready,
native box connected, webcam registry empty, candidate camera ports free. The
native Moonraker loopback `/access/info` returned `trusted=false`; no camera
mutation was attempted. The just-added camera install preflight rejects this
before file publication. Focused Windows Python 3.15.2 results: 16 registry
and 2 lifecycle-ordering tests passed. WSL was unavailable; whole lifecycle
suite under Windows had POSIX-only failures and is not reported as passing.

Worktree contains the 2 source files, 2 test files, and 6 knowledge/manifest/
handover files listed in the latest checkpoint above; branch remains at base
`342888f` with these changes uncommitted and unpushed. Preserve the unrelated
`/` directory and all staging/recovery artifacts. No camera binary has been
transferred to the target, and no native config/service/database change has
occurred. Continue with a secure native-authenticated registration design;
installation remains blocked until its exact API authorization gate passes.

## Latest live correction — native camera authorization verified (4 December 2026)

The earlier `/access/info trusted=false` interpretation was wrong: Creality's
installed endpoint omits `trusted`. A read-only local `/access/user` request
returned the reserved native trusted identity. Existing Moonraker local
authorization is sufficient; no user credential, API key/JWT, browser-session
token, trust-range change, or native configuration modification is needed.

The registry helper now uses that native endpoint and retains a fail-closed
preflight before publishing camera files. Because this helper is included in
the independent recovery payload, source advances to core 0.3.13-dev/recovery
v19. Focused Windows Python 3.15.2 tests passed: camera registry 16/16 and
lifecycle ordering 2/2. The targeted recovery migration test did not run on
Windows (`fcntl` unavailable); WSL bash did not launch, so Linux Actions after
push is required.

The accepted core 0.3.12-dev/recovery-v18 remains installed on target, Full
Fluidd 4408 and Mainsail 4409 remain active, and native Moonraker remains on
7125. Automatic Mainsail reconnect after core update remains outstanding; no
extra core update was made for it. No camera file/service/webcam-row or native
config was changed. The verified go2rtc v1.9.15 binary is local only. Changed
worktree now additionally includes `scripts/stock-first-bootstrap.py` and
`tests/test_stock_first_bootstrap.py`; preserve all prior edits and untracked
`/`. Next: focused checks/diff review, commit and push for CI, then prepare the
exact 0.3.13-dev/recovery-v19 package and seek explicit package-update approval
before physical deployment. Do not modify native configuration or bypass the
Home-Z/motion hold.

## Latest live checkpoint — native webcam schema correction (5 December 2026)

Core 0.3.14-dev/recovery-v19 was installed and the approved reference remained
verified. The first Option 05 installation then exposed a target-specific API
mismatch: installed Creality Moonraker normalizes webcam records, stores them
by name, and does not expose a UID, enabled flag, or extra_data ownership marker.
The legacy v19 recovery logic could not reconcile its pending write and, when
retried, attempted to create an unsupported disabled record. The resulting
attempt-created row was checked against its pending root-only journal and
removed through native Moonraker's DELETE-by-name API; v19 then recreated it.

Current target state: core 0.3.14-dev, recovery v19, Fluidd/Mainsail services
available, camera feature disabled, one pending camera registry journal and
its exact transaction row, with no go2rtc process. Do not retry v19 recovery.
Corrected source for 0.3.15-dev/recovery-v20 uses only the native field set,
tracks the exact name/entry in the Helper Script registry, and removes the row
when disabled. Focused offline camera tests pass 17/17; Linux CI and physical
recovery/install/browser acceptance remain pending. The motion safety hold
remains active.

## Latest supervisor follow-up — actual frontend camera authorization (5 December 2026)

The direct Codex browser inspection found Fluidd v1.38.1 camera settings with
the owned iframe profile disabled and no snapshot URL or aspect ratio. Mainsail
v2.19.0's webcam edit preview loaded the owned iframe but showed “Waiting for
native authorization…”; no advancing media was visible. No UI setting was
changed and no snapshot download was attempted.

The owned frontend bridge only returns a camera credential when it captured a
bearer/API key from native WebSocket identify parameters. The target has a
trusted-client path, but this browser's identify payload was not captured. A
missing credential is the source-supported leading cause of the viewer wait;
iframe origin/frame-match rejection remains possible. Official upstream
Moonraker oneshot-token semantics are single-use, five-second, IP-bound, and
query-delivered; target 1.0.5 behavior was not directly exercised. That
conflicts with project rules barring credentials in URLs/logs and does not
authenticate the gateway's distinct loopback request. No secure correction
was justified without a native-supported handoff or separately approved
architecture change.

**Option 05 remains BLOCKED, not accepted.** No new camera transport, private
Vue hook, auth bypass, native modification, motion, heat, CFS operation,
reboot, or camera configuration change was made. HFR advances to 1/3 after
this completed bounded investigation. The next action is to publish this
verified blocker and await a compatible authorized design before attempting
further Option 05 changes.

## Latest source checkpoint — Fluidd 4408 camera route lifecycle (8 December 2026)

The active continuation integrates the exact Fluidd 4408 camera route into
Option 05 ownership, integrity, lifecycle, Revert to Stock, and independent
recovery. The source version is 0.3.22-dev and retained recovery support is
v24. New route receipts may be captured only after the installed stock checker
passes. The route helper journals the exact native nginx file change, runs
`nginx -t`, reloads nginx, and only removes its exact marked route. Independent
recovery resumes the journaled enable/disable intent; the camera procd launcher
waits until that journal clears.

Focused Linux WSL Python 3.14.4 root tests passed 67 cases with four Node-only
bridge skips (63 passed, 4 skipped). The set includes procd wait behavior,
independent route recovery, and v23-to-v24 recovery migration. A stale
synthetic client signature was fixed and the affected test set passed on
rerun. Initial full GitHub Actions run 48141714401 then ran 385 tests on both
Python 3.9.25 and 3.15.2 and exposed two fixture-only issues: the previous-core
migration test did not remove the newly bundled nginx helper, and the Mainsail
WebSocket fixture patched a global after the function default had captured
port 7125. Both fixtures are corrected; the two focused regressions passed on
Ubuntu WSL Python 3.14.4/root. Corrected GitHub Actions run 48143001613 passed
all 385 tests on Python 3.9.25 and all 385 on Python 3.15.2. The
printer, desktop, browser, native nginx, and Moonraker were not contacted.

Physical deployment remains pending the exact target nginx diff and separate
approval. The procedure in `docs/option05-physical-acceptance-procedure.md`
defines the preconditions, exact managed route block, backup receipt, nginx
validation/reload, camera checks, and rollback. Target nginx shape and parser,
live camera authorization/video/snapshots/reconnect/coexistence/resource use,
and the Fluidd profile persistence issue remain unverified. Keep the
OrcaSlicer/Mainsail upload HTTP 404 separate; do not proceed to Option 06.
