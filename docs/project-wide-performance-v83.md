# Project-wide performance candidate — 0.3.80-dev / recovery v83

## Baseline and scope

The installed 0.3.79-dev / v82 remains untouched. The v82 physical report measured
95.070 s for the core update and scoped companion transactions of 85.058 s and
85.140 s. Staging and durable snapshots accounted for 63.373 s and 60.046 s,
and post-verification for 19.430 s and 19.113 s. These phases do not establish
the individual costs of copying, hashing or synchronization. No new physical
measurements were made.

## Changes

- Companion payloads are staged once in a private directory on the installation
  filesystem. The engine verifies exact files, digests, permissions and mount
  identity, synchronizes files and directories, then publishes by rename.
  Parallel file synchronization retains per-file durability. Publication checks
  the live inode and metadata against the verified transaction snapshot.
- The active installation inventory supplies the feature relocation identity
  without an additional tree walk. Staged core ownership uses the hashes already
  collected when constructing its registry. Independent rollback still verifies
  the exact previous state.
- Companion activation can reuse the verified file identities only during the
  same locked transaction. The startup handoff checks the live owner, boot,
  registry, mount and file identities. Missing or invalid evidence falls back
  to full verification. Normal boot retains full verification.
- Compatible pinned companion base runtimes can be copied from an installed
  companion after verifying its manifest and every copied file. Feature-specific
  packages remain independent. Matching installed packages can skip an update
  only after the installed feature is fully verified.
- The two optional native wheels are no longer part of the core archive. Their
  reviewed bytes remain available at the pinned source revision and are
  downloaded on demand with their existing SHA-256 pins. Other dependencies
  retain their existing pinned download mechanism. Offline installation of a
  missing optional dependency requires a previously available source.

## Boundaries and timing budget

The expected benefit is removing a complete companion payload copy and its
second content-hash pass, avoiding repeated activation hashing and redundant
core inventory walks. Actual target savings and compliance with the 15 s feature
and 30 s core limits remain unmeasured. Stock verification, native safety
checks, ownership validation, durable journaling and independent recovery
remain required. Routine menus still use metadata only; no performance claim is
made for menu launch or other unchanged feature paths.

The 1 s menu, 0.2 s navigation, 5 s health, 60 s fresh installation, 15 s feature
and 30 s core limits remain mandatory. A future authorized physical acceptance
must measure complete operations through the ready menu, with transfer and
download reported separately. Use one guarded update and only changed
companion lifecycle checks where separately authorized. Preserve the reference,
retained recovery bundles, user files and working native services.

## Evidence and recovery

Focused Linux fixtures cover prepared-tree tampering, exact ownership,
transaction interruption, runtime reuse, activation handoff and v82-to-v83
recovery compatibility. They do not establish physical performance or boot
acceptance. The existing journal and retained v82 recovery remain available.
No printer access, native modifications or physical deployment was authorized.
Public installation remains disabled.

## Verified offline candidate

- Source: `fb6859b0201f1f367606b286612cc1ab2b3b987f`
- Archive: `core-0.3.80-dev-fb6859b0201f1f367606b286612cc1ab2b3b987f.zip` (344,407 bytes)
- SHA-256: `e92696c77b2e4cb59997593549f13d4fc6287a90a43df99c1495aebd4470c2fe`
- Component digest: `9a0d111ed2b1d1cfb82da4619b46cbbe78badb99e6adc59512685eea8932cf06`
- [CI 50500727408](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/50500727408)
  passed 697 tests on Python 3.9.25 and 3.15.2, with one optional skip each.
  Test execution took 74.829 s and 64.969 s respectively.
- The archive source digest, shell/Python syntax and recovery metadata were
  verified in an isolated Linux extraction. The previous v82 archive was
  1,912,062 bytes. The new archive is 1,567,655 bytes smaller.
- An initial CI run exposed stale migration fixtures and a mock signature;
  those were corrected before the final passing run. The focused migration
  cases and staged-file mutation check passed.

The optional wheels still require a pinned download when no reusable package
is available. Shared base runtime reuse does not merge incompatible or mutable
site-packages. No physical deployment, service activation, native audit, or
full local regression run occurred.

## Publication verification

Both pinned native wheel URLs returned bytes matching their SHA-256 locks.
The published archive was downloaded from the development branch and its
SHA-256 matched the local candidate. The public README was merged in
[PR 31](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/pull/31);
the GitHub Wiki was published at `62129454143394eb9e4a62ddfcaa2e8d733469e6`.
[Web Wiki PR 14](https://github.com/sw3defy/Creality-Helper-Script-Wiki-K2-Plus/pull/14)
merged and [Deploy Wiki 50501131390](https://github.com/sw3defy/Creality-Helper-Script-Wiki-K2-Plus/actions/runs/50501131390)
passed. The homepage, banner, changelog and 15 affected pages returned the
updated status over HTTPS.
