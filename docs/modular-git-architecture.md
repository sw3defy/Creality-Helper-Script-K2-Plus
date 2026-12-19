# Modular Git architecture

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
