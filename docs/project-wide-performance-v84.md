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

## Verified offline candidate

- Source: `5629f5eee1879de1624d2a81b3cecfbab9c2fec9`
- Archive: `core-0.3.81-dev-5629f5eee1879de1624d2a81b3cecfbab9c2fec9.zip`
- Size: 347,144 bytes; SHA-256:
  `466fbee4bbbed2b876bdd89f9cd03fe571dcb3b18bdf0f5733eb35272a1c3c79`
- Component digest:
  `1d612ce755df0f7895e8dfa7eedd40191335ba0c251625615321f8c46e0cdf68`
- [CI 50507068822](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/50507068822)
  passed 699 tests on Python 3.9.25 and 3.15.2, with one optional skip each.
  Test execution took 62.802 s and 53.895 s respectively.
- The archive's exact source digest, Python and shell syntax, and recovery
  metadata passed isolated Linux verification. No target deployment occurred.

## Publication

The candidate archive was downloaded through the GitHub contents API and its
size and SHA-256 matched. The README was merged in
[PR 32](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/pull/32).
GitHub Wiki was published at `4d3e50f76d5e2e09630be4692e90b72908b2b337`.
[Web Wiki PR 15](https://github.com/sw3defy/Creality-Helper-Script-Wiki-K2-Plus/pull/15)
merged and [Deploy Wiki 50507429317](https://github.com/sw3defy/Creality-Helper-Script-Wiki-K2-Plus/actions/runs/50507429317)
passed. All 18 affected published pages returned HTTP 200 with the v84 status.
