# Option 17 — local Git backup

The offline implementation creates a private, full Git bundle of the current
configuration and its previous snapshots. It reuses Option 19's bounded,
read-only snapshot checks. It does not configure a remote, push data, install
Git, restore configuration, or alter native services. Configuration may contain
credentials. Bundles remain root-only local user data and are preserved through
Revert to Stock and Complete Uninstall.

An existing trusted Git executable is required. Each operation verifies the
latest private bundle and writes a new numbered directory atomically without
overwriting earlier versions. An unexpected or incomplete directory blocks
further backups for review. The operation has a 15-second internal deadline;
the complete user-visible duration and Git availability require target
acceptance. No physical deployment has been authorized.

On a separate trusted machine a user may inspect a copied bundle with standard
Git tools. Transfer and remote publication are separate user decisions.
