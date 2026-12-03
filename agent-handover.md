> **Active checkpoint — 3 December 2026 (supersedes stale status below).**
>
> Current branch is `development/stock-first`. The working tree contains the Fluidd 4408 presentation lifecycle integration, regression-test updates, development status docs, and a development-only CI workflow. Do not treat earlier “clean tree”, 54-test, or prototype-only route statements below as current.
>
> Route behavior now implemented offline: reference-bound presentation metadata is atomically published with the Fluidd feature transaction; procd supervisor waits for native Moonraker/nginx readiness and checks exact service identity/route health; disable/update/remove/core-update/recovery restore and verify native Fluidd; integrity rejects a disabled feature that remains mounted. Recent fixes include deterministic tree digest sorting, explicit `urllib.request`, and route-aware health checks.
>
> Final regression rerun: focused lifecycle/mount/bootstrap/recovery selection **154/154 PASS** on Ubuntu WSL Python 3.15.2; local full suite **291 tests, 289 passed, 2 Node-dependent skips** on both Python 3.9.25 and 3.15.2 because Node is absent in that WSL image. The two added Option 04 regressions passed locally. GitHub Actions run 47177703347 on `dd7f7ead9a94ad9b7ce763a7e62534c768282f7c` then passed **291/291 tests with no skips** on each Python version, using Node.js 26.13.1. The workflow enters and runs within its protected root-owned scratch directory while keeping Node on PATH.
> Public documentation synchronization is active: separate main-only README worktree, MkDocs Web Wiki clone, and the newly initialized GitHub Wiki. Update/push only verified docs to main; push verified code and docs to `development/stock-first`. Do not merge executable work, enable installer, or publish a release. Verify Actions result on the pushed SHA, Pages deployment/live pages, and remote commit.
>
> No printer contact or movement is allowed; physical motion testing remains suspended after the unresolved Home-Z incident. Full Fluidd route target acceptance, current Mainsail physical service, Camera Option 05, and native behavioral parity remain pending/blocked.
>
> Public status sync is complete: development branch, docs-only main README PR #17, GitHub Wiki, and MkDocs site are pushed; Pages run 47178422203 succeeded and live pages were checked. Latest source-branch CI run 47178420461 passed both 291-test matrices. Next: continue the active master queue in order with offline Mainsail acceptance and Option 05 work; physical printer access remains prohibited by the unresolved motion hold.
# Agent handover

This document is the shared work-in-progress record for Codex, Claude Code, and
Antigravity. Read it with `AGENTS.md` and all six project-knowledge documents
before acting. `AGENTS.md` controls if any handover note conflicts with policy.

## Current shared state

- Repository: `C:\Users\Yimmy\Projects\K2-Plus-Stock-First`
- Branch: `development/stock-first`
- Original task baseline: `85be0aabd5a83bdc4dc13541470243e6d20a277f`.
  Latest commit `d82882830dcfcd42516b257e6a553b71c7b3ba83` is on
  `development/stock-first` and verified on `origin/development/stock-first`;
  the worktree is clean.
- Current task: MASTER ASSIGNMENT — FLUIDD AND MAINSAIL. It supersedes the
  TEST 01.11A requirement for native Fluidd on a separate port. Permanent
  ports are Full Fluidd 4408, Full Mainsail 4409, native Moonraker 7125; native
  Fluidd is preserved for automatic restoration without a separate port.
  Implement a reversible independently owned mechanism that presents Full
  Fluidd through the existing native nginx listener without changing stock
  files/configuration. No printer contact or physical operation is authorized.
- The target has core `0.3.7-dev`, retained recovery v8, and Full Fluidd
  v1.38.1 installed, enabled, and automatically supervised. This assignment
  used read-only printer access only.
- One controlled reboot was performed after explicit owner approval. After
  boot, Moonraker responded, Klipper was `ready`, print state was `standby`,
  idle timeout was `Ready`, and the read-only CFS object was available. The
  retained v8 recovery verifier and approved stock-integrity checker passed;
  the private history chain validated with 93 records.
- The exact owned Fluidd procd query reported one instance and the isolated
  HTTP endpoint returned 200. The real Fluidd browser reconnected without a
  manual refresh and returned to Home/`READY`, with live status, temperatures,
  and 89 visible native macros. Creality Print 7.3 remained connected and its
  camera panel showed a live image. The owner reported touchscreen response and
  the native CFS self-test. Their touchscreen Home-Z check triggered rearward
  head motion with grinding and `[CM2728-x]` abnormal X-axis resistance / motor
  released. The supplied Klipper log corroborates X position-tracking
  (`key789`) and Y homing no-trigger (`key22`) errors. Root cause and current
  mechanical safety are unknown. Stop further physical testing; do not repeat
  homing or printing.
- Earlier TEST 01.10A scope remains recorded: the owner uploaded an STL then a
  G-code file through installed Full Fluidd. The G-code's file listing,
  metadata, and toolpath preview passed at observed UI level. Existing valid
  embedded PNG data was found in four other G-code files, but Fluidd's Jobs
  view showed a generic icon and Preview rendered toolpaths instead of the
  embedded bitmap. That thumbnail-rendering failure is unresolved and does not
  block the reboot result. No G-code was printed, changed, renamed, or deleted.
- Fluidd production removal and reinstall have not been performed. Obtain
  their separate required owner confirmation before those mutations. Do not
  repeat accepted upload, macro inventory, reference capture, core update, or
  unrelated tests.
- Latest Mainsail verification: full Ubuntu WSL Python 3.14.4 suite ran 272
  tests, 270 passed and 2 skipped; the focused Mainsail/Fluidd feature set ran
  147 tests, 145 passed and 2 skipped. The focused Mainsail server/lifecycle
  tests passed 9/9. An initial scratch run failed because the copied source tree
  retained Windows-user ownership; after fixing ownership in the isolated
  scratch copy, the suite passed. No printer operation occurred.
- HFR-001 and HFR-002 are recorded. The cadence is 0/3 after HFR-002.
- TEST 01.10A remains physically incomplete because its removal/reinstall
  checks are paused after the native motion incident. TEST 01.10B investigation
  is complete, but motion parity and cause remain UNKNOWN/BLOCKED.

## Provider instruction verification

- Codex: root `AGENTS.md` was supplied to this session and its Stock First,
  shared-writer, HFR, handover, and subscription-only constraints were applied.
- Claude Code: root `CLAUDE.md` imports `@AGENTS.md`, matching the documented
  Claude instruction-import mechanism. Actual loaded-context acknowledgement
  has not been observed in a Claude Code session.
- Google Antigravity: official provider documentation says it discovers root
  `AGENTS.md`; no redundant `GEMINI.md` policy copy is needed. Actual
  loaded-context acknowledgement has not been observed in an Antigravity
  session.
- Runtime comprehension verification for Claude Code and Antigravity remains
  unresolved. A future agent must verify the shared instructions in each
  provider's own context view before taking the writer slot.

## Writer slot and next action

Codex owns the writer slot for MASTER ASSIGNMENT — FLUIDD AND MAINSAIL.
Baseline `85be0aabd5a83bdc4dc13541470243e6d20a277f` on
`development/stock-first` was clean and verified on origin. Commits
`cb2e3f4` and `d828828` are pushed and verified remotely. The port
requirement is reconciled in AGENTS.md and project knowledge: Full Fluidd
4408 through native nginx, Full Mainsail 4409, native Moonraker 7125, and no
separate native Fluidd port. The candidate exact resource manifest is
`docs/fluidd-4408-routing-operation-manifest.md`.

Current code gap: registry/integrity/recovery support exact files and procd
resources but not mount identity, preservation of a verification view of the
covered native document tree, or mount-aware independent recovery. The static
Fluidd server still expects a private standalone listener. An isolated exact
bind-mount helper exists in `scripts/stock-first-mounts.py`, with synthetic
tests in `tests/test_stock_first_mounts.py`; it is not wired into production
lifecycle/recovery. The seven focused Linux tests passed; the Linux full suite
passed 280/282 with two Node.js-dependent skips. Continue mount-aware registry,
integrity, lifecycle, and recovery work; do not claim the route is implemented.
No printer contact or physical operation is authorized; the motion incident
safety hold remains active. Update Wiki/live Wiki only at a verified
milestone. HFR cadence remains 0/3 after HFR-002.
