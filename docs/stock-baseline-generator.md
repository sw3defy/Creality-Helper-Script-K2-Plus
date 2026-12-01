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
   each backup must also pass the same printer configuration and SAVE_CONFIG
   validation as the active `printer.cfg`. Nested files, directories, symlinks,
   hard links, and arbitrary printer-prefixed files are rejected.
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
   `auto_addr.mb_addr_table_uniids`, the four `input_shaper` fields,
   `box.cut_pos_x`, and the default `[bed_mesh default]` profile. The parser
   recognizes only Klipper's exact SAVE_CONFIG marker and generated-block
   notice, and accepts only native tab-indented multiline continuations.
   Unknown sections or keys, malformed or duplicate entries, repeated markers,
   and executable content after the marker stop generation. The four ROM
   input-shaper defaults may be commented only in `[input_shaper]`, preserving
   their original values, with the documented trailing blank line. Other main
   configuration edits stop generation.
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

## Runtime calibration-aware integrity

The schema-3 approved baseline and inventory remain byte-for-byte unchanged on
startup and core update. The V3.1 checker continues exact hash, owner, group,
permission, and file-type checks for protected ROM content, all five supporting
configuration files, and every previously inventoried configuration backup.
For `printer.cfg`, only a byte-hash difference whose active main section still
matches its own ROM template and whose SAVE_CONFIG block validates under the
rules below is classified separately as a validated native calibration delta.
Other differences remain integrity failures. No active file is restored or
rewritten by this process.

The bed mesh serializer was checked against the Creality Klipper code in the
private ROM reference and Creality's published
[F008 printer configuration](https://github.com/CrealityOfficial/K2_Series_Klipper/blob/main/config/F008/printer.cfg),
the Klipper [profile serialization and load implementation](https://github.com/Klipper3d/klipper/blob/master/klippy/extras/bed_mesh.py),
and the Klipper [configuration writer](https://github.com/Klipper3d/klipper/blob/master/klippy/configfile.py).
The accepted saved profile is exactly `[bed_mesh default]` with `version`,
`points`, `x_count`, `y_count`, `mesh_x_pps`, `mesh_y_pps`, `algo`, `tension`,
`min_x`, `max_x`, `min_y`, and `max_y`. Points must use the native six-decimal
row format, contain only finite numbers, and have dimensions matching the
profile counts. Counts, interpolation points, algorithm, tension, and bounds
are checked against the selected printer's own ROM `[bed_mesh]` settings; the
checker does not assume a universal mesh size or use saved mesh measurements as
allowlist values. The physical K2 Plus observation of a 9-by-9 profile is
covered by a synthetic fixture with synthetic point values. Klipper serializes
each point row with six decimal places, comma-space separators, and a two-space
continuation indent after the SAVE_CONFIG tab. The parser accepts that exact
indent and the zero-space continuation form observed in the archived native
tables; it rejects other indentation and numeric formatting. The private UDISK
archive available for this review did not contain the later physical bed-mesh
addition, so the exact indentation of those physical point rows was not
independently inspected from that archive.

Other saved calibration fields remain narrowly validated: input shaper types
must be native supported types and frequencies finite and positive; `cut_pos_x`
must be finite and within the ROM X-axis travel limits. The Creality
`auto_addr_wrapper.py` in the private ROM reference defines a four-entry
motorboard table, a maximum UNIID length of twelve bytes, and saves each entry
as `0xNN` bytes separated by comma-space. Its default unused-entry sentinel is
`0x00`. Klipper's saved-block reader removes the `#*# ` prefix; the actual
archived active config and backups show one tab followed by either zero or two
spaces before the first byte. The checker accepts only those two observed
indentation forms, exactly four rows, one to twelve uppercase hexadecimal byte
tokens per row, and the native comma-space delimiter. It does not flatten bytes
into IDs or reject repeated byte values. Address values are never displayed or
logged. The four archived rows use the native `0x00` sentinel for unused table
entries; no empty row was present. Empty rows remain rejected because their
semantics were not established by this source or archive.

The private UDISK archive was read-only inspected by streaming only
`printer.cfg` and its three timestamped backups. All four passed the corrected
validator offline against the matching F008 ROM template. The files contained
`auto_addr`, `input_shaper`, and `box` saved sections where present. One backup
had the verified two-space address-row form and one terminal blank line in its
main body; the checker accepts precisely one such terminal blank line. The
other backups and active file exercised the zero-space form. Their values and
device identifiers were not copied into tests or the repository. No archived
file contained the later physical bed-mesh profile, which is covered by the
source-matched synthetic fixture instead.

SAVE_CONFIG does not authorize edits to macros, movement settings, motor
safety, CFS settings, include directives, or other configuration.

Klipper's timestamped `printer-YYYYMMDD_HHMMSS.cfg` backup is accepted only as a
direct child regular file with a valid timestamp, root ownership, safe mode,
single link, and a complete configuration that passes the same ROM and
SAVE_CONFIG validator. Existing approved backups remain byte-hash protected;
new qualifying native-format backups are reported separately. A structurally
valid file is not cryptographic proof that Creality created it. This validation
establishes that its contents match the narrow supported native format; it does
not authenticate origin. Unrecognized or unexplained files and edits fail
closed. Integrity summaries count each distinct affected path once per issue
kind, even when both the protected-config reference and complete inventory
report the same file; the detail line combines those scopes.

The native print baseline remains mandatory: MR.55.09A single-color printing
passed 12/12 checks and MR.55.09B four-color CFS printing passed 13/13 checks.
Print quality and normal native calibration behavior are acceptance criteria;
users are not asked to regenerate an approved reference after normal printing.
