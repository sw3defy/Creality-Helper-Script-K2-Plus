# TEST SR.02 implementation and physical operation manifest

Status: prepared before TEST SR.02 implementation changes on 2026-12-02.
This document authorizes no printer-side mutation, capture, recovery, service
restart, or candidate activation.

## Repository changes planned

| Path | Intended operation | Validation |
|---|---|---|
| `scripts/stock-first-reference.py` | Harden selected-root traversal, mount-boundary and hard-link handling, source-change detection, storage preflight, durable staging, external export, and capture/history outcomes. | Synthetic tests for each path/type and injected failure; both supported Linux Python runtimes. |
| `scripts/stock-first-bootstrap.py` | Add evidence-based Creality persistent-state roots to the active snapshot; exclude bulk/private transient roots explicitly; record firmware/reference and integrity outcomes in the shared history. | Bootstrap tests with synthetic recorded path shapes; no printer paths used by tests. |
| `scripts/stock-first-recovery.py` | Record Revert and Complete Uninstall outcomes and distinguish hardware-affecting recovery preconditions from static removal only if the existing checks prove that separation safe. | Existing fail-closed recovery fixtures plus new event/safety tests. If safety cannot be established, retain the present gate and document the blocker. |
| `scripts/stock-first-menu.py` | Wire feature lifecycle history only where a production lifecycle call site exists; retain locked/unimplemented features as unavailable. | Menu and event-call tests. |
| `tests/test_stock_first_reference.py` | Add coverage for traversal boundaries, hard links, source mutation/membership change, preflight, failure history, and export fidelity. | Offline synthetic fixtures only. |
| `tests/test_stock_first_bootstrap.py` | Cover selected Creality state paths and firmware/integrity event integration. | Offline synthetic fixtures only. |
| `tests/test_stock_first_recovery.py` | Cover recovery history, Complete Uninstall predicates, interruption, and retained library behavior. | Offline synthetic owned-path fixtures only. |
| `docs/stock-reference-library.md` | Replace the retrospective SR.01 manifest with this pre-change manifest and document final capture scope, omissions, target limits, recovery distinctions, and acceptance procedure. | Review against source and sanitized current read-only inventory. |
| `docs/development-environment.md` | Record recovered runtime and ARMv7/BusyBox validation only if re-run in this assignment. | Runtime command records and result codes. |
| `AGENTS.md` | Update the recovery idle-state distinction for static Complete Uninstall and require future feature lifecycle events in the shared history API. | Rule/source consistency review. |
| `docs/project-knowledge/{test-register,verified-findings,architecture-decisions,known-failures,unresolved-questions}.md` | Record provenance, tests, stable inventory findings, design decisions, failures, and remaining target questions. | Cross-check all new claims to source, live read-only observations, or test output. |
| `C:\Users\Yimmy\AppData\Local\K2-Plus-Stock-First\private-records\TEST-SR02-read-only-inventory-2026-12-02.md` | Private, access-restricted, sanitized command/result record. Do not copy native values, credentials, IDs, or file contents into Git. | Confirm no secrets or raw device identifiers are present. |

## Implementation disposition

The table above is the pre-change authorization manifest. The following
dispositions record how the final patch followed it:

| Planned item | Final disposition |
|---|---|
| `scripts/stock-first-reference.py`, `scripts/stock-first-bootstrap.py`, `scripts/stock-first-recovery.py`, `scripts/stock-first-menu.py` | Implemented the listed bounded snapshot, durable reference/history, recovery, and failure-recording changes. |
| `tests/test_stock_first_reference.py`, `tests/test_stock_first_recovery.py` | Added the synthetic traversal, consistency, history, and recovery-gate tests. |
| `tests/test_stock_first_bootstrap.py` | Not changed: existing bootstrap coverage plus the full regression runs covered the affected paths; no distinct additional fixture was needed for this patch. |
| `docs/stock-reference-library.md`, `docs/development-environment.md`, `AGENTS.md`, `docs/project-knowledge/*.md` | Updated to record final scope, evidence, safety decisions, validation, and limitations. |
| `docs/stock-reference-operation-manifest-sr02.md` | Added this disposition section after implementation; the manifest itself was created before source edits. |
| Private sanitized inventory record | Kept outside the repository at the listed local path; no printer contents or identifiers were added to Git. |

The full repository suite passed 199/199 tests on Linux Python 3.9.25 and
199/199 on Linux Python 3.15.2. Printer capture, export, recovery, uninstall,
service operations, and runtime activation were not performed.

## Future target capture operation (not performed)

1. Through the independent recovery entry point, verify the approved model/build
   identity and an existing approved device-specific reference. Do not overwrite
   a committed identity. Obtain the distinct reference-capture confirmation.
2. Read-only inspect `/rom`, selected active OS roots, native service definitions,
   and these bounded persistent roots: `printer_data/config`, the documented
   native Moonraker database via its consistent-copy API, Creality
   `userdata/config`, `userdata/box`, `userdata/history`, `userdata/fault_code`,
   `userdata/cloud`, `gui/config`, `produceInfo`, and `printer_data/certs`.
   Preserve sensitive application data only inside the private root-only
   reference; mark credential/user/runtime state as snapshot-only and never
   auto-restore it.
3. Exclude `/dev`, `/proc`, `/sys`, `/run`, `/tmp`, log and delay-image trees,
   camera media, G-code, thumbnails if separately retained by the UI snapshot,
   OTA archives, point clouds, caches, the existing reference library, Helper
   Script install/diagnostic/test-backup paths, and any unverified mount or
   special file. Record exact exclusions in the per-device manifest without
   copying their contents.
4. Verify free blocks and inodes for staged trees, database snapshot workspace,
   metadata and rollback headroom. Verify source type/owner/group/mode/symlink
   target/hard-link relationship, mount identity, and stable path inventory.
   Reject special files and unexpected mount crossings. Publish only after
   content, manifest, and identity checks; fsync files and containing directories.
5. Verify the committed reference directly in place and compare its manifest
   against the live source. Do not extract an archive and do not restore any
   captured data. Measure actual storage delta.
6. Observe native service health, Moonraker/Klipper readiness, printer operating
   state, and native CFS status before, during, and after the read-only capture.
   If any impact or CFS activity is unknown, stop without recovery or service
   action and report the limitation.
7. Fault-inject interruption on an offline clone of the target filesystem
   format; verify the exact transaction journal/stage recovery and that committed
   references remain untouched. No physical power interruption is part of this
   read-only acceptance.
8. Export only to owner-provided private removable storage. Verify full
   manifest/hash equality and modes in place, no overwrite, and cleanup of only
   the operation's own temporary export directory.
9. Revert to Stock and Complete Uninstall require their own future authorization.
   Revert requires reliable print and native CFS idle interlocks because it may
   disable running services. Complete Uninstall may use a less restrictive
   interlock only after source review proves it can remove static owned files
   without affecting services, hardware, another transaction, or the independent
   recovery entry point; otherwise retain fail-closed CFS gating. Validate native
   services, stock integrity and preservation of settings/calibration/CFS,
   history and G-code before reporting success.

## Authorization boundary

The current assignment permits direct read-only SSH queries, local code and
documentation changes, offline tests, and Git publication to
`development/stock-first`. It does not permit target capture, reference export,
recovery, uninstall, service operations, or Moonraker/frontend activation.
