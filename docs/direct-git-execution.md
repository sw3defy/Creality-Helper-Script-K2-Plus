## Core 0.3.95-dev candidate

## Core 0.3.97-dev — candidate

Core discovery can defer manifest retrieval to the pinned Git checkout.
The manifest blob identity and version are checked before activation. Feature
discovery remains unchanged. Menu relaunch uses the existing deferred site
initialization path. [Correction](v97-final-performance.md).

The Git-only candidate retains Recovery v96. Release headers and attribute
discovery are batched; selected modules are read and verified once at use.
The existing operation timer is carried across the menu relaunch. The installed
v94 updater cannot supply the new timer handoff on its first update, so record
the complete first update externally through the ready prompt. Physical timing
remains unverified. Native and rollback gates are unchanged.

# Direct Git execution

Core 0.3.96-dev / Recovery v96 is installed on the development printer.
[The single guarded update](v96-direct-git-update.md) exceeded the 30 s limit.
Option 27 phase timings apply when the installed v96 updater runs a future
genuine update. The public installer remains disabled.

Core 0.3.93-dev / recovery v96 established direct execution on the development
printer in one guarded migration. The [migration result](v96-migration.md)
records the timing and its limits. Subsequent Option 27 updates fetch a pinned
commit, verify its manifest and selected files, fast-forward the component's
private worktree, and execute directly from it. The prior revision is retained
for rollback. Features have independent checkouts and scoped runtime refresh;
native files, settings, credentials, backups and recovery are outside Git.

Core 0.3.94-dev is the next **Git-only** correction. It retains the v96
independent recovery protocol and bundle unchanged. Update from v96 through
Option 27 only after separate authorization. The manifest's archive fields
support existing manifest tooling; no legacy installer archive is published
for this correction.

Option 31 disables add-ons and preserves their installed components. Option 32
uses the existing guarded stock uninstall, then removes only the verified
managed Git state. It preserves stock references, independent recovery and user
backups. Unknown or changed files stop cleanup for review. A durable cleanup
plan and standalone recovery script are prepared before removal. If interrupted,
finish any pending stock uninstall using independent recovery first, then run
the displayed `resume.py --resume` command. Reinstallation can create a fresh
managed checkout after cleanup. No physical uninstall has been performed.

The 30-second core and 15-second feature limits remain mandatory. A subsequent
genuine direct Git update has not yet been measured. Full stock audits remain
separate from routine updates.
