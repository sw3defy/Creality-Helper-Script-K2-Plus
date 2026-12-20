# Option 17 — GitHub Configuration Backup

Option 17 is opt-in. It keeps a private local Git history and can synchronize
selected configuration to a private repository you own. Option 19 remains an
independent full local backup, and Option 20 reviews selected files for recovery.

## Set up

1. Create a private GitHub repository under your account and initialize it with
   a README. Create a fine-grained token limited to that repository with
   Contents read/write access. Install Option 14 with Git; add age there if you
   want encrypted recovery.
2. Open Option 17 and enter the repository HTTPS URL and the token at the
   private prompt. The helper verifies access and privacy. The token is stored
   in the root-only feature settings outside the backup history.
3. Choose readable, encrypted or both. Review the listed files locally and
   select them separately for each mode. Screening excludes likely credentials
   and is not exhaustive. Inspect readable files for secrets before consenting
   to upload. For encrypted recovery, provide an age public recipient and keep
   its private identity and a separate recovery copy off the printer.
4. Confirm the initial backup and upload. Automatic backups require a separate
   confirmation and can use a time interval or detected changes. Use the menu to
   change selections, disable scheduling, or disconnect. A failed remote sync
   preserves local history for a later attempt. Unchanged data creates no new
   commit. Conflicting remote history is never force-pushed.

Readable mode publishes selected screened text for GitHub diffs. Encrypted
mode uploads ciphertext for selected recovery files. GitHub visibility is
checked before writes; keep the repository private. Credentials and private age
identities must never be selected for backup. New files require selection.

Use the history or recovery action to select a version. Recovery imports a
private review archive for Option 20; it does not apply native configuration.
Native restoration remains subject to its separate safety and approval gates.
Disconnecting preserves local and remote history. No live repository or printer
configuration has been used to validate the v94 menu changes.
