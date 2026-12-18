# Core 0.3.72-dev / Recovery v75

## Candidate identity

| Item | Value |
|---|---|
| Source | `76b95a9dda41085551a004e162b4db4a02006a81` |
| Archive | `candidate-packages/core-0.3.72-dev-76b95a9dda41085551a004e162b4db4a02006a81.zip` |
| Size | 276,165 bytes |
| SHA-256 | `197a081abad2a4706de4725369ed01c6e2d71a96e7757a5b6e07a5b26e38c48d` |
| Component digest | `cdef0f9399fc0806bd4aab43f1735b3dc60ce22b6e1bff91af05e6860522ff48` |

The [CI run](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/50285779919)
passed 635 tests on Python 3.9.25 and 3.15.2. Linux extraction verified the
component digest, recovery metadata, syntax and LF endings.

This candidate corrects the [v74 live guard failure](v74-physical-acceptance.md).
The checker recognizes the exact registered Timelapse 2.1.0 service resources
and still rejects unknown owners, paths, metadata and hashes. The v73-to-v75
migration preserves v73 and verifies v74 if it is already retained.

The frontend bridge correction remains included. The supported frontend update
still requires the pinned distribution archives and a scoped full feature-tree
transaction. No bridge-only update is implemented in this candidate. Target
timings and actual dashboard discovery remain unverified. A separate exact
package authorization is required before deployment. The installed baseline
remains v73.
