# Core 0.3.78-dev / recovery v81 — offline correction

The installed baseline remains Core 0.3.77-dev / recovery v80. The candidate
has not been transferred or installed.

The target synthetic Git history check exposed a missing random device in
the private Entware chroot. The correction creates a child-only mount
namespace, makes propagation private and binds the verified kernel random
device read-only. Failure to establish the namespace or device blocks Git.
The parent mount namespace and native files remain unchanged. The menu now
reports recorded installation for Entware and GitHub Backup.

The candidate retains the same protected references and advances recovery
to v81 because recovery-support files changed. The migration verifies any
retained intermediate bundles and preserves them. Focused namespace, menu,
credential, readiness and recovery-bridge tests passed on Linux.

The [companion dependency review](../tools/companion-build/README.md) records
the exact wheel locks and build provenance. Emulated ARMv7 imports and JPEG
round trips passed for both materialized trees. This is offline evidence.
Managed installation, credential storage, service lifecycle, native
authentication, recovery and physical acceptance remain incomplete.
The private-state credential planner and read-only native readiness
predicate are not an enabled service. No live account or notification was
created, and neither companion is exposed for installation.

The [v80 acceptance report](v80-physical-acceptance.md) records the completed
physical scope and failed timing limits. Public installation remains disabled.
