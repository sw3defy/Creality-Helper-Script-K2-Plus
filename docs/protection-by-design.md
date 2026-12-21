# Core 0.3.99-dev — protection by design

Core 0.3.99-dev is now installed. The [physical acceptance](v99-direct-git-update.md)
passed scoped native protection and failed the update and startup time limits.
The offline proposal below records the original design rationale.

The installed baseline remains Core 0.3.98-dev / Recovery v96. This Git-only
candidate retains v96 recovery, independent feature checkouts, ownership
registration, the transaction journal and the prior verified revision. No
native file or feature payload is changed by the correction.

The v96-driven update took 36.205 s through the ready menu excluding input
waits. Its native pre/post checks took 6.963 s and 4.855 s, and release
verification took 8.283 s. Menu relaunch took 1.412 s. Both limits failed.
[Physical evidence](v98-direct-git-update.md) describes the measured path.

The direct updater now checks each protected native file live before and after
publication. Within the locked transaction it can reuse the pre-check hash only
when the open file's device, inode, type, permissions, ownership, link count,
size, nanosecond timestamps and Linux mount identity still match. It checks the
path and descriptor for changes during verification. A changed identity causes
a fresh hash; unavailable mount identity prevents reuse. Firmware identity,
approved reference, verifier ownership and live readiness gates remain in place.
No proof persists across operations. A privileged actor able to alter the
registry or filesystem is outside the ownership boundary's threat model.

Selected modules are read and verified once rather than twice through path
resolution. The incoming bootstrap digest is checked before parsing and reused
for release validation. Compilation, pinned release checks and rollback remain.
The menu's existing deferred initialization is unchanged.

Focused Linux fixtures cover identity and mount changes, selected-source loading,
bad bootstrap digests and Git rollback. They do not measure printer speed.
The installed updater will perform the migration to this candidate; the new
updater's own timing remains unknown until a subsequent genuine update. No
physical access or comprehensive audit was performed. Public installation
remains disabled pending owner authorization and acceptance.
