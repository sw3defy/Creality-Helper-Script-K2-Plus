# TEST 01.09A implementation and staging manifest

Status: implementation and offline acceptance complete; the exact Fluidd ZIP
is staged privately on the target. Baseline was commit
`afd4b7dfb75545a992f99d4180c84538fa70d951` on `development/stock-first`.
The only printer write was the owner-authorized root-only package and manifest
under `/mnt/UDISK/.stock-first-staging/fluidd-v1.38.1/`. Feature installation,
activation, native service changes and reboot were not performed.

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
| `docs/project-knowledge/architecture-decisions.md` | Record the manually activated UDISK supervisor approach and reboot boundary. | No init.d/rc.d/rc.local/nginx/native service edits. |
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

- The corrected 0.3.3-dev package installed physically from commit `3612949`.
  Core component ownership and hashes, stock integrity, history, retained
  recovery v3, native Moonraker/Klipper status and unchanged reference digest
  passed. Recovery v1/v2 remain available.
- The first Fluidd install attempt stopped before transaction staging because
  package preparation selected the feature-owned server path before it existed.
  No feature file, registry record, process or journal was created. Package
  preparation now uses the exact registry-owned core payload. The correction
  passes 11/11 focused tests and the complete 242/242 Linux Python 3.9.25 suite;
  its two new tests also pass on Windows Python 3.15.2.
- A corrected install retry is proceeding under the owner's explicit approval.
  Authentication and real browser workflows, startup after reboot, and a
  complete current Linux Python 3.15.2 suite remain unverified.
- The first corrected retry was safely blocked because recovery-v3 lacked the
  updated feature-service support hash. No optional feature state was created.
  The offline fix advances the retained store to v4 and fails closed on
  same-version recovery-support drift; a second core-update/recovery migration
  and Fluidd retry are pending under the same explicit authorization.
