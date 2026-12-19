# Installation speed correction — Core 0.3.84-dev / recovery v87

The installed 0.3.82-dev / v85 remains unchanged. The v86 candidate was never
installed. No printer contact, physical operation or benchmark was performed.

## Evidence and scope

The [v85 trace](v85-installation.md) measured 95.992 s preparation to ready,
excluding 0.771 s transfer, versus the 30 s maximum. Local preparation took
20.181 s, the pre-check 18.172 s and scoped publication/verification 24.340 s.
Recovery consistency took 6.250 s. Native route/presentation verification took
10.234 s before and 2.477 s after publication. These phases overlap. The trace
does not isolate individual causes within preparation or route verification.

## Changes

- Core updates derive the approved native Fluidd tree identity from the
  authenticated ROM manifest and compare it with the registered identity.
  They still verify the live native view, exact bind and protected source.
  Fluidd operations and comprehensive audits retain the original copy checks.
- Scoped verification reuses a previously verified manifest only while its
  secure file and mount identities are unchanged in the same locked update.
  The descriptor walker checks the live no-follow identity before reusing a
  verified file hash. Changed files are opened and hashed again; mutable
  configuration remains live-verified.
- The updater rechecks the incoming package identity after preflight once,
  removing the intermediate duplicate traversal. An optional internal
  `--expected-component-digest` binds a guarded update to the independently
  verified candidate while the updater performs its normal hash and recovery
  checks. A controller can verify the archive, extract it once, then invoke the
  updater with this digest instead of separately running the same package and
  recovery validation. Retain the live safety gates and verify the archive
  against the authorized digest before executing any code.
- The exact v85-to-v87 transition permits the unpublished v86 gap; any retained
  intermediate bundle is still verified and preserved. Core-only publication,
  independent recovery, synchronization and rollback remain in force.

## Remaining acceptance

These changes remove duplicate work; they do not establish a 30 s result.
Live native verification, recovery publication and durability still take time.
The 20.181 s preparation was not separately instrumented, so no numerical
saving is claimed. A separately authorized single guarded update would measure
local preparation through the usable menu, transfer separately, and check
native readiness, retained recovery and transaction completion. No feature
cycles or new physical tests are needed.

## Verified candidate

Source `5211d67d069e601cf32e045b019b129e0f0b5be7`.
Archive `core-0.3.84-dev-5211d67d069e601cf32e045b019b129e0f0b5be7.zip`,
360,319 bytes, SHA-256
`63a2067a9a43420ea017bd892586ad78fec5efe4b68ecb4b49f56e06f967f180`.
Component digest
`870874f12fa713fa81ece9a3e331e0c7d2c79340927d82b741d3812318287c61`.
The isolated archive passed syntax, component identity and recovery metadata
validation. [Source CI](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/50532667709)
passed 710 tests on Python 3.9.25 and 3.15.2, one optional skip each
(49.090 s and 73.688 s of test execution).
