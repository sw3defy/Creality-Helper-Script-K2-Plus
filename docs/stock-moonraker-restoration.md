# Stock Moonraker detection and restoration

TEST 01.08 adds a read-only option 02 assessment. It does not repair or restart
Moonraker. Original Creality Moonraker remains the preferred authoritative
service; the pinned upstream candidate remains a separate fallback and is not
installed or started.

## Source of truth and classifications

The source for original native Moonraker is the device's independently
validated `original-rom/` tree under its Stock Reference Library entry. The
working snapshot is not an authority for original software. The read-only
classifier checks the reference history and manifest, compares the complete
active Moonraker source tree to that ROM tree, compares the service entry and
main configuration, inspects the single running process, and reads only the
loopback `server/info` API. It does not open the native database or call a
hardware API.

| Classification | Evidence rule |
|---|---|
| Original stock and verified | Approved ROM source and service/config match, one native entrypoint is running, and required native API components and Klippy readiness pass. Extra files are reported and preserved. |
| Original stock but damaged | Original source provenance matches, but an expected source file is missing or native runtime readiness/process is explicitly unhealthy. |
| Modified stock | A required source, service, or configuration file differs from the original ROM, or the process layout is not the single native instance. |
| Third-party replacement | Exact source files match a pinned, independently identified third-party release manifest. TEST 01.08 adds a fingerprint for official upstream Moonraker v0.11.0. Other unrecognized replacements remain modified or unknown; a version string alone is not proof. |
| Missing | The approved reference is valid but the native Moonraker source tree is absent. |
| Unknown or unverifiable | The reference, process, API, or other required facts are absent, unsafe, or contradictory. |

The installed server's `moonraker_version` field can be `?`; when so, the
classifier reports the version as `UNKNOWN`. The native API version is a
separate value and is not substituted for the software version.

## Current target check

TEST 01.08 used the existing pinned root SSH identity and read-only commands.
The native `/server/info` response reported API 1.0.5, Klippy connected and
`ready`, no failed components, and no warnings. One process used the original
`/usr/share/moonraker/moonraker.py` entrypoint. A bounded comparison found 106
expected entries and 107 active entries under the Moonraker source tree: all
106 original entries matched the read-only `/rom` source, with one additional
backup file. The init script, main Moonraker configuration, and entrypoint
matched their ROM counterparts. The additional backup file was preserved and
was not adopted as original stock.

The healthy/no-operation path is therefore **PASS (read-only target
observation)**: original native Moonraker is already operating and no reinstall
or restart is needed. The API reports software version `?`, so its exact
Moonraker software version remains `UNKNOWN`; API 1.0.5 is verified separately.
The 0.3.2-dev core update subsequently installed the read-only option-02
classifier. Its read-only `inspect_installed` function then returned
`ORIGINAL STOCK AND VERIFIED`, software version `UNKNOWN`, API 1.0.5, and one
additional Moonraker backup path, which remained untouched. The interactive
menu itself was not separately observed. Native Moonraker was not restored or
restarted.

## Restoration boundary

Restoration is not currently offered. The checker can distinguish an exact
upstream v0.11.0 source tree from the known original ROM; source changes for
other third-party versions cannot always be attributed more specifically than
modified/unknown. A restore package may be assembled only from the verified
original ROM or an authenticated official source, never from active files.

Before a future restoration can be enabled, it must prove all of the following
for the selected device and exact firmware identity:

- The complete runtime and native dependencies are covered by the original
  ROM source, not only the Moonraker Python tree.
- Database format/version compatibility is established without opening a
  database using an incompatible Moonraker. Native Moonraker uses LMDB schema
  1; the retained v0.11.0 alternative uses SQLite schema 2 and must never share
  or migrate the native database.
- User Moonraker configuration, authentication, camera settings, history,
  G-code, calibration, CFS state, and network settings are preserved. Any
  differing live configuration must block byte-for-byte restoration unless a
  separately verified preservation strategy exists.
- A complete pre-restoration recovery copy is verified before mutation, and
  the transaction can recover from every interruption boundary.
- An independent recovery entry point remains available if Moonraker is
  stopped or fails to start.
- A reliable native safety interlock proves printing and all CFS mechanical
  work are idle before service-affecting changes. The current K2 Plus CFS
  mechanical-idle state is `UNKNOWN`, so service restoration remains locked.
- Post-restoration native service health, API, Klipper, stock integrity and
  exact source bytes pass before success is reported.

No database migration, file repair, dependency installation, service restart,
or native setting modification occurred in TEST 01.08. The stock reference and
the active snapshot remain evidence only; neither is automatically restored.

## Offline evidence and limitations

`scripts/stock-moonraker.py` implements fail-closed read-only classification.
The source inventory never follows directory symlinks and never deletes
unmatched files. The v0.11.0 recognition manifest records the official tag
commit, the existing pinned upstream archive digest, and hashes for 75 source
files. Recognition also requires the active tree to contain exactly those
files and their parent directories, with no unlisted entries. It is an identity
index only; no upstream code was copied into the Helper Script package.

Synthetic classification fixtures cover healthy stock, extra unowned files,
missing files, changed files, an exact pinned third-party source, failed
runtime health, missing installation, and unavailable evidence. They do not
prove that a restoration is safe or that every third-party Moonraker release
can be identified.

Frontend and camera installation remain locked. The retained recovery bundle
now has feature-aware v2 support beside immutable v1 support; offline
interruption fixtures and direct target verification pass. The official browser UI
coverage gaps, active feature lifecycle, and
independent service startup design remain separate release blockers. See the
[TEST 01.08 operation manifest](test-0108-operation-manifest.md) and
[development menu specification](menu-specification.md).
