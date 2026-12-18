# Core 0.3.71-dev / Recovery v74

## Candidate identity

| Item | Value |
|---|---|
| Source | `b3d89c4e17f6264cf7fd78af991db64e6c3777fc` |
| Archive | `candidate-packages/core-0.3.71-dev-b3d89c4e17f6264cf7fd78af991db64e6c3777fc.zip` |
| Size | 276,002 bytes |
| SHA-256 | `f3f1c1d792ac0757b8582bbf422496439f22d0eedbf11e9d22f69c2f29a8c2a2` |
| Component digest | `da279c8f0aee9deb12edd8f4942817d12812324164891fdc44ec489e7bb6f11e` |

The source passed [CI 50281860382](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/50281860382), with 634 tests on each supported Python version.
The archive was extracted and validated on Linux. Component identity,
recovery-package consistency, source syntax and LF endings passed. The
installed baseline remains v73. The authorized attempt stopped before installation; see the [physical report](v74-physical-acceptance.md).

## Changes

The frontend bridges register the timelapse listener at WebSocket construction,
before the frontend's handler can consume the native response. An isolated
browser test confirmed the resulting navigation in both frontends. The
[physical report](v73-physical-acceptance.md) records the installed behavior and
remaining acceptance gaps. A future authorized update must also update the
owned Fluidd and Mainsail features to load the new bridge code. Core
installation alone preserves the existing feature tree.

Option 17 creates private local Git history bundles using the existing bounded
configuration snapshot. It requires an already installed trusted Git executable,
contacts no remote and preserves prior bundles. See its [scope](option17-local-git-backup.md).
Target availability and end-to-end timing remain unverified.

The first CI run failed on a WebSocket test double and synthetic recovery
fixtures. The corrected source guards missing event methods and models the
actual v73-to-v74 migration. No integrity guard was relaxed.
