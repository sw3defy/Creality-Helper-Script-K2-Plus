# Agent handover

This document is the shared work-in-progress record for Codex, Claude Code, and
Antigravity. Read it with `AGENTS.md` and all six project-knowledge documents
before acting. `AGENTS.md` controls if any handover note conflicts with policy.

## Current shared state

- Repository: `C:\Users\Yimmy\Projects\K2-Plus-Stock-First`
- Branch: `development/stock-first`
- Current checkpoint: `34fe06e467825220f291ea6af2c287352553e047` on
  `development/stock-first`, pushed to `origin/development/stock-first`; the
  worktree was clean when this assignment began.
- Current task: continue TEST 01.10B as read-only native motor-control incident
  analysis, prepare a sanitized Creality incident report, and make independent
  offline progress on Mainsail. Do not contact or move the printer. Motion
  acceptance remains blocked. Reuse the incident log/source conclusions in the
  TEST 01.10B knowledge records; do not repeat broad scans.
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
- TEST 01.10B targeted bridge regression after the synthetic fixture addition:
  Windows Python 3.15.2 + Node passed 6/6; Ubuntu WSL Python 3.14.4 passed 4
  and skipped 2 Node-only fixtures because Node is unavailable in WSL. No full
  suite was rerun because production code did not change; prior full-suite
  results remain as recorded in `test-register.md`.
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

Codex owns the writer slot for this assignment. Starting checkpoint is
`34fe06e467825220f291ea6af2c287352553e047`; the worktree was clean. The
current pending changes are documentation only: a sanitized Creality incident
report draft, a Mainsail offline operation manifest, and updated project
knowledge/test records. `git diff --check` passed. No regression suite was run
because no executable code changed. No printer contact, movement, service
operation, install/removal, or native-file modification occurred.

The first visible Home-Z axis-homing leg is logical Y-negative toward the
front. The explicit failed-G28 path calls `motor_off()`, clears Klipper's
homed-axis tracking, and raises before the later same-ID retry. No per-motor
step/dir, encoder, or driver-readiness trace is available; cause of the earlier
rearward movement remains UNKNOWN and physical movement remains on hold.
Historical MR54.01 reports 9/9 successful homing checks without raw traces.

Mainsail v2.19.0 historical UI findings were reused without repeating tests.
The current checkout has no `features/mainsail/`; the active procd manager is
Fluidd-specific. The old installer and historical transaction test fixture
are not production candidates. The new operation manifest records exact
proposed paths and gates; option 04 remains locked and no Mainsail package is
installed or activated. HFR cadence remains 0/3 after HFR-002.

Next action: review the completed documentation diff, commit and push verified
records, then update this handover to the resulting exact checkpoint. A future
Mainsail implementation assignment can start from its operation manifest; the
motion cause requires Creality's per-motor/encoder and initialization evidence.