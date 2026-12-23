# Final physical acceptance — 0.3.108-dev

Core 0.3.108-dev / Recovery v99 is installed. This continuation reused the
[previous register](v108-native-integration-acceptance.md) and prior scoped passes.
No uninstall, fresh install, calibration, print or CFS operation was repeated.

## Current observations

- The guarded direct Git core update took 15.087 s through the ready menu.
  Native scoped checks passed. No pending direct-update or feature transaction
  was found at the final check.
- Input Shapers 2.2.1 and Advanced Macros 1.1.1 were selected in 8.123 s and
  7.589 s respectively. The three approved native registrations were written
  with private backups and ownership records. Registration took 1.993 s
  for calibration, 1.923 s for resonance and 2.524 s for mesh comparison.
  The terminal displayed phase progress and percentages.
- The live native state showed Klipper ready, print complete, idle timeout
  ready, no pause or probe activity, and unknown CFS mechanical activity.
  The recovery gate therefore did not pass. No Klipper reload was issued.
  The new macros were absent from the live object list and remain pending
  reload and frontend verification. No calibration or motion was initiated.
- Camera Support 1.9.15 used the approved nginx route and owned Moonraker
  webcam registration. Scoped native checks passed. Both full frontends
  displayed decoded live video and valid snapshots through the normal
  addresses. Native authentication was retained. Complete installation
  took 273.224 s, exceeding the 15 s feature limit. Existing trace phases
  include 46.568 s enable and 17.388 s readiness across 151 checks. These
  measurements overlap and are not additive. The full route checker was
  not separately timed.
- Timelapse installation and activation took 56.326 s, exceeding 15 s.
  This interval excludes the preceding Git selection. Installation was
  4.531 s and activation 47.364 s; the 13.418 s service readiness interval
  overlaps. The live status reported automatic capture and rendering
  enabled, and both frontend Timelapse panels were reachable. Recording
  and export await a normal authorized print.
- Independent HelixScreen desktop 1.1.4 launched in an isolated desktop
  environment and displayed live printer status. No native touchscreen or
  AI integration was changed. Full native touchscreen parity remains
  unverified. The isolated desktop processes were stopped afterward.
- Scoped native protection passed after the approved changes. This is not
  a comprehensive stock audit or proof of native behavioral parity in every
  state. The Home-Z hold remains in force. No native selective restore,
  account pairing, backup upload, physical calibration, homing, heating or
  CFS actuation was performed.

## Acceptance register

| Option | Status | Evidence and remaining work |
|---|---|---|
| 01 Stock Reference & Recovery | PASS | Reused prior scoped reference and recovery evidence. |
| 02 Stock Moonraker | PASS | Reused prior stock assessment; no restoration. |
| 03 Full Fluidd | PASS | Reused prior managed installation and listener evidence. |
| 04 Full Mainsail | PASS | Reused prior managed installation and listener evidence. |
| 05 Camera Support | PASS | Scoped live video and JPEG snapshots in both frontends; installation exceeded 15 s. Full state-by-state native parity remains unverified. |
| 06 A Better Input Calibration | PENDING PHYSICAL ACCEPTANCE | 2.2.1 registered; reload blocked by unknown CFS inactivity. Live macro availability and separately authorized calibration remain pending. |
| 07 Advanced Klipper Macros | PENDING PHYSICAL ACCEPTANCE | Both blocks registered; live availability and use await a safely authorized reload. |
| 08 Timelapse | PENDING PHYSICAL ACCEPTANCE | Active, automatic capture/render enabled and panels reachable. Recording and export await a normal authorized print. Installation exceeded 15 s. |
| 09 HelixScreen | PASS | Independent desktop launch and read-only live status only. Native touchscreen integration and parity remain unverified. |
| 10 Entware | PASS | Reused private dependency evidence. |
| 11 OctoEverywhere | PENDING OWNER ACTION | Account authorization and pairing required. |
| 12 Mobileraker | PENDING OWNER ACTION | Account authorization, pairing and notifications required. |
| 13 GitHub Configuration Backup | PENDING OWNER ACTION | Owner-owned private repository, credentials and upload authorization required. |
| 14 Configuration Backup | PASS | Reused verified private archive. |
| 15 Selective Configuration Restore | PENDING OWNER ACTION | Prior comparison made no native write. No approved changed native target exists; exact supported restore proposal and separate approval required. |
| 16 Klipper Log | PASS | Reused prior bounded read-only check. |
| 17 Moonraker Log | PASS | Reused prior bounded read-only check. |
| 18 Installed Features | PASS | Reused prior registry display. |
| 19 Check Add-on Updates | PASS | Reused prior scoped Git release resolution. |
| 20 Audit Moonraker Configuration | PASS | Reused prior read-only topology check. |
| 21 Firmware Inspector | PASS | Reused prior native identity observation. |
| 22 Stock Mode | PENDING PHYSICAL ACCEPTANCE | Reliable CFS mechanical inactivity remains unavailable; no bypass. |
| 23 Complete Uninstall | PENDING PHYSICAL ACCEPTANCE | Final removal deferred until remaining features finish. Prior v106 removal evidence retained. |

## Next gates

Establish a supported native CFS inactivity signal before any gated reload or
Stock Mode operation. Recheck live safety immediately before any authorized
reload. Verify macro availability in both frontends afterward. Obtain the
separate account, private repository and exact native restore approvals when
applicable. Complete uninstall only after the remaining acceptance steps.
Keep public installation disabled. HFR remains 2/3 because this assignment is
incomplete.
