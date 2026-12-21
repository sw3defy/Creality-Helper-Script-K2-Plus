# Direct Git execution

Core 0.3.93-dev / recovery v96 is the offline migration candidate for the
installed v95 baseline. The first migration uses the existing guarded updater.
After it, select **27 — Updates**, set up direct Git execution once, and use
Option 27 for independent core or feature releases. No printer operation was
performed for this candidate.

The canonical core archive is 395,284 bytes, SHA-256
`6dda5155f347a9dcfb1aa5afa3158dce32ff85ee05c360789170d87923e858dd`.
Its component digest is
`b5d9592e2d8e3b8caa4a20cbea42a8ea073dd9091a173b882373d34f8376bef8`.

The launcher executes verified source from private Git worktrees under
`/mnt/UDISK/.stock-first-direct/`. Updates fetch an owner-published pinned
commit and fast-forward only the selected worktree. A durable transaction and
selection receipt retain the prior verified revision. Changed files and their
directories are synchronized before selection. Feature runtime changes use the
existing scoped lifecycle; unrelated services and dependencies are left alone.
Native files, settings, credentials, backups and the independent recovery
library remain outside Git. Existing feature data is never a Git target.

If publication is interrupted, use the retained independent recovery entry
point with `--resume`. The recovery validates the recorded revisions and
preserves unknown files. A feature refresh interrupted after selection is
resumable from Option 27. Stable launcher or recovery-protocol changes require
a separately guarded migration. A feature whose installed source cannot be
matched to the bundled Git baseline is blocked rather than given an unverified
rollback revision.

The existing native identity, idle, ownership and recovery gates still apply.
The live boundary checks the approved Klipper and Moonraker execution files
before and after selection. Full stock audits remain separate.
Routine updates do not perform comprehensive stock audits or rebuild the
recovery library. The 30-second core and 15-second feature limits remain
mandatory. Direct execution and its target performance await a separately
authorized physical migration and a genuine subsequent update.

The managed Git directories are retained if Complete Uninstall removes the
installed application. They contain software checkouts and rollback evidence;
current uninstall does not remove them automatically. Review their ownership
and contents before any separate cleanup. Reinstallation must account for the
retained selection.
