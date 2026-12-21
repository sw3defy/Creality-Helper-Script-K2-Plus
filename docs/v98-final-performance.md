# Core 0.3.98-dev — direct Git performance candidate

The subsequent authorized [v98 installation](v98-direct-git-update.md) passed
functional checks and took 36.205 s with the v96 updater, exceeding 30 s.
The v98 updater remains physically unmeasured. The following records the
preceding offline preparation.

Core 0.3.96-dev / Recovery v96 remains installed. Its authorized update took
35.107 s through the ready menu excluding confirmation waits, above the 30 s
limit. Scoped native protection passed. The v95 updater executed that update,
so v96 phase timings were not collected. Individual phase costs remain unknown.

## Corrections

Core discovery previously fetched the manifest over HTTPS before the direct
updater read it again from the pinned Git commit. The candidate verifies the
Git manifest blob and approved tag version before activation, removing that
duplicate request. Feature discovery is unchanged. Native, ownership, durability
and rollback gates remain in place.

Menu relaunch uses the normal deferred site initialization. Operation dispatch
now initializes site once even when the bootstrap is already supplied. The v97
prerelease was withdrawn after this dispatch gap was found. Its tag remains
pinned. Recovery v96 is unchanged.

Component digest: `6b0a70b6ccbe57e37be9e25c739a90f57a22cded544326289f27ffd5fb181221`.
The canonical manifest archive identity is 403392 bytes, SHA-256
`2ea99b326229d8c667899e9e1e01f44a0cd59e08a6beb179022bd98dbdc927d0`.
Routine updates use the Git commit and manifest without an archive installation.

## Acceptance boundary

Focused Linux tests covered deferred discovery, mismatched tag and blob
rejection, fast-forward and rollback, and one-time site initialization.
No printer operation, benchmark, full regression suite or feature cycle ran.

The installed v96 updater would perform the first update to v98. The new
updater and relaunch remain physically unmeasured. The 30 s limit is unaccepted.
No extra update is proposed for measurement. Public installation remains
disabled pending owner approval.

The [pinned source](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/commit/641afdbabfeb8612b80a23978d47ec3a7c8ab29c)
passed [essential CI](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/50830528528).
