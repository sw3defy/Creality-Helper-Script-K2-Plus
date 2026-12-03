# Full Fluidd and Mainsail physical acceptance procedure

**Status:** preparation only. No deployment is authorized by this document. The unresolved Home-Z motion incident keeps physical movement testing suspended; this procedure does not authorize printer contact, installation, service changes, reboot, or hardware commands.

## Fixed architecture

- Full Fluidd v1.38.1: port 4408 through the independently owned reversible presentation route on the existing native listener.
- Full Mainsail v2.19.0: independent service on port 4409.
- Original Creality Moonraker remains authoritative on port 7125.
- Disabling/removing Full Fluidd restores native Fluidd on 4408. Camera support remains separate under Option 05.
- Original Creality firmware, files, nginx, services, macros, configuration, calibration, CFS, print history, network settings, and Creality Print paths are protected.

## Required preflight when a later assignment authorizes target work

Stop before mutation if any check is missing, contradictory, or fails:

1. Confirm the later assignment explicitly authorizes printer contact and the exact operation. Obtain separate owner approval for each feature activation; obtain separate approval for controlled reboot.
2. Reconcile the current development package and target core/recovery versions. Verify the owner-controlled package commit/digest, official Fluidd/Mainsail release digests, approved per-device reference identity and manifest digest, ownership registry, integrity result, and permanent history chain.
3. Confirm the printer is idle and no print, pause, manual operation, calibration, CFS activity, or hardware operation is active. Query read-only native state and require owner confirmation for physical idle.
4. Confirm native Moonraker is healthy on 7125, native Klipper is ready, native nginx and Fluidd are healthy, CFS status is readable, approved stock integrity passes, and both requested ports/resources are available through the verified target interfaces.
5. Verify the exact ownership and recovery manifests for Fluidd and Mainsail, staged package hashes, rollback route, and independent recovery entry point. Do not recapture or regenerate the approved stock reference.
6. Because the Home-Z incident is unresolved, do not request or run homing, motion, CFS operation, printing, calibration, or any other hardware command. If the owner’s assignment or Creality guidance requires any such action to establish safety, stop and leave the feature acceptance blocked.

## Bounded installation order

Perform one feature transaction at a time through the production menu, with the shared yes/no confirmation describing the exact change. Capture pre-mutation stock, native runtime, ownership, reference-manifest, and history evidence.

1. Install/enable Option 03 Full Fluidd only. Keep its reversible 4408 route, native view, service identity, and startup resources within the exact verified ownership record. Verify the native tree and reference remain byte-identical and native Moonraker/Klipper/nginx remain healthy.
2. Install/enable Option 04 Full Mainsail only after Option 03 checks pass. Use the independent Mainsail profile and 4409. Verify its exact process/service identity, registry paths, package hashes, HTTP response, and WebSocket communication. Do not restart or replace any native service.
3. Verify both interfaces concurrently at 4408 and 4409 while Moonraker remains at 7125. Preserve Creality Print discovery/connectivity and native touchscreen operation. Do not install Option 05 as part of either transaction.
4. Exercise only non-hardware browser workflows: authentication and authorized reconnect; status/temperature subscriptions; file listing/metadata; upload-only with an owner-supplied harmless file; change notification; thumbnail when suitable valid data is available; settings persistence; native macro descriptions, parameters, defaults and visibility. Do not press print or issue console/macro commands that could affect hardware.
5. Verify automatic service startup, dependency wait, duplicate-instance prevention, bounded recovery of only the exact owned frontend process, disable/reenable persistence, and removal of each feature’s registered resources. Verify native Fluidd returns on 4408 after Full Fluidd is disabled/removed and all native applications remain available.
6. Do not test a reboot unless the later assignment and owner separately authorize one after all prior checks pass. Do not deliberately interrupt power. If reboot is approved, verify native services first, then exactly one owned frontend instance per enabled feature, followed by stock integrity and permanent history.

## Stop conditions and recovery

Stop immediately on native service degradation, unexpected frontend routing, failed authentication, duplicate/unknown process, port conflict, unknown mount, ownership mismatch, stock/reference/history failure, CFS state change, unexpected movement, or any new motion/fault indication. Do not continue into a dependent feature. Preserve unknown/unowned files and diagnostic evidence.

Use the accepted journaled feature removal/rollback path only for exact Helper Script-owned resources and only when its safety predicates pass. Verify the native route and services after rollback. Never restore or rewrite native files, regenerate the approved baseline, use Complete Uninstall to bypass unresolved recovery gates, or report success after an incomplete verification.

## Current evidence and limitations

- Full Fluidd 4408 presentation lifecycle and native-route restoration are implemented and offline tested; target nginx, OpenWrt mount behavior, procd startup, and physical acceptance remain unverified.
- Mainsail v2.19.0 server, auth bridge, service ownership, lifecycle, recovery, and 4409 profile are implemented and offline tested; physical UI/authentication/service/reboot acceptance remains pending.
- Two synthetic coexistence tests verified simultaneous HTTP listeners on 4408, 4409, and synthetic Moonraker 7125. They do not prove official frontend behavior or target coexistence.
- GitHub Actions run 47179438644 passed 291 tests on Python 3.9.25 and 3.15.2 with Node.js 26.13.1. Offline regression is not physical acceptance.
- Physical work remains blocked by the motion-incident hold and current no-printer-contact restriction. Camera integration is a later, separate Option 05 assignment.
