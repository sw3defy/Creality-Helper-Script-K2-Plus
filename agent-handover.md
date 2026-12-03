# Agent handover

This document is the shared work-in-progress record for Codex, Claude Code, and
Antigravity. Read it with `AGENTS.md` and all six project-knowledge documents
before acting. `AGENTS.md` controls if any handover note conflicts with policy.

## Current shared state

- Repository: `C:\Users\Yimmy\Projects\K2-Plus-Stock-First`
- Branch: `development/stock-first`
- Policy commits: `5dc1d647cfbf567fe1652cfb52cbbca61c45976f` and
  `661525abe5251e1dbc9d20696bd03ee157eb03de`; both are pushed to the remote
  development branch.
- Prior pushed TEST 01.10A documentation checkpoint:
  `e7b5619379f972b0263406b9a0242874ccbcb708`. This documentation-only handover
  records the subsequent read-only target thumbnail inspection and browser
  verification. After this checkpoint is pushed, release the writer slot
  while awaiting reboot approval.
- TEST 01.10A remains **in progress**, not accepted as complete. The installed
  target state recorded in the knowledge register is core `0.3.7-dev`, retained
  recovery v8, Fluidd v1.38.1 enabled and automatically managed. Its approved
  stock baseline and reference manifest were verified unchanged in that
  checkpoint. Do not repeat that verification without a relevant change.
- Previously recorded checks include read-only target integrity/recovery,
  browser readiness/reconnect, settings persistence, and one macro's
  parameters. The owner has now confirmed two uploads through installed Full
  Fluidd v1.38.1: first an STL, then a G-code file. The G-code is visible in
  the installed app's file list; Fluidd displayed parsed metadata and rendered
  a 703-layer toolpath preview. It was not printed, renamed, or deleted.
- The upload and metadata path passes at application level for the current
  authenticated browser session. The file list updated without an agent-issued
  reload, consistent with a live update, but no raw notification frame or
  bridge RPC trace was captured. Read-only target inspection found four other
  existing G-code files with two valid PNG thumbnails each; the owner's upload
  had none. Full Fluidd v1.38.1 showed a generic file icon and its G-code
  Preview rendered toolpaths instead of the embedded thumbnail. This is a
  physical UI failure with valid test data; root cause remains unresolved.
  It does not block the separate reboot test. No files were modified.
- No controlled reboot, production Fluidd removal, or reinstall has occurred.
  A reboot requires separate explicit owner approval. Removal and reinstall
  require their own later approval. Fluidd remains enabled and automatically
  supervised.
- HFR-001 is recorded. TEST 01.10A remains incomplete, so the cross-provider
  cadence remains **0/3 subsequent completed test assignments**.

- This checkpoint changes documentation only; there are no production code
  changes or printer-side mutations. Reuse the previously recorded regression
  results; do not rerun them for this documentation correction.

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
- Local Claude Code and Antigravity application processes were present, but
  their windows were minimized and neither `claude`, `antigravity`, `agy`, nor
  `gemini` was available as a shell command. No undocumented app API, separate
  provider account, or separately billed API was used. Runtime comprehension
  verification remains unresolved; the next agent using each provider must
  confirm the loaded file in its own instruction/context view and acknowledge
  the shared-writer and HFR rules before taking the writer slot.

## Writer slot and next action

The next TEST 01.10A action is to request the owner's explicit confirmation
for one controlled reboot. Thumbnail rendering failed with suitable existing
data and remains a separate unresolved issue; it does not block the reboot
acceptance. Do not print, delete, rename, or upload another file. After reboot
acceptance, request separate approval before production Fluidd
removal/reinstall. Do not start a later TEST assignment or activate another
feature from this handover.

Before acting after this handover, verify `git status --short --branch` and
`git rev-parse HEAD`; the commit containing this handover is its exact shared
state boundary. Update this document before any provider switch or subsequent
mutation.
