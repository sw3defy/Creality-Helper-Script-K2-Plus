# Stock First baseline generation

`scripts/integrity/stock-baseline.py` creates a schema-3 candidate from the
read-only ROM and the active configuration directory. It does not install,
restore, or change printer files. Run it locally on the intended printer.
Finalization must run as root so the published references satisfy the V3.1
ownership checks. Candidate files may contain device-specific configuration
and must remain private.

## Review flow

1. Run `python3 stock-baseline.py candidate --output /tmp/stock-candidate`.
   The command verifies the ROM mount is read-only, compares each protected
   live firmware root with ROM, fingerprints the firmware, identifies exactly
   one ROM template from the five supporting configuration files, checks the
   executable part of `printer.cfg`, and inventories the full active config
   directory.
2. Review `candidate.json` and the complete contents of every inventoried
   native printer backup. Calibration field names are recognized for review;
   their values are never printed. A timestamped backup filename is not a
   trust signal.
3. Independently review and record the displayed candidate, identity,
   configuration-hash, and backup-hash digests. The approval is for those
   exact bytes only. The supported native SAVE_CONFIG fields are
   `auto_addr.mb_addr_table_uniids`, the four `input_shaper` fields, and
   `box.cut_pos_x`; unknown sections, fields, malformed entries, or duplicate
   entries stop generation. Approval does not make other config changes
   acceptable.
4. Finalize only after approval:

   ```sh
   python3 stock-baseline.py finalize \
     --candidate /tmp/stock-candidate \
     --output /mnt/UDISK/stock-reference/approved-2026-11-30 \
     --approve-candidate CANDIDATE_SHA256 \
     --approve-identity IDENTITY_SHA256 \
     --approve-configs CONFIG_HASHES_SHA256 \
     --approve-backups BACKUP_HASHES_SHA256
   ```

   Omit `--approve-backups` only when there are no native printer backups.
   Finalization recomputes live state immediately before publication and
   rejects any change since candidate creation or review. The output directory
   must be new; publication stages and fsyncs all four schema-3 baseline and
   inventory files before one directory rename. The V3.1 checker accepts the
   generated baseline and inventory paths and their `.sha256` companions.

The utility fails closed on unknown or ambiguous templates, writable ROM,
firmware drift, unapproved executable configuration, unsupported filesystem
objects, and malformed or unexpected SAVE_CONFIG entries. Candidate approval
must be performed by a reviewer who has privately inspected the exact config
contents; hashes establish what was approved, not who reviewed it.
