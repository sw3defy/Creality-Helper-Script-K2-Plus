# Shared performance architecture

## v66 physical result — 17 December 2026

The approved 0.3.63-dev / v66 update succeeded functionally. It took 97.103 s
internally and 101.875 s from SSH launch to the ready menu. The full local
preparation and preflight envelope took 123.907 s excluding 0.706 s transfer.
Standalone target launch through prompt took 1.101 s. Both mandatory limits
failed. The two live stock checks took 20.649 s and 28.852 s, totalling
49.501 s. A second registered service check followed the parallel verification
and took 8.754 s. The source branch permits this duplicate. Removing it alone
cannot meet 30 s. Feature lifecycle and first-install limits were not retested.
See the test register for evidence and timing scope.

## Earlier offline scope and evidence

The offline architecture assignment prepared Core 0.3.63-dev / recovery v66
for the then-installed 0.3.62-dev / v65 baseline. No printer connection was
made in that assignment. The later physical result is recorded above.
The mandatory limits remain 1 s for startup, 0.2 s for submenu and return,
15 s for feature operations, 30 s for core updates and 60 s for first install.

## Critical path

The scoped checker uses the approved ROM manifest as the comparison reference
when the live ROM is an unambiguous read-only mount and the live build identity
matches. It still reads the extended nginx ROM scope and verifies the live
native tree and mutable configuration. Ambiguous ROM mounts use the full ROM
comparison. Explicit comprehensive audits retain the full ROM walk. Within one
locked update, a second scan can reuse only previously hashed ROM-identical
native Python/shared-library content when the open file's device, inode,
permissions, ownership, link count, size, nanosecond modification/change times
and mount identity are unchanged. Other files are hashed live. Changed or
unavailable identities invalidate reuse. The approved reference is rehashed on
each check before its parsed representation is reused.

Core staging preserves installed feature trees and only manages services whose
declared runtime dependencies changed. Unchanged-service readiness can overlap
the post-publication stock scan. Incoming source hashes are calculated once;
secure file and mount identities are rechecked after preflight and staging, and
the staged component hashes must match the initial source hashes. Existing
journaling, atomic exchange, rollback and recovery-bundle rules remain in force.

The first prompt uses secure registry metadata only. Read-only device, runtime
and history observations start after the prompt without delaying it. They appear
on a subsequent render as last observed. `R` explicitly refreshes status.
Operation guards perform their own live checks. Cancel, locked options and the
installed-feature list avoid loading the transaction engine on the input path.

## Timing budget and limits

The v65 physical update measured 121.182 s internally, 130.000 s from SSH launch
to ready menu and 136.853 s from transfer through menu after initial preflight.
The two scoped stock checks took 47.297 s in total. Stopping and starting
services took 6.208 s and 12.164 s, and checking unaffected services took 8.459 s.
Native identity took 1.559 s, syntax validation 4.900 s, recovery consistency
5.697 s, ownership verification 6.117 s and reference identity 6.962 s.

For planning only, subtracting the old stock passes, service stop/start,
unaffected check and identity time from 121.182 s leaves 45.495 s. This assumes
those old phases are disjoint, unchanged services need no restart, and all
identity/readiness work overlaps other work. Add the new live stock-check time
and any non-overlapped readiness. Source-identity reuse also removes two source
hash passes, but their separate physical costs were not retained. The 45.495 s
figure is a conservative residual estimate, not a measured candidate duration or
a lower bound. It does not demonstrate a 30 s pass.

Even with a zero-cost stock scan, that estimate exceeds 30 s by 15.495 s. A
possible next architecture is a read-only preparation phase that overlaps
independent ownership, reference, recovery and syntax checks, followed by one
serialized publication. Using the old 6.117, 6.962, 5.697 and 4.900 s readings,
perfect overlap could save at most 16.714 s if they were disjoint and independent.
That leaves approximately 28.781 s before the new live stock checks. Storage
contention and dependencies can reduce the saving. This is a feasibility
estimate, not an implemented or measured pass. If live verification exceeds the
remaining budget, a versioned immutable core deployment with an independently
verified rollback pointer would need a separate design and measured filesystem
support. Preserve live native checks and durability in either design.

The remaining limit is live native verification and the other serialized
ownership, recovery, syntax, publication and durability work. The old trace
does not establish the candidate cost of these phases. No 15 s feature or 1 s
startup pass is claimed. Camera installation and update can still require
separate native route and webcam transactions. If physical measurements exceed
the limits, collect phase timings during the next authorized operation and
address the measured bottleneck without repeating installations for profiling.
