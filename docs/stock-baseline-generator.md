# Stock First baseline generation

`scripts/integrity/stock-baseline.py` creates a schema-3 candidate from the
read-only ROM and the active configuration directory. It does not install,
restore, or change printer files. Run it locally on the intended printer.
Candidate generation and finalization must run as root. Candidate directories
are mode 0700 and candidate files are mode 0600. Candidate files may contain
device-specific configuration and must remain private.

## Review flow

1. Run `python3 stock-baseline.py candidate --output /tmp/stock-candidate`.
   The command verifies the ROM mount is read-only, compares each protected
   live firmware root with ROM, fingerprints the firmware, identifies exactly
   one ROM template from the five supporting configuration files, checks the
   executable part of `printer.cfg`, and inventories the full active config
   directory. All six protected configuration files must be root-owned regular
   files with secure modes. Other additions stop baseline creation except
   direct, root-owned backups named exactly `printer-YYYYMMDD_HHMMSS.cfg`;
   nested files, directories, symlinks, and arbitrary printer-prefixed files
   are rejected.
   Firmware identity files are read only from the read-only ROM. The native
   `/rom/etc/os-release` form is accepted only as the relative symlink
   `../usr/lib/os-release`, resolving to a regular file beneath ROM through
   root-owned, non-writable parent directories. Legacy regular-file
   `os-release` references remain compatible; other symlinks are rejected.
2. Review `candidate.json` and the complete contents of every inventoried
   native printer backup. Every backup's exact content hash requires separate
   explicit approval; a timestamp is only a filename constraint. Calibration
   field names are recognized for review; hardware address values are never
   printed.
3. Independently review and record the displayed candidate, identity,
   configuration-hash, and backup-hash digests. The approval is for those
   exact bytes only. The supported native SAVE_CONFIG fields are
   `auto_addr.mb_addr_table_uniids`, the four `input_shaper` fields, and
   `box.cut_pos_x`. The parser recognizes only Klipper's exact SAVE_CONFIG
   marker and generated-block notice, and accepts only the native tab-indented
   multiline continuation for `auto_addr.mb_addr_table_uniids`. Unknown
   sections, fields, malformed or duplicate entries, repeated markers, and
   executable content after the marker stop generation. The four ROM input-shaper defaults may be commented
   only in `[input_shaper]`, preserving their original values, with the single
   documented trailing blank line. Other main configuration edits stop
   generation.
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

   `--approve-backups` is always required, including when its value is the
   displayed digest for an empty backup set. Finalization recomputes candidate,
   identity, protected config, backup, count, and calibration metadata, then
   revalidates live state immediately before publication. The existing output
   directory is never overwritten. The destination parent must already be a
   root-owned secure directory with no symlinked path components. Publication
   requires Linux `renameat2(RENAME_NOREPLACE)` and fails closed if unavailable;
   the published directory is mode 0700 and all four V3.1 files are mode 0600.

The utility fails closed on unknown or ambiguous templates, writable ROM,
firmware drift, unapproved executable configuration, unsupported filesystem
objects, and malformed or unexpected SAVE_CONFIG entries. Candidate approval
must be performed by a reviewer who has privately inspected the exact config
contents; hashes establish what was approved, not who reviewed it.
