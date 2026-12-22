# Final physical acceptance — 0.3.104-dev / v97

## Published candidate and live preflight

The [development release](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/releases/tag/core-v0.3.104-dev)
is pinned to `2dcf275772f6cc86f82570cd8b79b46ce81f70ce`. The canonical local
archive is 447050 bytes, SHA-256
`cd05efd9633a5bb1ef39895ff49df145477f347848f64cb9c4f8498129cc1dbd`.
Component digest `8e90576ae588012ba0b4694da113380c436436d31c17d01a6092fcc9cd1f43f3`.
[Essential CI](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/51037864487)
passed. The full regression job was not run.

Read-only preflight observed the selected 0.3.99-dev / v96 core, one connected
four-slot CFS, K2 Plus F008 firmware 1.1.8.0 and armv7l. Klipper reported
ready, print standby, no pause or manual probe, and idle-timeout ready. Native
heater targets were all zero in the complete read-only inventory. Native
service processes and retained recovery verified; no pending transaction was
found. CFS connectivity is not a verified activity signal. Timelapse, Camera
Support, Fluidd and Mainsail were active. The registered camera nginx route
matched its recorded identity. No printer mutation occurred.

## Current physical acceptance — 22 December 2026

The owner reports several successful prints after the earlier homing incident,
with no recurring homing or printing problem. This is owner-reported operational
evidence. It does not establish a hardware-specific Home-Z clearance; the hold
remains. No new print, calibration or CFS actuation was requested.

The installed selected core remains 0.3.99-dev / v96. The v104 candidate has not
been installed. The installed standalone Timelapse uses its own service and does
not change native Moonraker configuration. Its disable does not require a
Moonraker restart. The earlier preflight conclusion to the contrary was incorrect.

A normal-menu Timelapse disable was attempted. The service-stop command returned,
but the menu did not return within the 180-second observation limit. The earlier
attempt did not retain the full error output; the captured retry ended after the
stop command and did not reveal the underlying exception. A subsequent read-only
check found Timelapse active and healthy with no pending transaction. The exact
cause remains unknown. Do not repeat the operation just to measure it.

Full Mainsail was independently disabled through the installed menu. Its own
verification reported success, with 22.515 s internal disable and 43.222 s through
the ready menu, excluding confirmation wait. This exceeds the 15 s feature limit.
The post-check found Mainsail disabled and its listener unavailable. Camera and
Fluidd remain active; no pending transaction was observed.

Stock Mode still requires verified CFS mechanical inactivity, which the current
native adapter cannot establish. Static Complete Uninstall has a separate guard
for safe print, pause, idle-timeout and probe state, and requires all add-ons to be
disabled first. Neither connectivity nor loaded filament proves mechanical idle.
The remaining native camera-route restoration and owned webcam removal require
exact owner approval. Fluidd disable also restores the registered native view by
unmounting its owned presentation. No native file was changed in this run.

The original preflight above records its observations only. Acceptance of the
23-option candidate, complete uninstall and fresh installation remains pending.

This register records the current run. The reported installed starting point is
0.3.99-dev / v96. Historical evidence is retained in the
[previous register](final-physical-acceptance.md). A pending entry is never a
physical pass. The public installer remains disabled.

## Baseline and sequence

First verify live idle state, independent recovery, ownership, installed features
and pending transactions. Obtain separate confirmation for Complete Uninstall.
Use the installed menu's actual option number. Verify the clean stock baseline
once, preserve user data and recovery, then privately bootstrap the exact
candidate. Stop on a failed safety or ownership guard. The new Option 23 requires
its own confirmation after the other options. Never initiate motion, heating,
homing, CFS actuation, printing, calibration, reload or reboot without the
applicable separate authorization. Home-Z remains held.

## Option register

`P` means PENDING PHYSICAL ACCEPTANCE. `—` means no measured duration or installed
version yet. `N/A` means NOT APPLICABLE. Results from the installed v99 menu do
not establish acceptance of the v104 candidate.
Native preservation is unobserved until the relevant operation completes. Existing
evidence is identified by the previous register and linked project records.

| No. | Option | Installed version | Installation | Function | Lifecycle | Native | Progress | Seconds | Evidence reused | Remaining limitation | Acceptance |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 01 | Stock Reference & Recovery Library | — | N/A | P | P | P | N/A | — | Previous register | Confirm retained reference and recovery | PENDING PHYSICAL ACCEPTANCE |
| 02 | Install / Restore Stock Moonraker | — | N/A | P | P | P | N/A | — | Previous register | Healthy native installation must not be damaged for a test; restoration needs exact approval | PENDING PHYSICAL ACCEPTANCE |
| 03 | Full Fluidd | — | P | P | P | P | P | — | Previous register | Verify port 4408 and native route preservation | PENDING PHYSICAL ACCEPTANCE |
| 04 | Full Mainsail | 2.19.0 (prior) | P | P | Disable PASS | P | P | 43.222 (disable) | Installed v99 menu | Now disabled; candidate installation and acceptance pending | PENDING PHYSICAL ACCEPTANCE |
| 05 | Camera Support | — | P | P | P | P | P | — | Previous register | Verify native and both frontend streams and snapshots | PENDING PHYSICAL ACCEPTANCE |
| 06 | A Better Input Calibration | — | P | P | P | P | P | — | Calibration design and source review | Home-Z hold; native registration, reload and physical calibration separately authorized | PENDING OWNER ACTION |
| 07 | Advanced Klipper Macros | — | P | P | P | P | P | — | Previous register | Use existing data only; native registration and reload need approval | PENDING OWNER ACTION |
| 08 | Timelapse | 2.1.0 (prior) | P | P | FAIL (disable timeout) | P | P | — | Installed v99 menu | Prior active state healthy; exact failure unknown; capture/export pending normal print | FAIL (disable); candidate PENDING PHYSICAL ACCEPTANCE |
| 09 | HelixScreen | — | P | P | P | P | P | — | Previous register | Desktop only; native touchscreen integration remains locked | PENDING PHYSICAL ACCEPTANCE |
| 10 | Entware Package Manager | — | P | P | P | P | P | — | Previous register | Verify private package operation | PENDING PHYSICAL ACCEPTANCE |
| 11 | OctoEverywhere | — | P | P | P | P | P | — | Previous register | Cloud pairing requires owner authorization | PENDING OWNER ACTION |
| 12 | Mobileraker Companion | — | P | P | P | P | P | — | Previous register | Pairing and notifications require owner authorization | PENDING OWNER ACTION |
| 13 | GitHub Configuration Backup | — | P | P | P | P | P | — | Previous register | Live private repository and credentials require approval | PENDING OWNER ACTION |
| 14 | Backup Klipper Configuration | — | N/A | P | P | P | P | — | Previous register | Verify one private archive without disclosing contents | PENDING PHYSICAL ACCEPTANCE |
| 15 | Selective Configuration Restore | — | N/A | P | P | P | P | — | Previous register | Review supported scope; native apply needs separate approval | PENDING OWNER ACTION |
| 16 | View Klipper Log | — | N/A | P | N/A | P | N/A | — | Previous register | Read-only display | PENDING PHYSICAL ACCEPTANCE |
| 17 | View Moonraker Log | — | N/A | P | N/A | P | N/A | — | Previous register | Read-only display | PENDING PHYSICAL ACCEPTANCE |
| 18 | Show Installed Features | — | N/A | P | N/A | P | N/A | — | Previous register | Compare live ownership state | PENDING PHYSICAL ACCEPTANCE |
| 19 | Check Add-on Updates | — | N/A | P | P | P | P | — | Previous register | Use direct Git; update only if a genuine approved release exists | PENDING PHYSICAL ACCEPTANCE |
| 20 | Audit Moonraker Configuration | — | N/A | P | N/A | P | N/A | — | Previous register | Read-only audit | PENDING PHYSICAL ACCEPTANCE |
| 21 | K2 Plus Firmware Inspector | — | N/A | P | N/A | P | N/A | — | Previous register | Report actual detected facts and unknowns | PENDING PHYSICAL ACCEPTANCE |
| 22 | Disable All Add-ons — Stock Mode | — | N/A | P | P | P | P | — | Previous register | Verify preserved user data and native readiness | PENDING PHYSICAL ACCEPTANCE |
| 23 | Uninstall Helper Script and Restore Stock | — | P | P | P | P | P | — | Previous register | Separate confirmation after other options; verify Git cleanup | PENDING OWNER ACTION |

Record actual versions, elapsed times, outcomes and specific failures as observed.
Initial uninstall evidence does not establish acceptance of the new Option 23.
