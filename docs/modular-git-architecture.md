## Current status — v94 installed, v95 offline

The authorized v94 update completed in 97.723 seconds. The private Git runtime uses Git 2.50.1 and corrected zlib 1.2.13. The v95 candidate is offline. Routine core and feature updates use separate pinned Git checkouts.

## v95 transaction scope

Git selects paths from the pinned tree and verifies the release SHA-256 when
bytes are used. It no longer streams every selected blob through a separate
hashing process. Changed core files and checker dependencies are staged once;
unchanged recovery support can use the live verified installed bytes. The
native pre/post inventory still checks paths, metadata and changes, reusing
file hashes only within the locked transaction when the live file and mount
identities match. Changed files are hashed again. Display-only CFS and network
queries are omitted from core preflight; live activity and firmware gates remain.

New private Git runtimes use the pinned Debian ARM zlib 1.2.13 library. Existing
registered runtimes remain untouched. Independent recovery and comprehensive
audits remain available. Target performance has not been measured for v95.

# Modular Git architecture

## Git checkouts — Core 0.3.90-dev / recovery v93

The v93 candidate replaces per-file HTTP downloads with Git itself. Option 27
uses a fixed owner repository, resolves the published release tag to a commit,
and checks the manifest at that commit. It fetches filtered Git objects and
fast-forwards a separate sparse checkout for each component. Git never runs
against native Creality paths, installed services, credentials or user data.
Only the selected component is published through the existing ownership journal.
Feature code updates remain independent of core updates; applying a feature's
runtime changes uses that feature's existing guarded menu action.

Private checkouts live under `.stock-first-git` beside the installation, with
root-only ownership, an exclusive lock, fixed Git configuration, HTTPS
verification, no hooks or credential helpers, and no force updates. The
installed receipt advances only after the transaction succeeds. A failed
transaction can leave the private checkout ahead; the next operation reconciles
it against the installed ownership record before proceeding. Unexpected local
changes or divergent history block the update. A release manifest and SHA-256
bind the selected files to the resolved commit. This relies on the fixed
repository's HTTPS publication and is not a publisher signature.

On first use, matching installed files can seed Git objects after live ownership,
SHA-256 and Git object identity checks. Unchanged bytes need no network download.
The v91-to-v93 migration uses the installed v91 updater once, preserving retained
recovery versions. Subsequent updates use Git and the scoped journal directly.
The independent recovery library remains outside the checkouts and does not
depend on Git. Existing feature data and native configuration are left in place.

The updater uses a suitable root-owned system Git when available. Otherwise it
offers to install an independently owned, pinned ARMv7 Git HTTPS runtime and CA
bundle from verified Entware packages. It does not install Entware globally,
change `/opt`, or execute package scripts. The runtime has its own ownership
record and is included in normal uninstall recovery. The private checkout cache
is retained for review; it contains published source objects, not backups or
credentials. The authorized v93 migration completed in 144.736 s; subsequent Git update timing remains unmeasured.

The sections below describe earlier releases and their migration behavior.

## Changed-component updates — Core 0.3.86-dev / recovery v89

This offline candidate retains the reported v88 installation. The v88
launcher still performs its existing Git preparation for the first migration.
The incoming bootstrap uses the scoped transaction directly. Once v89 is
installed, the launcher resolves the owner-published tag and commit, retrieves
only changed Git blobs, and stages six small execution helpers from verified
owned files when unchanged. It does not clone a repository, extract a core
archive, or copy unchanged payloads. A layout change outside the supported
mapping is blocked for a separately guarded migration.

The incoming inventory is bound to the release's component digest. Under the
normal operation lock, staged bytes and metadata are verified, unchanged
components must match the ownership records, and the existing core transaction
verifies live installed content and preserves rollback. Independent recovery
is published and checked using the same protected sources. The native
pre/post checks remain live. Read-only core/recovery preparation no longer
competes with the native pre-check for storage; whether contention explains the
v88 timing increase is unproven.

Individual feature releases retrieve only changed Git blobs. A disabled,
same-layout module uses the existing changed-component transaction; a new or
structurally changed module uses the existing guarded feature transaction.
Feature runtime application remains a separate normal-menu operation. Release
code updates never restart unrelated services. The repository and HTTPS
release identity are trusted as described below, with no Git credentials or
checkout required on the printer.

The [v88 report](v88-installation.md) measured 130.521 s total, 66.374 s
publication/verification and 33.580 s pre-check, versus 84.084 s, 20.755 s
and 16.738 s for v87. These aggregate timings cannot establish the exact
source of the regression. Native pre/post verification, durable recovery
publication and target storage speed remain unavoidable costs. The 30 s
limit and 15 s feature limits remain unverified on hardware.

The [v89 development release](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/releases/tag/core-v0.3.86-dev)
is bound to source `f84fdc3bf7f073bbe04c1569ed5d5d0cc9480ede`.
`core-0.3.86-dev.zip` is 362,019 bytes, SHA-256
`91924ee5ed3df3802a9e598ac8a0f83b56817332b558afb882de1a36089fbce6`.
Component digest `a1e29708743922ee4aa5dca387ff47b7c1649f18122c49dbe2268bfb90521b0a`.
[Source CI](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/50550691163)
passed on both supported Python versions. The release contains the core
archive only; unchanged feature releases retain their existing identities.

## Original modular release design

Core 0.3.85-dev / recovery v88 is the consolidated **offline migration candidate**
from v87. The installed v87 baseline is unchanged. No printer operation or
physical acceptance was performed in this assignment.

## Layout and ownership

`scripts/stock-first-modular.py` defines the component catalog, allowed paths,
dependencies and release verification. Existing shared lifecycle and recovery
transactions remain responsible for publication. `manifests/feature-versions.json`
tracks independent feature-code versions and `manifests/releases/` binds each
release to its exact files, archive size and SHA-256. The `features/` and `tools/`
sources referenced by the catalog remain the feature development sources.
`core/legacy/` is the frozen v87-compatible fallback used when migrating an
existing installation. Do not update it for an ordinary feature release.

The core owns shared menu, transaction and safety code. Optional release code
is installed under `features/module-<name>/` with an exact ownership record.
Installing release code leaves the currently running feature and private data
untouched. Use the feature's own Update or Repair action to apply it through
the established lifecycle. Removing release code restores the core fallback.
Settings, credentials, backups and retained recovery bundles remain outside
release archives. Shared dependencies are never removed implicitly.

The catalog covers Fluidd, Mainsail, Camera Support, input shapers, Timelapse,
HelixScreen, Entware, OctoEverywhere, Mobileraker, GitHub backup, configuration
backup and restore. Existing locked or read-only capabilities remain so.
Frontend and camera upstream binaries retain their current reviewed pins;
changing those pins requires updating the shared compatibility checks and
affected upstream bridge validation. An unreviewed upstream release is never
installed automatically. The normal install path can reuse a verified staged
asset or fetch the exact pinned official asset after confirmation.

## Release trust and update flow

Option 27 checks core or individual feature releases on the fixed Sw3Defy
repository. It resolves a published tag to a commit and reads the manifest at
that commit over HTTPS. Every downloaded archive and every file is verified.
This trusts the repository's release publishers and HTTPS, not a local hash as
a publisher signature. Development builds explicitly permit prereleases.

Core updates prefer an isolated, shallow Git fetch of the approved commit.
Only changed blobs are retrieved; unchanged installed components are checked
against live ownership before reuse. If Git is absent or fails, the pinned
lightweight archive is used. The existing guarded updater receives the exact
component digest and handles publication and rollback. It leaves installed
feature trees and retained recovery versions in place. No Git operation is
run against the live installation or user data.

Feature releases can use `feature-<name>-v<version>` tags and their matching
`<name>-<version>.zip` asset. The initial core prerelease also carries the
individual feature archives for bootstrap. A dedicated feature release takes
precedence over the bundled bootstrap. A release must have its manifest at the
tagged commit. Code is staged under the exact feature ownership directory and
published through the existing journaled transaction.

## Publishing

Use the existing development branch and CI. For a changed feature, update only
its source and version in `manifests/feature-versions.json`; regenerate and
review the manifests. For a core change, advance the core and recovery version
according to the existing recovery migration rules. Do not edit frozen legacy
files for ordinary feature changes. Build with stock zlib 1.3.1 to reproduce
the release ZIP bytes. Other zlib implementations can check source inventory
but cannot publish canonical archives.

```sh
python3 -B tools/build-modular-release.py --write-manifests --output candidate-packages/modular-release
python3 -B tools/build-modular-release.py --check
```

Publish only the intended ZIP as a release asset, with its manifest committed
at the tag. The v88 migration uses one development prerelease containing the
core and twelve feature archives. The stable/public installer remains disabled.

## Recovery and acceptance

The v87-to-v88 migration uses the normal guarded updater and the independent
v88 recovery bundle. Options 31 and 32 retain the existing reversible stock
mode and complete-uninstall behavior under their approved names. Native
Creality, Moonraker, Klipper, CFS, camera, settings and recovery safeguards
remain in force. The physical migration, independent feature lifecycle and
mandatory timing limits require a separate authorized target acceptance.

## Published development candidate

The [v88 development release](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/releases/tag/core-v0.3.85-dev) is bound to
source `02351fdf6043a6887f4558a1e2f35d87d2194f8f`. The core archive
`core-0.3.85-dev.zip` is 360,075 bytes, SHA-256
`b248a1e73ad794b0d8f14cba94ceefeb2dbc74a4f982d6017fe6d8af3d1c17f9`.
Its component digest is
`6f79a2705223963a8ad59ae4e1a54b363a915270c121bbe022f5ec5052304c61`.
The release includes twelve separate feature-code archives at version 1.0.0.
The tag and all 13 published asset sizes and SHA-256 digests were checked.
[Source CI](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/50543391821)
passed on both supported Python versions. This release does not authorize
physical deployment or enable the public installer.
