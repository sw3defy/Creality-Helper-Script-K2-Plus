# Verified findings

Updated 2026-12-01. This document distinguishes historical physical reports,
source review and offline evidence. It does not authorize printer access.

## Native Moonraker and Creality integration

- The reviewed firmware 1.1.8.0 stock archive contains Creality Moonraker based
  most closely on the sampled upstream v0.8.0 source. The exact fork point is
  unknown. Python file/AST comparison is a source inventory, not vendor
  attribution.
- The stock configuration and service records reviewed show the native
  Moonraker service loads its original configuration, which includes the
  UDISK-side extension configuration. An earlier Helper Script replacement of
  the canonical startup entry launched duplicate Moonraker processes and
  caused address-in-use errors; that was recovered in a historical printer
  test. Never run an extension-only configuration as a second Moonraker.
- The archived source has no Creality CFS-specific Moonraker component or
  endpoint. Native Klipper provides the `box` object; generic
  `printer.objects.query` and subscription methods carry it through Moonraker.
  The supervisor supplied MR55.08D.4/.5 summaries agree, but are not new
  runtime checks.
- The permanent source requirements designate `fw_printenv version` as the
  primary native firmware source and top-level `sys_version` as a secondary
  cross-check. A detected valid primary value is displayed even if untested or
  in disagreement; a pending OTA target is not an installed version.
- CFS connection count, slot capacity and filament presence are separate facts.
  Only verified unit state/type/version patterns count as connected; unknown or
  contradictory state remains unknown/contradictory. Never infer loaded
  filament from color/material metadata, or emit serial, UUID, RFID or raw
  `box` payloads.

## Source-level compatibility

- The checked-in [Moonraker comparison](../moonraker-comparison.md) and
  [symbol delta](../moonraker-v080-symbol-delta.md) identify missing optional
  methods used by some current Fluidd/Mainsail pages. Basic printer-object,
  G-code and print lifecycle APIs are shared in the compared sources; this is
  not proof that every panel or action is compatible.
- Native file-watcher/upload timing, metadata and path handling, machine
  provider behavior, update routes and DB schema differ from upstream. Native
  LMDB/schema 1 must not be shared with a newer SQLite/schema 2 runtime.
- Moonraker's optional component loader imports modules from its
  `moonraker.components` package and optional components are enabled via a
  Moonraker configuration section. Its separate external Agent API supports
  independent processes over WebSocket or local Unix socket; clients call an
  agent through `server.extensions.request`. This API does not silently add
  arbitrary top-level native Moonraker endpoints.
- Stock configuration has object processing disabled, machine provider `none`
  and queueing disabled in the archived build. Preserve those values unless a
  separately approved change analysis proves need and safety. Do not implement
  machine/update/config-write/database mutation proxies to make UI pages look
  available.

## Pinned Moonraker candidate findings

- The pinned upstream v0.11.0 tag declares Python `>=3.10`, while the
  recorded native Moonraker environment is Python 3.9.25. An isolated uv
  compatibility dry-run confirms Python 3.9.25 is rejected. This is a source
  metadata finding, not target-device execution evidence.
- Upstream v0.11.0 `KlippyAPI.start_print` defaults `wait_klippy_started` to
  false. The native implementation waits for Klippy readiness before sending
  `SDCARD_PRINT_FILE`. The offline candidate patch restores a true default while
  retaining explicit false for internal lifecycle callers; two synthetic tests
  verify the call order and opt-out. This does not establish native integration
  or target acceptance.
- Moonraker v0.11.0 uses SQLite schema 2; the compared native/v0.8 database is
  LMDB schema 1. Candidate state must be independent; native database reuse or
  migration is prohibited.
- Upstream v0.11.0 registers host reboot, shutdown, service-mutation, and
  sudo-password endpoints even when its machine provider is `none`; its base
  reboot/shutdown implementation invokes host commands. The offline candidate
  patch gates those registrations and remote methods behind a default-false
  option. The candidate profile also disables writes to its config root. Static
  AST/profile tests verify these settings; no Moonraker server was started.

## Offline project findings

- The current Stock First bootstrap already contains tested read-only firmware
  and CFS summarization logic. Reuse its classifier instead of introducing a
  second CFS interpretation.
- The current core installer writes only exact Helper Script-owned paths into
  its schema-1 registry and uses transaction staging, integrity preflight and
  post-publication verification. Optional features remain locked pending
  individual validation.
- Historical option-1 lifecycle code in the original Helper Script development
  branch has substantial offline transaction/recovery coverage. It does not
  become Stock First-compatible automatically: earlier behavior modified
  Moonraker configuration/runtime paths and startup/service state. Reuse only
  components that pass the current stock-preservation rules.
- The current compatibility recommendation is to preserve one native
  Moonraker, adapt Fluidd/Mainsail separately, and expose narrowly scoped
  optional read-only data only where a supported interface exists.

## Evidence references

See the test register for historical K2-MR reports, supervisor-supplied
acceptance summaries and offline results. Original detailed records are in the
historical validation repository; private reference archives stay outside this
public repository.
