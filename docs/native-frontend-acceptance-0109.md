# TEST 01.09 — Independent add-on services and Fluidd readiness

The following is the historical TEST 01.09 report. Its active lifecycle
blocker was addressed offline in TEST 01.09A, documented at the end.

## Decision

**Fluidd installation: BLOCKED.** The current core can install dormant files,
but it cannot own or recover an active procd service, its `/etc/init.d` entry,
or its `/etc/rc.d` enablement link. The existing integrity checker treats both
directories as protected native trees. No startup or service files were added.
Options 03–05 remain locked.

The official [Fluidd v1.38.1 release](https://github.com/fluidd-core/fluidd/releases/tag/v1.38.1)
distribution is prepared in the workstation's external package cache. Its
release asset is `fluidd.zip`,
4,425,434 bytes, with locally calculated SHA-256
`eea2b7e95dbe4b1ddec4fc97547a36fd8aeac411070ad86f6cd77d67ddb57bc6`. The asset
is outside Git and was not transferred to the printer. GitHub's release API
reports the same SHA-256 asset digest. The v1.38.1 tag/release is shown by
GitHub as signed and verified, with the signing key expired.

## Native macro preservation

The previously accepted K2 inventory reports 94 original native definitions,
89 visible by default and five hidden underscore-prefixed definitions. Keep
all names, bodies, descriptions/help, parameters/defaults, variables, include
dependencies, and visibility exactly as supplied by native Klipper. Fluidd and
Mainsail must discover and execute only the existing native macros through
native Moonraker. No copied, renamed, wrapped, shadowed, overridden, or generic
movement, homing, fan, calibration, filament, or CFS macro is acceptable by
default.

Acceptance is per verified model and firmware/build identity, not a hard-coded
universal count. A read-only native inventory and approved matching reference
must be compared at installation and feature verification. Any unexplained
addition, omission, changed definition/help/parameter/default/dependency, or
visibility difference fails acceptance. The 94/89/5 counts remain historical
K2 evidence; this assignment did not repeat discovery or invoke a macro.

## Service-manager evidence

Direct read-only inspection found OpenWrt `procd` and `ubus`; boot calls
`/etc/init.d/rcS`, with native services in `/etc/init.d` and enablement links
in `/etc/rc.d`. No separate `/mnt/UDISK` service directory was found. The
target's BusyBox build does not expose an `httpd` applet. The native Moonraker
preflight accepted an HTTP CORS preflight from `http://192.168.50.247:8088`
and the listed auth headers. This was an unauthenticated `OPTIONS` request,
not an authenticated Fluidd browser workflow.

The add-on can use the native service manager only after the following are
implemented and tested offline:

1. A distinct Helper Script-owned procd init file and its exact enablement link,
   each recorded as a typed, root-owned external path with content/target and
   metadata verification. Refuse collisions with every existing path.
2. Integrity classification that verifies exact registered service paths and
   still reports every other addition/change under native service roots.
3. Process identity tied to the exact executable/package digest and recorded
   process start identity. Stop only that instance; reject PID reuse, duplicate
   instances, port conflicts, and unknown processes.
4. Journaled enable/start/health/disable/stop/update/removal and independent
   recovery support that can act if Moonraker, Fluidd, or the feature tree is
   unavailable. Recovery must preserve the approved reference and history.
5. Root-owned static serving compatible with Fluidd's SPA paths, explicit
   listener/port checks, native authentication, and a health check which cannot
   report readiness from HTTP 200 alone.

The current core/recovery schemas implement none of those external service
transactions. Adding only a procd file would create an untracked boot artifact,
so this report does not propose a physical deployment.

## Frontend workflow evidence and gaps

Prior TEST 01.04–01.07 browser results are historical and remain in their
original reports. TEST 01.09 reused them without repeating accepted tests.
This assignment did not run an authenticated session of Fluidd v1.38.1 or
exercise upload-only, file-change notifications, metadata/thumbs, settings
persistence, auth/reconnect, macros, or camera behavior. The CORS preflight
does not establish any of these workflows.

The accepted camera design from TEST 01.07 remains the basis for Option 05;
this assignment did not install or activate it. Mainsail v2.19.0 and Camera
Support remain later numbered options and are not enabled ahead of Fluidd.

## Files changed and result

See [TEST 01.09 operation manifest](test-0109-operation-manifest.md) for the
planned paths and exact boundaries. No production source, recovery code, menu
capability, native printer file, service, configuration, macro, or process was
changed. Documentation now records the permanent macro policy, official asset
identity, read-only service-manager findings, and active lifecycle blockers.

**PASS:** pinned official release fetched and hashed; read-only target service
manager/source facts; read-only CORS preflight; macro policy recorded.

**FAIL:** none of the read-only checks failed.

**Offline regression:** 227/227 tests passed on Linux Python 3.9.25 and
227/227 on Linux Python 3.15.2 from a root-owned Linux-local clone of the
accepted source commit. No production code was changed; the existing suite does
not exercise active procd lifecycle behavior that has not been implemented.

**BLOCKED:** persistent Fluidd service lifecycle, independent active-service
recovery, and real Fluidd application workflows. No physical installation or
activation authorization was requested because the implementation and
recovery gates have not passed.

## TEST 01.09A addendum — implementation and physical update status

At that historical checkpoint, the manually activated UDISK lifecycle,
read-only Fluidd static server, ownership/runtime registry state, lifecycle
journal and recovery-v3 handler
are implemented on `development/stock-first`. The pinned official archive was
validated on Linux Python 3.9.25 and 3.15.2. Current tests pass 242/242 on
Linux Python 3.9.25; the 11-test lifecycle suite also passes there. The two
new source-binding tests pass on Windows Python 3.15.2. A full Linux Python
3.15.2 rerun is unavailable in this session. BusyBox 1.37 syntax and
ShellCheck passed earlier for the unchanged shell entry points.

ARMv7 execution is **BLOCKED** in the current Docker Desktop session because
both the cached ARM/v7 Python image and an ARMv7 Alpine image return
`exec format error`. No emulation registration or Docker restart was attempted.

The physical core update to 0.3.3-dev and recovery-v3 publication passed. The
approved manifest digest stayed `5beae24bdb0352fb4a809ef76d30c4bed1c3aa1e4213ed8034f39b72f07e8e73`; recovery v1/v2 remain, history validates, and stock/native
checks passed. The first Fluidd install attempt stopped before a feature
transaction because the installer requested its not-yet-installed
`features/fluidd/server.py`; post-failure checks found no feature files,
registry entry, process or journal. Source resolution now uses the exact
core-owned payload and its focused tests pass. The then-authorized corrected
retry was pending. The later automatic-service correction superseded that
package; it has not been deployed. Fluidd browser workflows and reboot
persistence remain untested. A second install attempt stopped before staging because recovery-v3
support was stale; the v4 migration and final retry remain pending. No native
service, macro, camera path or configuration was changed.

## Mandatory correction — automatic service management

The manual lifecycle and deferred-startup wording above is superseded. Current
offline code prepares core `0.3.4-dev`/recovery v5. Fluidd's independently
owned procd definition and exact registered boot links are installed on feature
enable, removed on disable, and managed across feature/core updates. Dependency
wait for UDISK availability, bounded respawn configuration, registry/integrity
checks and interrupted enable/disable/revert recovery have offline coverage.
The service definition is
generated from the repository-owned feature manager; no Creality service,
startup script, `rc.local`, nginx or system setting is changed. Fluidd has not
been physically installed. Do not call it production-ready until controlled
target service and reboot acceptance passes.

The init link can run before UDISK is mounted: its one procd instance remains
in a shell wait until the exact registered service manager file is readable.
The service runner then waits for transaction completion and verified feature
assets. Procd's `respawn 3600 5 5` provides a bounded retry window; it is not a
claim of successful target restart-loop behavior. No production service or
printer reboot was performed for this correction.
