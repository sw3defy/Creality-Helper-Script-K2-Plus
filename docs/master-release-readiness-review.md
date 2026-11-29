# Maintenance candidate independent review

Subsequent independent review withheld acceptance. Option 3 now refuses every mutation. The [corrective review report](corrective-offline-validation.md) records the rollback decision and original pin closure findings. Treat the phase results below as historical development evidence.

The offline development queue covered all nine phases. Release readiness remains blocked on independent acceptance of deployment scope and the required physical validation. No printer was accessed and no release was published.

## Review evidence

| Phase | Verified batch |
| --- | --- |
| 1 Bootstrap and fault handling | `5b981e8`. Whole-tree bootstrap refusal. ENOSPC and pre-restart rename failure. |
| 2 Moonraker | `e339a8b`. Canonical procd ownership, config and process checks, updater and idle refusals. |
| 3 Fluidd | `6f6ed67`. File-level publication and recovery prototype in tests only. Same-mount overlay kernel behavior is skipped under fixed Docker isolation. |
| 4 Mainsail | `9f227e6`. Official v2.19.0 commit-independent archive SHA-256 pinned. Ambiguous ZIP paths, symlinks and tampering tested. |
| 5 Options 4–16 | `920d4d6`. Per-feature evidence and direct refusal fixtures. Camera route and fix preserved. |
| 6 Tools and Option 29 | `c363651`. Unsafe manual actions blocked. Separate allowlisted, pinned update fixture remains test-only. |
| 7 Integration | `c9a90cc`. Mixed dependency and registry fixture. Production Python 3.9 grammar checked under a newer interpreter. |
| 8 Menu and documentation | `52be62f`. Nonrecursive navigation, EOF, action status, updated menu and maintenance README draft. |
| 9 Final review | The commit containing this report tests promotion failure with and without an independently re-created target. An unexpected target and existing backup are retained for review. |

The final PR comment records the exact clean candidate SHA, normalized input manifest hash, seven suite exits and known skip. The runner uses Docker Python 3.12, loopback-only networking, no pull, non-root execution, and a read-only source mount. Cross-device EXDEV was reproduced in the fixture. Kernel lower-layer copy-up, real overlay power-loss persistence, firmware-specific Python imports, and physical CFS, printing and camera stream behavior remain unverified. Mainsail directory renames still need exclusive maintenance access and a reviewed interruption procedure. Option 2 and Option 29 remain blocked.

## Deployment manifest and approval gate

The existing [pinned adopted deployment manifest and rollback plan](moonraker-option-1-final-safety-review.md) remains tied to `14f17ef1d10986a0eff828577826e396cdf56993`. Its 14 source paths are exact. This report does not authorize that pin or substitute the newer development head. On independent acceptance, produce a new signed-off candidate and compare that candidate's allowlist against the live installation's verified hashes and metadata. Deployment approval must identify the exact pin, allowlist, diagnostics and rollback scope. No other feature is included in the first deployment.

## Hardware validation checklist for a later approved session

1. Verify SSH target identity, board `CR0CN240110C10` and firmware `1.1.5.5`. Capture protected camera, CFS, stock config and canonical Moonraker fingerprints, including any retained baseline files.
2. Confirm idle state, zero queued work, safe temperatures, sufficient verified UDISK space and a writable mount matching the expected device. Confirm one canonical procd Moonraker instance, ready Klipper and native updater absent. Record the adopted ownership, registry, journals, KAMP and Timelapse baseline.
3. Independently verify the pin and payload and validate the staged Option 1 closure. Exclude other writers. Record original metadata and absence for each allowlisted file, verify hashes from a durable backup, and keep the manifests off-printer.
4. After separately approved promotion, run only adopted verification, retain the same Moonraker PID, and compare all pre/post protected and ownership fingerprints. A changed protected file, unknown state, pending journal or failed verification ends the test.
5. Use a separate approved fixture printer for fresh activation, owned rollback and reboot-persistence testing. Treat service interruption, reboot, actual printing, G-code, heating, motion and physical CFS tests as distinct owner approvals. Preserve the current adopted installation and existing dependencies.

For a failed or interrupted approved code promotion, freeze helper entrypoints. Match each path against the exact baseline and pin. Restore only verified changed files from metadata-preserving backups or remove exact newly introduced files when the baseline recorded absence. Leave independently changed paths and evidence intact. Recheck registry, health, camera, CFS and stock fingerprints before opening helper entrypoints again. Keep original backups.
