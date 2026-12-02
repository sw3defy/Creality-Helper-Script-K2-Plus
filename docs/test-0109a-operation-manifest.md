# TEST 01.09A implementation and staging manifest

Status: initial implementation and offline acceptance complete; the exact Fluidd ZIP
is staged privately on the target. The later automatic-service correction is
offline-only; current core/recovery changes have not been transferred. Baseline was commit
`afd4b7dfb75545a992f99d4180c84538fa70d951` on `development/stock-first`.
The only printer write was the owner-authorized root-only package and manifest
under `/mnt/UDISK/.stock-first-staging/fluidd-v1.38.1/`. Feature installation,
activation, native service changes and reboot were not performed.

This status and the original implementation plan below describe the initial
manually supervised proposal and are superseded by the automatic-service
correction recorded at the end of this manifest. The staged target ZIP remains
unchanged and no target service was installed.

## Planned local repository changes

| Path | Operation | Safety boundary |
|---|---|---|
| `docs/test-0109a-operation-manifest.md` | Record this manifest before implementation. | Planning record. |
| `scripts/stock-first-feature-service.py` | Implement independent root-only static server, exact process identity, start/stop/health/duplicate/port checks and lifecycle journal/recovery helpers. | Python stdlib only; no Moonraker proxy, no hardware API or generic process matching. |
| `features/fluidd/server.py` | Add the feature-owned static HTTP server entry point, SPA fallback, and read-only health route. | Runs from the feature directory so an active instance survives an atomic core tree exchange; no API proxy or fabricated Moonraker response. |
| `scripts/stock-first-bootstrap.py` | Register the new source component, advance development core, publish recovery v3 beside v2, and preserve optional feature bytes/state during core update. | Preserve v1/v2 and all approved schema-3/reference bytes; do not regenerate any baseline. |
| `scripts/stock-first-recovery.py` | Add exact managed-process recovery integration and recognize the new lifecycle journal from the retained v3 bundle. | Verify executable path, command digest, process start ticks and owner before signaling; no broad kills. |
| `scripts/stock-first-menu.py` | Implement Option 03 stock-Moonraker preflight and Fluidd install/activate/status/disable/update/removal routing. | Keep 04/05 and unvalidated legacy changes locked; shared confirmation format only. |
| `scripts/stock-first-ui.py` | Show accurate installed/healthy/locked status for Option 03 only after live checks. | Preserve numbering and terminal behavior. |
| `tests/test_stock_first_feature_service.py` | Add disposable-process and synthetic package/lifecycle regression. | Never access native printer paths or send hardware commands. |
| `tests/test_stock_first_recovery.py` | Add retained recovery lifecycle and interrupted-transition cases. | Synthetic temporary trees and harmless processes only. |
| `tests/test_stock_first_bootstrap.py` | Verify v2-to-v3 retained bundle publication and active-feature preservation through core update. | Approved reference bytes remain identical. |
| `tests/test_stock_first_ui.py` | Add focused Option 03 state/consent coverage. | Do not unlock other options. |
| `docs/feature-installation-and-recovery.md` | Record verified lifecycle and any separate reboot-persistence limitation. | Distinguish offline from target validation. |
| `docs/native-frontend-acceptance-0109.md` | Replace prior lifecycle blocker with implementation/test results and physical staging boundary. | Do not claim real frontend or printer acceptance before observation. |
| `docs/project-knowledge/README.md` | Index TEST 01.09A report and manifest. | Keep historical records. |
| `docs/project-knowledge/test-register.md` | Record focused/full tests and physical staging results with provenance. | Do not repeat accepted tests. |
| `docs/project-knowledge/verified-findings.md` | Record source and target staging evidence. | No device identifiers, credentials or private payloads. |
| `docs/project-knowledge/architecture-decisions.md` | Record independently owned procd management and the physical reboot boundary. | No Creality init.d/rc.d/rc.local/nginx/native service edits. |
| `docs/project-knowledge/known-failures.md` | Record any verified test/runtime failures and resolutions. | No hypothetical failures. |
| `docs/project-knowledge/unresolved-questions.md` | Keep only evidence-backed remaining questions. | Do not claim reboot persistence unless tested. |

## Package and target paths

- Official Fluidd asset: `https://github.com/fluidd-core/fluidd/releases/download/v1.38.1/fluidd.zip`
- Required SHA-256: `eea2b7e95dbe4b1ddec4fc97547a36fd8aeac411070ad86f6cd77d67ddb57bc6`
- Workstation cache: `%LOCALAPPDATA%\K2-Stock-First\packages\fluidd-v1.38.1.zip` (outside Git).
- Target staging result: `/mnt/UDISK/.stock-first-staging/fluidd-v1.38.1/` contains only `fluidd.zip` (4,425,434 bytes, mode 0600, root:root) and `manifest.json` (261 bytes, mode 0600, root:root). ZIP SHA-256 is `eea2b7e95dbe4b1ddec4fc97547a36fd8aeac411070ad86f6cd77d67ddb57bc6`. Parent and staging directories are mode 0700, root:root. Package was not expanded or started.
- Target installed feature, only after later owner confirmation: `/mnt/UDISK/stock-first-helper/features/fluidd/`.

## Validation and stop boundary

Run the new focused tests first, then all tests on Linux Python 3.9.25 and
3.15.2. Run Python compilation and BusyBox checks for any added shell source;
run ARMv7 fixture execution only if native code requires it. Review archive
content, package digest, full diff, Git archive line endings and clean status.

After offline acceptance, direct target preflight may verify the exact core,
registry, retained v2 reference, baseline, history, native stock Moonraker
health and free space. Only the exact Fluidd ZIP and its manifest may be staged
under the private staging path. Verify staged hashes and permissions and
re-run stock/recovery checks. Do not copy into the installed feature directory
or start the server. Present the exact install/activate operation for separate
owner confirmation.

Never modify `/etc/init.d`, `/etc/rc.d`, `/etc/rc.local`, nginx, Moonraker,
Klipper, camera services, native macros/configuration, calibration, CFS data,
print history or G-code. No printer operation, movement, print, CFS command or
reboot is included.

## TEST 01.09A initial implementation results (superseded by follow-up)

- Full offline regression: 239/239 on Linux Python 3.9.25 and 239/239 on Linux
  Python 3.15.2. Targeted lifecycle tests: 9/9 on each version.
- Package preparation verified 257 registered paths totaling 13,045,499 bytes
  with the pinned ZIP digest on both supported Python versions.
- BusyBox 1.37 `sh -n` and ShellCheck passed for the unchanged start and
  independent recovery entry points.
- ARMv7 runtime check is **BLOCKED** in this Docker Desktop session. The cached
  ARM/v7 Python image and ARMv7 Alpine both returned `exec format error`. No
  privileged emulation setup, security change, Docker restart or image change
  was made.
- Target preflight verified core 0.3.2-dev, ownership registry, no optional
  features, the accepted canonical reference manifest digest, valid history
  chain, retained recovery v2, stock integrity and native service health.
  The previously accepted stock-Moonraker classification was reused; no extra
  full Moonraker source scan was repeated.
- Target staging passed package and root-only metadata checks. The frontend was
  not installed or activated, and native services were not changed. The
  required owner confirmation is for the combined 0.3.3-dev core/recovery-v3
  migration and Fluidd v1.38.1 installation and activation.

## Modified files

The implementation modified the bootstrap, menu, recovery, reference-history
modules; added the Fluidd static server and lifecycle manager; added focused
service tests and updated bootstrap/UI regression tests; and updated the
development lifecycle report and the six permanent project-knowledge
documents. No native printer file or original Creality component was changed.

## Authorized physical follow-up

- At that historical checkpoint, the corrected 0.3.3-dev package installed physically from commit `3612949`.
  Core component ownership and hashes, stock integrity, history, retained
  recovery v3, native Moonraker/Klipper status and unchanged reference digest
  passed. Recovery v1/v2 remain available.
- The first Fluidd install attempt stopped before transaction staging because
  package preparation selected the feature-owned server path before it existed.
  No feature file, registry record, process or journal was created. Package
  preparation now uses the exact registry-owned core payload. The correction
  passes 11/11 focused tests and the complete 242/242 Linux Python 3.9.25 suite;
  its two new tests also pass on Windows Python 3.15.2.
- At that historical checkpoint, a corrected install retry was proceeding
  under the then-current approval. The later automatic-service correction
  superseded that package and no physical retry occurred. Authentication and
  real browser workflows, startup after reboot, and the then-current Python
  3.15.2 suite were unverified at that checkpoint.
- The first corrected retry was safely blocked because recovery-v3 lacked the
  updated feature-service support hash. No optional feature state was created.
  The offline fix advances the retained store to v4 and fails closed on
  same-version recovery-support drift; a second core-update/recovery migration
  and Fluidd retry were pending under the approval then in force. That
  authorization does not cover the current package's activation or a physical
  reboot.

## Mandatory correction — automatic service management

The project owner superseded all manual process-management and deferred-startup
references above. The implementation uses native OpenWrt procd with only
independently owned resources:

- `/etc/init.d/stock-first-fluidd`, generated at the fixed Helper Script UDISK
  path and published through a transaction-specific staged file.
- `/etc/rc.d/S95stock-first-fluidd` and `/etc/rc.d/K10stock-first-fluidd`,
  exact symlinks to the independently owned init definition.
- Registry entries bind exact paths, content digests, owner/modes and link
  targets. The integrity checker allows only these registered service paths or
  journal-bound in-progress resources; it does not add broad exclusions.
- Procd starts one instance, retries missing verified Fluidd files with a
  capped exponential delay, and uses `respawn 3600 5 5`, `term_timeout 10`, and
  stdout/stderr capture. The static server has no Moonraker process dependency;
  frontend browsers connect directly to native Moonraker.
- Enable/disable transitions have an independent recovery journal. Disable
  stops the exact procd service and removes its init definition and boot links.
  Feature removal runs under a journal that lets stock verification recognize
  only the exact pending owned init resource. Core updates stop/restart active
  registered services around atomic publication and recover the prior service
  after rollback.
- Complete Uninstall is allowed only after each feature is disabled and its
  service resources have been removed. Revert to Stock continues to use its
  stricter hardware-idle safety gate.

The current offline package changes the core version to `0.3.4-dev` and retained
recovery store to v5. It does not update the physical printer. Do not remove
the previously staged Fluidd ZIP or alter its target manifest; it remains a
private, staged-only artifact. Target install, service supervision, disable
persistence, boot ordering, reboot/power restoration, and live Fluidd behavior
remain untested and require separate confirmation.

### Automatic-service offline evidence

The generated init definition is checked with BusyBox `sh -n` and ShellCheck.
The first standalone ShellCheck run reported only SC2034 for `START`, `STOP`,
and `USE_PROCD`, which `/etc/rc.common` consumes dynamically; the generated
definition has a narrow explanatory SC2034 directive. Final lint results are
recorded in the TEST 01.09A correction test-register entry.

The procd contract, dependency-delay and interrupted enable/disable fixture
tests run on Linux Python 3.9.25 and 3.15.2. Final full suite counts are
recorded in the TEST 01.09A correction test-register entry. Actual procd respawn
semantics, duplicate-instance prevention, service stop/start behavior, UDISK
mount ordering, and boot persistence remain physical acceptance items, not
proven by a configuration fixture.

### Modified files for this correction

`AGENTS.md`; `scripts/stock-first-bootstrap.py`;
`scripts/stock-first-feature-service.py`; `scripts/stock-first-recovery.py`;
`scripts/stock-first-menu.py`; `scripts/integrity/stock-integrity-check.py`;
`tests/test_stock_first_feature_service.py`;
`tests/test_stock_first_bootstrap.py`; `tests/test_stock_first_recovery.py`;
`docs/feature-installation-and-recovery.md`;
`docs/native-frontend-acceptance-0109.md`; this operation manifest; and the
six `docs/project-knowledge/` documents. No printer path was changed.

## TEST 01.10 — Physical acceptance sequence

1. Capture read-only ownership, approved baseline and reference checks,
   independent recovery, private history, native service state and the pinned
   Fluidd archive digest before changing the target.
2. Obtain approval for the exact core package. Transfer only its production
   components to a private staging directory. Verify the archive again and
   run the production bootstrap update. Verify recovery v5, preserved baseline
   and reference bytes, the history chain, and native stock integrity.
3. Obtain separate Fluidd installation approval. Use production Option 03.
   Verify exactly one owned service and its registered init definition and
   two links. Compare the native and full Fluidd macro panels and run the
   authorized browser workflows with a disposable upload.
4. Test duplicate-instance prevention, recovery from termination of the
   exact owned service process, disable and reactivation. Check native
   health and stock integrity before and after the service tests.
5. After those checks pass, obtain approval for one controlled reboot.
   Observe Fluidd returning without a start command. Verify a single process,
   stock integrity, history, native Moonraker, Klipper, and read-only CFS
   status. Ask the owner to check touchscreen, Creality Print and native
   camera operation. Physical power interruption is outside this test.
6. Use production removal with its confirmation. Verify the service and its
   registered startup resources are gone and stock health passes. Obtain
   separate reinstall approval and verify the reinstalled service is healthy.
