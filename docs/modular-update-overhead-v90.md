# Modular update overhead — v90 candidate

The installed baseline remains Core 0.3.86-dev / recovery v89. The owner-reported
[published v89 installation record](v89-installation.md) reports 99.285 s through the ready menu,
excluding 0.825 s transfer. Preparation took 19.347 s. The reported internal
15.523 s core/recovery preparation, 18.193 s live stock check and 19.233 s
publication/verification overlap the enclosing measurements. The private trace
does not establish the individual cost of each file operation.

## Changes

- The modular updater retains bounded, transaction-local copies of already
  verified changed components and execution controls. Reuse requires the exact
  secure live file identity. Changed or oversized files follow the normal
  verification path. The core transaction and recovery publication share these
  bytes instead of reading and hashing them again.
- Core and feature ownership checks share anchored, no-follow directory
  descriptors. The descriptor cache is bounded and directory identities are
  checked when it is cleared. Content and metadata are still verified.
- Recovery publication reuses identities of exclusive, synchronized writes.
  The complete layout and file identities are checked before and after the
  atomic rename. Independent recovery verification still hashes retained files
  when no live write evidence exists. Original bundles are never overwritten.
- Scoped native checks reuse approved reference parsing and bytes only within
  the current session when both reference files and the mount identity match.
  Live native inventories, configuration checks and the pre/post guards remain.

These are source-level reductions in repeated reads, hashing and path traversal.
No target timing or benchmark was performed. The live native check, mandatory
durability and the original v89 launcher preparation remain on the critical
path. The 30 s limit remains unverified. The first migration uses the installed
v89 launcher for Git preparation; subsequent updates use the new code.

## Candidate and acceptance

Core 0.3.87-dev / recovery v90 uses the existing changed-component Git mechanism
and recovery format. The release manifest binds the archive and component
digests. A separately authorized single guarded update is needed to measure
complete preparation through the ready menu and verify native readiness,
retained recovery, reference preservation and journal completion. No feature
cycles, additional audits or hardware operations are needed for that check.
