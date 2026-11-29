# Option 1 final transaction safety review

Assignment 003 reviewed the code following `61ba25f1d5b8747503a2689d51ea32808bf4d117`. The pinned implementation for the proposed deployment is `14f17ef1d10986a0eff828577826e396cdf56993` on `maintenance/2026-11-safe-update-audit`. This plan requires independent review and separate owner approval before execution.

The later [pin closure audit](corrective-offline-validation.md) found that the exact archived shell files contain CRLF and fail Linux shell validation as-is. Treat this pin as historical evidence. A future reviewed payload must have a verified byte manifest and a passing exact-payload test. The pin itself remains unchanged.

## Findings and fixes

| Boundary | Verified behavior |
| --- | --- |
| Candidate planning and backup | The plan binds to file snapshots. Changed sources are refused before backup or replacement. A crash before publication of the pending marker leaves preparation artifacts and no managed file writes. |
| Replacement and rollback | Each replacement checks content and metadata just before the write and checks for a changed file identity after staging and fsync. Recovery validates both the current state and the backup immediately before restoration, then rechecks restored files after service verification. Unexpected edits halt recovery and leave the journal available for review. |
| Journal parsing and publication | Pending markers are published atomically. Truncated or conflicting markers, duplicate JSON keys, invalid record schemas, unexpected paths, symlinks and changes to a validated manifest are refused. A failure after commit can be finalized on retry when the operation and ownership are identifiable. |
| Registry and retirement | Registry replacement checks the captured file identity and verifies the resulting marker. A conflicting retirement link blocks registry removal. A valid link is durable before the marker is cleared, so retry can complete archival. The old alternate mutation helpers were removed after confirming no repository callers. |
| Menu and installation | Option 1 has one confirmation. It reports failure and the child exit status, and keeps the interactive menu available. The maintenance installer validates both Python entrypoints and their imports against the new tree before staging, where old files could otherwise hide a missing module. |
| Adopted verification | `--verify-adopted` checks firmware, adopted ownership, journal state, the existing registry marker, corrected files, effective settings and metadata generation. It uses a temporary metadata fixture and does not reconcile state or restart Moonraker. |

All four Docker suites passed using the cached Linux Python 3.12.16 image, no networking, and disposable fixtures. The source mount was read-only. Shell files were normalized to LF in the disposable copy for the Windows checkout. The lifecycle suite passed **38 of 38** cases, up from 25. The migration planner passed five cases, the static safety and shell checks passed, and the camera preservation suite passed. Its duplicate ZIP entry warning is expected. The maintenance installer also passed `sh -n`.

The final stat check and rename are separate Linux operations. Option 1 serializes its own transactions, but an unrelated process writing in that interval can still race. Keep other writers stopped during any approved change. Hardware activation, power-loss behavior on the printer, and recovery when the printer cannot establish a healthy idle service remain outside this evidence. Retain and escalate ambiguous journals or backup changes.

## Pinned deployment plan for the existing adopted installation

This is a targeted Helper Script code refresh. The current printer has adopted Moonraker corrections with KAMP and Timelapse present. Use a local workstation checkout of the exact commit above and the independently approved manifest. The whole-tree maintenance installer follows a branch and can replace tracked local assets. The deployment below uses an exact allowlist instead.

1. **Authorize the scope and take a read-only baseline.** Confirm strict pinned-host SSH to `K2Plus-DE6C`, board `CR0CN240110C10`, firmware `1.1.5.5`, idle printer, no queued jobs, safe temperatures, and sufficient space for persistent backups and the staging data. Confirm exactly one canonical procd Moonraker instance, ready Klipper, no API warnings or failed components, native Update Manager absent, adopted ownership, and one `moonraker_extensions` registry entry. Record KAMP and Timelapse registry and runtime state. Inventory the journal area. Stop on any pending, unclassified, conflicting or unfamiliar journal or any unexpected local edit. Close all Helper Script sessions and exclude other writers for the maintenance window.
2. **Build the allowlisted payload off-printer.** Verify the commit with `git rev-parse --verify 14f17ef1d10986a0eff828577826e396cdf56993^{commit}`. Use `git archive` with that exact commit and the paths below so shell bytes come from Git rather than the Windows working tree. Generate SHA-256 for every path and record the full commit plus path/type/mode manifest. Compare the package against the reviewed Git blobs. Include `install-maintenance.sh` only in the offline validation materials, where its `--check-option1 TREE` mode can validate the staged tree without installing it.

   ```text
   helper.sh
   scripts/moonraker.sh
   scripts/moonraker_activation.py
   scripts/moonraker_candidates.py
   scripts/moonraker_install.py
   scripts/moonraker_journal.py
   scripts/moonraker_lifecycle.py
   scripts/moonraker_ownership.py
   scripts/moonraker_recovery.py
   scripts/moonraker_removal.py
   scripts/moonraker_remove_entry.py
   scripts/moonraker_service_guard.py
   scripts/moonraker_service_recovery.py
   scripts/moonraker_transaction.py
   ```

3. **Back up and stage before promotion.** Under a unique directory on `/mnt/UDISK/helper-backups`, preserve the existing allowlisted files, their owner/group and mode, the absence of any missing paths, and a verified pre-change hash manifest. Keep a copy of the manifests off-printer. Record SHA-256 and metadata for `.installed`, adopted ownership, original journal/backup inventory, the corrected Moonraker config and module, canonical startup entries and the protected stock, CFS and camera baselines. Include existing camera scripts, go2rtc configuration, injected blocks and nginx configuration. Save prior `/tmp/K2-MR-*.sha256` baselines to persistent approved storage if available. Verify backups byte for byte and confirm each target is a regular file or absent, with no symlink components. Stage the payload separately, verify its hashes, and validate its syntax and import closure with the printer's `python3` using `--check-option1`. Supply an unchanged copy of the live `scripts/system.sh` for this check. If the printer lacks the required interpreter or any import fails, stop before promotion.
4. **Promote only the approved files.** With the same exclusion of other writers, recheck each pre-change hash, existence and metadata. Write same-directory temporary files, preserve existing modes and ownership, and use reviewed modes and ownership for new files. Verify the staged bytes, fsync, and replace each path atomically, then fsync its parent directory. Keep a persistent record of the exact targets and the per-file promotion results. An interrupted batch can contain both old and new files. Keep all Helper Script entrypoints closed until every path matches the approved package or the original backup. Do not promote camera or stock files, change the installed registry, or write a source-commit marker that would imply the full mixed tree matches this pin.
5. **Validate adoption without activation.** Verify the promoted hashes and execute only `python3 -B /mnt/UDISK/helper-script/scripts/moonraker_install.py --verify-adopted`. This checks the existing corrections and preprocesses a temporary test file without uploading, queuing or executing it. Compare pre/post protected hashes and registry and ownership records. Confirm canonical single-instance Moonraker with the original PID, ready Klipper, loaded Timelapse, available KAMP, and native Update Manager absent. An unexpected result stops the validation. Keep the original working corrections in place.

## Rollback after an interrupted or failed deployment

Keep all Helper Script entrypoints closed. Confirm identity, maintenance conditions and the pre-change backup hashes again before any rollback. Classify every allowlisted destination as unchanged, promoted with the exact pinned hash and metadata, or independently changed. Leave unchanged paths alone. Restore a promoted pre-existing file only from its verified backup with the original mode and owner/group, using the same flush and per-file atomic replacement. Remove a newly introduced path only if the verified baseline records it as absent and its current bytes and metadata match the approved deployment. Stop on a third state and retain all versions for review.

Confirm every restored path matches the recorded baseline and compare the registry, ownership, backups, stock, CFS and camera fingerprints again. Repeat read-only service health checks. The rollback covers Helper Script files and needs no service restart. Retain deployment and rollback evidence. If any step would require changes outside the approved allowlist, a service interruption, reboot, motion, heating or G-code, stop for separate approval.

No live printer changes, service interruptions, reboots or G-code execution occurred during Assignment 003. Only the code and this review plan are proposed for review.
