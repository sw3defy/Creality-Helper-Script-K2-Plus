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
