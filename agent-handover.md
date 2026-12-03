# Agent handover

This document is the shared work-in-progress record for Codex, Claude Code, and
Antigravity. Read it with `AGENTS.md` and all six project-knowledge documents
before acting. `AGENTS.md` controls if any handover note conflicts with policy.

## Current shared state

- Repository: `C:\Users\Yimmy\Projects\K2-Plus-Stock-First`
- Branch: `development/stock-first`
- Current checkpoint: `e49cd85c6486f9969ca1b65c0d80cec649eca929` on
  `development/stock-first`, verified on `origin/development/stock-first`;
  worktree is clean.
- Current task: TEST 01.11A Mainsail port correction is complete offline. The
  permanent allocation is Full Fluidd 4408, Full Mainsail 4409, native
  Creality Fluidd 8090, and native Moonraker 7125. Mainsail was corrected from
  the initial 8090 implementation to 4409. Full Fluidd 4408 routing remains
  blocked: historical evidence records stock nginx and native camera routes
  on 4408. No compliant independent router is established. No printer contact
  or physical operation occurred.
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

TEST 01.11A implementation and handover are committed on
`development/stock-first`. Mainsail's service default/profile, core-update
health check, and recovery default use 4409. No other active service port
changed. Offline Linux WSL Python 3.14.4 tests: Mainsail 11/11, Fluidd
service/recovery 34/34, full suite 275 total, 273 passed and 2 skipped.
Windows Python 3.15.2 subset: 8 passed, 2 root-metadata skips; one initial
transient Fluidd socket-abort failure passed isolation and the repeat run.
Python 3.9 syntax grammar passed across 10 files; no 3.9 runtime was installed.
Full Fluidd remains on legacy 8088 because required 4408 conflicts with the
historical native nginx/camera listener. Native Fluidd 8090 and a compliant
route remain unverified. No native nginx/network settings changed, no printer
contact occurred, and option 04 stays locked. HFR cadence is 0/3 after HFR-002.
Writer slot is released. Next action: a future assignment must resolve the
Full Fluidd 4408/native listener collision using a Stock First-compliant route
or leave the requirement blocked; do not modify native nginx/network settings.
