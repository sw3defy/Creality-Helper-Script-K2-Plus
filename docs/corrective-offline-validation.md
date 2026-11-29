# Corrective offline validation

This work follows supervisor comment `7256150538` and the independent review in comment `7249190236`. Acceptance remains withheld. No printer was contacted.

## Mainsail rollback

The former updater could move an independently changed target during post-publication rollback, then recursively discard recovery evidence. The current shell, menu and Python mutation entrypoints refuse before accessing state or performing network or service operations. No directory restoration or cleanup remains reachable through those entrypoints. Existing dashboards are preserved. Disposable tests cover shell aliases, main and removal menus, and direct Python refusal. Offline archive/digest, camera byte and limited promotion tests remain useful for a future separately reviewed transaction. They do not demonstrate a safe production health-check rollback.

## Original Option 1 pin

Archived the 14 payload paths at `14f17ef1d10986a0eff828577826e396cdf56993` from the existing manifest, plus validation-only `install-maintenance.sh` and `scripts/system.sh`. The tar SHA-256 was `cb0286d20eb45fba50f4c050c6041234311abe396d881172bb3242c38d084189`. Restricted Docker command `sh /pin/install-maintenance.sh --check-option1 /pin` failed on the exact archive with exit 2 and `set: Illegal option -` (CRLF). The archived copies of `helper.sh`, `install-maintenance.sh`, `scripts/moonraker.sh` and `scripts/system.sh` contained CRLF. Later inspection confirmed the underlying Git blobs were LF. On an isolated LF-normalized copy the exact declared module closure passed. Removing `scripts/moonraker_lifecycle.py` caused the expected import failure.

This is a packaging blocker for exact old-pin bytes. The pin was neither changed nor activated. Future packaging must explicitly define the reviewed bytes, test that exact payload, and record hashes, owner/group and mode before seeking physical approval. Follow the existing manifest and rollback proposal only after a reviewed replacement payload has been accepted.

## Manifest reconciliation

Earlier runner output normalized shell text only and measured a live Windows working copy, where other text files can have mixed endings. The older digests do not match the deterministic all-LF replays from Git. Treat the old values as historical working-copy observations rather than clean Git proofs.

| Commit | Reported historical digest | Replay from Git with all text normalized to LF |
| --- | --- | --- |
| `2d05838` | `e8057417ab14113b7a0a358871f95904d177bd946a91ce1914c04aeb9503d30d` | `7a61bb4b7cba339e298afb3814d563e240c46af2ee7cb225e1907b1a0eb90073` |
| `db6d6b8` | `c80cc0b99dbbcdf6ae65816db021e645955e19f054a9e6aeda19c7274b4d4ca9` | `76303426ee9313637abab732f829159670f9af98a4334f749d690f0e315a4aea` |

The fixed command and its isolation controls are unchanged. The runner now normalizes known text types uniformly in its disposable input tree. The final PR evidence includes independent comparison with a manifest computed directly from clean Git blobs.

## Fluidd and hardware barriers

The fixed container now attempts `unshare --user --map-root-user --mount --propagation private` for the same-mount overlay fixture. It returned `unshare: unshare failed: Operation not permitted`. The runner records one explicit skip and the cross-device and publication fixtures still run. No extra privileges were requested. Fluidd and Option 29 remain blocked.

Any later owner-approved hardware test must begin with exact pin and package validation, a read-only idle, health and storage check, and confirmed stock, CFS and camera fingerprints. Preserve the existing adopted installation and dependencies. Close helper entrypoints before a reviewed promotion or rollback, retain hash-verified originals, and stop on independently changed paths. Restart, reboot, physical motion and printing require separate approval.
