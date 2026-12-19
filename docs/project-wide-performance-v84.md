# Consolidated performance candidate — 0.3.81-dev / recovery v84

## Evidence and scope

The installed 0.3.79-dev / v82 remains untouched. The v82 physical report measured
95.070 s for the core update and 85.058 s / 85.140 s for the two companion
transactions. The v83 offline candidate already removed duplicate companion
staging and reduced the core archive to 344,407 bytes. Its target performance
has not been measured. No printer contact occurred in this assignment.

## Changes

- Core updates reuse the verified installed inventory for live transaction
  rechecks. File identities and directory change stamps are checked against
  the current mount; changed entries or directories fail closed. Recovery uses
  a fresh complete tree identity after directory moves.
- Unchanged core files may be cloned using the filesystem's Linux reflink
  operation. Clones have independent inodes, are checked against the prior
  ownership and incoming digest, and are content-verified in staging. Filesystems
  without reflink support use the existing copy path. Changed files always come
  from the verified package.
- Package syntax checks use the same bytes as the incoming digest. Parent-path
  checks reuse the validated package inventory while it remains unchanged.
- Approved reference bytes are staged from the verified ownership snapshot.
  Recovery publication verifies the durable copy once and checks the exact tree
  identity across rename. Already synchronized reference and registry files are
  not synchronized a second time; directory synchronization remains required.
- The first menu prompt does not wait for registry parsing or native observations.
  Pending values are labeled and can be refreshed with R. Selections wait for
  strict metadata loading and operations still enforce their live safety gates.

## Remaining limits

The existing atomic root exchange, feature-tree relocation, ownership checks,
stock verification, independent recovery and service impact checks remain in
place. The installed v82 baseline can advance to v84 when the unpublished v83
bundle is absent. If v83 is retained it is verified and preserved.

Reflink support on the target filesystem is unverified. Complete core update,
feature operations, startup, navigation, health and first-install limits still
require authorized target measurements. Stock checks remain live and may
dominate the critical path. No physical performance pass is claimed.

The mandatory limits remain 30 s for core updates, 15 s for feature operations,
60 s for first installation, 1 s for startup, 0.2 s for navigation and 5 s for
health checks. A future acceptance should perform one guarded update, measure
through the ready menu, and verify native readiness, retained recovery and
transaction completion. Test only changed lifecycle paths when authorized.
