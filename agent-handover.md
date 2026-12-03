# Agent handover

This document is the shared work-in-progress record for Codex, Claude Code, and
Antigravity. Read it with `AGENTS.md` and all six project-knowledge documents
before acting. `AGENTS.md` controls if any handover note conflicts with policy.

## Current shared state

- Repository: `C:\Users\Yimmy\Projects\K2-Plus-Stock-First`
- Branch: `development/stock-first`
- Current checkpoint: `c075ab6ed7fec8591c6faff1a18baa1d0ed2d760` on
  `development/stock-first`, verified on `origin/development/stock-first`;
  worktree was clean before this assignment.
- Current task: NEXT ASSIGNMENT — IMPLEMENT MAINSAIL, offline. Mainsail v2.19.0
  server, independent feature profile, procd resources, lifecycle/recovery
  routing, and synthetic regression coverage are implemented in the worktree.
  Do not contact or operate the printer. Option 04 remains locked until separate
  physical acceptance. The native motion incident remains under safety hold.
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

NEXT ASSIGNMENT — IMPLEMENT MAINSAIL is complete offline and committed/pushed
as `a17b1b0ae1cafb4290780acd5fab69cadf468c7b` on
`development/stock-first`; `origin/development/stock-first` was verified at
the same SHA and the worktree is clean. The full Linux WSL suite ran 272 tests
(270 passed, 2 skipped); focused Mainsail tests passed 9/9, focused Fluidd
service/recovery tests passed 33/33, and the Python 3.15.2 subset passed 6 with
3 secure-root fixtures skipped. Python 3.9 grammar parsing passed, but no 3.9
runtime is installed here, so target-runtime execution remains unverified. The
private release archive is verified at SHA-256
`c4d9d96f89851c6ae0709c2f20725447f3fe8c57cf193869b0083441bd93378a`; it remains
outside Git. Option 04 stays locked for separately authorized physical
acceptance. No printer access or native change was performed. HFR cadence
remains 0/3 after HFR-002. Next action: await the next assignment or separate
physical Mainsail acceptance authorization; do not unlock option 04 from these
offline results.
