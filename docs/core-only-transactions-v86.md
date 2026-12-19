# Core-only transaction correction — 0.3.83-dev / recovery v86

The [v85 installation](v85-installation.md) succeeded functionally but took
95.992 s from local preparation to the ready menu, excluding transfer. The
30-second limit remains mandatory. v85 stays installed until a separate
physical authorization.

The shared core transaction retains secure, descriptor-checked identities for
files verified during that transaction. Before reuse it checks the exact file
identity, permissions, ownership, link count, timestamps and mount identity.
Changed files are hashed again. Staged snapshots are still verified before
publication; unchanged snapshots need not be reread before rename. Recovery
without the in-memory evidence performs the full existing verification.
Independent recovery and retained versions are unchanged.

Core identity detection reads the protected configuration files without walking
unrelated backup entries. The live scoped stock checks still verify the
applicable full configuration inventory before and after publication. Explicit
audits and legacy paths retain their existing checks. No native file or
service change is part of this candidate.

The change removes duplicate reads and hashing in the core path. It does not
remove the live native route checks, which accounted for 10.234 s before and
2.477 s after publication in v85. The physical benefit of the new code is
unmeasured, and the 30 s limit is not established. A future authorized update
should record complete preparation-to-ready time and the existing phase trace.
No feature cycling or hardware operation is needed.
