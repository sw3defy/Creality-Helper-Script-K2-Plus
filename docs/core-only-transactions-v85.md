# Core-only transactions — 0.3.82-dev / recovery v85

## Baseline and evidence

The owner-reported v84 installation remains the physical baseline. The
[installation record](v84-installation.md) measured 202.083 s from updater
launch to the ready menu, plus 16.406 s of local preparation and 0.751 s of
transfer. The mandatory core limit is 30 s.

The retained v84 trace attributes 44.535 s to whole-installation ownership
processing, 9.434 s to feature relocation, 10.935 s to relocated registry
verification, 6.993 s to incoming tree processing and 18.469 s to post-update
ownership processing. Service stop, start and unaffected-service verification
reported 11.990 s, 13.998 s and 11.316 s respectively. These phases can overlap
or contain one another and must not be added as independent elapsed time.
The scoped native pre/post checks reported 23.866 s and 9.783 s. These are
historical measurements, not measurements of this candidate.

The upstream [Guilouz updater](https://github.com/Guilouz/Creality-Helper-Script/blob/main/helper.sh),
[Fluidd installer](https://github.com/Guilouz/Creality-Helper-Script/blob/main/scripts/fluidd.sh)
and [Mainsail installer](https://github.com/Guilouz/Creality-Helper-Script/blob/main/scripts/mainsail.sh)
use direct updates and extraction. Their native configuration changes and
service restarts are not adopted here.

## Architecture

Core updates now retain the installation root and feature trees. The shared
core transaction verifies the owned core and protected references, stages
only changed core files, records the previous and incoming registries, and
publishes each file by same-filesystem rename. Unchanged feature ownership,
payloads, user settings and shared dependencies are left in place. Unknown
destinations, unexpected content and unsupported layout changes fail closed.
The bootstrap is published last. Feature operations retain the existing
component-level transaction and their own scoped verification.

The independently retained v85 recovery bundle is published before core
mutation, while v84 and earlier bundles remain untouched. Schema-4 recovery
checks the journal, mount, exact registry snapshots and file identities;
interrupted recovery can resume from the remaining snapshots. Native checks
remain live before and after publication. If the installed core cannot start,
use the verified v85 recovery entry point in the protected stock-reference
library with `--resume` and the normal confirmation. A prior core is restored
before its supervisors are started. Unknown transaction contents are preserved
for review. Older journal formats remain supported.

For a core-only transaction, the native checker still verifies the approved
native Fluidd tree, the preserved native view, the exact read-only presentation
bind and its protected source. It does not recursively hash the unrelated
public Fluidd payload. Fluidd operations and explicit audits retain their full
applicable checks. The exact v84-to-v85 supervisor change only adds a journal
guard, so the existing running supervisors need no restart. Other changes to
service-facing components still trigger their registered lifecycle handling.

## Verification and limits

Focused isolated Linux fixtures cover core-only publication, untouched
optional payloads, restartable rollback, unexpected core content, an occupied
unowned destination, and native Fluidd route verification without a public
payload scan. Existing CI provides the complete regression coverage. No
printer was contacted and no physical installation, benchmark or hardware
operation was performed.

The 30 s core, 15 s feature, 60 s fresh installation, 1 s menu, 0.2 s navigation
and 5 s health limits remain mandatory. Removing the whole-tree and unrelated
service work should reduce the critical path. The historical native checks
alone took 33.649 s, so meeting 30 s cannot be asserted from this evidence.
Live native verification, storage durability and target filesystem behavior
remain the principal uncertainties. No timing pass is claimed.

The next physical step requires separate approval of the exact candidate.
Perform one guarded v84-to-v85 update, measure preparation through the ready
menu with transfer separate, and verify native readiness, registered states,
retained recovery and no pending journal. Avoid repeating accepted feature
cycles or physical hardware tests.

## Candidate identity

- Source: `9011a95cf34ac548a76e339ceac71d3142eb5108`
- Archive: `core-0.3.82-dev-9011a95cf34ac548a76e339ceac71d3142eb5108.zip`
- Size: 358,326 bytes
- SHA-256: `878b9f33dced5a93a9d9c33a630fed2cd66e160f3dac74a5a78cfbd34807738b`
- Component digest: `d81aa6409e24b91794f36addfb1ff54a7012b7c6358fa4431e82f4a63980e870`
- Archive syntax, source digest and recovery metadata passed isolated Linux
  validation. [Source CI](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/50515266965)
  is the authoritative full regression result.
