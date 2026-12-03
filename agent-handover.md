# Agent handover

This document is the shared work-in-progress record for Codex, Claude Code, and
Antigravity. Read it with `AGENTS.md` and all six project-knowledge documents
before acting. `AGENTS.md` controls if any handover note conflicts with policy.

## Current shared state

- Repository: `C:\Users\Yimmy\Projects\K2-Plus-Stock-First`
- Branch: `development/stock-first`
- The prior documentation checkpoint `50bdf129c21dab6867b83a01a60569bc2e1b5146`
  is pushed to `origin/development/stock-first`; verify exact `HEAD` before
  continuing.
- Current task: TEST 01.10B owner-corrected unexpected pre-home motion
  investigation is continuing read-only; do not treat the rearward movement as
  normal Y-first homing. Motion acceptance remains blocked. Starting
  commit: `26e3554b4852d3f604e07c5336e45394f759c1a9`. Evidence, test, policy,
  and project-knowledge commit: `7ba326bfd1ef1a7a975ee1e6f582036c90414b90`.
  The handover was finalized in a subsequent commit. Verify the actual local
  and remote `HEAD` before any next work.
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

The current writer is Codex. Commit `7ba326b` added the mandatory Native
Behavioral Parity rule, stock-versus-Full-Fluidd matrix, HFR-002 record, and a
synthetic exactly-once/correlation test. A focused read-only target follow-up
verified Moonraker's config root and Klippy's actual config/include graph:
both resolve to `/mnt/UDISK/printer_data/config/`. The five support files
served to Fluidd are exactly those included by Klippy. Their hashes and
2026-06-23 05:52:34 +0300 mtimes match the selected F008 ROM template; the UTC
timestamp exactly matches the ROM BusyBox build timestamp. The live
`printer.cfg` mtime aligns with the native SAVE_CONFIG log and named backup;
its main body matches the approved working snapshot/backup and no homing,
movement, or motor-protection setting changes were found. Current clock, log,
uptime, and running NTP are consistent, but full historical clock accuracy is
not provable. The read-only findings are recorded in verified findings and
the test register; the known-failure note, unresolved questions, README,
behavioral matrix, and handover were updated in commit `4fcac26`, pushed to
origin, and verified against the remote ref. No target file was modified.
Earlier sanitized log
counts found frequent Serial_485 records, including before and around the
incident, without causal evidence. No confirmed Helper Script production
defect was found. Targeted tests passed 6/6 on Windows Python 3.15.2 with Node;
WSL Python 3.14.4 passed 4 and skipped two Node-only tests. The follow-up
documentation is committed and pushed. Remaining evidence needed to determine
the motion incident's cause includes the touchscreen's exact request and
event-time homed axes/coordinates, plus Creality's interpretation of the native
fault. Do not perform physical motion, printing, service changes, reboot,
installation, or removal. Before another writer starts, verify local and remote
branch heads.

After this documentation/source-only commit, do no printer motion, printing,
service restart, reboot, installation, removal, or stock modification. The
owner-reported native Home-Z fault and Klipper X/Y errors remain unresolved;
physical motion acceptance must await Creality-guided resolution and a new
explicitly scoped assignment. The owner clarified all axes were unhomed and
the rearward move was an extra wrong-way movement before the later normal XY/Z
sequence. Read-only logs show a first failed homing invocation followed 110 ms
after its final error response by a second override invocation. The approved
snapshot/ROM homing values infer Y-negative (usual frontward home); static
configuration does not explain the extra rearward move. No `SET_KINEMATIC_POSITION`
or Y+100 FORCE_MOVE was logged, but compiled PRTouch caller logic and the exact
touchscreen request are unavailable. Do not equate this with the normal
Y-first path or test motion. Findings are being updated in the permanent
knowledge docs. Fluidd remains installed and enabled. Keep the thumbnail
failure, uploaded user files, and existing stock/reference state.

Before a provider switch, commit, or further physical mutation, verify the
working tree and exact `HEAD`, then update this handover with the resulting
checkpoint and next action. Do not start a later TEST assignment.
