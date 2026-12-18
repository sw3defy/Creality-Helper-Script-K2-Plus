# Core 0.3.73-dev / recovery v76 component updates

This is an offline candidate. Installed Core 0.3.72-dev / recovery v75 remains
unchanged. Separate owner authorization is required for deployment.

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
Physical performance and the changed-bridge path remain unverified.
