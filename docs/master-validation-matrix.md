# Maintenance master validation matrix

Baseline `2d05838a51204d14f17324d1e59569ae3dd2a79d`. All five fixed Docker suites passed, with 47 lifecycle, six extended camera and five Fluidd cases, zero skips and zero expected failures. Normalized input manifest SHA-256 `e8057417ab14113b7a0a358871f95904d177bd946a91ce1914c04aeb9503d30d`.

| Area | Evidence and current gate | Remaining dependency and next action |
| --- | --- | --- |
| Bootstrap | The old moving-branch whole-tree overlay is refused. Staged Option 1 validation remains available. | Complete a reviewed pinned allowlist deployment plan. Whole-tree mixed-version replacement and uninstall remain blocked. |
| 1 Moonraker | Offline lifecycle, interruption and canonical procd start checks. Real guard fixture verifies refusal of a loaded native updater, non-procd process, malformed config invocation and queued work. | Hardware acceptance, real power-loss tests and deployment approval remain outstanding. |
| 2 Fluidd | All mutations blocked. Disposable Linux fixtures cover real cross-device refusal and a test-only index-last prototype, retained old assets, readable mode, interrupted publication and hash-checked rollback. | Same-mount lower-backed kernel overlay fixture unavailable under fixed isolation. Production recovery and hardware remain blocked. |
| 3 Mainsail | Existing-install update only. Pinned official v2.19.0 archive digest, capacity gates and canonical ZIP path validation. Disposable archive, preservation, promotion and rollback checks. | Fresh install, broader cache compatibility, power-loss recovery and removal remain unverified or blocked. |
| 4 Camera Support | Existing integration and routing protected. Exact updater transplant covered offline. | Keep the production integration unchanged. Verify later frontend compatibility on approved hardware. |
| 5–16 | See the [offline menu dependency audit](overnight-menu-dependency-audit.md) for individual gates and dependencies. | Review each entrypoint in menu order. Leave unvalidated mutations blocked. |
| Tools and Option 29 | Current tool gates need independent review. Native updater remains disabled in Option 1. | Verify tool refusal and design the separate updater against disposable inputs. |

The current scope uses disposable fixtures only. No printer access or release approval is implied.
