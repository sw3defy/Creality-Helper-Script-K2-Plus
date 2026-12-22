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

Complete Uninstall requires all add-ons disabled. Installed Stock Mode requires
verified CFS idle, and Timelapse disable also requires it before restoring its
native Moonraker configuration and restarting Moonraker. The native status
adapter returns unknown for CFS activity, so these guards cannot pass. Do not
bypass them. Native route and webcam changes and native Moonraker restart also
require exact owner approval. No uninstall, installation, feature cycle or
stock audit has been performed. The physical run is blocked until a reliable,
supported CFS activity signal and the applicable approvals are available.
Preserve the existing installation and recovery.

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

`P` means pending physical observation. `—` means no measured duration or installed
version yet. `N/A` applies to operations without an installation or progress bar.
Native preservation is unobserved until the relevant operation completes. Existing
evidence is identified by the previous register and linked project records.

| No. | Option | Installed version | Installation | Function | Lifecycle | Native | Progress | Seconds | Evidence reused | Remaining limitation | Acceptance |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 01 | Stock Reference & Recovery Library | — | N/A | P | P | P | N/A | — | Previous register | Confirm retained reference and recovery | Pending |
| 02 | Install / Restore Stock Moonraker | — | N/A | P | P | P | N/A | — | Previous register | Healthy native installation must not be damaged for a test; restoration needs exact approval | Pending |
| 03 | Full Fluidd | — | P | P | P | P | P | — | Previous register | Verify port 4408 and native route preservation | Pending |
| 04 | Full Mainsail | — | P | P | P | P | P | — | Previous register | Verify port 4409 and native connection | Pending |
| 05 | Camera Support | — | P | P | P | P | P | — | Previous register | Verify native and both frontend streams and snapshots | Pending |
| 06 | A Better Input Calibration | — | P | P | P | P | P | — | Calibration design and source review | Home-Z hold; native registration, reload and physical calibration separately authorized | Pending |
| 07 | Advanced Klipper Macros | — | P | P | P | P | P | — | Previous register | Use existing data only; native registration and reload need approval | Pending |
| 08 | Timelapse | — | P | P | P | P | P | — | Previous register | Capture and export require an authorized normal print | Pending |
| 09 | HelixScreen | — | P | P | P | P | P | — | Previous register | Desktop only; native touchscreen integration remains locked | Pending |
| 10 | Entware Package Manager | — | P | P | P | P | P | — | Previous register | Verify private package operation | Pending |
| 11 | OctoEverywhere | — | P | P | P | P | P | — | Previous register | Cloud pairing requires owner authorization | Pending |
| 12 | Mobileraker Companion | — | P | P | P | P | P | — | Previous register | Pairing and notifications require owner authorization | Pending |
| 13 | GitHub Configuration Backup | — | P | P | P | P | P | — | Previous register | Live private repository and credentials require approval | Pending |
| 14 | Backup Klipper Configuration | — | N/A | P | P | P | P | — | Previous register | Verify one private archive without disclosing contents | Pending |
| 15 | Selective Configuration Restore | — | N/A | P | P | P | P | — | Previous register | Review supported scope; native apply needs separate approval | Pending |
| 16 | View Klipper Log | — | N/A | P | N/A | P | N/A | — | Previous register | Read-only display | Pending |
| 17 | View Moonraker Log | — | N/A | P | N/A | P | N/A | — | Previous register | Read-only display | Pending |
| 18 | Show Installed Features | — | N/A | P | N/A | P | N/A | — | Previous register | Compare live ownership state | Pending |
| 19 | Check Add-on Updates | — | N/A | P | P | P | P | — | Previous register | Use direct Git; update only if a genuine approved release exists | Pending |
| 20 | Audit Moonraker Configuration | — | N/A | P | N/A | P | N/A | — | Previous register | Read-only audit | Pending |
| 21 | K2 Plus Firmware Inspector | — | N/A | P | N/A | P | N/A | — | Previous register | Report actual detected facts and unknowns | Pending |
| 22 | Disable All Add-ons — Stock Mode | — | N/A | P | P | P | P | — | Previous register | Verify preserved user data and native readiness | Pending |
| 23 | Uninstall Helper Script and Restore Stock | — | P | P | P | P | P | — | Previous register | Separate confirmation after other options; verify Git cleanup | Pending |

Record actual versions, elapsed times, outcomes and specific failures as observed.
Initial uninstall evidence does not establish acceptance of the new Option 23.
