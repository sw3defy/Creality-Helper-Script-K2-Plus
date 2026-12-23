# Native startup activation review

The installed native startup path reads the registered configuration, but also
constructs the CFS wrapper. Mechanical safety during startup is not established.
A read-only native object query found Klipper ready, print complete, and all
three expected module/macro pairs absent. No reload, restart, calibration or
marker change occurred. Options 06 and 07 remain pending. The
[conditional post-start verification procedure](native-startup-activation.md)
does not authorize a restart or clear the Home-Z hold.

Timelapse recording and export remain for normal owner printing. Options 11–13
need private owner pairing or repository setup; Option 15 needs an exact
owner-selected supported change and approval. Stock Mode and final uninstall
follow outstanding acceptance. No physical mutation occurred in this review.

---

# Core 0.3.109-dev guarded update

One direct Git update selected `a99de1d24c894e9d22bd86df4a18206c5442149c`
from Core 0.3.108-dev / v99. The ready menu appeared after 32.963 s from
selection. The updater reported 31.975 s excluding confirmation waits. Both
exceed the 30 s limit. The live pre/post native checks passed, and the final
read-only check found Klipper ready, print complete, idle timeout ready, no
pause or manual probe, required native processes present, and no known pending
transaction. CFS mechanical activity remains unknown. No native service reload,
hardware operation, feature reinstall, restore, Stock Mode or uninstall occurred.

Measured updater phases included release verification 7.997 s, live native
pre-check 6.756 s, post-check 4.889 s, Git fetch 1.011 s, and checkout 1.870 s.
These are internal phases within the complete operation. They do not establish
the individual cost of each verification substep. No repeat was run.

The new gate separates non-actuating Stock Mode and file-only restore from
native reload. Stock Mode and restore remain physically unaccepted. Options 06
and 07 still await a supported safe reload; physical calibration also remains
held. Account pairing, private GitHub setup and normal-print Timelapse export
remain owner actions. Final uninstall follows the remaining acceptance. Earlier
scoped passes below remain valid within their recorded scope.

---

# Physical acceptance continuation — Core 0.3.108-dev / Recovery v99

23 December 2026. This continuation reused the scoped passes in the
[v109 register](v109-physical-acceptance.md). The core was not reinstalled.

## Direct observations

- The guarded, independently versioned Git mechanism selected OctoEverywhere
  and Mobileraker 1.0.0. Their managed installation and activation completed.
  Scoped native protection and native Moonraker communication passed.
  Both managed services were active at the final check. No account pairing or
  notification delivery was verified.
- Recorded lifecycle phases were 35.098 s installation and 105.437 s activation
  for OctoEverywhere, and 49.134 s installation and 177.562 s activation for
  Mobileraker. These are internal phase times, not complete menu-to-ready times.
  All exceed the 15 s feature limit. The combined guarded workflow took
  562.866 s, including Git selection and checks. No operation was repeated
  to benchmark it.
- Final read-only state reported Klipper ready, print complete, idle-timeout
  ready, no pause or manual probe, and unknown CFS mechanical activity.
  The scoped native boundary passed and no direct-update or recovery
  transaction was pending. This does not establish mechanical CFS inactivity
  or comprehensive native behavioral parity.
- No native reload, motion, heating, homing, calibration, CFS actuation,
  print, restore, or reboot was performed. The Home-Z hold remains active.

## Acceptance register

| Option | Status | Evidence and remaining work |
|---|---|---|
| 01 Stock Reference & Recovery | PASS | Reused prior scoped reference and recovery acceptance. |
| 02 Stock Moonraker | PASS | Reused prior scoped native assessment. |
| 03 Full Fluidd | PASS | Reused prior managed frontend acceptance. |
| 04 Full Mainsail | PASS | Reused prior managed frontend acceptance. |
| 05 Camera Support | PASS | Prior scoped live streams and snapshots in both frontends. Installation exceeded 15 s. |
| 06 A Better Input Calibration | PENDING PHYSICAL ACCEPTANCE | 2.2.1 registered; native reload requires a supported CFS inactivity signal. Live macro discovery and separately authorized calibration and scoped saving remain unverified. |
| 07 Advanced Klipper Macros | PENDING PHYSICAL ACCEPTANCE | Both blocks registered; live discovery awaits the same safe reload. |
| 08 Timelapse | PENDING PHYSICAL ACCEPTANCE | Active with automatic capture and rendering enabled; panels previously passed. Recording and export await a normal authorized print. Prior installation exceeded 15 s. |
| 09 HelixScreen | PASS | Independent desktop and live status only. Native touchscreen and AI integration remain unverified. |
| 10 Entware | PASS | Prior scoped private dependency acceptance retained. |
| 11 OctoEverywhere | PENDING OWNER ACTION | Managed 1.0.0 active; owner must complete official account linking. |
| 12 Mobileraker Companion | PENDING OWNER ACTION | Managed 1.0.0 active; owner must connect the app and enable notifications. Delivery awaits normal use. |
| 13 GitHub Configuration Backup | PENDING OWNER ACTION | Owner must select their private repository, enter its scoped credential privately, and authorize upload. No live upload occurred. |
| 14 Backup Klipper Configuration | PASS | Prior verified private backup retained. |
| 15 Selective Configuration Restore | PENDING OWNER ACTION | Prior private comparison passed. A selected supported change, exact native approval and a passing safety gate are needed before writing. |
| 16 Klipper Log | PASS | Prior bounded read-only check retained. |
| 17 Moonraker Log | PASS | Prior bounded read-only check retained. |
| 18 Installed Features | PASS | Prior registry display retained. |
| 19 Check Add-on Updates | PASS | Prior scoped Git resolution retained. |
| 20 Audit Moonraker Configuration | PASS | Prior read-only topology check retained. |
| 21 Firmware Inspector | PASS | Prior native identity observation retained. |
| 22 Stock Mode | PENDING PHYSICAL ACCEPTANCE | Mechanical CFS inactivity is unknown. Connectivity and print state do not establish inactivity. No guard was bypassed. |
| 23 Complete Uninstall | PENDING PHYSICAL ACCEPTANCE | Final removal follows remaining acceptance; earlier guarded uninstall and fresh installation remain documented. |

## Owner actions and safety gates

Complete OctoEverywhere's official account-linking page privately. Add the
printer in the Mobileraker app and configure notifications. For Option 13,
create a private GitHub repository and enter its URL and repository-scoped
credential in the private interactive setup. Confirm upload only when ready.
No credentials or pairing links are included in this record.

- Option 11 is already active. Follow the existing service's private linking
  prompt to sign in and authorize the printer with
  [OctoEverywhere](https://octoeverywhere.com/getstarted/). Avoid installing a
  second copy.
- In [Mobileraker](https://mobileraker.com/), add the existing Moonraker
  printer, then configure the companion's notifications in the app. Delivery
  can be checked during normal use.
- For Option 13, initialize a private GitHub repository with a README and
  use a fine-grained token limited to that repository with Contents read/write
  access. Enter the token only in the private terminal prompt. The setup step
  verifies access without uploading. Review and separately confirm the first
  backup upload.
- For Option 15, select a real supported change from a private backup. Review
  the exact proposed change and approve it separately. The current supported
  `printer.cfg` projection is limited to `[respond] default_type` when it
  matches the verified native reference. If no meaningful supported change
  exists, leave the operation pending.

A supported native CFS mechanical-inactivity signal or documented safe
procedure is still needed for the gated reload and Stock Mode. The current
adapter cannot establish that signal. A desired supported Option 15 change must
be selected and reviewed as an exact native diff before separate approval.
Physical calibration and any motion require their own authorization and
resolution of the Home-Z hold. No native restore target was invented.

Public installation and v1.0.0 publication remain disabled pending final
owner approval. No new candidate or full regression run was produced.

## Follow-up: CFS evidence review

A targeted review of Creality's published indicator guidance and a separate
third-party protocol description did not establish a supported whole-unit
mechanical-idle interlock. The existing native adapter remains fail-closed.
See [CFS inactivity evidence and the narrow support request](cfs-inactivity-evidence.md).
No printer contact, mutation, reload, calibration or new tests occurred in
this follow-up. Options 06, 07 and 22 remain pending. The other recorded
acceptance scopes and owner actions are unchanged.

## Operation-specific maintenance candidate

Core 0.3.109-dev / Recovery v99 is a development candidate, not installed.
Its Stock Mode path disables owned features before asking for separate native
macro removal and reload. File-only selective restore uses the existing static
state predicate with its exact approval and rollback checks. Both macro menus
now require the strict CFS predicate before dispatching Klipper RESTART.
The native source rebuilds the CFS wrapper during configuration loading; its
mechanical effect on this build remains unverified. No reload, restore,
Stock Mode, calibration or uninstall was performed in this assignment.

The 14 prior scoped passes remain valid. Options 06, 07, 15, 22 and 23 retain
physical acceptance gaps. Owner account pairing, private repository setup and
normal-print Timelapse export remain pending. Public installation stays disabled.
