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

## TEST 01.09A addendum — Offline implementation status

The manually activated UDISK lifecycle, read-only Fluidd static server,
ownership/runtime registry state, lifecycle journal and recovery-v3 handler
are implemented on `development/stock-first`. The pinned official archive was
validated on Linux Python 3.9.25 and 3.15.2. The full regression suites passed
239/239 on each version. BusyBox 1.37 syntax and ShellCheck passed for the
unchanged shell entry points.

ARMv7 execution is **BLOCKED** in the current Docker Desktop session because
both the cached ARM/v7 Python image and an ARMv7 Alpine image return
`exec format error`. No emulation registration or Docker restart was attempted.

The exact pinned Fluidd v1.38.1 ZIP and `staged-only` manifest are staged
root-owned, mode 0600 under `/mnt/UDISK/.stock-first-staging/fluidd-v1.38.1/`;
parent directories are mode 0700. Post-stage digest, core/registry, no-feature,
reference manifest, history, retained recovery-v2, stock integrity and native
service checks passed. The ZIP was not expanded, installed or activated. No
core update, v2-to-v3 recovery migration, browser workflow or reboot test
occurred. Startup is manual; reboot-persistent launch is not implemented.
Physical core/recovery migration and Fluidd installation/activation remain
**BLOCKED pending exact owner confirmation**. Existing native services, macros,
camera paths and configuration were not changed.
