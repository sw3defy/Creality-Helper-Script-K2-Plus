# TEST 01.08 operation manifest

Status: prepared before implementation. This manifest defines the intended
offline changes and the separately gated physical sequence. Any additional
source path must be added here before it is modified.

## Baseline

- Branch: `development/stock-first`.
- Accepted commit: `1420e17e5cd829ee232c4b304ff9462f883e229a`.
- Initial working tree: clean.
- Physical target access: existing pinned root SSH key; read-only checks only
  until the owner separately confirms each requested mutation.

## Planned repository file operations

| Path | Planned operation | Boundary |
|---|---|---|
| `docs/test-0108-operation-manifest.md` | Add this manifest before implementation. | Planning record only. |
| `scripts/stock-first-ui.py` | Update the menu names and sections for options 01–05 while preserving reserved recovery options 31 and 32. | No option becomes mutation-capable solely because its label changes. |
| `scripts/stock-first-menu.py` | Wire option 02 to the installed read-only classifier and report a no-operation result for verified healthy native Moonraker. | Does not repair files, install a package, or restart a service. |
| `scripts/stock-moonraker.py` | Add a fail-closed, read-only native Moonraker assessment using the device's approved original-ROM reference, live process/service facts, and a bounded read-only API result. | No file repair, package operation, database open, service signal, or restart. |
| `references/moonraker-v0.11.0-source-manifest.json` | Install the pinned upstream source-hash index at this exact core-owned path. | Required for exact, verified v0.11.0 replacement identification only. |
| `scripts/stock-first-bootstrap.py` | Register the new classifier in the verified core package and advance its development package version. | Existing reference and baseline bytes are preserved. |
| `scripts/stock-first-bootstrap.py` | Publish new feature-aware recovery support under a new versioned retained-bundle directory. | Keep the prior v1 bundle byte for byte; the old core remains recoverable until atomic core publication. |
| `moonraker-candidate/moonraker-v0.11.0-source-manifest.json` | Add an exact source-hash index derived from the already pinned official upstream archive, for narrowly verified detection of that third-party version. | The archive SHA and official commit are recorded; no upstream code is added to the Helper Script. |
| `tests/test_stock_moonraker.py` | Add isolated fixtures for original/healthy, damaged, modified, third-party, missing, and unverifiable states, including the read-only menu assessment path. | Synthetic temporary trees and injected runtime facts only. |
| `tests/test_stock_first_ui.py` | Update only expectations affected by the new menu order and labels. | Existing confirmation and color behavior remains covered. |
| `docs/menu-specification.md` | Record the approved 01–05 layout and locked/verified status rules. | No unvalidated option becomes available. |
| `docs/stock-moonraker-restoration.md` | Document source-of-truth rules, classifications, database/data safety, CFS safety blocker, and locked restoration workflow. | Restoration stays unavailable where safe service interruption cannot be established. |
| `docs/stock-first-recovery.md` | Align its menu references and integration notes with the approved option 01–05 sequence. | Existing independent recovery behavior remains unchanged. |
| `docs/feature-installation-and-recovery.md` | Document verified dormant transactions, versioned independent recovery migration, and missing active lifecycle/startup support. | Clearly marks frontend and camera installation locked. |
| `docs/project-knowledge/architecture-decisions.md` | Record native Moonraker authority, original-ROM provenance, and restoration safety gates. | Keep retained upstream candidate. |
| `docs/project-knowledge/verified-findings.md` | Record the current read-only target check and evidence provenance. | No private identifiers or device data. |
| `docs/project-knowledge/known-failures.md` | Record any verified limitation found during this assignment. | Do not convert an unresolved condition into a failure claim. |
| `docs/project-knowledge/unresolved-questions.md` | Resolve only evidence-backed questions; retain unresolved CFS-idle, database-compatibility, feature-startup, and frontend gaps. | No claims based only on fixtures. |
| `docs/project-knowledge/test-register.md` | Add TEST 01.08 results after they are actually run. | Separate offline, target-read, blocked, and owner-observed results. |
| `docs/project-knowledge/README.md` | Index the new menu and restoration reports. | Do not replace historical evidence. |
| `AGENTS.md` | Update menu labels only if needed to reflect the approved 01–05 layout. | Preserve all existing permanent recovery and safety rules. |

## Explicitly out of scope for this manifest

- No changes to native Moonraker, Klipper, Fluidd, nginx, camera services,
  Creality files, configuration, macros, startup, or service definitions.
- No restoration, package install, activation, disablement, migration, or
  restart on the physical printer before the corresponding separate consent.
- No changes to private firmware archives, the approved reference, the public
  installer, `main`, or the live Wiki.
- No printing, motion, homing, calibration, filament, or CFS hardware command.

## Physical operation sequence

1. Read-only preflight and original-stock/no-operation assessment for option 02.
2. Prepare and independently verify the core/recovery update package and exact
   retained bundle migration plan; request separate confirmation before deploy.
3. If core/recovery deployment is accepted and verified, prepare Fluidd v1.38.1
   package and manifest; request separate confirmation before install/activation.
4. Verify Fluidd independently, then prepare and request separate confirmation
   for Mainsail v2.19.0.
5. Verify both, then prepare and request separate confirmation for the camera
   component. Preserve the native producer and Creality Print path.
6. After each confirmed operation, verify ownership, history, approved stock
   reference, native Moonraker/Klipper/CFS status, recovery, and bounded resource
   use before proceeding to the next numbered option.

Any failed precondition stops the dependent sequence before mutation. The exact
confirmation wording and reviewable package details are presented only after
the corresponding offline preparation is complete.

## Physical core update result

The owner approved package commit `f1fb7d8b58229c6da75542488de03c1c8f7ed14b`.
It updated the actual 0.3.1-dev installation to 0.3.2-dev and published
recovery v2 while retaining v1. Post-checks validated 20 owned paths, the
approved reference manifest and permanent history, byte-identical approved
reference files in both bundles, independent recovery verification, stock
integrity, Moonraker API 1.0.5, and Klippy readiness. No native service or
optional feature was changed. Fluidd/Mainsail/camera still require separate
implementation, validation and activation approval.
