# Core 0.3.73-dev / recovery v76 component updates

This record describes the v76 offline candidate. The owner subsequently
authorized one update. Core 0.3.73-dev / recovery v76 is now installed;
see the [physical acceptance report](v76-physical-acceptance.md).

The shared component transaction accepts an existing disabled feature with
the same owned file layout and metadata. It validates ownership and content,
stages only changed files and exact registry snapshots, and publishes through
a durable journal. Independent recovery verifies the journal, snapshots,
current files and registry before restoring the previous state. Unknown files
or ambiguous identities fail closed. Existing full-tree transactions remain
the path for structural changes. Unchanged files retain their inodes.

Fluidd and Mainsail reuse the installed pinned asset manifest when the
published distribution identity is unchanged. An unchanged bridge is a
verified no-op. A changed bridge is updated without extracting or replacing
the official distribution. Only the affected owned service is stopped and
started when necessary. Fluidd presentation identity is recomputed against
the native reference. A changed distribution or layout uses the existing
full-tree path.

Option 17 is locked in the candidate until a trusted Git dependency is
established. No dependency is installed. HelixScreen remains blocked.

Focused synthetic Linux tests cover changed-only publication, unchanged
inodes, interrupted publication and repeated recovery, unknown content,
ownership rejection, pinned manifest reuse and recovery migration from v75.
Physical v76 core timing failed its limit. The changed-bridge path remains
unverified on target because no bridge change was needed.

## Verified offline candidate

| Item | Value |
|---|---|
| Source | `c952cf37677c7830eb1a04f55885063d6d9a8397` |
| Archive | `candidate-packages/core-0.3.73-dev-c952cf37677c7830eb1a04f55885063d6d9a8397.zip` |
| Size | 280,215 bytes |
| SHA-256 | `2483147c0f2d8685814fddabf742cc54a0bf9fe754e1ae3e5e0da23ca1a22f33` |
| Component digest | `4c51b4bd8729e9c8161a79e01f2a731f1ba24f9e24451652c6d3fcc7b97118df` |

Linux archive extraction verified the component digest, recovery metadata,
syntax and LF endings. The focused v75-to-v76 migration test preserves v75;
the existing historical migration tests remain in place.

[CI 50291007566](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/50291007566)
passed 643 tests on both Python 3.9.25 (52.586 s) and 3.15.2 (65.373 s).
The prior CI run failed two obsolete migration fixtures, corrected before this
passing run. The later authorized v76 deployment is documented separately.
