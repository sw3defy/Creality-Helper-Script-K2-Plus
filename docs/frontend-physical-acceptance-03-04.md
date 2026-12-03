# Full Fluidd and Mainsail physical acceptance procedure

**Status:** revised approval procedure; preparation only. The unresolved Home-Z incident keeps physical movement testing suspended. This document does not itself authorize printer contact, installation, service changes, reboot, or hardware commands. Obtain the project owner's explicit approval of the bounded Mainsail preflight/install procedure before any printer contact.

## Fixed architecture

- Full Fluidd v1.38.1: port 4408 through the independently owned reversible presentation route on the existing native listener.
- Full Mainsail v2.19.0: independent service on port 4409.
- Original Creality Moonraker remains authoritative on port 7125.
- Disabling/removing Full Fluidd restores native Fluidd on 4408. Camera support remains separate under Option 05.
- Original Creality firmware, files, nginx, services, macros, configuration, calibration, CFS, print history, network settings, and Creality Print paths are protected.

## Required preflight after owner approval for this procedure

Stop before mutation if any check is missing, contradictory, or fails:

1. Reconcile current target core/recovery versions against an owner-controlled package commit and digest. Current local source advertises core `0.3.8-dev` and retained recovery store v9; the last recorded target report says `0.3.7-dev` with recovery v8. These historical values are not a live check. If a core/recovery migration is required, stop and request separate approval before updating it.
2. Verify the private official Mainsail v2.19.0 archive is staged and matches SHA-256 `c4d9d96f89851c6ae0709c2f20725447f3fe8c57cf193869b0083441bd93378a`; verify the approved per-device reference identity and manifest digest, ownership registry, stock integrity result, and permanent history chain.
3. Confirm the printer is idle and no print, pause, manual operation, calibration, CFS activity, or hardware operation is active. Query read-only native state and require owner confirmation for physical idle.
4. Confirm native Moonraker is healthy on 7125, native Klipper is ready, native nginx and native Fluidd are healthy on 4408, CFS status is readable, approved stock integrity passes, and Mainsail port 4409 and exact owned resources are available. Do not change the existing Fluidd route during this first step.
5. Verify the exact Mainsail ownership/recovery manifests, package hash, transaction rollback, and independent recovery entry point. Do not recapture or regenerate the approved stock reference.
6. If all checks pass, install and activate only Option 04 Mainsail v2.19.0 on port 4409 through the production menu and shared confirmation flow. Keep native Moonraker on 7125 and existing Full Fluidd/native routing unchanged. If any migration, route change, recovery update, or extra dependency is required, stop and seek separate approval for that materially different operation.
7. Because the Home-Z incident is unresolved, do not request or run homing, motion, heating, CFS operation, printing, calibration, or any hardware command. If safe passive acceptance requires any such action, stop and leave that criterion blocked.

## Bounded practical order

Perform one feature transaction at a time through the production menu, with the shared yes/no confirmation describing the exact change. Capture pre-mutation stock, native runtime, ownership, reference-manifest, and history evidence.

1. Install/enable Option 04 Full Mainsail first, on 4409. Leave both the current native Fluidd route on 4408 and any already installed Full Fluidd state untouched. Verify exact process/service identity, registered paths, release/package hashes, HTTP/WebSocket communication, and native Moonraker health. Do not restart or replace a native service.
2. Only after Mainsail passes its bounded acceptance, proceed to Option 03 Full Fluidd on 4408 through the reversible route. This requires a separate concrete approval for the distinct route mutation. Verify native Fluidd restores on 4408 after disable/removal; do not alter native nginx configuration or its service.
3. Verify both interfaces concurrently at 4408 and 4409 while Moonraker remains at 7125. Preserve Creality Print discovery/connectivity and native touchscreen operation. Do not install Option 05 as part of either transaction.
4. Exercise only passive/non-hardware browser workflows: authentication and authorized reconnect; status/temperature subscriptions; file listing/metadata; upload-only with an owner-supplied harmless file; change notification; thumbnail when suitable valid data is available; settings persistence; native macro descriptions, parameters, defaults and visibility. Do not press print or issue console/macro commands that could affect hardware.
5. Verify automatic service supervision, dependency wait, duplicate-instance prevention, bounded recovery of only the exact owned frontend process, disable/reenable persistence, and removal of each feature’s registered resources. Any disable/remove/reinstall is a distinct mutation and needs its own approval.
6. No reboot is included in this approval procedure. Request separate explicit approval only after all preceding passive checks pass. Do not deliberately interrupt power.

## Stop conditions and recovery

Stop immediately on native service degradation, unexpected frontend routing, failed authentication, duplicate/unknown process, port conflict, unknown mount, ownership mismatch, stock/reference/history failure, CFS state change, unexpected movement, or any new motion/fault indication. Do not continue into a dependent feature. Preserve unknown/unowned files and diagnostic evidence.

Use the accepted journaled feature removal/rollback path only for exact Helper Script-owned resources and only when its safety predicates pass. Verify the native route and services after rollback. Never restore or rewrite native files, regenerate the approved baseline, use Complete Uninstall to bypass unresolved recovery gates, or report success after an incomplete verification.

## Current evidence and limitations

- Full Fluidd 4408 presentation lifecycle and native-route restoration are implemented and offline tested; target nginx, OpenWrt mount behavior, procd startup, and physical acceptance remain unverified.
- Mainsail v2.19.0 server, auth bridge, service ownership, lifecycle, recovery, and 4409 profile are implemented and offline tested. The Option 04 menu wiring defect has now been corrected in the next development core; physical UI/authentication/service acceptance remains pending.
- Two synthetic coexistence tests verified simultaneous HTTP listeners on 4408, 4409, and synthetic Moonraker 7125. They do not prove official frontend behavior or target coexistence.
- GitHub Actions run 47179438644 passed 291 tests on Python 3.9.25 and 3.15.2 with Node.js 26.13.1. Offline regression is not physical acceptance.
- Only passive frontend installation/verification can be considered under the owner's separate approval of this bounded procedure. The motion-incident hold still prohibits movement, homing, heat, printing, calibration, and CFS commands. Camera integration remains a later, separate Option 05.
