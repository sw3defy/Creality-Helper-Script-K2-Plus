# Development environment verification

- **Assignments:** DEV-ENV-02, DEV-ENV-03B and TEST 01.01C
- **Updated:** 2026-12-01
**Scope:** Offline development tooling, source-level Moonraker compatibility analysis, and read-only TEST 01.03 inspection. No printer files, services, firmware, Fluidd, nginx, configuration, or hardware were modified; no physical validation was performed.

## Final status

- **PASS:** ARMv7 Docker execution before and after a second Docker Desktop restart, cross-compiled ARMv7 executable execution, firmware-version regression, Python 3.15.2 and 3.9.25 complete regression suites, and BusyBox behavior checks.
- **PASS WITH WARNING:** ShellCheck reported only the intentional SC1007 `CDPATH=` idiom described below; equivalent behavior was verified.
- **FAIL:** None in the completed DEV-ENV-03B checks.
- **LIMITATION:** The supervisor supplied MR55.08D.4/.5 findings after the earlier review. They are incorporated as historical evidence in the Moonraker comparison; the original test artifacts were not independently reproduced.

## Environment status

DEV-ENV-01 is recorded as **PASS (17/17 Windows checks)** and DEV-ENV-02A as **PASS (EXIT 0)** from the project owner's installation report. Ubuntu 26.04.1 LTS is installed under WSL 2. The installed Linux tool versions reported by the owner are x86_64, GCC 15.2.0, ShellCheck 0.11.0, BusyBox 1.37.0, CMake 4.2.3, Ninja 1.13.2, Git 2.53.0, jq 1.8.1, and ripgrep 15.1.0. This session confirmed the tool commands are reachable from Ubuntu; it did not repeat the completed package version audit.

The session also accessed Windows Python 3.15.2, WSL's system Python 3.14.4, and the Windows Docker Desktop engine. The Ubuntu distro cannot invoke the Docker engine because Docker Desktop WSL integration is unavailable there; Docker checks used the Windows CLI.

## Isolated Python environments

`uv` 0.13.10 is installed per-user on Windows and Ubuntu. Isolated environments created for this project are:

| Platform | Python | Environment |
| --- | --- | --- |
| Windows | 3.15.2 | `%USERPROFILE%\.venvs\k2plus-stock-first-py3.15.2` |
| Ubuntu WSL 2 | 3.15.2 | `/home/jimmy/.venvs/k2plus-stock-first-py3.15.2` |
| Ubuntu WSL 2 | 3.9.25 | `/home/jimmy/.venvs/k2plus-stock-first-py3.9.25-user` |

Python 3.9.25 was provisioned because the recorded native Moonraker runtime is Python 3.9 ([Moonraker comparison](moonraker-comparison.md#service-management-and-startup)). It is a compatibility test environment only; nothing was installed on the printer.

The repository has no `pyproject.toml`, `requirements.txt`, or `uv.lock`, and its project and test imports use the Python standard library. `uv pip check` succeeded in the Python 3.15.2 Windows and Ubuntu environments and Python 3.9.25 Ubuntu environment; each reported zero installed packages to check. This confirms compatibility for the current dependency-free project environment, not compatibility of optional third-party Moonraker packages with Python 3.15.

## Smoke and regression checks

- Windows Python 3.15.2 compiled the project scripts and tests. Ubuntu Python 3.15.2 and 3.9.25 also compiled them successfully.
- The targeted test `test_native_firmware_version_rejects_bad_or_ambiguous_environment_output` was run first. After the correction below, it passed; then the complete synthetic unittest suite passed **168/168 tests** on both Python 3.15.2 and 3.9.25 from a Linux-local clone with root-owned fixtures.
- The original failure was an implementation defect, not an obsolete expectation. `ad6afd348cfde93d1d1443fbb68454e0d3fcdecd` introduced the test case `version=1.2.3.4-pending` as invalid, but its broad version regex accepted arbitrary `-` and `+` suffixes. A shared version validator now rejects `pending` qualifier tokens for both `fw_printenv version` and JSON `sys_version`; valid primary values still display when the firmware is untested or `sys_version` disagrees. The existing native-versus-secondary conflict test passes. The original expected `UNKNOWN` assertion was retained, and one test was added to verify that secondary `sys_version` also rejects a pending label.
- The permanent requirements in [AGENTS.md](../AGENTS.md) and the existing [Stock First firmware detection decisions](stock-first-bootstrap.md) identify `fw_printenv version` as the authoritative primary source, `sys_version` as its secondary cross-check, and prohibit treating a pending OTA target as installed. The supervisor subsequently supplied MR55.08D.4/.5 summaries confirming native `box` exposure and independent firmware/CFS classification. Those summaries are recorded as supervisor-supplied historical findings in the [Moonraker comparison](moonraker-comparison.md); the original records were not independently reproduced.
- BusyBox `ash -n` accepted all five shell entry points checked: `development-install.sh`, `helper.sh`, `scripts/stock-first-start.sh`, `scripts/stock-first-menu.sh`, and `scripts/diagnostics/native-firmware-version.sh`.
- GCC built and ran a small native C program through CMake and Ninja. ShellCheck found one SC1007 warning in `development-install.sh` for `CDPATH= cd`. This is an intentional portable idiom: the empty assignment prevents `CDPATH` search/output from changing the script-directory `cd`. BusyBox `ash` confirmed equivalent behavior for `CDPATH=` and `CDPATH=""`; no shell behavior was changed. The five shell files produced no other ShellCheck findings when SC1007 was excluded. jq and ripgrep synthetic/read-only smoke checks passed.
- ARM cross-compilation succeeded in an ephemeral amd64 Debian container using `gcc-arm-linux-gnueabihf`. The result was a 32-bit ARM EABI5 hard-float ELF executable.
- **Root cause and resolution:** Before the first restart, Docker selected the correct `linux/arm/v7` image but lacked an effective ARM binfmt/QEMU handler, producing `exec format error`. Docker Engine is x86_64 and the containerd image store is enabled. Docker Desktop's built-in emulation is the supported path. A manual `tonistiigi/binfmt --install arm` registration enabled a one-time run but was not persistent, so it was not retained as the solution. Restarting Docker Desktop restored its native ARM emulation; the binfmt status then included ARMv7, and actual ARM runs succeeded. The same results passed after a second Docker Desktop restart. No Docker Desktop settings or internal WSL files were modified, and no extra emulator installation is required after restart.
- **Reproducible ARM container check:** After `docker desktop restart`, wait for `docker info` to succeed, then run `docker run --rm --platform linux/arm/v7 alpine:3.22 /bin/busybox uname -m`. Expected output is `armv7l`. The check passed both after the first restart and after the second restart. Docker Desktop engine reported server 29.7.2, Docker Desktop, x86_64.
- **Cross-compiled executable check:** A synthetic C program was statically cross-compiled as 32-bit ARM EABI5 hard-float with `arm-linux-gnueabihf-gcc -static -march=armv7-a -mfpu=vfpv3-d16 -mfloat-abi=hard`. `file` and `readelf` confirmed its architecture. It printed `ARMv7 hard-float executable: PASS` from `debian:bookworm-slim` selected with `--platform linux/arm/v7`, both before and after the second Docker Desktop restart. To repeat with a host directory containing `armv7-smoke`, use `docker run --rm --platform linux/arm/v7 --mount type=bind,source=<host-test-directory>,target=/out,readonly debian:bookworm-slim /out/armv7-smoke`.

  The synthetic source was:

  ```c
  #include <stdio.h>
  int main(void) {
  #if defined(__arm__) && defined(__ARM_ARCH_7A__)
      puts("ARMv7 hard-float executable: PASS");
      return 0;
  #else
      puts("wrong executable architecture");
      return 2;
  #endif
  }
  ```
- The authorized Docker Desktop restarts interrupted the trading bot. Its container remains present as `tradingbot` with status `Exited (137)`; no container, image, volume, configuration, or data was deleted. The container was not restarted.
- See [Docker's multi-platform guide](https://docs.docker.com/build/building/multi-platform/), which documents Docker Desktop's default QEMU emulation, and the [binfmt tool's install and verification instructions](https://github.com/tonistiigi/binfmt#installing-emulators), which were used for diagnosis only.

## Remaining limitations

- ARMv7 emulation and cross-compiled executable checks are verified across two Docker Desktop restarts. These desktop results do not establish printer compatibility, target-device performance, native print quality, or physical safety. Cross-compilation and emulated execution are separate checks.
- The original MR55.08D.4/.5 records remain unavailable for direct audit; their supervisor-supplied summary is captured in the Moonraker comparison.
- **TEST 01.01C source analysis:** The owner rejected TEST 01.01B as complete. This follow-up compares native Moonraker and current official Fluidd/Mainsail source, documents runtime-sensitive source differences, maps frontend APIs, and evaluates architectures in [the Moonraker comparison](moonraker-comparison.md) and [the semantic symbol review](moonraker-v080-symbol-delta.md). It recommends adapted frontends with narrow, independently owned extensions while preserving one native Moonraker process. This is not implementation or physical acceptance.
- **Physical acceptance remains unverified:** The current assignment used read-only printer contact only. The required CFS power-on initialization, slot-presence detection, spool recognition, touchscreen information, filament operations, motor protection/safety, communication after a full power cycle, and side-effect checks were not repeated. Historical pass results are labeled as supervisor-supplied or locally recorded in the comparison report.

## TEST 01.03 and Stock First recovery update

- **PASS (read-only):** Dedicated key-only root SSH access is established using the authorized key enrollment. Runtime inspection confirmed the recorded ARMv7l/OpenWrt/Python 3.9.12 environment, native service/process inventory, Fluidd/nginx routing, and read-only Moonraker/Klipper status. Creality Print caller routes and portions of the touchscreen/device-manager IPC graph remain unresolved.
- **PASS (completed source comparison):** The owner-reported native footer is `© 2026 fluidd: v1.30.0-f3e4ac3`. Its package matches the official upstream v1.30.0 release exactly: 153/153 files, with no missing or extra files. This completed comparison was not repeated for this update.
- **PASS (offline recovery implementation):** A standalone recovery engine and launcher, option-30 routing, exact ownership checks, a journaled Complete Uninstall path, and fail-closed Klipper state checks were added. Recovery-focused synthetic tests passed 8/8 and the full suite passed 176/176 on Python 3.15.2 and 3.9.25 in a root-owned Linux ext4 working copy.
- **BLOCKED (physical recovery):** Read-only status and compiled CFS source review exposed no verified CFS mechanical-idle signal. The recovery gate reports CFS activity `UNKNOWN` and refuses before consent or mutation. Do not equate Klipper standby or CFS connectivity with mechanical idle. Real target Python/BusyBox execution, complete install/update interruption windows, power-loss behavior and physical recovery remain unverified.
- No recovery action, G-code, write API, service restart, or printer mutation was performed. No TEST 02 or Stock Reference & Recovery Library assignment was started.

## TEST SR.02 environment and regression update

- **PASS:** the existing uv-managed Ubuntu environments were found without
  installation or package changes: uv 0.13.10, Python 3.9.25, and Python
  3.15.2.
- **PASS 199/199 on each:** the full project suite passed on both Linux Python
  runtimes from a root-owned disposable ext4 copy under Ubuntu WSL. The first
  unprivileged copy run was invalid because project tests require root-owned
  fixture metadata; that run was discarded. A later test-only import error was
  corrected before the final passes.
- Docker Desktop was inspected read-only before any possible restart. No running
  containers were present. The existing tradingbot container remains present
  in Exited state. No Docker restart or container/image/volume/data operation
  was performed because the previously authorized DEV-ENV-03B ARMv7 recovery
  and execution checks were already complete and the current application
  changes do not touch Docker or native binaries.
- Prior DEV-ENV-03B ARMv7 container, cross-compiled executable and BusyBox
  results remain historical verified evidence; SR.02 did not repeat those
  successful checks. None establishes physical printer compatibility.
- Direct printer access in SR.02 remained read-only. No reference capture,
  LMDB open/copy, export, Revert, Complete Uninstall, service action or hardware
  operation occurred.

## TEST SR.03 target compatibility and capture correction

- The actual printer runtime is CPython 3.9.12 with py-lmdb 0.97. The offline
  full regression suites remain Linux Python 3.9.25 and 3.15.2; they are not
  evidence of complete target compatibility. The accepted package was parsed
  by target Python 3.9.12, and packaged shell entrypoints passed the target
  `/bin/sh -n` check. BusyBox is not used as a substitute for native Python.
- The first authorized capture stopped before copying when the ROM walker
  reached the empty `/rom/mnt/UDISK` placeholder. A narrowly allowlisted
  exclusion now omits and records only `mnt/UDISK` from the ROM tree while
  preserving other `/rom/mnt` content. The first corrected retry then showed
  that overlay lower-layer files can have a different `st_dev` from their
  merged directory without being a mountpoint. Mount-boundary checks now use
  the target's `/proc/self/mountinfo`; targeted tests passed 25/25 and full
  suites passed 202/202 on Linux Python 3.9.25 and 3.15.2. The successful
  SR.03 retry below covers the LMDB copy, manifest verification and reuse.
- The following target copy attempt encountered two native `wpa_supplicant`
  AF_UNIX sockets under `/etc`. A scoped scan found no FIFO, character, or block
  device in the selected active roots. The transaction removed its private
  stage and journal; no library reference or native state was changed. Socket
  objects are now omitted and their relative paths recorded in the manifest,
  with final rescan requiring the same socket set. The targeted reference tests
  passed 26/26 and the full suite passed 203/203 on Linux Python 3.9.25 and
  3.15.2. The successful SR.03 retry recorded both socket exclusions.
- The next target capture ran for roughly 15 minutes, reached final source
  rescan, and aborted because a selected source state had changed. Its journal
  and stage were removed and no reference was published. Moonraker remained
  HTTP 200, print state remained `standby`, and free space remained above 26 GB.
  Temporary private read-only diagnostics later identified changing CFS state
  and GUI state JSON files; two CFS files changed continuously during a short
  sampling interval. The latest correction allows content/size/mtime changes
  only for two exact CFS paths, one exact upload-offset file, and dated GUI pipe
  JSON names, while retaining per-entry digest verification and stable path,
  type, owner, group and mode checks. The private root-only capture manifest
  records changed paths. Targeted tests passed 28/28 and complete suites passed
  205/205 on Linux Python 3.9.25 and 3.15.2. The accepted physical retry
  completed with 11,885 ROM entries, 11,728 working entries, one LMDB archive,
  two excluded runtime sockets, two recorded allowlisted volatile changes, and
  386 scoped ROM/active differences. An independent target pass validated the
  committed manifest and content hashes. The reference uses 839,428 KiB and
  left more than 26 GB free. Approximate capture duration was 17 minutes based
  on the observed target process elapsed time shortly before return; no precise
  start/end timer was recorded.
- Capture and physical-idle confirmation were supplied first; a separate
  confirmation then authorized the core update. The transactional update from
  `0.2.0-dev` to `0.3.0-dev` succeeded, reported the approved baseline
  preserved, and final registry/layout validation passed with 18 owned paths.
  All 11 installed source components match the exact accepted package. The
  read-only menu validated one device reference and showed options 02–30 locked.
  The production reference path reused the reference and recorded a valid
  history event. Post-update checks report stock integrity verified, Moonraker
  Klippy `ready`, print state `standby`, and native Fluidd HTTP 200. No optional
  feature was activated and no native file, database, service, configuration
  or hardware operation was changed or invoked.

## Modified files

- `AGENTS.md`, `README.md` — permanent recovery policy and current offline/physical status.
- `docs/development-environment.md`, `docs/moonraker-candidate.md`, `docs/moonraker-comparison.md` — DEV-ENV/TEST findings, candidate strategy and prior source comparisons.
- `docs/project-knowledge/README.md`, `architecture-decisions.md`, `known-failures.md`, `test-register.md`, `unresolved-questions.md`, `verified-findings.md` — recovery requirements, read-only TEST 01.03 evidence, exact Fluidd build comparison and test outcomes.
- `docs/stock-reference-library.md`, `scripts/stock-first-reference.py`, `tests/test_stock_first_reference.py` — physical capture results, narrowly allowlisted volatile-file consistency handling, manifest reporting, and regression coverage.
- `docs/stock-first-bootstrap.md`, `docs/stock-first-recovery.md` — option-30 design, operation manifest, offline tests and current CFS-idle blocker.
- `scripts/stock-first-bootstrap.py`, `stock-first-menu.py`, `stock-first-ui.py`, `stock-first-recovery.py`, `stock-first-recovery.sh` — register, display and invoke the independent recovery path.
- `tests/test_stock_first_bootstrap.py`, `test_stock_first_ui.py`, `test_stock_first_recovery.py` — core-version fixture, menu, read-only state gate, ownership and interruption tests.

No stock Creality file, private firmware backup, public installer, or live Wiki was modified.
