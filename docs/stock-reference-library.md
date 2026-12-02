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
top-level trees (`dev`, `proc`, `sys`, `run`, and `tmp`) and the exact nested
`/mnt/UDISK` mountpoint under `/rom`. That empty mountpoint is recorded as
`capture_scope.rom_exclusions: ["mnt/UDISK"]`; the bounded native UDISK roots
below are captured separately from the active filesystem. The exclusion is an
allowlisted path, not a broad `mnt` exception. The active snapshot
selects `/bin`, `/sbin`, `/lib`, `/usr/bin`, `/usr/sbin`, `/usr/lib`,
`/usr/local/bin`, `/usr/local/lib`, `/opt`, `/etc`, `/usr/share`, and bounded
native roots under `/mnt/UDISK/printer_data` and `/mnt/UDISK/creality`.
`/usr/share` includes native Klipper, Moonraker, Fluidd, Creality application
assets, and runtime environments located there. The capture walks only these
explicit selections; it never recursively copies UDISK.

TEST SR.02's read-only target inventory confirmed persistent native roots at
`creality/userdata/config` (system and camera settings), `userdata/box` (CFS
and material state), `userdata/history` (print history and small thumbnails),
`userdata/fault_code`, `userdata/cloud` (private account state), `gui/config`
(GUI settings and small generated photos), and `produceInfo`. The device-manager
startup definition and its binary are in the captured OS roots; no separate
`/etc/config/device_manager`, camera, CFS, or box configuration file was found
in the inspected `/etc/config`. The native web/app services and supporting code
are covered by the selected `/usr`, `/etc`, `/opt`, and `/usr/share` paths.
These are source/path observations, not proof that every runtime dependency or
IPC caller has been captured.

During TEST SR.03, the first production capture attempt exposed that `/rom/mnt`
contains the UDISK mountpoint. The original walker correctly rejected copying
the UDISK root, but did not yet support recording that exact ROM-side exclusion.
The attempt stopped before staging any reference data and left only the library
serialization lock. The corrected walker prunes only `mnt/UDISK`, preserves
other `/rom/mnt` entries, and records the exclusion in the manifest.

A second target retry showed that the active root uses an overlay filesystem:
lower-layer regular files can report the squashfs `st_dev` while their merged
parent directory reports the overlay device. This is not sufficient evidence
of a nested mount. The walker now compares the nearest mount ID in
`/proc/self/mountinfo` and still rejects a true nested mount. The target retry
stopped before staging. The corrected walker was included in the successful
SR.03 capture below.

The subsequent target copy scan found two native `wpa_supplicant` Unix control
sockets beneath `/etc`. They are runtime endpoints and cannot be reproduced by
archiving. The bounded capture omits socket objects from the ROM/active
inventories, records their exact relative paths in private capture-scope metadata,
and verifies the socket set has not changed before publication. Other unsupported
special files remain fatal. The offline regression passed and SR.03 recorded
both socket exclusions in the committed manifest.

One target attempt then failed the final source-stability check after copying.
The journal and stage were removed. The exact changed path was not retained.
The current offline-tested rule ignores size and mtime only on a directory
containing explicitly excluded runtime sockets, while retaining ownership,
permission, child-file, and socket-set verification. The successful SR.03
package included this rule.

Later private read-only comparison identified active CFS and GUI state JSON
files that changed during the long capture interval. The CFS pair also changed
repeatedly during a short sample. A subsequent offline-tested revision allows
content, size and mtime variance only for the exact two CFS state files, the
specific GUI upload-offset file, and GUI pipe-state files with the documented
date-shaped filename. The copy still verifies each captured file's digest and
preserves/checks path, type, owner, group and mode; additions/removals and all
other file changes remain fatal. A private root-only manifest records the
changed relative paths. This makes the captured state a bounded point-in-time
snapshot; it does not claim that rapidly changing CFS records are mutually
transactional, and these files are never restored automatically. Offline
coverage is 28 targeted and 205 full regression tests on Python 3.9.25 and
3.15.2. The accepted physical capture recorded two changed paths and completed
the final rescan and independent reference validation.

## TEST SR.03 first physical device reference

The first device-specific reference was captured on the authorized K2 Plus
after the owner confirmed physical idle. The capture took approximately 17
minutes, using the target Python process elapsed-time observation shortly
before it returned; an exact monotonic start/end timer was not recorded. The
committed entry occupies 839,428 KiB on UDISK, leaving over 26 GB free. Its
validated manifest contains 11,885 ROM entries, 11,728 working entries, one
LMDB archive, two runtime socket exclusions, two allowlisted volatile working
paths changed during capture, and 386 scoped ROM/active differences. An
independent target validation recomputed and accepted the manifest and content
checks. The capture manifest itself remains root-only on the printer; no private
firmware data, user-state file contents, identity key or digest is published.

Moonraker remained HTTP responsive with Klippy `ready`, print state `standby`,
and native Fluidd HTTP 200 after capture. No native file, database, service,
configuration, calibration or hardware was modified. LMDB `Environment.copy()`
completed during live operation on this target. The two mutable CFS state files
were individually copied and hashed, but their values are not guaranteed to
represent one atomic point in time and are never eligible for automatic restore.
At capture time the Helper Script core was `0.2.0-dev`; after a separate owner
confirmation the transactional updater installed `0.3.0-dev`, validated all 11
source components against the accepted package, and preserved the approved
baseline. The production reference-reuse path validated and reused this library
entry after update.

The active scope also includes `printer_data/config`, the `printer_data/database`
LMDB snapshot, and `printer_data/certs`. It deliberately excludes UDISK logs,
delay-image/video media, local G-code, generated thumbnail media, OTA archives,
temporary point clouds, caches, generic AI/layer/timelapse user data, and the
existing `stock-reference-1.1.8.0` archive. The inspected target contained
large amounts of such generated or private data; those files are not needed to
identify native software and would inflate or expose the reference. The small
settings/history roots are kept with owner-only reference permissions; private
cloud and user state is retained for comparison only and is never automatically
restored. No active snapshot is evidence of original stock.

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
| First reference capture | ROM source `/rom` into `stock-reference/<identity>/original-rom/`, excluding the exact ROM-side `/mnt/UDISK` mountpoint; selected OS and native persistent roots above into `working-snapshot/`. | Read-only sources, explicit path validation, allowlisted mountpoint exclusion recorded in `capture_scope`, reject all other unexpected nested mount crossings and special files, preserve in-scope symlinks and hard links, hash source before/after copy, final membership/content rescan, block/inode headroom preflight, private stage and journaled publication; exclusive identity path. |
| Native database snapshot | `/mnt/UDISK/printer_data/database` into `working-snapshot/mnt/UDISK/printer_data/database.lmdb.tar`. | Uses the existing py-lmdb `Environment.copy()` API; missing target DB blocks production capture; non-LMDB database files fail closed without an explicit consistent-backup provider. |
| Reuse | Existing `stock-reference/<identity>/` only. | Validates manifest, content, identity, modes and exact path inventory. Invalid or partial references block and are not overwritten. |
| Interrupted capture recovery | Exact `.capture-<identity>.json.tmp`, `.capture-<identity>.json` journal, and its named `.reference-stage-<32-hex-nonce>/` directory. | Removes only a regular identity-scoped temporary journal owned by the library owner; validates the committed journal digest/schema/identity and exact private stage metadata before removing that named stage. Unknown files outside those reserved transaction paths are preserved. |
| Chronology | `stock-reference/history.jsonl`. | Private SHA-256 chained records with `fsync`; capture, ROM/active difference, reference reuse, firmware identity change, routine integrity checks, core installation/update failures and Revert/Complete Uninstall events are connected to current production paths. Feature install/update/removal has no production call site because all such menu entries remain locked; future implementations must append these events before reporting success. |
| External export | Caller-supplied existing private directory, into a child named by reference identity. | No overwrite; stage, verify manifest and hashes, then publish. Physical removable-storage testing remains outstanding. |
| Complete Uninstall | Only exact paths listed in the Helper Script ownership registry and exact journal/checker/history support artifacts. | The external `stock-reference/` directory is outside the install root and is neither owned nor traversed. The recovery transaction stages a hash-verified copy of the integrity checker, approved reference files, and history support before removing the registered copies; synthetic regression verifies the library survives. |

The TEST SR.02 pre-implementation manifest is recorded in
[stock-reference-operation-manifest-sr02.md](stock-reference-operation-manifest-sr02.md).
The table above is the final implementation mapping. The manifest documents the
future target sequence and explicit no-deployment authorization boundary.

## Database and native evidence

The target's read-only native Python inspection reported py-lmdb 0.97 and an
available `Environment.copy()` method. The official [py-lmdb documentation](https://lmdb.readthedocs.io/en/latest/)
describes `Environment.copy()` as making a consistent copy and warns that even
read-only opens modify the lock file. The reference therefore archives the
consistent database data but discards transient `lock.mdb` and excludes that
file from source-change comparisons. No database copy was run on the printer.
Target runtime impact and service coexistence require a controlled acceptance.
The production capture path fails closed if the known native database
directory is absent.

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
| Complete project regression before TEST SR.02 changes | **PASS 191/191**, Ubuntu WSL Python 3.14.4, Linux ext4 copy with root-owned test fixtures. | Historical SR.01 result; offline only. |
| TEST SR.02 complete project regression | **PASS 199/199** on Linux Python 3.9.25 and **PASS 199/199** on Linux Python 3.15.2, root-owned disposable ext4 copies under Ubuntu WSL. | Offline synthetic tests. One initial run was invalid because it ran as the unprivileged WSL user; the corrected root-owned run passed. No target capture or printer operation was run. |
| TEST SR.02 reference safety additions | **PASS** in the full suites: in-scope hard-link preservation, nested-mount rejection, source membership-change rejection, LMDB transient-lock exclusion, chained event ordering/concurrency, static uninstall gate, and existing interruption/export/integrity cases. | Synthetic fixtures only. Does not verify target filesystem mount topology, power-loss behavior, LMDB service coexistence, or physical recovery. |
| New reference/bootstrap source grammar | **PASS (SR.01 historical check):** Python 3.9 grammar parser and Python 3.15.2 source parse. | Superseded by the full 199/199 runtime suites under both Linux interpreters in SR.02. |
| BusyBox recovery launcher syntax | **PASS (prior DEV-ENV/TEST SR.01 evidence; not repeated)**, installed BusyBox `ash -n` on `scripts/stock-first-recovery.sh`. | Shell launcher is unchanged by TEST SR.02; no target shell was executed. |
| ARMv7 Python execution | **FAIL (SR.01 initial attempt; later resolved in DEV-ENV-03B):** cached `python:3.9.25-alpine3.22` first returned `exec format error`; after the authorized Docker Desktop procedure, actual ARMv7 container and cross-compiled executable checks passed. | SR.02 reused that completed result without restarting Docker. Emulation is not target hardware compatibility. |
| Native Python 3.9 runtime suite | **NOT RUN in SR.01; superseded in SR.02:** Linux Python 3.9.25 now passes 199/199. | The printer's historical CPython 3.9.12 runtime itself was not tested. |

## TEST SR.04 readiness

The `0.3.0-dev` Complete Uninstall would have removed the approved schema-3
baseline and inventory and deleted their temporary copies. Its bootstrap would
have generated a new schema-3 bundle for an absent installation. The installed
recovery entry point and bootstrap support also lay within the removal scope.
SR.04 stopped at preflight. See the
[failure register](project-knowledge/known-failures.md#test-sr04-preflight-blockers).

Future first captures report source scans, ROM and active snapshot copying,
native database copying when applicable, and verification phases in the terminal.
Existing reference reuse skips capture. SR.04 verified the progress change with
synthetic fixtures while retaining the accepted physical snapshot.

## Permanent approved integrity bundle

The root-only `approved-recovery-v1/<identity>/` sibling of the captured
identity directory contains the four original approved schema-3 files, their
review candidate files, and independently executable recovery support. Its
manifest binds those files to the firmware identity and build. Migration
stages byte-identical copies, verifies ownership, permissions and digests,
then publishes by atomic rename without overwriting an approved entry.

After Complete Uninstall, bootstrap verifies the existing capture and copies
the retained approved files into installation staging. It blocks reinstall
for an identity with prior core history when the original bundle is missing
or fails validation. Use of an approved bundle keeps the original schema-3
creation metadata and hashes intact. See the [recovery design](stock-first-recovery.md).

SR.04A verified this lifecycle on the printer. The approved files and committed
capture manifest matched their original digests after both Complete Uninstall
and reinstall. The independent checker passed with the installation absent.
The owner reported a working touchscreen, Creality Print connectivity, and native
camera preview at that point. The production reinstall reused the committed
capture, logged a reuse event, and completed in 165.12 seconds as measured by
bootstrap. See the [test register](project-knowledge/test-register.md).

## Remaining acceptance

- Verify recovery behavior during power loss on the target filesystem under
  a separately authorized procedure. SR.04A used offline fault injection.
- SR.02 passed the complete offline suite on Linux Python 3.9.25 and 3.15.2.
  DEV-ENV-03B restored and verified ARMv7 emulation. See the table above for
  those results and the SR.03 section for physical evidence.
- All currently implemented reference/core and recovery production paths append
  history events. Feature installation, update and removal paths do not yet
  exist; their menu options remain locked and they must use this API before
  becoming available.
- Verify export to external storage and the captured tree against any future
  native-format stock integrity acceptance.
- Verify full Fluidd and Mainsail macro groups/parameters against their exact
  builds while preserving native macros and settings.
- Identify a reliable native CFS-operation-idle source before permitting
  Revert to Stock, runtime switching, or other CFS-affecting actions. Complete
  Uninstall uses a separate static-file predicate that tolerates
  CFS UNKNOWN only while all features are disabled and print/pause/idle-timeout/
  probe/native-service/stock-integrity gates pass. The physical procedure
  also required the owner's idle confirmation and separate uninstall consent.

## TEST SR.02 target acceptance procedure

This procedure is prepared for a separately authorized physical assignment; it
was not executed in TEST SR.02:

1. Verify model/build and the existing approved reference, printer idle state,
   native services, current storage blocks/inodes, and current CFS status. Obtain
   the distinct reference-capture confirmation.
2. Capture the bounded ROM and active snapshot, including the native LMDB through
   its consistent-copy API. Measure before/after storage and inspect the private
   manifest in place. Compare hashes, ownership/modes, symlink targets, hard-link
   groups, mount roots, and recorded native configuration/CFS/history roots.
3. Check native Moonraker/Klipper readiness, Creality service/process health,
   print state, and CFS status before, during, and after capture. Stop and retain
   the journal on any source mutation, unexpected mount, integrity error, or
   unknown service impact. Do not restart services to make capture pass.
4. Repeat capture only as a read-only reuse check for the same verified identity;
   verify its manifest digest is unchanged and no file is overwritten.
5. On an offline ext4 copy, fault-inject interruption at journal, copy, verify,
   rename, and directory-sync points; confirm exact-stage cleanup and that a
   committed reference is immutable. A physical power cut is not part of this
   acceptance.
6. Export to owner-provided private media and verify hashes, modes, complete
   path inventory, no-overwrite behavior, and cleanup of only the transaction's
   staging directory.
7. Revert to Stock and Complete Uninstall each require a separate assignment.
   Revert requires reliable native CFS-idle evidence and verifies stock/native
   service state while preserving settings, calibration, CFS data, history, and
   G-code. Complete Uninstall may ignore only CFS activity UNKNOWN under its
   static-only preconditions; verify the library remains accessible and native
   service behavior is unchanged.

Read-only SSH checks, source capture, manifest comparison, and native service
queries are technically scriptable by Codex. The project owner must observe the
physical operating state and approve capture, media export, Revert, and Complete
Uninstall in their separate assignments. No printer operation is authorized by
this offline procedure.
