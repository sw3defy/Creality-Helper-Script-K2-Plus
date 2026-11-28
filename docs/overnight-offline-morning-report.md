# Overnight offline review report

The PR #7 supervisor queue authorized offline investigation while Assignment 003 awaits independent acceptance. No printer was accessed. No service operation, firmware change, merge or release was performed.

| Work item | Evidence |
| --- | --- |
| Option 1 transaction challenge | Commit `7e2c8c9` addresses an observed commit-marker rename followed by a failed directory sync. The new fault-injection case confirms retry refuses to register until sync succeeds. The existing deployment pin remains pending review. See `docs/moonraker-overnight-transaction-challenge.md`. |
| Fluidd EXDEV fixture and design | Commit `e098f89` adds four passing cases, including real cross-device EXDEV and index-last publication with old assets retained. The test is a stand-in served tree. Actual kernel same-mount overlay copy-up remains unverified. Option 2 and its production code remain untouched. See `docs/fluidd-exdev-offline-design.md`. |
| Fixed test runner | Commit `0983cb6` adds an exact saved Docker command with an image pin, no pull, no networking, a read-only repository bind and unprivileged execution. Tests use disposable tmpfs under the container. See `docs/offline-regression-runner.md`. |
| Camera preservation | Three new cases passed for exact UTF-8 bytes, intact legacy injection and rejection of a noncontiguous legacy block. Two new cases document existing updater gaps as expected failures. A CRLF camera block is normalized and invalid UTF-8 is replaced rather than refused. These are unresolved byte-preservation findings for the future web UI review. The camera installer, updater, stock camera files and routing were left unchanged. |
| Later feature audit | `docs/overnight-menu-dependency-audit.md` records observed routes and proposed acceptance tests without enabling any feature. In addition to blocked prerequisites, the source audit found that the Mainsail wrapper does not check the registry write result and three placeholder features return shell success. |

The saved runner returned zero for all five suites. The lifecycle suite passed 39 of 39, the migration planner passed five scenarios, static safety and shell checks passed, the camera suite ran the earlier cases plus five new cases with two expected failures, and the Fluidd fixture passed four of four. The original camera suite's duplicate ZIP warning is intentional.

The deployment closure test also builds the disposable staged tree from the exact documented allowlist and the two validation-only files. Removing the lifecycle module is rejected before promotion.

The sandbox denied access to `.git/index.lock` when staging the last batch. The tested changes remain in the working tree in `tests/test_moonraker_lifecycle.py`, `tests/test_web_ui_camera.py`, `docs/overnight-menu-dependency-audit.md`, and this report. The last pushed head is `0983cb6`.

Review blockers remain the Option 1 deployment pin, actual overlayfs semantics for Fluidd, and the two web UI byte-preservation gaps. Future hardware validation and any software deployment require separate owner approval.
