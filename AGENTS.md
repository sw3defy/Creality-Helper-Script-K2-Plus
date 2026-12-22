# Current visible interface

The approved offline menu has 22 consecutive visible options. Keep internal
registry and Git IDs unchanged. The mapping is in
[the interface record](docs/interface-finalization.md). Visible 18 manages
updates, 21 enters Stock Mode and 22 performs Complete Uninstall. Visible 12
is GitHub backup, 13 local backup and 14 selective restore; 09 supplies
Entware. References in dated historical records retain their original numbers.
Use cyan headings, white options and prompts, green verified success, red
errors or safety warnings, and grey inactive or unavailable states. Never
use yellow. Describe each state-changing operation and use the exact shared
prompt `Do you want to proceed: yes (y) / no (n)?`. Public installation stays disabled
until the owner approves the finalized interface and physical acceptance.

## Permanent Git update boundary

Use the isolated, root-owned Git checkouts for core and individual feature
releases. Fetch the pinned owner release and fast-forward only; never run Git
against native Creality files, installed user data, or recovery libraries.
Publish only verified changed components through the existing durable ownership
journal. Keep independent recovery usable without Git. Do not revive per-file
HTTP downloads or a full-install pipeline for routine updates. The v91-to-v93
migration is the one-time guarded bridge. See
[the architecture](docs/modular-git-architecture.md).

## Native protection and proportionate verification


Prioritize native Creality files, Moonraker, Klipper, configuration and behavior.
Verify incoming package identity, relevant ownership and prerequisites, transaction
consistency and rollback, and the changed functionality. Keep comprehensive audits
for explicit requests, recovery or evidence of corruption. Reuse accepted evidence
for unchanged behavior and test only changes and their safety dependencies.
Do not repeat physical cycles, benchmarks, dependency research or full local suites
without a documented technical reason. Use the existing CI workflow for consolidated
regression coverage. Consolidate genuinely duplicate tests when touching them, while
preserving meaningful safety coverage. Documentation-only work needs no software
regression run. Progress is measured by working functionality and reliability.

## Option 12 backup architecture

Option 12 provides opt-in, user-owned private GitHub configuration history and
separately selected age-encrypted recovery. Keep private identities off the
backup repository and never upload authentication credentials or private keys.
Verify private repository ownership and write access before each write; never
force-push. Preserve independent Option 13 and use Option 14 for reviewed,
separately authorized restoration. Option 09 supplies optional isolated Git and
age. No additional menu retirement is authorized. Physical acceptance remains
separate from offline evidence.

## Component-level updates and dependency availability

For a same-layout owned feature, prefer the shared journaled component
transaction when only owned components change. Preserve verified unchanged
assets and running services where possible. Retain the full-tree transaction
for structural changes and all applicable live safety, ownership, stock and
independent recovery gates. Never claim an offline timing as physical
acceptance. Option 12 uses verified private Entware Git and a separately
confirmed private GitHub repository as described below.

## GitHub configuration backup

Retain the local Git foundation and use Option 09's private, pinned Git runtime.
Remote synchronization is opt-in and limited to a user-owned private GitHub
repository. Verify visibility and write access before each write, never force
push, and keep credentials outside backup history. Only reconstructed, explicitly
allowlisted non-sensitive values may enter the new Git history or remote.
Preserve legacy history and user files. Keep Option 13 independent and use
Option 14 for selective review. Removing Option 09 must not break Option 12.
No live credentials, repository creation or printer upload during offline work.

# Permanent development rules

## Permanent operation progress display

Show a progress bar, percentage and current phase for initial installation,
core updates, feature installation, update, removal, activation and deactivation,
restoration, recovery and Complete Uninstall. Use real byte counts where known
and completed transaction stages otherwise. Keep the last completed stage while
work is unmeasurable. Show 100% only after mandatory verification succeeds.
Report cancellation and failure without claiming completion. Use the shared
terminal colors and an ASCII fallback for PuTTY or limited terminals. Reuse
existing events without adding delays, network requests or verification.

## Owner-approved v1.0.0 release deviations

For this release only, the owner accepts the v99 update measurements of
34.465 s excluding confirmation waits and 36.698 s externally, standalone
startup of 3.306 s and internal startup of 0.872 s. Scoped native protection
passed. The 30 s update and 1 s startup limits were exceeded. Keep these
recorded as accepted deviations, with the original targets available for future
work. Do not repeat installations or create a performance candidate to
remeasure them. Public installation requires final owner approval.

## Protection by design

- Protect native Creality and Moonraker through exact ownership and write
  boundaries. Installers may act only within their authorized scope.
- Keep features independently installable, updateable and removable. Direct
  Git is the permanent update path, with verified revisions and rollback.
- Scope routine verification to the operation. Reserve comprehensive stock
  audits for explicit audits, recovery, identity changes or integrity anomalies.
  Reuse verified evidence only while its transaction and live identities hold.
- Treat performance limits as hard maxima and minimize elapsed time without
  weakening safety, durability or recovery. Include required local work.
- Reuse accepted evidence. Avoid repeated tests and investigations, and focus
  development on a complete, usable product.

## Feature retirement requires owner consent

Keep every existing option and its implementation unless the owner explicitly
approves retiring that option. Record evidence and a recommendation when a
feature duplicates native behavior or cannot be safely integrated. A blocked
or locked feature remains listed. Preserve menu numbering and recovery options.
Previously approved retirements remain historical and must not be reintroduced
without a separate decision.

## Feature value and simplification

Before implementing an option, compare its proposed behavior with the native
Creality controls and the existing Fluidd and Mainsail capabilities. Reuse
recorded evidence and source. Implement only a demonstrated, meaningful addition.
Prefer improving an existing capability where that meets the need. Retire
duplicate options and their unused code and exclusive tests, preserving history
and the numbering of other options. Avoid extra dependencies, maintenance and
installation work for convenience alone. Do not run physical tests to justify
an unnecessary feature or deploy a core update solely to retire one.

Present proposed retirements to the owner and obtain explicit consent before
removing any menu option or implementation. Preserve undecided options and
their numbers. A value review alone grants no retirement authority. The owner
approved retirement of 07, 08, 10, 18, 21, 22, 23 and 30, and retained 13 as an
alternative touchscreen.

The owner also approved retiring Option 09 in the v79 offline assignment.
Options 11, 13, 14, 15, 16, 17 and 20 remain listed. A compatibility blocker
does not authorize retiring an option.

## Mandatory performance limits — owner decision, 17 December 2026

These limits supersede all earlier preferred and maximum times for the listed
operations. They apply to every existing and future option.

| Operation | Mandatory maximum |
|---|---:|
| Main menu startup | 1 s |
| Submenu startup | 0.2 s |
| Return to menu | 0.2 s |
| Feature install, activation, deactivation, update, repair or removal | 15 s |
| Core update | 30 s |
| First installation | 60 s |

Measure from the requested operation through the next usable menu prompt.
Include local preparation, validation, extraction, publication, service work,
cleanup and rendering. Report external downloads and transfers separately, and
exclude user input wait. Never move a measurement boundary to obtain a pass.
Health checks remain scoped and within their existing 5 s maximum.

Every listed time is a hard upper limit. Optimize for the minimum safe execution
time, including when an operation already meets its limit. Aim for near-instant
menus and avoid processing simply because time remains in the budget. A faster
operation is preferable when native protection, integrity and recovery remain
equivalent. Measure only necessary operations.

Optimize the shared engine and reuse verified results only within a valid,
unchanged transaction. Preserve stock integrity, ownership, authentication,
durability and independent rollback. Do not increase timeouts or skip safeguards.
Record an exceeded limit as a failure. When a limit cannot be met safely, identify
the demonstrated bottleneck and propose a practical solution. Offline timings
are preliminary and do not establish printer acceptance. Consolidate fixes before
preparing a package and use focused tests and existing CI.

## Project knowledge record

- Before starting a development assignment, read all six documents in
  `docs/project-knowledge/`: `README.md`, `test-register.md`,
  `verified-findings.md`, `architecture-decisions.md`, `known-failures.md`, and
  `unresolved-questions.md`.
- Update the relevant knowledge documents whenever an assignment adds evidence,
  changes an architecture decision, fixes or discovers a failure, or leaves a
  question unresolved. Record new tests and verified results in
  `test-register.md` in the same change as their implementation.
- Keep evidence provenance explicit: distinguish owner/supervisor-supplied
  historical reports, independently reviewed historical artifacts, source
  findings, offline test results, and physical results observed directly in the
  current assignment. Never turn a historical report into a new verification
  claim, infer missing logs, or repeat a completed test without a documented
  technical reason.
- Do not copy private firmware, printer configuration, credentials, identifiers,
  or raw CFS payloads into these public knowledge documents. Summarize only the
  minimum evidence needed and link to local/private references by descriptive
  title without exposing private paths.

These requirements apply to every agent and future assignment in this repository.

The approved current interface has 23 consecutive visible options. Preserve
stable internal IDs and historical numbering in earlier reports. Advanced
Klipper Macros is visible Option 07. The public installer remains disabled
until the owner approves release and the required physical acceptance.

## Background execution and desktop non-interference

- Never take control of the owner's mouse or keyboard, steal window focus, or
  interfere with active desktop applications. If an independently controlled
  Codex pointer is available and has been verified not to capture owner input
  or focus, it may be used for a task that truly requires graphical interaction;
  otherwise use background/headless methods or ask before desktop interaction.
- Run commands, builds, scripts, and tests as background/non-interactive
  processes. Use hidden or minimized terminal windows and headless browser
  verification where supported.
- A separate window is not sufficient if it interferes with active desktop
  use. If required graphical interaction would control the owner's desktop,
  stop and ask for permission before doing it.
- Preserve the current development state and continue safe work that does not
  require desktop interaction. Report an execution-environment limitation
  promptly when the required background or isolated execution is unavailable.

## Permanent accelerated development strategy

Use the ordered cycle **PROTECT -> INSTALL -> TEST -> VERIFY -> CONTINUE** for
every feature and maintenance assignment:

1. **PROTECT:** identify protected stock and user state, verify the approved
   reference and ownership boundary, and prepare a tested independent recovery
   route before any mutation.
2. **INSTALL:** stage and publish only independently owned changes, within the
   exact authorized scope, using a serialized transaction. This sequence never
   supplies physical-operation approval or overrides any safety gate.
3. **TEST:** run only the focused regression, integration, or physical checks
   required by the change; reuse accepted evidence and do not repeat tests
   without a documented technical reason.
4. **VERIFY:** verify postconditions, native behavior, integrity, recovery,
   ownership, and remote CI where applicable before reporting success.
5. **CONTINUE:** proceed to the next authorized task or menu option in numerical
   order without pausing for routine progress confirmations. Stop only for
   required owner authorization, manual intervention, or a genuine
   safety-critical blocker; keep independent safe work moving.

This strategy accelerates execution but cannot relax Stock First, native
behavioral parity, transaction safety, approval boundaries, or physical
hardware restrictions.

## Shared multi-agent development and handover

OpenAI Codex, Anthropic Claude Code, and Google Antigravity share this checkout,
the `development/stock-first` branch, Git history, all six project-knowledge
documents, and the root `agent-handover.md`. This file remains the single
authoritative source of project rules. Provider-specific files may only point
to or import this file; they must not copy or override its policies.

- Codex and Antigravity use the root `AGENTS.md`. Claude Code uses the thin root
  `CLAUDE.md` import of `AGENTS.md`. Before relying on provider discovery, verify
  the file appears in that provider's loaded instruction/context view.
- Before any assignment, read all six documents in `docs/project-knowledge/`
  and `agent-handover.md`. Confirm this repository path, branch, HEAD, worktree
  state, current assignment, active writer, pending owner approvals, and HFR
  counter. A provider's private memory is never a substitute for these records.
- All providers use this same local checkout. Do not create a second clone,
  worktree, or branch to work around the shared-writer rule. Only one named
  agent may modify repository files or the physical printer at a time. Read-only
  inspection is allowed, but no second agent may start a mutation while the
  writer owns the handover slot.
- Claim the writer slot in `agent-handover.md` before the first mutation. Before
  handing off, record the exact branch and commit, worktree/staged/untracked
  state, changed paths, tests/processes/transactions in progress, printer state
  when relevant, completed and pending approvals, and the single next action.
  Release the slot only after changes are verified and the handover is updated.
  The receiving agent must read and acknowledge that exact state before writing.
- The Historical Findings Review (HFR) cadence is project-wide and stored in
  `docs/project-knowledge/test-register.md`; switching providers, sessions,
  branches of conversation, or machines never resets it. Advance it only when
  a test assignment is completed, not for policy/documentation-only work or an
  interrupted assignment. Perform HFR at each third completed test assignment.
- Preserve accepted evidence, architecture, safety requirements, and pending
  owner approvals across handoffs. Do not repeat accepted tests without a
  documented technical reason. A handoff does not grant printer access or
  approve a physical operation.
- Use existing provider subscription allowances only. Do not configure or call
  separately billed APIs, add paid credits, or move credentials between
  providers. If a provider workflow requires separate billing, do not use it.
- Provider-specific instruction support does not change Stock First: preserve
  native Creality functionality, independent recovery, ownership boundaries,
  and all other safeguards in this file.

## Stock First

**STOCK FIRST. NATIVE FIRST. ADD-ONS SECOND.** Stock First means preserving
native functionality, including Creality Print, CFS, touchscreen, cameras,
Moonraker and hardware safety. It does not require every stock file to remain
byte-identical. Necessary, narrowly scoped changes to native configuration,
macros or software are permitted when they add genuine value, preserve native
behavior, are documented and reversible, and have ownership, backup and recovery
protection. Prefer the simplest compatible solution. Apply the exact-change
review and approval process below before physical application. No policy change
releases a motion, calibration or other safety hold.

This is not an absolute prohibition on native changes. In particular, a
camera feature may require a narrowly scoped change to a native camera-related
file, nginx route, camera service startup, or frontend integration. Do not
reject a proven and technically justified camera solution solely because it
needs such a change. Prefer the smallest effective reversible change, preserve
the original bytes and metadata, retain native camera access and authentication,
and verify firmware-update compatibility. This clarification authorizes offline
development and analysis only; physical application remains subject to the
separate physical-operation authorization for the active assignment. The owner
has now explicitly authorized Codex to modify, replace, add, or remove any
necessary non-motion-related files for Helper Script development, including
native camera/nginx/service/startup/frontend/networking components and
installation, recovery, tests, and documentation. No additional approval is
needed for individual source changes within that scope. Every change must be
documented, preserve original bytes/metadata and native authentication,
transactionally reversible through feature removal and Revert to Stock, and
firmware-update compatible. Printer motion, homing, heating, calibration,
printing, CFS actuation, reboot, and all protected motion/safety files remain
subject to existing restrictions. Never indirectly compromise protected
motion or safety behavior.

## Permanent frontend and native service ports

The required allocation is:

| Service | Required port |
|---|---:|
| Full Fluidd | 4408 |
| Full Mainsail | 4409 |
| Native Moonraker | 7125 |

These are architectural requirements, not proof that the current target has
already been routed to them. Native Creality nginx continues to own port 4408;
Full Fluidd must be presented through that listener by an independently owned,
reversible mechanism. Preserve the native document tree beneath the add-on
presentation so disabling/removing Full Fluidd restores native Fluidd on 4408
automatically. Do not assign native Fluidd a separate port. The previously
used Full Fluidd ports 8088 and 8090 are superseded and must not be used as
workarounds. Keep Mainsail on 4409 and Moonraker on 7125.

Any port-routing design must be separately owned, reversible, transactional,
and exactly represented in ownership/integrity/recovery records. It must
preserve native nginx API/WebSocket proxying and camera routes, Creality Print,
CFS, and other native behavior. Fail closed on occupied or unexpected routes.
Do not edit native nginx configuration, native service definitions, startup
files, or network settings merely to force the frontend port allocation. The
owner's explicit non-motion development authorization permits a camera-related
change in those files only when it is necessary for the camera feature and
meets the preservation, authentication, transaction, recovery, and compatibility
requirements above. If no safe solution can preserve these requirements, record
the conflict and leave the route blocked; do not weaken Stock First or claim the
requested allocation is implemented.

- Preserve original Creality firmware, scripts, macros, configuration, calibration,
  startup scripts, service definitions, `rc.local`, movement, homing, CFS, fan
  selection, motor protection, and Creality Print connectivity.
- Prefer native macros, commands, and APIs. Never replace working native
  functionality with generic alternatives or sacrifice it for third-party
  compatibility.
- Require a complete change analysis before feature installation. Verify stock
  integrity before and after every installation, update, and removal. Verify native
  runtime functionality as well as file integrity.
- Never make untracked, automatic, or incidental changes to stock files. If an
  add-on compromises native functionality, redesign or abandon it. A native
  modification is allowed only as a specifically approved controlled exception
  under the process below; integrity checks, updates, and recovery must never
  silently restore or overwrite native state.
- Prefer original Creality macros and supported native interfaces. Use independent
  Helper Script-owned files. Never create hidden stock modifications, broad path
  exceptions, or automatic stock-file restoration.
- Preserve native Klipper macro definitions by default. Do not copy, rename,
  override, wrap, shadow, or add generic replacements for native macros without
  a specifically approved, reversible change. Preserve native names, definitions, descriptions, parameters,
  default, variable, dependency, and native visibility rule. Frontends must
  discover and invoke the original macros through native Moonraker. Macro
  acceptance is dynamic for each verified model/firmware/build: compare the
  native inventory and full definitions against that identity's approved
  read-only reference and exact registered changes. Fail acceptance on an
  unexplained addition, missing macro, or changed definition. The historical K2 Plus inventory of 94 macros,
  89 visible and five hidden underscore-prefixed macros, is evidence for that
  tested device only, not a universal count.
- All installed/enabled Helper Script services must be automatically managed.
  Installation/activation starts them; enabled services start after reboot and
  power restoration; services wait for required dependencies and recover from
  unexpected exits or temporary dependency loss with bounded restart-loop
  behavior. Disabled state persists across reboot. Updates restart only affected
  owned services; removal stops them and removes their exact registered startup
  resources. Complete Uninstall removes all Helper Script-owned services and
  startup resources. Normal operation must not require SSH, PuTTY, manual
  service commands, or manual configuration edits.
- Use native OpenWrt `procd` where appropriate. Keep Helper Script init
  definitions and boot links independently owned, exactly registered, integrity
  checked, and covered by transactional recovery. The integrity checker may
  recognize only exact verified registered additions and approved changes.
  Native service and startup changes require the exact-change process below.
  Firmware and protected safety changes remain separately restricted. Never
  broaden integrity exclusions or regenerate an
  approved stock baseline. Offline service-manager fixtures do not establish
  physical boot acceptance; prepare a separately confirmed controlled reboot
  test.
- If evidence indicates that a feature may require a native-file or native-
  configuration change, first document the exact path, proposed minimal diff,
  technical justification, compatibility, risks, preserved metadata, and tested
  rollback procedure. Prefer a simple, maintainable change when a complex
  workaround would be less reliable; do not make a native change solely for
  convenience or frontend parity. Offline implementation and synthetic tests
  may proceed without modifying the printer. Physical application requires
  explicit owner approval of that exact change; a generic Yes/No installation
  confirmation or general printer-access authorization is not sufficient.
- Before physical application, preserve the exact original file and metadata;
  register the approved modification and its original/replacement hashes in the
  ownership and integrity system without changing the approved Stock Reference
  Library. Apply it transactionally, verify model/firmware compatibility and
  native behavior, and provide exact rollback. Disabling/removing the owning
  feature must restore only its registered original state after validating the
  current modified bytes and metadata. Preserve unrelated runtime settings and
  unknown files. Never restore a stock file automatically during ordinary
  integrity checks, unrelated updates, or recovery.
- This exception process does not authorize changes to motor configuration,
  motion or homing safety, calibration, CFS safety, or other components
  prohibited by an active incident hold. Firmware changes remain subject to
  any separate release, compatibility, and safety requirements; this exception
  process is not permission to change firmware. Do not weaken safety
  protections under any exception.
- Never access or deploy to a physical printer unless the project owner explicitly
  authorizes that separate validation assignment.
- The project owner has authorized persistent root SSH access for direct
  read-only investigation. Use the dedicated local SSH key and verify the host
  key against the existing trusted pin. Never put passwords or private keys in
  Codex chat, GitHub, source code, or public documentation. Root access does not
  broaden the operation scope: installation, recovery, runtime switching,
  service restart, and hardware actions still need authorization in the current
  assignment.
- The owner has asked not to be repeatedly prompted for physical idle. Treat
  their standing report as idle unless they report activity. Still check live
  native state and fail closed on active, contradictory, or unavailable required
  safety evidence. This does not authorize installations or hardware actions.
  Follow any assignment that explicitly requires a fresh physical observation.
- Do not enable the public installer or enable features before their individual
  validation. Preserve menu numbering and validate features in numerical order.
- Preserve the established camera functionality requirements for future feature
  work; do not claim camera support until separately validated.
- Camera Support must use an exact Helper Script-owned Moonraker webcam record
  through the native API; never edit Moonraker's database directly. Any camera
  gateway must validate the current native user credential with Moonraker,
  restrict origins/routes and the camera source, keep credentials out of URLs
  and logs, and keep a relay's general API loopback-only. Do not mark the camera
  feature available or accepted until its transactional service lifecycle,
  recovery, target architecture, browser streaming/snapshots, reconnect,
  coexistence, and resource limits have passed their assigned checks.
- Future Moonraker acceptance must verify native CFS power-on initialization,
  automatic filament-presence detection across all slots, native spool recognition
  where supported, correct touchscreen filament information, native filament
  loading, unloading, cutting, retraction, feeding, purging, and switching, native
  motor protection and safety behavior, and native communication after a full
  power cycle. Integrity checks alone do not establish acceptance.

## Mandatory Native Behavioral Parity

- Official Fluidd and Mainsail must preserve the behavior of the original native
  Creality touchscreen and supported native controls for movement, homing, motor
  protection, CFS, calibration, printing, and recovery. Native behavior has
  priority over frontend completeness or convenience.
- A frontend or compatibility layer must delegate machine operations to the
  original native Moonraker/Klipper path exactly once. It must not synthesize,
  reorder, retry after ambiguous execution, bypass native readiness/safety
  checks, suppress native errors, or replace native macros and controls.
- Acceptance is per verified model/build and state. Maintain a behavioral
  matrix for the native frontend and each full frontend covering startup,
  reconnect, released/faulted state, no/partial/full homing, and relevant native
  controls. Mark behavior UNKNOWN until directly supported by evidence. Macro
  name parity, static API discovery, source review, file hashes, or desktop
  tests alone do not establish behavioral parity.
- Never reproduce or validate a reported motion fault by moving hardware. Stop
  physical acceptance when unexpected motion, resistance, or a native safety
  error occurs; leave the printer's native protections intact and require the
  fault to be resolved under Creality guidance before separately authorized
  physical testing.
- Every feature acceptance record must state its parity evidence and remaining
  gaps. An unresolved parity criterion remains BLOCKED/UNKNOWN and must not be
  reported as passed.

## User experience and confirmations

- Ordinary users must not enter hashes, digests, tokens, or uppercase approval
  words. Candidate, identity, configuration, backup, ownership, and package hashes
  remain internal and are verified automatically.
- Use one shared confirmation implementation and exactly:
  `Do you want to proceed: yes (y) / no (n)?` after describing the operation. Accept y/yes and n/no in any
  case, trim whitespace, treat empty input as No, repeat after invalid input, and
  cancel on EOF or Ctrl+C. Invalid input is never consent.
- Obtain separate consent for a materially different operation or missing required
  dependency. Do not silently install optional dependencies or repair existing
  software. Do not repeat consent for an already-approved shared dependency.
- Resolve dependencies deterministically. Detect cycles, compatibility and
  version failures. Preserve pre-existing dependencies. Never remove shared
  dependencies with a feature. A failed operation must not continue into its
  dependent feature.
- Display concise progress only for work that is occurring. Report success only
  after verification. Explain errors and recovery in plain English; retain useful
  technical detail in private, bounded diagnostic logs.
- Show READY, INSTALLED, HEALTHY, or VERIFIED only after the corresponding live
  check passes. Use UNKNOWN when data cannot be verified.

## Integrity, ownership, and transactions

- Preserve the V3.1 checker and schema-3 approved references. Use three explicit
  verification levels: metadata-only for startup/menu presentation; operation-
  scoped ownership, dependency, native-state, package and rollback checks for a
  routine feature operation; and comprehensive stock/configuration/calibration/
  ROM audits for initial capture, explicit audits, firmware changes, recovery,
  Complete Uninstall, or escalation after inconsistent evidence. Fail closed;
  consent never bypasses a failed applicable check. A scoped check must never be
  reported as a comprehensive stock-integrity result. Main-menu presentation
  and installed-feature lists use registry metadata only; run live feature health
  probes only when the user explicitly requests a health check or an operation
  requires readiness verification.
- Normal user-requested health checks for Fluidd, Mainsail, Camera Support, and
  future service-managed features must use the shared lightweight scoped health
  path. Check secure registry structure, relevant ownership metadata, required
  mount identity, the affected service/process, and its live dependency/API only;
  do not hash the native Moonraker tree, feature payloads, recovery bundle, or
  unrelated ownership records. Aim for 2 seconds and never exceed 5 seconds;
  bound each network or native-status probe to fit that limit. Prefer UNKNOWN or
  unhealthy when a bounded live probe cannot complete. Full content hashing is
  reserved for explicit integrity audits, relevant transaction verification,
  recovery, or evidence that previously verified content may have changed. Reuse
  a content-verification result only inside the same valid serialized transaction
  while ownership and mount identities remain unchanged; if either identity is
  invalid or changes, perform the necessary scoped verification again. A live
  health result does not assert comprehensive stock integrity.
- Never adopt an existing stock or unknown file into the add-on ownership registry.
  Registry paths must be exact, Helper Script-owned paths with verified content,
  permissions, and ownership. Registry updates need independent validation and
  atomic publication.
- Serialize operations with a secure transaction lock. Stage and verify only the
  affected component set before publication. Optional feature transactions must
  journal exact prior/incoming feature-tree and registry identities, publish by
  same-filesystem rename, and recover only those exact paths. Core updates must
  not copy installed frontend/camera payloads: they may relocate the verified
  features/ tree under a schema-versioned durable journal, and recovery must
  return it to the old root before validating or exchanging core trees. Preserve
  a recoverable prior state through post-checks. Roll back only exact Helper
  Script-owned paths and verify recovery. Preserve unknown files/artifacts for
  review; do not silently delete them. Keep readers compatible with prior journal
  schemas during migration.
- Recovery logic must recognize every valid durable intermediate layout created
  by either the forward transaction or an earlier recovery attempt. After each
  rename or registry publication, synchronize the affected parent directories
  before proceeding. A retry must validate exact journal identities and content,
  finish deterministically, and fail closed on missing, duplicate, or ambiguous
  paths. Fault-injection coverage must interrupt recovery itself, then invoke a
  fresh recovery attempt and verify the restored state.
- `verify_files=False` is metadata-only: it may validate schema, exact keys,
  types, allowed identifiers and receipt shape, but must not hash owned payloads,
  import or execute optional feature helpers, or run feature-specific content
  checks. Keep executable receipt validation in the explicit affected-feature,
  comprehensive, and recovery paths that own that feature.
- Avoid repeat work only when the earlier result covers the same immutable bytes
  and scope within the serialized transaction. Preserve required file fsyncs and
  synchronize affected directories; do not fsync the same written file again.
  Measure package digests, affected-file hashing, retained recovery verification,
  prerequisite checks, imports, and stale-stage scans before removing work.
- Preserve the existing approved baseline and inventory byte-for-byte during core
  updates. Never regenerate an already-approved baseline during update.
- Retain the approved schema-3 bundle and verified recovery support outside the
  removable installation and outside the committed capture tree. Reinstall on
  the same identity must reuse the byte-identical bundle. Missing, invalid or
  mismatched retained data blocks reinstall.
- Normal startup/menu presentation validates secure registry metadata only; it
  must not label a feature healthy or imply stock integrity. A feature guard
  verifies the exact affected feature, required recovery components and relevant
  native dependencies. Explicit integrity actions and escalation use the
  comprehensive installed checker. A core update that replaces a checker must first verify the existing
  ownership registry, installed-file hashes, secure metadata, and approved
  reference bundle, then validate live stock with the syntax-checked incoming
  checker before confirmation. Do not require the obsolete installed checker to
  accept the same stock state as a prerequisite for its replacement. Preserve
  the approved reference byte-for-byte, and retain all stock, transaction,
  feature, and post-publication checks. The local incoming-package digest detects
  changes during the transaction; it is not a signature or proof of publisher
  identity. Development packages must come from an owner-controlled source whose
  expected commit or package digest was verified independently before transfer.
- A local ownership registry helps detect accidental changes; it does not protect
  against a malicious root user who can change both files and registry.
- Keep the public installer disabled. Development entry points must remain separate.

## Mandatory Revert to Stock Creality recovery

- Menu option 01 is permanently reserved for **Stock Reference & Recovery
  Library**. Every first bootstrap must create or verify the device-specific
  reference before any feature installation. Store it separately at
  `/mnt/UDISK/stock-reference/`, never overwrite an approved firmware identity,
  and preserve the library through Complete Uninstall.
- Visible menu option 21 is reserved for **Disable All Add-ons (Stock Mode)** and
  option 22 for **Uninstall Helper Script and Restore Stock**. Every current and future feature must
  have a documented and tested recovery procedure integrated with this central
  recovery design. Historical test IDs are not renumbered with menu options.
- Keep the stock ROM snapshot distinct from the current active/persistent
  snapshot. Record file type, source metadata, symlinks, and SHA-256 manifests;
  exclude virtual/runtime paths and bulk user files. Use a documented consistent
  database snapshot method or block capture when none is verified. Record each
  ROM-side `/mnt/UDISK` mountpoint as the exact allowlisted exclusion when it
  exists beneath `/rom`; never broaden this to `/rom/mnt`, and capture selected
  persistent UDISK roots only through the separate bounded active snapshot.
  Record this exclusion in the per-device capture scope. Record each
  capture, firmware change, integrity result, feature lifecycle event, detected
  difference, and recovery in the private chained library history. Never publish
  device IDs, credentials, or firmware contents into this repository.
- Provide two distinct levels: **Revert to Stock** disables all Helper Script
  additions and returns operation to native Creality services; **Complete
  Uninstall** removes independently owned Helper Script components only after
  verified native recovery. Require separate confirmation for Complete Uninstall.
- Preserve original Creality firmware, scripts, macros, configuration, services,
  and current calibration, CFS/network settings, print history, and G-code files.
  Never restore historical calibration/configuration merely to match old hashes.
  Never perform a factory reset or firmware reinstallation.
- Use only the verified ownership registry and approved stock reference. Disable
  or remove only exact, positively identified Helper Script-owned paths. Preserve
  unknown files and artifacts for review. Integrity verification must allow the
  documented native calibration/runtime deltas and must never overwrite them.
- Before recovery mutation, verify the printer is idle and that no print or
  hardware operation is active using reliable native state. If state is unknown,
  contradictory, or active, fail closed without changing files or services.
- Serialize recovery with the secure transaction lock. Journal intent and each
  publication/removal step durably; make recovery idempotent and interruption-safe.
  Failed installs/updates, candidate startup failure, or interruption must leave
  an independent recovery entry point available.
- The recovery entry point must not depend on Moonraker, Fluidd, Mainsail, the
  candidate runtime, or another optional add-on. Keep its verified core files and
  dependencies outside add-on-owned mutable paths.
- Before Complete Uninstall, validate a complete recovery entry point outside
  the removal scope. Resume a pending journal from that location even when
  the installed menu, launcher, bootstrap or entire installation is absent.
- Verify protected stock integrity, exact owned-component state, native service
  health, and native communication after recovery. Report success only when every
  required verification passes; otherwise report recovery as unverified and retain
  the journal and evidence for repair.
- Describe the Revert to Stock operation and use the shared confirmation:

  ```text
  This will revert your printer to Stock Creality operation.
  Your printer settings, calibration and personal files will be preserved.
  Do you want to proceed: yes (y) / no (n)?
  ```

  Complete Uninstall must separately explain removal of owned Helper Script
  components and request its own confirmation with the shared input rules.

## Terminal interface

- Use the shared Sw3Defy terminal UI module: cyan headings, white options and
  prompts, green verified results, red errors and safety warnings, and grey
  inactive states. Do not use yellow. Keep groups aligned and include text labels.
- Respect `NO_COLOR`, `TERM=dumb`, redirected output, and terminals without color.
  Use ASCII framing when Unicode is unsupported, reset color after every message,
  handle narrow widths, and require no UI package beyond the native runtime.
- Preserve visible menu numbers 01-22 and option 0. Keep unvalidated mutations
  locked; read-only status must describe actual capabilities.
- The approved menu sequence is: 01 Stock Reference Library; 02 Install / Restore
  Stock Moonraker; 03 Full Fluidd; 04 Full Mainsail; 05 Camera Support. Existing
  options continue at 06–22 as listed in the interface record. Options 21 and 22
  remain the two separate recovery operations. Option 02 may perform a read-only
  assessment while actual restoration stays locked until its source, data,
  transaction, independent recovery, and hardware safety gates all pass.
  Options 03–05 retain their existing package, lifecycle, recovery, and live
  safety gates. Physical acceptance of the revised interface remains pending.
- Preserve the required main-menu device metadata during performance work:
  firmware build classification from the validated approved-reference identity
  (clearly labeled as cached/reference-derived), current printer state and CFS
  connection/capacity from a bounded read-only native query, and stock integrity
  as `NOT AUDITED` unless a valid, scoped, freshness-aware cached audit exists.
  Unavailable or contradictory facts remain `UNKNOWN` or untested. Invalidate
  reference-derived results when the approved identity or current native
  firmware facts conflict. Never reuse menu metadata to bypass a safety,
  ownership, compatibility, or integrity check. Do not remove these fields to
  meet a startup target; optimize their queries while retaining truthful status.

## Runtime and validation

- Shell and Python source committed to the repository must use LF line endings.
  Preserve BusyBox shell compatibility and the printer's supported Python runtime;
  avoid unnecessary dependencies.
- Run necessary regression tests in the isolated Linux environment with synthetic
  fixtures. Never point tests at real firmware paths or a physical printer.
  Routine development pushes run only essential native-protection and release
  manifest checks. Run the existing full regression suite on explicit request
  through the manual workflow. Do not routinely run multiple Python versions,
  benchmarks, or unchanged feature tests. Test changed behavior and its safety
  dependencies when a concrete change or defect warrants it.
- Routine Git updates verify consumed bytes once against the pinned release and
  reuse live identity evidence only inside the same locked transaction. Keep
  native safety, ownership, durability and independent recovery checks intact.
  Do not repeat accepted tests or run benchmarks to justify routine changes.
- Report skipped tests separately. Do not claim physical compatibility from offline
  tests. Review the complete diff, Git archive line endings, and archived shell
  syntax before committing.
- Document platform limitations and the next required controlled physical checks.
- Review existing verified hardware results before introducing detection methods or
  requesting tests.
- Reuse previously verified implementations and reference information.
- Never repeat completed physical tests without a documented technical reason.
- Combine related diagnostics and validation steps.
- Test against actual recorded Creality environment values, not only idealized
  synthetic Linux values.
- Retest only affected functionality and relevant safety dependencies.
- Separate automatic device fact detection from compatibility validation. Detect
  the current model identifier, architecture, Creality firmware identity, OS,
  network address, and operating state on installation and startup where
  applicable; show `UNKNOWN` when a fact has no verified native source.
- Keep compatibility decisions in a centralized, extensible registry of verified
  model, firmware, and build identities. Never treat a shared SoC, architecture,
  OS release, owner IP address, or test-printer configuration as a unique model
  or universal detected value. Unknown or contradictory identities fail closed
  for incompatible mutations while their observed facts remain truthfully
  reported.
- Reuse authoritative native Creality identity sources and verified build
  fingerprints. Require an explicit verified registry entry before adding a
  model. Keep firmware test history separate: an untested F008 build may install
  the core when actual technical and safety checks pass, with a clear warning.
- Detect the installed Creality firmware version automatically from the native
  current-version source, independent of compatibility checks. Do not make an
  exact build fingerprint the primary version lookup, confuse OpenWrt/Klipper/
  Moonraker/MCU/CFS versions with printer firmware, or report a pending OTA
  target as installed. Do not require internet or user input. Show `UNKNOWN`
  only when reliable native information and verified installed-image fallback
  are both unavailable. If live native validation is required, provide one
  consolidated read-only diagnostic script and do not request repeated tests.
- On the verified K2 native interface, query `fw_printenv version` first and
  cross-check the top-level string `sys_version` from
  `/mnt/UDISK/creality/userdata/config/system_version.json`. If reliable native
  sources disagree, always display the valid primary native version and show a
  separate warning. Never replace a detected primary version with `UNKNOWN`
  because it differs from a secondary source or prior build record. Use the
  verified build record only after both native sources are unavailable. Firmware
  version detection and compatibility validation are independent: compatibility
  or integrity checks may block a mutation, but must not hide a detected version.
- Detect CFS automatically from Moonraker's read-only `box` status object. Count
  a unit only when its per-unit native state, type, and firmware version match a
  verified connection pattern; recognize unused entries only by their verified
  native sentinel pattern. Count slot capacity separately from filament
  presence. Never infer loaded filament from material/color metadata, and never
  display or log serial numbers, UUIDs, RFID identifiers, or raw box payloads.
  A missing object or failed query means `UNKNOWN`, not “no CFS”.
- This is a public project. Do not restrict core installation to the development
  printer's exact build fingerprint, serial, calibration, configuration hashes,
  network settings, or CFS setup. Require verified model identity and the core's
  actual technical and safety prerequisites. Mark an otherwise compatible but
  untested firmware build as untested and warn; confirmation cannot bypass a
  failed prerequisite.
- Create a separate approved stock reference from each printer's own verified
  read-only ROM and native configuration. Preserve that printer's calibration
  and runtime data. Never adopt modified active files as original stock, and
  preserve its approved reference byte-for-byte through core updates.
- The Stock Reference & Recovery Library at `/mnt/UDISK/stock-reference/` is
  independently owned and must survive Complete Uninstall. First publication
  of the Helper Script requires a verified ROM and separate active-state
  reference. Record ROM/active differences without assigning their cause;
  never restore either snapshot over live native files. Verify paths, content,
  modes and identity before reuse or export. Wire firmware, integrity,
  feature-lifecycle and recovery events to the private history when those
  production paths are implemented. A future feature must not be offered until
  its recovery and history behavior are documented and tested. Existing core,
  integrity, reference and recovery operations must append truthful chained
  events before reporting success. Future feature install/update/removal code
  must append its matching lifecycle and failure events; keep absent lifecycle
  paths locked.
- Keep physical verification, technical core compatibility, firmware test
  status, and each optional feature's compatibility separate. A feature must
  check its own model, architecture, firmware capabilities, native APIs,
  hardware, dependencies, storage, integrity, runtime behavior, and safety.
  An unavailable optional feature check must not block unrelated safe core work.
- Detect optional hardware only through verified, read-only native interfaces.
  Do not initialize, move, heat, cut, feed, or reconfigure hardware to detect it.
  Unknown or unavailable status is not evidence that hardware is absent. Require
  positively verified hardware and communication before any dependent feature.
- Preserve documented native inventory and completed physical test results.
- Native calibration must keep working. Normal native printing, SAVE_CONFIG,
  and timestamped Klipper configuration backups must not require users to
  regenerate an approved integrity baseline. Validate only documented native
  serialization against the printer's own verified ROM template; preserve
  byte-level protection for all other stock and configuration content. Report
  validated calibration deltas separately from unauthorized differences, and
  do not claim structural validation proves Creality provenance.
- Before changing a native-format validator, inspect the available private
  stock/reference archives and the corresponding native Creality/Klipper
  parser and serializer. Validate actual archived files offline when available;
  use redacted, synthetic fixtures in the repository and never rely only on
  synthetic approximations when real reference material is accessible.
- Native print quality and reliability are mandatory acceptance requirements.
  If an add-on conflicts with native functionality or print quality, correct or
  abandon the add-on; never modify stock functionality to accommodate it.
  Do not repeat completed physical diagnostics without a specific technical
  reason; use synthetic regression fixtures for routine changes.

## Permanent public documentation and CI synchronization

- Every verified development milestone must be reflected in the appropriate
  public documentation as part of normal development: development README and
  changelog, public main README when a documentation-only update is useful,
  GitHub Wiki where it is initialized, and the separate MkDocs website.
- Keep `Implemented`, `Offline tested`, `Physically tested`, `Accepted`,
  `Pending`, and `Blocked` claims distinct. Never present offline fixtures or
  historical physical acceptance as acceptance of current code.
- Review open issues, discussions, and pull requests when their guidance is
  made obsolete by a verified architecture or safety decision. Update status
  without merging unfinished executable development into `main` or publishing
  the public installer.
- Essential native-protection and manifest checks run on
  `development/stock-first` and report the exact tested commit. The existing
  full, multi-version regression suite remains available through manual
  dispatch. Avoid duplicate workflows or release triggers.
- After every push to either `sw3defy/Creality-Helper-Script-K2-Plus` or
  `sw3defy/Creality-Helper-Script-Wiki-K2-Plus`, identify every triggered
  GitHub Actions workflow, wait for completion, inspect failed-job logs, fix
  confirmed causes, commit and push the correction, and monitor the resulting
  workflows until they pass or a genuine external blocker is established. Do
  not ask the owner to report routine failures. Do not disable tests or weaken
  integrity/safety checks to obtain a green run.
- After publishing MkDocs documentation, verify the Pages workflow succeeds and
  inspect the rendered live homepage, banner, changelog, and affected pages. A
  local change or Git commit alone is not proof of publication. Pages artifacts
  must retain the official name `github-pages` and archive format. To recover
  same-run reruns, replace that artifact with `actions/upload-artifact@v4`
  `overwrite: true`; grant only the artifact deletion permission needed by that
  step. Do not use custom artifact names or weaken the deploy check.

## Mandatory owner direction — remove unnecessary complexity

Stock First, Native First, Add-ons Second, Always Reversible, Remove Unnecessary Complexity.

Routine feature operations must use operation-scoped verification of affected files, ownership, relevant native dependencies, transaction state and applicable idle/safety predicates. Retain the full stock integrity checker for initial reference validation, explicit audits, firmware changes, recovery when required, and escalation on unexpected integrity evidence. Do not repeatedly audit unrelated firmware references during normal feature operations. Do not replace existing guards until equivalent scoped protection and rollback behavior are implemented and tested. Read-only submenu navigation must not perform full audits. Provide truthful progress, current activity and elapsed time throughout long operations; use an activity indicator when a percentage is not measurable. The mandatory performance limits above govern all operations. These are acceptance limits, not verified results. Preserve native camera, Moonraker and motion safety. No deployment or interruption of an active transaction merely to apply these changes.

## Mandatory performance instrumentation

For routine core updates, scope immutable ROM reference reuse to a verified
read-only mount and live build identity. Verify mutable native content live.
Reuse code hashes only within the locked transaction while open-file metadata
and mount identities remain unchanged. Bind staged core bytes to verified
incoming hashes. Render the menu before nonessential observations and label
background results as last observed. These observations never authorize actions.
The critical-path design and its unmeasured physical limits are recorded in
`docs/fundamental-performance-architecture.md`.

- Measure and report startup, main-menu render, submenu open/close, prerequisite
  checks, ownership and relevant-file checks, firmware identity checks,
  independent recovery preparation, package verification, extraction, staging,
  publication, required storage synchronization, affected service actions,
  post-operation verification, transaction cleanup, return-to-menu, and total
  operation time wherever each phase occurs. Prefer separate phase timings when
  they are available from the shared operation engine; do not infer one phase's
  duration from a combined measurement.
- The ordinary operation total includes all local work through the next usable
  `Select an option:` prompt, including cleanup and return-to-menu. Exclude only
  external download time and time spent waiting for user input. For an operation
  that removes the menu, report through its final cleanup and exit instead.
- Progress counts, bytes, speed, and percentages must be measured from completed
  work; never invent completion. Use a bounded activity indicator for work with
  no meaningful denominator. Keep output concise and do not add polling that
  materially increases CPU use.
- Treat workstation and synthetic fixture timings as preliminary diagnostic
  data only. Do not mark any printer performance target passed until measured on
  the target device under the approved test scope. Record the platform,
  interpreter, exact operation, elapsed result, and exclusions in the test
  register.

## Mandatory no-repeat assignment scope

Before a test assignment, read the six project-knowledge documents, the latest
handover and HFR-001 through HFR-005. Use the latest superseding evidence.
Identify the genuinely new work, the evidence being reused, why each new test
is necessary, the implementation being improved and how it advances practical
acceptance. Repeat a passed operation only when a documented change invalidates
its evidence. Preserve the project-wide HFR counter.

The authorized v69 acceptance completed with functional PASS and performance
FAIL. Retain the healthy installation and use the [physical report](docs/v69-physical-acceptance.md).
The historical Option 06 fan control was retired after an owner value review. Keep native fan
controls unchanged. Option 07 remains locked until a distinct, justified benefit
is established. No physical deployment or hardware action is authorized by this
review. Future physical operations require separate exact authorization and live
safety gates.

## Shared performance work

Keep transaction evidence confined to the same locked operation and invalidate it
when file, mount, ownership or firmware identity changes. Never cache live safety
or native integrity decisions across operations. Preserve file and directory
synchronization, independent recovery and full verification on fallback. Optional
pinned payloads may be distributed separately from the core when their exact
digests and recovery dependencies remain verifiable. Measure through the usable
menu and keep physical performance acceptance separate from offline evidence.

## Transaction performance boundary

Reuse verified identities only inside the current locked transaction and recheck live file, directory and mount identities before publication. Keep the independent recovery path, native checks and durability guarantees. Reflink copies require independent inodes and staged content verification; unsupported filesystems use the existing copy path. Menu metadata may load after the first prompt and never authorizes an operation.

## Permanent modular Git architecture

Keep Core, independently versioned feature releases, shared dependencies, private
user data and independent recovery separate. Feature updates must not reinstall
the core or unrelated features. Maintain the catalog and pinned release manifests
in `manifests/`, and use the existing journaled ownership and recovery engine.
Use `core/legacy/` only for the frozen migration fallback. Ordinary feature
changes belong in the feature source and its own versioned manifest. Publish
trusted owner-controlled release artifacts only after applicable CI. Never use
Git against live user files or force-push remote history.

Option 18 manages releases. Option 21 is Disable All Add-ons (Stock Mode), and
Option 22 is Uninstall Helper Script and Restore Stock. Keep the existing
native protections and explicit physical approval boundary. No stable installer
publication before final acceptance. The mandatory timing limits remain in force.
See [the architecture](docs/modular-git-architecture.md).

For modular releases, retrieve only changed Git blobs bound to the resolved
owner-published commit and manifest. Retain the existing guarded component
transaction and independent recovery. Keep native pre/post verification live,
and avoid overlapping storage-heavy preparation with the native scan. The
legacy launcher may still prepare a full tree on its first migration. Do not
claim target timing passes without physical measurements.
## Direct Git execution

After the one-time guarded migration, use the private Git worktree as the
runtime. Routine updates fetch a pinned owner-published commit and fast-forward
only the selected component. Do not copy the core into a second installation
tree, rebuild unchanged recovery bundles, or use the legacy installer as a
routine fallback. Keep native files, private data and independent recovery
outside Git. Preserve a verified previous revision, durable journals and live
safety checks. Record actual performance separately from offline evidence.
## A Better Input Calibration and release completeness

Option 06 uses the separately owned coordinator described in
[the design](docs/input-calibration-design.md). It delegates measurement and
fitting to the reviewed native Klipper implementation and saves only the four
approved input-shaper fields. Never invoke the global CXSAVE_CONFIG as a
scoped save or override native calibration. The Home-Z hold remains active.
Native registration, reload and physical calibration each require separate
explicit authorization. Source checks and offline fixtures do not establish
physical acceptance.

The final public menu must not advertise permanently unfinished features.
Distinguish temporary safety interlocks from incomplete implementations.
Complete incomplete features or obtain owner approval to defer them from the
public menu. Do not retire features without owner consent. Additional macro
collections remain research only pending owner approval of scope, benefit,
native compatibility and reversible registration.
