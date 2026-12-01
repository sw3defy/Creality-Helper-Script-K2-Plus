# Stock Reference & Recovery Library

Updated for TEST SR.01. This records the offline implementation; it does not
record a printer-side capture or authorize deployment or physical recovery.

## Layout and capture boundary

The device-specific library is a separate directory at
`/mnt/UDISK/stock-reference/<identity-sha256>/`, outside Helper Script
ownership. Each committed reference has an `original-rom/` tree, a separate
`working-snapshot/`, and a private manifest. The identity contains the
available model, firmware, platform and ROM build facts; unavailable values
remain `UNKNOWN`. Serial numbers, UUIDs, network addresses and raw CFS payloads
are not identity fields.

The ROM tree captures the mounted read-only ROM except virtual and temporary
top-level trees (`dev`, `proc`, `sys`, `run`, and `tmp`). The active snapshot
selects `/bin`, `/sbin`, `/lib`, `/usr/bin`, `/usr/sbin`, `/usr/lib`,
`/usr/local/bin`, `/usr/local/lib`, `/opt`, `/etc`, `/usr/share`, and the
specific native printer configuration and database paths under
`/mnt/UDISK/printer_data/`. It does not recursively copy UDISK, G-code, logs,
or the full user-data volume. `/usr/share` covers native Klipper, Moonraker,
Fluidd and application assets and Python environments located there; other
locations outside the selected paths are not covered.

File, directory and symlink metadata, source ownership, permission mode,
symlink target, and file SHA-256 are recorded. The copied content is verified
against the source, including permission modes. A ROM/active comparison records
scoped path, content, type and metadata differences. It does not determine
whether a difference is vendor-owned, user-created, or third-party; the active
snapshot is never labeled as original stock and no file is restored from it.
UDISK configuration and database paths are retained separately from the ROM
comparison.

## File-operation manifest

| Operation | Exact path scope | Guard and result |
|---|---|---|
| Install ownership | `scripts/stock-first-reference.py` is added at the exact Helper Script-owned path `scripts/stock-first-reference.py`. | Included in the core ownership manifest and hash validation; removed only through its registered path on Complete Uninstall. |
| First reference capture | ROM source `/rom` into `stock-reference/<identity>/original-rom/`; selected active roots above into `working-snapshot/`. | Read-only sources, path validation, ROM virtual-tree exclusion, free-space preflight, private stage, source/copy digest and mode checks, journaled publication, exclusive identity path. |
| Native database snapshot | `/mnt/UDISK/printer_data/database` into `working-snapshot/mnt/UDISK/printer_data/database.lmdb.tar`. | Uses the existing py-lmdb `Environment.copy()` API; missing target DB blocks production capture; non-LMDB database files fail closed without an explicit consistent-backup provider. |
| Reuse | Existing `stock-reference/<identity>/` only. | Validates manifest, content, identity, modes and exact path inventory. Invalid or partial references block and are not overwritten. |
| Interrupted capture recovery | Exact `.capture-<identity>.json.tmp`, `.capture-<identity>.json` journal, and its named `.reference-stage-<32-hex-nonce>/` directory. | Removes only a regular identity-scoped temporary journal owned by the library owner; validates the committed journal digest/schema/identity and exact private stage metadata before removing that named stage. Unknown files outside those reserved transaction paths are preserved. |
| Chronology | `stock-reference/history.jsonl`. | Private SHA-256 chained records with `fsync`; capture, detected ROM/active differences, reuse and interrupted-capture recovery are currently wired. The API defines other event types, but firmware-change, routine integrity, feature lifecycle and recovery events are not yet wired to their respective production paths. |
| External export | Caller-supplied existing private directory, into a child named by reference identity. | No overwrite; stage, verify manifest and hashes, then publish. Physical removable-storage testing remains outstanding. |
| Complete Uninstall | Only exact paths listed in the Helper Script ownership registry and exact journal/checker artifacts. | The external `stock-reference/` directory is outside the install root and is neither owned nor traversed. A synthetic regression verifies it survives Complete Uninstall. |

**Process note:** the operation manifest above was finalized after implementation
work had begun. The required pre-implementation manifest ordering was missed;
this document is an accurate retrospective manifest, not evidence that the
ordering requirement was met.

## Database and native evidence

The target's read-only native Python inspection reported py-lmdb 0.97 and an
available `Environment.copy()` method. The official [py-lmdb documentation](https://lmdb.readthedocs.io/en/latest/)
describes `Environment.copy()` as making a consistent copy. No database copy
was run on the printer. The method opens a read-only LMDB handle, but LMDB may
update transient reader-lock metadata; target runtime impact and service
coexistence require a controlled acceptance. The production capture path fails
closed if the known native database directory is absent.

The verified private ROM macro inventory contains 94 definitions, five with
leading underscores. Fluidd's [macro documentation](https://docs.fluidd.xyz/features/macros/)
says underscore-prefixed macros are hidden automatically. `94 - 5 = 89`,
matching the historical report of 89 uncategorized native Fluidd macros. This
explains the count difference; it is not evidence that macros are missing. The
native Fluidd `v1.30.0-f3e4ac3` asset comparison (153/153 files identical to the
official release) was previously accepted and was not repeated. Mainsail's
grouping, visibility and parameter behavior still needs pinned-build source
verification.

The direct read-only CFS follow-up found that native `box.py` loads a compiled
wrapper, `device_manager` is started by procd, and `refresh_device_status`
depends on it. No inspected interface provides a verified CFS mechanical
busy/idle interlock. The Klipper `box` state exposes connectivity and slot
information only. Recovery remains fail-closed for hardware-affecting actions
while CFS activity is `UNKNOWN`.

## Menus and recovery

Option 01 opens reference status. Historical menu options 01–29 shift to
02–30; historical test identifiers do not change. Option 31 is Revert to Stock
Creality and option 32 is Complete Uninstall. Revert removes or disables only
positively owned Helper Script components and never restores historical native
files. Complete Uninstall requires verified native recovery and leaves this
external library in place.

The initial capture is invoked as a bootstrap prerequisite before Helper
Script publication and uses separate consent from core installation. The
installed core's recovery code remains independently invokable and does not
require Moonraker, Fluidd or Mainsail.

## Offline verification

Synthetic reference tests cover fresh capture and reuse, distinct firmware
identities, pre-existing ROM/active differences, preservation of a native macro
file in both trees, insufficient space, traversal
and virtual path rejection, symlink/mode integrity, consistent-database
callback use, corruption detection, no-overwrite export, history-chain
tampering, interrupted journal-write and copy recovery, and post-publication
interruption reuse.
Recovery tests cover migrated menu routing and preservation of the external
library after simulated Complete Uninstall.

| Check | Result | Boundary |
|---|---|---|
| Complete project regression | **PASS 191/191**, Ubuntu WSL Python 3.14.4, Linux ext4 copy with root-owned test fixtures. | Offline synthetic tests only; no target or printer execution. |
| New reference/bootstrap source grammar | **PASS** under Python 3.9 grammar parsing; Python 3.15.2 also parsed the new Python source files. | Grammar/source parsing only; neither is a Python 3.9.25 runtime test or a full Python 3.15.2 suite run. |
| BusyBox recovery launcher syntax | **PASS**, installed BusyBox `ash -n` on `scripts/stock-first-recovery.sh`. | The shell launcher itself was not changed; syntax check does not exercise printer recovery. |
| ARMv7 Python execution | **BLOCKED/FAIL:** cached `python:3.9.25-alpine3.22` image, explicitly requested as `linux/arm/v7`, failed with `exec format error`. | No emulator configuration was changed or restarted. This is not a Python compatibility result. |
| Native Python 3.9 runtime suite | **NOT RUN:** no Linux Python 3.9 runtime is currently available in the active environment. | The printer's historical CPython 3.9.12 inspection is not a test of this code. |

## Remaining acceptance

- Create the reference on the target only under a separately authorized
  physical assignment; measure storage, LMDB and service impact, and verify
  recovery/power-loss behavior on the target filesystem.
- Run the complete regression suite on Linux Python 3.9.25 and the supported
  Linux Python 3.15.2 environment when available; restore ARMv7 execution before
  claiming target architecture coverage.
- Wire firmware-change capture, routine integrity, recovery and future feature
  lifecycle results into the history at their production call sites.
- Verify ownership/modes and complete ROM/active differences on a captured
  device-specific reference. No active printer snapshot has been produced.
- Verify the reference survives real Complete Uninstall and export to external
  storage; synthetic tests alone do not prove physical recovery.
- Verify full Fluidd and Mainsail macro groups/parameters against their exact
  builds while preserving native macros and settings.
- Identify a reliable native CFS-operation-idle source before permitting
  physical recovery, runtime switching or other CFS-affecting actions.
