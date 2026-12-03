# Agent handover

This document is the shared work-in-progress record for Codex, Claude Code, and
Antigravity. Read it with `AGENTS.md` and all six project-knowledge documents
before acting. `AGENTS.md` controls if any handover note conflicts with policy.

## Current shared state

- Repository: `C:\Users\Yimmy\Projects\K2-Plus-Stock-First`
- Branch: `development/stock-first`
- Baseline before this policy change: `a3da7ad55adfd3a2098e6d7d2d9bd00324ebd2b4`
- Policy commit: `5dc1d647cfbf567fe1652cfb52cbbca61c45976f`.
- Final handover commit: the commit containing this version of `agent-handover.md`;
  its parent is the policy commit above. Verify the exact current commit with
  `git rev-parse HEAD` and the clean state with `git status --short --branch`.
- Policy change set: `AGENTS.md`, `CLAUDE.md`, `agent-handover.md`, and the six
  `docs/project-knowledge/` documents. No production code, printer files, or
  private printer data changed. No tests or background transactions were run.
- Writer: Codex's single-writer slot is released after this handover commit is
  pushed and its remote commit is verified. Until then, no other agent may
  modify the repository or printer.
- TEST 01.10A remains **in progress**, not accepted as complete. The installed
  target state recorded in the knowledge register is core `0.3.7-dev`, retained
  recovery v8, Fluidd v1.38.1 enabled and automatically managed. Its approved
  stock baseline and reference manifest were verified unchanged in that
  checkpoint. Do not repeat that verification without a relevant change.
- Already recorded TEST 01.10A checks include read-only target integrity and
  recovery checks, browser readiness/reconnect, settings persistence, and one
  macro's parameters. The exact browser upload-only workflow remains blocked:
  Codex's browser control could open Fluidd's upload menu but cannot select its
  native file chooser. No upload request or print action occurred.
- Harmless synthetic upload fixture, if needed for the owner-assisted browser
  step: `C:\Users\Yimmy\AppData\Local\Temp\TEST-01.10A-upload-only.gcode`
  (359 bytes, comments/metadata only; SHA-256
  `FC3927E91F56B10690660CA21142327A1D5A15B0C14B23E8BABEABAD0E34349C`). It is
  not a printer command file. The owner should select **Upload Files** only and
  must not select Upload & Print, print, or execute a macro.
- No TEST 01.10A controlled reboot, production Fluidd removal, or reinstall has
  occurred. These remain gated on completion of the upload workflow and
  separate owner approval. Do not imply those steps were approved by a prior
  confirmation to continue.
- HFR-001 is recorded. Cross-provider cadence is **0/3 subsequent completed
  test assignments**. This policy task does not increment the counter.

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

Codex's only mutation in this handoff is the policy/documentation change. After
the final handover commit is pushed and verified, the writer slot is released.
The next development action remains TEST 01.10A: have the owner perform
the one harmless upload-only selection in the already-open Fluidd UI, verify
upload/notification/metadata/thumbnail outcomes, and only then continue through
its separately approved physical acceptance gates. Do not start a later TEST
assignment or activate another feature from this handover.

Before acting after this handover, verify `git status --short --branch` and
`git rev-parse HEAD`; the commit containing this handover is its exact shared
state boundary. Update this document before any provider switch or subsequent
mutation.
