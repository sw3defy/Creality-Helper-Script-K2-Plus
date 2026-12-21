> Withdrawn development candidate. The dispatch correction is in [v98](v98-final-performance.md).

# Core 0.3.97-dev — direct Git performance correction

Core 0.3.96-dev / Recovery v96 remains installed. Its authorized update took
35.107 s through the ready menu excluding confirmation waits, above the 30 s
limit. Scoped native protection passed. The v95 updater executed that update,
so v96 phase timings were not collected. The exact cost of each phase is unknown.

## Source correction

Core release discovery previously downloaded the manifest from raw GitHub and
the direct updater then retrieved it again from the same pinned Git commit.
The core path now resolves the published tag and commit, then validates the
manifest from Git before activation. Its blob identity and version must match
the pinned object and approved tag. Feature discovery retains its existing
behavior. Native checks, ownership, durability and rollback are unchanged.

The menu relaunch now uses the same deferred site initialization as normal
startup. The operation engine still initializes the site environment when
needed. This removes one redundant HTTPS manifest request and avoids loading
site at menu relaunch. The time saved on the printer has not been measured.

Recovery v96 is unchanged. The source candidate's component digest is
`b8c6dba0ee1da95f36ee743426ec4b2d8358965719a16a2125d0a38be9808dc1`.
The canonical manifest archive identity is 403344 bytes, SHA-256
`b05076907b335ee470b85a194e996dbce2ebf886b84ef8ec7081d6ffaab442a5`.
Routine updates use the Git commit and manifest, with no archive installation.

## Verification and release boundary

Focused Linux tests covered deferred discovery, mismatched tag and blob
rejection, and the changed fast-forward and rollback fixture. Existing essential
CI covers the release manifest and native protection. No printer operation,
benchmark, full regression suite or feature cycle ran for this correction.

The installed v96 updater would perform the first update to v97. The new
discovery and relaunch changes are exercised only when v97 runs a subsequent
genuine update. No extra update is proposed to measure them. The 30 s limit
remains unaccepted, and public installation remains disabled pending owner review.
