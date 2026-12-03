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
> Public status sync is complete: development branch, docs-only main README PR #17, GitHub Wiki, and MkDocs site are pushed; Pages run 47178422203 succeeded and live pages were checked. Latest source-branch CI run 47179438644 passed both 291-test matrices. Next: finish offline Mainsail readiness and the combined reversible frontend acceptance procedure, then proceed to Option 05 in order; physical printer access remains prohibited by the unresolved motion hold.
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

Codex owns the writer slot for the active MASTER ASSIGNMENT — FLUIDD AND MAINSAIL. The current development branch is `development/stock-first`; source commit `9cec66f9981c7cba39055bdab50d6763833d4511` is pushed and its regression workflow 47179438644 passed both Python 3.9.25 and 3.15.2 jobs (291/291 with Node.js 26.13.1).

Full Fluidd 4408 presentation lifecycle, ownership, integrity, transaction integration, supervisor and recovery are implemented and offline tested. Physical target acceptance remains blocked by the unresolved Home-Z motion incident. Mainsail v2.19.0 has its independent server, authentication bridge, port 4409, owned service resources and recovery integration; physical UI/service/reboot acceptance remains pending. Synthetic simultaneous 4408/4409/7125 integration passed 2/2 but is not official frontend or target acceptance.

The documentation-only main README PR #17 is merged at `e82a89873965a538d4c6bf6b310a8a00e376ebba`. GitHub Wiki head is `a2e3f6c`; MkDocs source head is `7056f34`; Pages run 47178422203 succeeded and live homepage, changelog, Helper Script overview, Stock Reference Library and Recovery pages returned HTTP 200. The deployment failure at 1b38106 was artifact metadata discovery; a fresh run succeeded. Permanent after-push workflow monitoring is recorded in AGENTS.md and project knowledge.

No printer contact, movement, installation, service restart or reboot is authorized. Motion testing remains suspended. Keep native Creality files/services untouched and all physical acceptance gates pending.

Combined reversible Fluidd/Mainsail physical acceptance procedure is prepared at `docs/frontend-physical-acceptance-03-04.md`; it contains no authorization to deploy and preserves the motion-incident stop. Offline Option 03/04 work is at its current limit without target access. Next: continue Option 05 offline in the assigned order, reusing historical camera findings and leaving activation locked. Preserve historical test evidence and the HFR cadence (0/3 after HFR-002).