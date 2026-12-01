# Unresolved questions

Updated 2026-12-01. These items remain open unless evidence is linked and the
test register is updated.

## Creality-compatible Moonraker candidate

- Which exact upstream v0.11.0 behavior changes are necessary to preserve
  Creality Print discovery and its request/response expectations? The historical
  upstream test summary does not establish successful Creality Print use; do not
  infer compatibility or invent protocol behavior.
- What are the complete proprietary caller paths and expectations for Cloud,
  touchscreen, device manager/app server, CFS, native socket, subscriptions,
  websocket/authentication, file upload/metadata/readiness, camera, OpenWrt,
  procd and database access? Source unavailable means unresolved.
- Which v0.8-to-v0.11 changes are required Creality deltas versus ordinary
  upstream development, platform adaptation, obsolete behavior, or unresolved
  attribution? Preserve evidence and label uncertain origin rather than
  guessing.
- Can the candidate support the exact selected Fluidd and Mainsail official
  builds without enabling unsafe machine, firmware-update, configuration-write,
  or destructive database controls? Offline source/API checks are not client
  acceptance.
- What isolated candidate install layout and process boundary can be exercised
  on the target without changing native service/startup/configuration or sharing
  native sockets, state, dependencies, or files? This assignment remains
  offline; no process will be started on the printer.
- Does ARMv7 emulation remain operational after Docker Desktop restart in the
  current environment? Prior failures reported exec-format errors; no successful
  current execution is established by this cleanup pass.
- Can a supported Python 3.9-compatible upstream base or carefully maintained
  backport be produced without losing v0.11 security and API correctness? The
  selected v0.11.0 source explicitly requires Python 3.10 or later.
- What exact official Fluidd and Mainsail production builds and API paths should
  be used for a synthetic end-to-end candidate harness? The existing source
  inventory is not a full-build runtime result.

## Evidence gaps

- The exact Creality Moonraker upstream ancestor and vendor patch attribution
  remain unknown.
- The complete raw MR01–MR43 packet and a Moonraker database migration
  acceptance result were not recovered in the inspected project knowledge.
- The full proprietary touchscreen, Creality app-server, device-manager and
  Creality Print caller graph was unavailable; no new network trace was taken.
- Some historical operator reports do not retain raw logs in this repository.
  Their summarized outcomes remain historical, not independently reproduced.
- CFS initialization regression causation after a prior add-on install is
  unresolved. Do not change startup, macros or CFS configuration to test a
  hypothesis without separate approval.
- Full Fluidd/Mainsail panel behavior, macro execution, safe fan sliders,
  Timelapse behavior, and printing/CFS safety after any Moonraker candidate or
  future frontend change
  require a later specifically authorized physical acceptance phase.
- The opaque MCU/CFS firmware safety implementation and target resource
  headroom for an always-on agent have not been independently measured.

Update this list when an item is resolved with evidence, not merely when an
implementation or synthetic fixture exists.
