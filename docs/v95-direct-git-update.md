# Core 0.3.95-dev direct Git update

One authorized Option 27 update on 21 December 2026 selected
`49eefdffed77c09deff4234abdb72dfc113c3d89`. The component digest matched
`e63a52d7c188e49393d7b094ab4aefac1dd0ef59bf7a99ebb51a9492a018e3e4`.
Recovery v96 remained unchanged. No pending direct transaction or feature
refresh remained.

| Measurement | Result |
| --- | ---: |
| Selection through confirmation | 8.698 s |
| Confirmation through ready menu | 42.377 s |
| Complete selection through ready menu | **51.075 s** |
| Mandatory maximum | 30 s — **failed** |

The external controller included a release-tag identity check in the selection
segment. Its duration was not measured separately. The installed v94 updater
ran the transaction; the v95 source improvements apply to future genuine updates.
The available timing does not isolate native verification, Git retrieval,
publication or menu relaunch, so the cause of the overrun remains unestablished.

The guarded native boundary passed. Read-only post-checks observed Klipper
ready, print state standby, idle-timeout Ready, no pause or manual probe, and
Moonraker HTTP 200. No comprehensive stock audit, feature cycle, hardware
command, restart or repeated update ran. This does not establish full native
behavioral parity or a performance pass.
