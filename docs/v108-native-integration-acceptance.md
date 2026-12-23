# Native integration acceptance — 23 December 2026

The approved camera, calibration and advanced-macro registrations remain pending.
The installed printer baseline is 0.3.107-dev / recovery v99. The current native
status reported printing and a printing idle-timeout state, so the guarded
update and all native writes and reloads were stopped before execution. No
hardware operation was issued. A later assignment can resume only when the
live safety gates pass. The CFS activity signal remains unknown.

## Source correction

Core 0.3.108-dev / recovery v99 and Input Shapers 2.2.1 recognize the new
calibration block. Cancel revokes the outstanding token before closing the
prompt. Earlier registration blocks remain recoverable. Advanced Macros
1.1.1 carries the shared coordinator without changing the approved macro
definitions. The installed advanced revision was not changed.

Focused synthetic checks passed, with two platform-dependent skips. Release
manifest validation and essential CI passed for the published source. These
results do not establish native runtime or physical acceptance.

## Acceptance register

The [v107 register](v107-remaining-acceptance.md) and its linked records contain
the earlier scoped evidence and measured times. No physical lifecycle was
repeated for this assignment.

| Option | Status | Evidence or remaining work |
|---|---|---|
| 01 Stock Reference & Recovery | PASS | Reuse v106 scoped reference evidence. |
| 02 Stock Moonraker | PASS | Read-only stock assessment; no restoration. |
| 03 Full Fluidd | PASS | Managed installation and listener. |
| 04 Full Mainsail | PASS | Managed installation and listener. |
| 05 Camera Support | PENDING PHYSICAL ACCEPTANCE | Exact route and webcam approved; install and verify streams and snapshots. |
| 06 A Better Input Calibration | PENDING PHYSICAL ACCEPTANCE | Cancellation corrected offline. Register and verify macro availability; motion remains separately held. |
| 07 Advanced Klipper Macros | PENDING PHYSICAL ACCEPTANCE | Register both approved blocks and verify with available measurements. |
| 08 Timelapse | PENDING PHYSICAL ACCEPTANCE | Camera dependency and normal authorized print required for recording and export. |
| 09 HelixScreen | PENDING PHYSICAL ACCEPTANCE | Independent desktop only; native integration remains unverified. |
| 10 Entware | PASS | Private dependencies verified previously. |
| 11 OctoEverywhere | PENDING OWNER ACTION | Cloud pairing and credentials. |
| 12 Mobileraker | PENDING OWNER ACTION | Pairing and notifications. |
| 13 GitHub Configuration Backup | PENDING OWNER ACTION | Private repository and credentials. |
| 14 Configuration Backup | PASS | One private archive verified previously. |
| 15 Selective Configuration Restore | PENDING OWNER ACTION | Selection and comparison passed. Native application needs exact approval. |
| 16 Klipper Log | PASS | Prior bounded read-only check. |
| 17 Moonraker Log | PASS | Prior bounded read-only check. |
| 18 Installed Features | PASS | Prior registry display. |
| 19 Check Add-on Updates | PASS | Prior scoped Git release resolution. |
| 20 Audit Moonraker Configuration | PASS | Prior read-only topology check. |
| 21 Firmware Inspector | PASS | Prior native identity observation. |
| 22 Stock Mode | PENDING PHYSICAL ACCEPTANCE | Reliable CFS inactivity evidence required. |
| 23 Complete Uninstall | PENDING PHYSICAL ACCEPTANCE | Final-version supported uninstall; earlier removal passed. |

## Remaining acceptance

Reuse the scoped passes and owner-reported successful prints in the
[v107 register](v107-remaining-acceptance.md). Options 05–07 need their approved
guarded registrations and live checks. Recalculate each native configuration
identity after the preceding registration. One consolidated Klipper reload
requires verified safe state and its conditional approval. Calibration motion
and Home-Z remain separately held.

Option 08 requires Camera Support and a normal authorized print for recording
and export. Option 09 remains independent desktop only. Options 11–13 need
separate owner account or repository authorization. Option 15 needs approval
of an exact native restore. Option 22 requires reliable CFS inactivity evidence.
Option 23 requires the final supported uninstall sequence. Existing scoped
passes for the other options remain in the v107 register. Public installation
stays disabled.
