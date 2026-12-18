# Option 12 — bounded native compatibility review

## Result

**BLOCKED for physical activation.** The installed native loader and startup
configuration do not satisfy the existing v71 activation gates. No activation,
restart, configuration change or hardware operation was performed. The v71
archive and installed baseline remain unchanged.

## Evidence

The review used the existing pinned, read-only SSH method, bounded file and
process inspection, native read-only status endpoints and the Klipper query
socket. It did not run a stock audit, recreate a reference, exercise a feature,
or inspect raw CFS payloads. The retained reference checksum sidecars matched;
this was not a comprehensive integrity audit.

| Gate | Direct observation | Consequence |
|---|---|---|
| Loader | The native entry point and component package match the approved reference. Source inspection found `importlib.import_module('components.' + component_name)` in the loader. The separate `server.py` required by v71 is absent. | The import mechanism exists, but the v71 file identity gate cannot pass. Loader source alone does not establish a successful component load. |
| Startup | One root-owned Moonraker process uses the native configuration beside the entry point. That configuration matches the reference in content and metadata. The v71 UDISK configuration path is absent, and the native configuration has no includes or timelapse section. | The v71 suffix would target the wrong file. Do not create the missing file or redirect startup. |
| Bytecode and paths | Neither the running command/environment nor the inspected native init definition establishes the `-B` / `PYTHONDONTWRITEBYTECODE=1` policy required by v71. The native code filesystem reports writable. | Importing an added module cannot be assumed free of bytecode writes. Do not add a link or change startup. |
| Native readiness | Moonraker reported Klipper ready with no failed components. Klipper reported standby, ready idle timeout, no pause or manual probe, and zero bed/extruder targets at the observation. | These are point-in-time indicators, not proof of mechanical idle. |
| CFS activity | The box object was present, but no verified native operation-idle predicate was available. | The existing safety gate remains unknown and must fail closed. Connectivity and slot presence do not prove CFS idle. |

The existing v71 code also requires Camera Support and encoder readiness. Those
activation-only checks were not repeated after the earlier gates failed.
No exact physical activation or rollback is offered for approval while these
preconditions fail. A future proposal must first establish a supported loader
and bytecode policy, the exact active configuration and ownership boundary,
and a reliable non-actuating CFS idle predicate. It must include the exact
original bytes and metadata, validated reversible change, independent recovery
and explicit owner approval for any native mutation or restart. The current
receipt-based v71 path must not be used against a different configuration.

## Boundaries

No CFS actuation, motion, heating, homing, calibration, printing, service
control, native modification, package transfer or installation occurred.
No v71 package was rebuilt. Frontend behavior, capture and performance remain
unverified. See the [candidate record](v71-timelapse-candidate.md) and
[separate-screen preparation](option13-helixscreen-preparation.md).
