# Option 1 Moonraker Extensions development and regression

## Review scope

Branch `maintenance/2026-11-safe-update-audit`, PR #7. The starting commit was `d507b101ec9566999979ca8818e841761ff66cf2`. Development and test changes are in `b31e4e7186b1fd5101ee336394623d35855971fe`. This report is committed separately on the same branch.

The starting K2-MR-068 handoff recorded 21 of 23 passing scenarios. Reinstallation and production owned removal failed. The committed-interruption case established refusal only. Reviewed `2ed796ccf133d6281df9dbce174814f2ada01449` and `69e51853c02db682f9d3a625640c4e5be79905ca` and the preceding ownership, service and rollback history. The maintained suite now exercises those lifecycle cases through the Python entrypoints invoked by the menu. Its numbering is independent of K2-MR-068.

## Implementation

- Option 1 installation and removal share a nonblocking lock. The Python lifecycle owns the `.installed` update and preserves other registry entries. Installation verifies effective processing and runs the metadata check before marking the component installed.
- Owned removal restores only files identified by the active ownership record and backed by its verified installation journal. It verifies the restored service state and the inverse journal, clears the registry marker, and archives the ownership record. Original and inverse backups remain available. Adopted removal clears the marker and retains the adopted provenance and existing user corrections.
- New journals carry the operation, installed-service baseline, service script fingerprint and manifest hash, plus an ownership link for removals. With recognized fingerprints and a healthy, idle printer, a retry rolls back a pending transaction before attempting the requested operation. A committed transaction interrupted during registry or ownership updates is reverified and finalized. Unknown legacy pending or unclassified committed journals require manual review.
- Both operations refuse unsupported board or firmware, invalid journals, modified backups, unauthorized paths, and ambiguous ownership. Removal checks the registry and active Moonraker/Klipper dependencies for Timelapse and KAMP. Prompts identify when Moonraker may restart. Failed changes roll back using the saved originals and service state. A failed rollback restart leaves a pending journal.

### Files

- Menu entrypoint and orchestration. `scripts/moonraker.sh`, `scripts/moonraker_install.py`, `scripts/moonraker_remove_entry.py`, `scripts/moonraker_lifecycle.py`, `scripts/moonraker_removal.py`.
- Transaction, recovery and validation. `scripts/moonraker_activation.py`, `scripts/moonraker_journal.py`, `scripts/moonraker_ownership.py`, `scripts/moonraker_recovery.py`, `scripts/moonraker_service_guard.py`, `scripts/moonraker_transaction.py`.
- Tests and CI. `tests/test_moonraker_lifecycle.py`, `tests/test_safety.py`, `.github/workflows/safety-checks.yml`. Static checks were aligned with the existing Option 1 implementation and menu order. The Linux CI workflow runs the behavioral suite.
- This report. `docs/moonraker-option-1-regression-2026-11-28.md`.

## Regression evidence

Windows Python entries were Store aliases, the Python launcher was unavailable, and WSL listed only the Docker Desktop distro. The cached local Docker image supplied Linux Python 3.12.16. Tests ran with networking disabled, a read-only source mount and disposable Linux files. For the full suite the shell files were normalized to LF in a disposable container copy to account for the Windows Git checkout.

Run `python3 -B tests/test_moonraker_lifecycle.py` in a Linux checkout. The suite uses real filesystem transactions, modes, ownership metadata and locking, with mocked service and API responses, functional verification and preprocessor preparation. It exercises the actual config candidate preparation.

| Check | Result |
| --- | --- |
| Option 1 lifecycle integration | 25 passed, 0 failed |
| Existing migration planner | 5 scenarios passed |
| Static safety and shell syntax | Passed, including 21 shell files |
| Existing offline camera preservation | Passed. The test intentionally creates a duplicate ZIP entry and emits a warning. |

The lifecycle tests cover fresh install, adoption, repeat install and removal, reinstallation, metadata and registry preservation, committed and pending interruptions, restart and rollback failures, archive tampering, unexpected journals, unauthorized paths, lock contention, modified files and dependency refusals. They also compare protected camera and stock fixture contents after each scenario. The initial full-suite run exposed outdated static requirements for the old blocked Moonraker routes and superseded menu numbering. Those requirements were corrected and the full suite passed. No remaining isolated test failures were observed.

## Read-only live findings

**CANCEL_CHAMBER_FAN_SWITCH.** The June 2026 changelog lists the message as historical. The strict SSH scan at 20:57 UTC on 28 November found zero matching errors in the current Klipper log and five retained rotations. Moonraker's read-only command registry currently lists `CANCEL_CHAMBER_FAN_SWITCH`. No evidence of current recurrence was found in these sources. Log retention limits the observation. The command was never executed.

**Helper Script provenance.** The live directory has no detected Git checkout or explicit version file and its changelog says `Unreleased`. `helper.sh`, `install-maintenance.sh` and `scripts/system.sh` matched the starting HEAD blobs. The following hashes match older history, so the live tree cannot be assigned a single verified repository revision.

| Live file | SHA-256 | Matching local history change |
| --- | --- | --- |
| `scripts/moonraker.sh` | `610dd72392e41e77aefd869c4af64289094acf0b4370f39d40f318f5c2f7a4ba` | `0f85848e8b3d882a061575861e0d3fc6d4c7fd1c` |
| `scripts/moonraker_install.py` | `33c4896985494024a1dbfd026b644014982e06abc3f6efb7a41894518f2b3ddb` | `527ee8d4f02db71b7e579160e5a4301bd85991be` |

No printer files were modified during Assignment 002. There was no service interruption, reboot, G-code execution or deployment. The authorized key created during the previous assignment was already present.

## Safety limitations and proposed live validation

- The firmware gate allows board `CR0CN240110C10` and firmware `1.1.5.5`, based on the inspected printer. Local tests use a Linux filesystem and mocked activation. Exact firmware overlay rename and fsync behavior, interrupted power, fresh activation, reboot persistence, real camera delivery, physical CFS and printing remain unverified. Shared locking serializes Option 1; concurrent changes by unrelated scripts or external editors remain outside that lock.
- Automatic recovery requires identifiable journals, validated originals and candidates, the expected service script, and healthy, idle Moonraker and Klipper. When the API is unavailable or fingerprints are ambiguous, retain the backups and obtain a separate recovery review. Durable data under `/mnt/UDISK/helper-backups` includes original content, hashes and file metadata for restoration.
- Before any live validation, obtain owner approval for the exact deploy and test scope, and separate approval for service interruption, reboot, and any physical operation. Capture protected fingerprints, record ownership and registry state, verify backups and their recovery instructions, and confirm idle state, healthy services, safe temperatures, queue and free space.
- On this adopted printer, validate existing installation verification first, confirm that it needs no restart, and confirm that dependency protections refuse removal. Preserve the current adopted corrections, Timelapse, KAMP, camera, CFS and stock files.
- Validate fresh activation, owned removal, reinstallation and service rollback on a separately approved fixture printer with exact firmware and no protected dependencies. Compare fingerprints and metadata at each phase, confirm canonical single-instance Moonraker, ready Klipper, native updater absent, and verify object-processing metadata without starting or queuing a job. Keep recovery artifacts. Reboot and physical CFS or print validation require separate approvals.

Option 2 and live deployment are held for independent technical review.
