# Test and validation register

Updated 2026-12-01. Results below retain their original provenance. Do not treat
historical or supervisor-supplied results as re-run in a later assignment.

## Historical printer and UI reports

| Evidence | Provenance and result | Boundaries |
|---|---|---|
| K2-MR-007 | Historical operator report: native Moonraker configuration was adjusted to enable object processing; Moonraker restarted and health/effective setting were checked. | This was a live configuration change in the historical project, not authorized by TEST 01.02 and not repeated. The Stock First policy now prefers no stock/native configuration change. |
| K2-MR-008–017 | Historical operator report: Moonraker health, file upload, metadata processing and EXCLUDE_OBJECT command correction passed; K2-MR-017 reports 0 queued/started jobs and standby state. | One firmware environment and selected synthetic slicer input; not full frontend or print acceptance. The old preprocessor correction is not copied unless independently shown compatible. |
| K2-MR-020–033 | Historical UI report: Fluidd 1.38.1 staging succeeded but live promotion failed with cross-device `EXDEV`; Mainsail 2.19.0 promotion succeeded. User observed camera, macro list, console and Timelapse panel. | Macro execution, printing, installed-UI rollback and power-loss recovery were not tested. No version-wide compatibility claim. |
| Duplicate-process recovery, 2026-11-24 | Existing report records three Moonraker processes, duplicate address-in-use errors, restoration of the canonical procd-managed instance and a normal reboot with one healthy instance. | A single identified printer/build. The former Helper Script had modified stock startup. Do not reproduce that approach or infer general firmware behavior. |
| Hardware baseline, 2026-11-24 | Existing operator report: one canonical Moonraker process, ready Klipper, no failed components/warnings, and an include from stock Moonraker configuration to UDISK configuration. | Historical read-only observation. Component presence did not establish stream delivery. |
| Timelapse investigation, 2026-11-24 | Existing read-only report covers stored G-code calls, current (not historical-print) settings and macro path. | Clogging cause remains unproven; do not repeat prints or attribute cause to Timelapse without controlled evidence. |

Supervisor-supplied historical acceptance summaries: MR54.01 native homing
9/9 PASS; MR55.08D.4 native `box` exposure; MR55.08D.5 firmware/CFS
classification; MR55.09A single-colour 12/12 and MR55.09B multicolour 13/13;
MR55.10C.1 stock-integrity PASS; MR55.10D.1 native power-cycle/touchscreen/CFS/
Creality Print/camera 8/8; MR55.10D.2 installed-core startup/integrity PASS.
These are supervisor-supplied summaries; original artifacts were not
independently reproduced in the source-analysis assignment.

## Historical offline evidence

| Evidence | Result in existing report | Boundaries |
|---|---|---|
| Option 1 lifecycle, K2-MR-068 handoff | 21/23 scenarios passed; reinstall-after-removal and production owned-removal integration failed at that handoff. | This is an intermediate status, superseded by later offline fixes and results below. |
| Option 1 regression report | 25 lifecycle cases passed; migration planner 5 scenarios; static/shell checks including 21 shell files; offline camera preservation passed. | Linux Python 3.12.16 Docker environment, synthetic fixtures, no network, read-only source mount. |
| Option 1 final safety review | Later lifecycle suite reported 38/38; migration planner, static/shell checks and camera preservation passed. | Exact archived files and environment are described in that report. Not printer-side power-loss or hardware validation. |
| Moonraker transaction challenge | Offline fault-injection reproduced rename followed by directory-sync failure; retry refused unsafe registration and later completed when sync recovered. | Simulated system-call failure; not actual printer power-loss behavior. |
| Exact archive candidate | Existing report records a Git-archive SHA and LF/shell/import-closure checks passing on unchanged archive bytes. | Candidate is not deployment approval; an earlier deployment pin remains historical and requires review. |
| Stock First firmware detection | Existing development-environment report records targeted regression pass followed by 168/168 synthetic tests on Python 3.15.2 and 3.9.25. | Linux-local clone, root-owned fixtures. Not printer runtime validation. |
| DEV-ENV-03B | Existing report records ARMv7 Docker execution and cross-compiled executable execution before/after Docker Desktop restart, BusyBox checks, and 168/168 tests on Python 3.15.2 and 3.9.25. | Desktop emulation/cross-compilation do not establish printer hardware compatibility. Tradingbot container was left stopped after authorized Docker Desktop restarts. |

## Controlled cleanup baseline

| Assignment check | Result and provenance | Boundaries |
|---|---|---|
| Accepted baseline regression suite, commit `2275c180ef77b1d7b07b207ba4ec44741dde7e92` | Independently rerun from a disposable Linux ext4 clone under Ubuntu WSL with the cached Python 3.9.25 interpreter: `python3.9 -m unittest discover -s tests -v`; **168/168 PASS**. | Synthetic/offline suite only. Python 3.15.2 was not independently rerun in this cleanup pass; the prior DEV-ENV report remains historical evidence. |

## Revised TEST 01.02 status

The frontend-specific Agent adapter from the interrupted strategy was removed
before it was committed. The revised strategy is an isolated upstream
Moonraker candidate. Record each new test here with exact version, command,
count, outcome, fixture/platform scope, and whether it is offline or physical.
Physical checks remain out of scope.

| Candidate check | Result and provenance | Boundaries |
|---|---|---|
| Source archive, pinned build, and patch application | **PASS:** official v0.11.0 commit `985c1d0bbeb90bc057d34a232c9dc3b05e0c6c8d`; fixed archive SHA verified by `moonraker-candidate/build_candidate.py`; two patches applied in a new Linux ext4 temp directory. | Source packaging/build only. Does not run Moonraker or connect Klipper. |
| Candidate source archive reproducibility | **PASS:** 1,178,623-byte archive, 208 entries, SHA-256 `6fc8123c5da4a0c47857b837d5a4efb6f06e2272f3f1198cce834f1635387dfd`; a second independent build matched the same digest. | The archive is source code and offline config, not an installed service. |
| Candidate synthetic regression | **PASS 8/8:** Python 3.15.2 in the temporary uv environment; from the rebuilt candidate root, `PYTHONPATH=.:scripts .venv/bin/python -m pytest -c /dev/null -q /mnt/c/Users/Yimmy/Projects/K2-Plus-Stock-First/moonraker-candidate/tests`; readiness default/opt-out, profile isolation, static AST host-control gate, generic `box` query, provider-`none` refusal, rooted file listing, and SQLite codec/schema boundary. | Focused synthetic method/config/source fixtures; no full Klippy transport, dashboard runtime, or printer. |
| Candidate syntax | **PASS:** Python 3.15.2 `python -m compileall -q moonraker scripts tests`. | Syntax check only. |
| Python 3.9.25 project compatibility | **FAIL/BLOCKED:** uv dry-run rejected upstream `requires-python >=3.10`. | No dependency install attempted for Python 3.9.25. Native-target compatibility is not established. |
| Upstream test harness | **BLOCKED:** v0.11 upstream pytest harness requires external Klipper and `base_server` fixture setup failed under pytest-asyncio 1.5.0 (`EventLoop.reset()` called without a running loop). | Failure is recorded; no full-suite pass claimed. |
| Official full Fluidd/Mainsail release assets | **PASS (static inventory only):** official `fluidd.zip` v1.38.1 (259 files, 101 JS files, SHA-256 `eea2b7e95dbe4b1ddec4fc97547a36fd8aeac411070ad86f6cd77d67ddb57bc6`) and `mainsail.zip` v2.19.0 (200 files, 145 JS files, SHA-256 `c4d9d96f89851c6ae0709c2f20725447f3fe8c57cf193869b0083441bd93378a`) were fetched from official GitHub release assets in memory. | 109 Fluidd and 152 Mainsail `server.*`/`machine.*` API identifiers; no full runtime integration or UI rendering test. |
| Fluidd/Mainsail candidate integration | **BLOCKED:** no full dashboard was run against a synthetic Klipper-connected candidate. | No UI/physical compatibility claim. |
| ARMv7, BusyBox/ShellCheck, Creality Print discovery | **NOT RUN/BLOCKED:** no ARM target package, candidate shell launcher, or proprietary client fixture exists. | Prior tool/environment reports are not candidate acceptance. Creality Print remains a mandatory open criterion. |

## Recordkeeping rules

- Link to a detailed existing report instead of duplicating its entire log.
- Preserve failures, later corrections and supersession chronology.
- Report skipped tests separately. Do not convert an unexecuted test into a
  result because its implementation or fixture exists.
- Never include credentials, serial/UUID/RFID values, raw `box` payloads, or
  private archive contents.
