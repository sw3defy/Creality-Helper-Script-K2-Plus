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

## Candidate identity

Source `6586b87af3df881dd8840c04f31cff5663251c76`.
Archive `core-0.3.83-dev-6586b87af3df881dd8840c04f31cff5663251c76.zip`,
359,038 bytes, SHA-256
`5a7bd6a1f89d0c12ef385a7287be348ca6a7c83add38240df6c56635edf1ee49`.
Component digest
`a4b9b1a3f831e9a6a2d1f7f659c17a28ddf954df69642abc5d8ea898973c90be`.
The isolated archive passed syntax, component identity and recovery metadata
validation. Recovery v85 remains retained during the proposed v86 update.

[Source CI](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/50518425961)
passed 706 tests on Python 3.9.25 and 3.15.2, with one optional skip each
(60.798 s and 65.219 s). The prior CI run exposed two stale synthetic v84
recovery fixtures. They were corrected to model the v85 baseline before
this source was published. No physical retry was performed.
