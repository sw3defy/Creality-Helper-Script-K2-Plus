# TEST 01.09 operation manifest

Status: planning baseline. Prepared before implementation on the clean
`development/stock-first` checkout at `37b655c1a2e0437a1b87d7047abc158eb6d094e6`.
This assignment permits offline source changes and read-only target inspection.
It does not authorize target installation, service activation, service restart,
printer reboot, or physical operations.

## Planned repository operations

| Path | Planned operation | Boundary |
|---|---|---|
| `docs/test-0109-operation-manifest.md` | Record this file-operation and test plan before implementation. | Planning record; no target mutation. |
| `AGENTS.md` | Add mandatory native-macro preservation and dynamic inventory acceptance rules. | Does not alter native macro files or change the 29 existing legacy option numbers. |
| `scripts/stock-first-bootstrap.py` | If the design passes review, extend exact ownership validation to a constrained set of separately registered add-on service files and enablement links. | No broad `/etc` exclusions; unknown, stock-colliding, malformed, or unregistered objects fail closed. Existing approved bundles and baseline bytes stay unchanged. |
| `scripts/integrity/stock-integrity-check.py` | If supported by the exact registry schema, distinguish verified native entries, exact registered Helper Script service additions, and all other differences. | Native ROM, protected services, and configuration remain byte-protected. No registry wildcard or broad path exception. |
| `scripts/stock-first-feature-service.py` | Add a feature-scoped process identity, start/stop, health, and recovery helper only if its checks can be independently verified by retained recovery. | No generic process-name matching, broad kill, native runtime control, or Moonraker replacement. |
| `scripts/stock-first-recovery.py` | Add versioned recovery support for service lifecycle transitions only if exact ownership, process identity, durable journaling, and rollback can be proven offline. | Never modify native Creality files or weaken CFS, stock, history, or transaction gates. |
| `tests/test_stock_first_feature_service.py` | Add synthetic process/service-manager, path ownership, duplicate-start, PID-reuse, interrupted-transition, and recovery tests for any implemented lifecycle. | Disposable fixtures only; no native printer paths or process signals. |
| `tests/*` | Update/add only focused regression tests required by source changes. | Existing accepted test outcomes are not relabeled or repeated as new evidence. |
| `docs/feature-installation-and-recovery.md` | Replace the dormant-only description with verified lifecycle design or an exact remaining blocker. | No assertion of physical service acceptance from fixtures. |
| `docs/native-frontend-acceptance-0109.md` | Record macro invariants, Fluidd/Mainsail workflow coverage, and deployment gates. | Separate historical reports, source findings, offline results, target reads, and owner observations. |
| `docs/menu-specification.md` | Keep Options 03–05 locked unless all required offline acceptance conditions pass. | No production activation capability is exposed prematurely. |
| `docs/project-knowledge/README.md` | Index TEST 01.09 records. | Existing evidence records remain available. |
| `docs/project-knowledge/test-register.md` | Add only tests executed in this assignment and their precise provenance. | Historical 94/89/5 macro counts stay identified as previously reported/source-inferred unless reverified. |
| `docs/project-knowledge/verified-findings.md` | Record read-only procd/startup and native macro evidence. | No private printer identifiers, configuration payloads, or raw device data. |
| `docs/project-knowledge/architecture-decisions.md` | Record exact native macro preservation and independently owned service boundaries. | No native service/init file is modified in this assignment. |
| `docs/project-knowledge/known-failures.md` | Record verified implementation or compatibility failures. | Unknown states are not mislabeled as failures. |
| `docs/project-knowledge/unresolved-questions.md` | Retain unresolved native frontend, auth, persistence, target deployment, and recovery questions. | Close only evidence-supported items. |

No printer file, native service, init script, boot link, firmware, configuration,
database, calibration, macro, Moonraker runtime, camera service, or hardware
state is planned to be modified. The official Fluidd release package is not yet
present in this checkout. The official GitHub release API identifies the
`fluidd-core/fluidd` v1.38.1 asset `fluidd.zip` (4,425,434 bytes). It has been
downloaded to the workstation's external package cache and hashed as
`eea2b7e95dbe4b1ddec4fc97547a36fd8aeac411070ad86f6cd77d67ddb57bc6`. The asset
is not committed; the local digest matches GitHub's release API asset digest.
GitHub marks the release tag as signed/verified, with an expired signing key.
Before any target transfer, re-download only from the exact official release
URL and require this digest.

## Validation plan

- Confirm the source and mode of the target's service manager and startup hooks
  using direct read-only inspection; record only non-sensitive findings.
- Reuse the accepted native inventory evidence: 94 definitions, 89 visible,
  five hidden underscore-prefixed definitions. Do not execute macros or repeat
  an accepted browser inventory test without a technical reason.
- Exercise only synthetic ownership, lifecycle, interrupted-transaction,
  duplicate-process, and safe command-forwarding fixtures for changed code.
- Run focused tests first, then the complete supported Linux Python regression
  suite, BusyBox syntax checks for shell files, and ARMv7 fixture execution only
  if a changed component is applicable.
- Review the complete diff, LF line endings, archives and shell syntax before
  committing. Push only to `development/stock-first` and verify the remote SHA.

## Separately gated operations

Preparing the verified official Fluidd v1.38.1 package and install transaction
does not install or activate it. A physical install, procd service activation,
service restart, or reboot needs a separate owner confirmation after the exact
package, file-operation list, recovery route, and pre/post checks are reviewable.
Options 04 Mainsail and 05 Camera remain in numerical order and require their own
acceptance. No movement, homing, CFS, calibration, print, or physical recovery
action is part of this assignment.

## Execution record

- The read-only target service-manager and Moonraker origin checks completed.
- The official Fluidd release artifact was verified against its GitHub API
  digest and remains in the external workstation package cache.
- The complete existing suite passed 227/227 on Linux Python 3.9.25 and
  227/227 on Linux Python 3.15.2 from a root-owned Linux-local clone. There
  were no source changes, so no additional production lifecycle coverage was
  created by this run.
- Documentation and permanent macro-preservation rules were updated. The
  bootstrap registry, stock checker, service supervisor, active lifecycle,
  retained recovery bundle, and service tests were **not** changed because the
  required design has not yet been implemented or verified. The exact
  lifecycle blocker remains recorded in the feature report and unresolved
  questions.
- No printer file, process, service, link, configuration, macro, Moonraker
  runtime, or physical state was changed.
- `docs/project-knowledge/known-failures.md` was not changed: TEST 01.09
  established an implementation gap and unresolved workflows, not a new
  runtime defect.
- Final changed files are `AGENTS.md`, this manifest,
  `docs/native-frontend-acceptance-0109.md`,
  `docs/feature-installation-and-recovery.md`, `docs/menu-specification.md`,
  and project-knowledge `README.md`, `architecture-decisions.md`,
  `test-register.md`, `unresolved-questions.md`, and `verified-findings.md`.
