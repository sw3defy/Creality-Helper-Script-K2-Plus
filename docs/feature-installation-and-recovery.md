# Feature installation and recovery status

Updated for TEST 01.08. This document describes the development branch only.
It does not enable public installation or authorize physical deployment.

## Accepted dormant transaction

The core has an offline transaction for installing, updating, or removing an
optional feature while it is **disabled**. It verifies the package path and
content, exact `features/<id>/` ownership, stock and native preconditions,
staged registry data, and a journaled directory exchange. The separate
recovery entry point can restore the prior feature tree after an injected
interruption. Unknown and unowned feature files block removal. Core updates
preserve registered optional files and ownership records.

TEST 01.07 exercised interrupted dormant install, update, and removal with
Linux fixtures. The existing complete project suite includes those regressions.
This verifies file transactions only; it does not start, stop, or restore a
running service.

## Versioned independent recovery support

Before a feature can be activated, the device must have independently verified
recovery support for the exact core and feature transaction behavior. TEST
01.08 changes the next development package to publish feature-aware support at
`stock-reference/approved-recovery-v2/<identity>/`. The current installed
bundle remains at v1 until an approved core update. The update writes v2 as a
new atomic directory and preserves every v1 file, approved schema-3 baseline
file, reference manifest, and history record. The previous core still refers to
v1; the updated core refers to v2.

Offline fixtures cover interruption immediately before and immediately after
the v2 rename, retry after publication, exact v1 retention, and unchanged
approved bytes. The target still has v1. The target-side v2 publication and
independent verification have not been performed.

## Active lifecycle not yet implemented

There is no production handler for `activate`, `disable`, or quiesce-and-update
of active services. The registry does not currently bind an active process to
an independently verified executable identity and stop proof. The independent
recovery entry point therefore cannot safely stop a newly running frontend or
camera process. No production menu option calls the dormant file transaction.

The frontend and camera packages also need a persistent independently owned
startup service, without changing native Creality service or startup files.
The current external-path ownership and integrity registry does not yet verify
such a service definition and its enablement link as one exact reversible
feature transaction. A manually started process is not sufficient production
startup or recovery behavior.

Consequently:

- Option 03 Fluidd, option 04 Mainsail, and option 05 Camera Support remain
  locked.
- The accepted workstation camera relay and browser fixtures are not a target
  deployment package or persistent printer service.
- Do not add a competing Moonraker controller, native nginx route, native
  service, startup hook, macro, or firmware/configuration change to bypass this
  lifecycle gate.
- The CFS mechanical-idle interlock remains `UNKNOWN` and independently blocks
  restoration or other service-affecting actions that might affect physical
  safety.

## Next required engineering work

1. Define an exact external-path ownership record for only independently owned
   service files, including modes, owner, link targets, and enablement state.
2. Implement a root-owned supervisor whose PID/process identity and owned files
   can be revalidated before start or stop; prevent PID reuse from stopping an
   unrelated process.
3. Journal activation and shutdown before changing process state. Make the
   retained recovery bundle independently able to recover each transition and
   preserve unknown files.
4. Test interrupted activation, shutdown, update, and removal with synthetic
   process fixtures before proposing target deployment.
5. Add feature-specific health probes and exact history events. Only then
   prepare individual physical confirmations for Fluidd, Mainsail, and camera.

No active feature was installed or activated during TEST 01.08.
