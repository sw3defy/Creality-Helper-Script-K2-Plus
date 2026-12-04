# MASTER ASSIGNMENT — Frontend Acceptance and Option 05 Camera Support

> **Current corrective-action checkpoint — 4 December 2026:** this status
> supersedes the older live checkpoints below where they conflict. The target
> remains on core 0.3.9-dev/recovery v17; Full Fluidd ownership is active, but
> its Helper Script service is stopped after a failed route recovery. Mainsail
> and native Moonraker were responsive at the last read-only checkpoint. The
> unregistered `.pyc` artifact is already absent. Core 0.3.12-dev/recovery v18
> has not been installed. Read-only inspection confirmed the registered
> temporary Full Fluidd source path `/tmp/stock-first-fluidd-<registered package digest>` is absent, while the native Fluidd root exists and no Fluidd route mounts remain. The installed recovery-v17 helper validates that absent source before mount-state inspection, causing update pre-stop and rollback failure. The local update now uses validated incoming route recovery for pre-stop. Focused route and add-on rollback tests pass, with 102 bootstrap tests and 17 Mainsail lifecycle tests. The correction is not yet installed; exact package approval and physical health verification remain. Do not start Option 05 until core and both frontends are healthy. Motion/Home-Z hold remains active.

> **Live checkpoint update — 4 December 2026:** the camera operation itself
> was authorized and read-only preflight completed. The target is core
> 0.3.8-dev/recovery v14; both pass the approved stock check, but lack the
> camera cross-store journal recovery now required by the implementation.
> The owner approved core 0.3.9-dev/recovery v15, but the update safely stopped
> before mutation on an unregistered stale `bin/stock-first-bootstrap.pyc`.
> Camera installation is blocked until the artifact receives a verified
> disposition and recovery v15 is installed and verified. See the manifest and
> agent handover for the complete current state. The motion safety hold remains.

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
