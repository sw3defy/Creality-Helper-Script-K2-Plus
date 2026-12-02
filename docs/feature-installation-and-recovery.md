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
recovery support for the exact core and feature transaction behavior. The
0.3.2-dev package publishes feature-aware support at
`stock-reference/approved-recovery-v2/<identity>/`. Its update writes v2 as a
new atomic directory and preserves every v1 file, approved schema-3 baseline
file, reference manifest, and history record. The previous core referred to
v1; the installed core uses v2 while v1 remains available.

Offline fixtures cover interruption immediately before and immediately after
the v2 rename, retry after publication, exact v1 retention, and unchanged
approved bytes. The target now has both v1 and v2. Direct post-update checks
validated both bundles, confirmed identical approved reference bytes, and ran
the v2 independent recovery `--verify` successfully. No optional feature was
activated.

## Active lifecycle blocker

The accepted transaction remains limited to **disabled static files**. There
is no production handler for `activate`, stopping an active service, or
quiesce-and-update. The ownership registry does not bind a running process to
an independently verified executable identity or stop proof, and the recovery
handler table is empty. The independent recovery entry point therefore refuses
unknown active features rather than signalling an unverified process. No
production menu option calls the dormant file transaction.

Persistent frontend/camera startup needs a Helper Script-owned service and boot
link. The current registry confines feature files to
`/mnt/UDISK/stock-first-helper/features/<id>/`; it cannot register or recover
the exact external service file and enablement link. The stock integrity checker
also treats `/etc/init.d` and `/etc/rc.d` as protected native paths. Adding a
boot service without an exact ownership/recovery and stock-accounting design
would either leave an unowned startup artifact or weaken the stock check. No
such path was written. Do not modify `rc.local`, existing Creality services,
their startup scripts, or the native nginx configuration to work around this.

Recovery v2 on the target preserves approved references and supports dormant
file transactions, but it does not add active-process recovery handlers. Thus
the 0.3.2-dev update did not make active features recoverable and did not
authorize them.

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
5. Establish a separately owned boot/service path and exact integrity
   accounting that does not alter or broadly exempt Creality-owned paths.
6. Add feature-specific health probes and exact history events. Only then
   prepare individual physical confirmations for Fluidd, Mainsail, and camera.

No active feature was installed or activated during TEST 01.08.
