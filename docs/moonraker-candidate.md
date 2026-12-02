# Creality-compatible Moonraker offline candidate

Status: **candidate service remains offline**. TEST 01.03B verified an independent
ARMv7 interpreter and candidate source parsing on the printer. The project still
requires the ARMv7 dependency set, native compatibility, and a verified recovery
and safety design before activation. See the [target readiness report](moonraker-target-readiness-0103b.md).

## Pinned source and license

The candidate uses official Moonraker v0.11.0 tag commit
`985c1d0bbeb90bc057d34a232c9dc3b05e0c6c8d` (GPL-3.0-only). The commit matches
the previously reviewed upstream reference. `moonraker-candidate/` contains the
pristine official Git archive, its SHA-256, a two-patch downstream series, a deterministic
builder, and focused regression tests. No proprietary Creality source is
redistributed. The patch is independently authored and the upstream `LICENSE`
is retained in each rebuilt candidate. Redistribution of a modified candidate
must preserve GPL notices and source availability. This is a project license
review, not legal advice.

Official release assets used for the static UI inventory: [Fluidd v1.38.1](https://github.com/fluidd-core/fluidd/releases/tag/v1.38.1) and [Mainsail v2.19.0](https://github.com/mainsail-crew/mainsail/releases/tag/v2.19.0). Their full release archives were scanned in memory and were not retained or redistributed.

The current native runtime was recorded as Python 3.9.25. Upstream v0.11.0
declares `requires-python >=3.10`. `uv sync --dry-run --locked` against the
installed Python 3.9.25 interpreter rejects the candidate. A Python 3.9 port
would be a separate compatibility project and is not included. Candidate build
and test results on Python 3.15.2 do not establish native-target compatibility.

## Modification register

Classification is based on the completed three-way source review (native
firmware 1.1.8.0, nearest sampled upstream v0.8.0, and v0.11.0) plus the
existing 44-file/514-symbol inventory, 174 method-body and 28 signature-only
results. It is not a claim that every source difference was authored by
Creality. The exact nearest public ancestor is not proven. For source changes
whose origin or effect cannot be demonstrated, the fail-closed classification
is **unresolved difference**; none is silently discarded.

| Area / source | v0.8/native evidence and v0.11 status | Class | Candidate treatment |
|---|---|---|---|
| Klippy print start — `components/klippy_apis.py` | Native waits for Klippy readiness before `SDCARD_PRINT_FILE`; v0.8 and v0.11 expose an optional wait with a false default. | **Required Creality compatibility modification** | Patch default to `True`; preserve explicit `False` for internal callers that cannot wait from Klippy lifecycle callbacks. Add a synthetic ordering regression. |
| Printer-object query/subscription and `box` — `components/klippy_apis.py`, `klippy_connection.py` | Generic query/subscription exists in both. `box` is native Klipper state, not a Creality Moonraker component. v0.11 retains generic transport. | **Already implemented upstream** | No CFS endpoint or second classifier. Preserve the native Klipper object and macros; no CFS write/initialization calls. |
| Upload completion, filesystem watcher and metadata — `components/file_manager/file_manager.py`, `metadata.py` | Native `INotifyHandler`/`NotifySyncLock`, upload completion ordering, path/symlink handling and metadata parsing differ from v0.8. v0.11 still has a watcher and synchronization lock, but equivalence to native semantics was not established. | **Unresolved difference** | Do not transplant native source. Candidate file uploads, completion events, metadata, thumbnails, archive endpoints and path security remain gated pending synthetic differential tests. |
| Native Klipper readiness and subscriptions — `klippy_connection.py` | Native start behavior and readiness details differ from v0.8; generic APIs exist. Exact reconnect/subscription equivalence to v0.11 has not been demonstrated. | **Unresolved difference** except print-start patch above | Keep the rest of upstream implementation unchanged pending fixture coverage. No second client is pointed at a printer. |
| Machine/service provider — `components/machine.py` | Native source has supervisor/OpenWrt service behavior; the archived stock configuration selects provider `none`. v0.11 supports other host providers and machine APIs. | **Packaging/platform adaptation** | Candidate configuration must remain isolated and must not enable service, reboot, install, or machine controls. Preserve `none` in offline profile. No procd/service calls are made. |
| Host-changing machine endpoints — `components/machine.py` | v0.11 registers reboot, shutdown, host service mutation and sudo-password endpoints even when provider is `none`; default base-provider reboot/shutdown invokes host commands. | **Stock First safety adaptation** | Patch registrations behind `enable_unsafe_controls`, whose default is false and which is absent from the candidate profile. Gate reboot/shutdown remote methods too. Do not set this option. An AST regression checks these registrations remain inside the default-off gates. |
| Configuration writes — `components/file_manager/file_manager.py` | v0.11 enables configuration-root writes by default. | **Stock First safety adaptation** | Set `enable_config_write_access: False` in the offline candidate profile. The profile points only to an isolated synthetic config root. |
| Update manager — `components/update_manager/*` | Upstream adds update and package controls that do not map to the native OpenWrt/procd contract and are restricted by Stock First. | **Ordinary upstream development** | Retain upstream source as source, but candidate policy must not expose or invoke firmware, system, package, Moonraker or Klipper update actions. |
| Database — `components/database.py` | Native/v0.8 is LMDB schema 1; v0.11 uses SQLite schema 2 and has conversion tooling. | **Ordinary upstream development; separate-path adaptation required** | Use only a new isolated candidate database. Never open, share, copy, migrate, or convert the native database. |
| Authentication/WebSocket — `components/authorization.py`, `websockets.py`, `app.py` | Native trusted-network behavior and WebSocket/session implementation have runtime AST differences; proprietary client handshake expectations are unavailable. | **Unresolved difference** | No authentication weakening or trusted-origin expansion. Creality client interoperability is not claimed. |
| Discovery/Cloud/device manager/touchscreen — `components/zeroconf.py`, `extensions.py`, `paneldue.py`, `mqtt.py`, `simplyprint.py`, `app.py` | The proprietary caller graph and exact discovery/communication flows are unavailable. Existing historical Creality Print pass is evidence about the native setup only; prior upstream testing did not conclusively establish Creality Print compatibility. | **Unresolved difference; mandatory acceptance blocked** | No guessed protocol patches. Candidate cannot pass the Creality Print criterion without a separately controlled, authorized test after target runtime and isolation blockers are resolved. |
| Camera — `components/webcam.py`, `components/http_client.py` | Native URL probing differs; it describes reachability and does not prove a stream path. | **Unresolved difference** | Do not proxy or rewrite native camera URLs without evidence. No camera-support claim. |
| GPIO, power, WLED, buttons — `components/gpio.py`, `components/power.py`, `components/wled.py`, `components/button.py` | Host-specific hardware APIs and provider semantics differ; stock safety, fans, motors and CFS must remain native. | **Unresolved difference / platform adaptation** | Candidate profile leaves these controls unavailable. Do not initialize, switch, move, heat, cut, or reconfigure hardware. |
| Remaining v0.8 shared-file delta | The complete path list is indexed in `moonraker-comparison.md`; method-level AST results are in `moonraker-v080-symbol-delta.md`. | **Unresolved difference unless classified above** | Preserve upstream v0.11 behavior; review each behavior before any future patch. No obsolete Creality modification has been proven, so none is marked obsolete. |

### Coverage index for all 44 changed shared Python paths

The classifications below are path-level coverage labels. Any unreviewed
symbol-level behavior under an unresolved path remains unresolved, rather than
being assumed safe.

| Classification | Paths |
|---|---|
| Required compatibility patch | `components/klippy_apis.py` (print-start readiness only) |
| Platform/separate-state adaptation | `components/database.py`, `components/dbus_manager.py`, `components/machine.py`, `components/gpio.py`, `components/power.py`, `components/update_manager/base_config.py`, `components/update_manager/base_deploy.py` |
| Upstream behavior retained but gated/disabled by candidate profile | `components/job_queue.py`, `components/update_manager/__init__.py`, `components/update_manager/app_deploy.py`, `components/update_manager/git_deploy.py`, `components/update_manager/update_manager.py`, `components/update_manager/zip_deploy.py` |
| Unresolved vendor attribution or native/client effect | `app.py`, `components/announcements.py`, `components/authorization.py`, `components/button.py`, `components/data_store.py`, `components/extensions.py`, `components/file_manager/__init__.py`, `components/file_manager/file_manager.py`, `components/file_manager/metadata.py`, `components/history.py`, `components/http_client.py`, `components/job_state.py`, `components/ldap.py`, `components/mqtt.py`, `components/notifier.py`, `components/octoprint_compat.py`, `components/paneldue.py`, `components/proc_stats.py`, `components/secrets.py`, `components/shell_command.py`, `components/simplyprint.py`, `components/template.py`, `components/webcam.py`, `components/wled.py`, `components/zeroconf.py`, `confighelper.py`, `eventloop.py`, `klippy_connection.py`, `moonraker.py`, `websockets.py` |

The table intentionally does not label unexplained differences as obsolete.
No exact Creality fork commit or full vendor patch history was recovered.

## Candidate isolation and operation/dependency manifest

### Operations executed for this offline candidate

| Operation | Exact path/effect | Ownership and recovery |
|---|---|---|
| Store pinned upstream source | `moonraker-candidate/moonraker-v0.11.0-upstream.tar.gz` plus `.sha256` in this repository. | Official GPL source only; verified by fixed SHA-256 before extraction. No private stock source included. |
| Build candidate output/archive | Caller-supplied new output directory and optional new archive under existing parents. Builder rejects existing paths; extracts regular files/directories, uses temporary output-local Git metadata to apply both patches, removes that metadata, copies `offline-synthetic.conf`, writes `STOCK_FIRST_CANDIDATE.json`, and can produce a deterministic `.tar.gz` plus SHA-256 sidecar. | Candidate output/archive are independently owned. On failure it removes only those new outputs. It does not modify source tar, dependencies, service definitions, or native paths. |
| Prepare test environment | Temporary WSL ext4 directory under `/tmp`; isolated `.venv` made by `uv sync --locked --no-install-project --group dev` using Python 3.15.2. Pytest, pytest-asyncio, pytest-timeout and the test harness's LMDB import were installed only in that temporary venv. | Temporary environment was not persisted in the project or system Python. No printer dependencies were installed. |
| Candidate runtime config/state | Not created or installed. | No database, logs, socket, service, port listener, credentials, or printer endpoint is configured. |

### Intended future target layout (proposal only; no such paths were written)

| Purpose | Proposed isolated prefix |
|---|---|
| Program and virtual environment | `/opt/creality-helper/moonraker-candidate/v0.11.0/` |
| Configuration | `/etc/creality-helper/moonraker-candidate/` |
| State/database | `/var/lib/creality-helper/moonraker-candidate/` |
| Logs | `/var/log/creality-helper/moonraker-candidate/` |
| Runtime socket/PID | `/run/creality-helper/moonraker-candidate/` |

Before any target deployment, use an exact-path ownership registry and staged
transaction; verify package digest, configuration, ownership, permissions and
integrity before/after; never use native Moonraker paths, data, socket, service,
or package manager state. A separate service/user, listener and Klippy endpoint
would require an explicitly reviewed physical switching plan. This assignment
does not authorize it.

### Mandatory central recovery gate

Any future Moonraker candidate deployment must be covered by menu option 31,
**Revert to Stock Creality**, and its independent recovery entry point before
physical acceptance. Recovery must verify idle/native state, use the exact
ownership registry and transaction journal, and disable only candidate-owned
components before rechecking native services and stock integrity. It must preserve
current calibration, CFS/network settings, print history and G-code files;
historical hashes may not be used to overwrite legitimate native state. The
recovery path cannot depend on Moonraker, Fluidd, Mainsail or candidate startup.
Complete Uninstall is separate, separately confirmed, and only follows verified
native recovery. An interruption must retain an independently invokable recovery
path and journal. This is a mandatory design and offline test gate, not an
implementation or authorization to switch runtimes. TEST 01.03 remains read-only;
no recovery action has been performed.

Runtime dependencies are the pinned dependencies in the included v0.11.0
`pyproject.toml`/`uv.lock` (Tornado, pyserial, Pillow, streaming-form-data,
distro, inotify-simple, libnacl, paho-mqtt, zeroconf, preprocess-cancellation,
Jinja2, dbus-fast, Apprise, ldap3, python-periphery and importlib-metadata;
optional msgspec/uvloop). The project does not vendor or install these into the
printer. The Python 3.9 target blocker supersedes any assumption that desktop
dependency resolution proves target installability.

## Offline validation results

| Check | Result | Scope |
|---|---|---|
| Pinned source digest and clean extraction | **PASS** — builder checked SHA-256 `5b3dc7b2957fde037334bd50e04220219b35808b5d63e8d7e978364e46ac0593`, extracted to a new Linux ext4 temp path and applied both patches. | Reproducible source packaging only. |
| Candidate release archive | **PASS** — deterministic source archive is 1,178,623 bytes, 208 entries, SHA-256 `6fc8123c5da4a0c47857b837d5a4efb6f06e2272f3f1198cce834f1635387dfd`; an independent second build produced the same digest. The archive contains the upstream GPL license, both patches applied, offline config, and candidate metadata. | Standalone source artifact, not an installed or activated Moonraker service. |
| Patch application | **PASS** — `git apply --check` then apply. | Candidate source change only. |
| Candidate synthetic regression | **PASS 8/8** — Python 3.15.2 uv environment; from the rebuilt candidate root, `PYTHONPATH=.:scripts .venv/bin/python -m pytest -c /dev/null -q /mnt/c/Users/Yimmy/Projects/K2-Plus-Stock-First/moonraker-candidate/tests`. Coverage includes print-readiness ordering/opt-out, default-off host controls, config isolation, generic `box` query forwarding, provider-`none` service refusal, rooted synthetic G-code listing, and SQLite record codec/schema separation. | Focused synthetic method/config/source fixtures. Does not test full Klippy transport, upload completion/metadata differential, full database API lifecycle, real browser UI, or physical printing. |
| Candidate source syntax | **PASS** — `python -m compileall -q moonraker scripts tests` on Python 3.15.2. | Syntax/import compilation, not execution or target compatibility. |
| Python 3.9.25 compatibility | **FAIL (upstream declared unsupported)** — `uv sync --dry-run --locked --no-install-project --python ...py3.9.25...` rejects `requires-python >=3.10`. | Hard target-runtime mismatch; no install attempted. |
| Full upstream test suite | **BLOCKED** — upstream test harness expects a Klipper source tree and has test-fixture assumptions not met by this environment; the first focused attempt exposed `EventLoop` fixture initialization under pytest-asyncio 1.5.0. No result is claimed for the upstream suite. | No Klipper source was cloned or installed solely to manufacture a pass. |
| Official full Fluidd/Mainsail release assets | **PASS (static inventory only)** — official `fluidd.zip` v1.38.1 (259 files, 101 JS files, SHA-256 `eea2b7e95dbe4b1ddec4fc97547a36fd8aeac411070ad86f6cd77d67ddb57bc6`) and `mainsail.zip` v2.19.0 (200 files, 145 JS files, SHA-256 `c4d9d96f89851c6ae0709c2f20725447f3fe8c57cf193869b0083441bd93378a`) were fetched from the official GitHub release assets in memory and scanned without retaining or modifying the ZIPs. | Identifier inventory only: 109 Fluidd and 152 Mainsail `server.*`/`machine.*` API identifiers. Not a browser/runtime integration test. |
| Full official Fluidd/Mainsail UI integration | **BLOCKED** — no full dashboard was run against a synthetic Klipper-connected candidate. The target Python mismatch, missing fake Klippy end-to-end harness, and unresolved client expectations prevent a meaningful runtime acceptance. | No physical client or printer test. The frontend matrix remains source-level evidence. |
| Creality Print discovery | **BLOCKED** — mandatory proprietary client behavior is not established by available offline evidence. | Do not claim compatibility. Requires a later, separately authorized controlled acceptance plan. |
| ARMv7, BusyBox/ShellCheck | **Historical offline scope:** no ARM binary or target package was prepared in TEST 01.02. | TEST 01.03B later passed a target interpreter and source parsing diagnostic. The candidate service still requires a complete ARMv7 dependency set. |

The upstream repository's test requirements do not pin pytest/pytest-asyncio.
The temporary test environment selected pytest 9.2.0 and pytest-asyncio 1.5.0;
the existing upstream `base_server` fixture fails during setup because
`EventLoop.reset()` requests a running loop from a synchronous fixture. The
candidate-specific independent test avoids that harness and passes. This
failure is recorded, not hidden.

## Security, resources and limitations

- The pinned compressed source archive is 1,170,248 bytes; the rebuilt source
  tree was 3,620,637 bytes across 182 files. On Python 3.15.2, uv resolved 75
  locked packages and the development environment installed 52 runtime/dev
  packages, then six additional packages for pytest and its test tooling. These
  are desktop build sizes only; target installed footprint and RAM/CPU use are
  not measured.
- The standalone candidate source archive is 1,178,623 bytes with 208 entries;
  its deterministic digest is recorded above.
- The candidate is a full network-facing Moonraker runtime. It is not safe to
  expose until authentication, trusted origins, listener binding, update and
  machine-control surfaces, file roots, logging and package ownership have a
  concrete separate design and review.
- No second runtime CPU, RAM, storage, startup latency or target dependency
  measurements are available. Do not estimate target headroom from desktop or
  emulated runs.
- Upstream SQLite schema 2 must use a separate database. Never point candidate
  code at the native LMDB/schema-1 path or run conversion tooling on native data.
- Mandatory Creality Print discovery and proprietary Cloud/touchscreen/app/
  device-manager expectations remain unresolved. Historical native pass
  summaries do not prove upstream candidate compatibility.
- File watcher/upload/metadata/path behavior, camera streams, OpenWrt/procd
  behavior, CFS timing, socket multi-client safety, and candidate boot/recovery
  remain unverified.
- Python 3.9.25 is unsupported by upstream v0.11.0. No complete printer-target
  candidate exists until this incompatibility is resolved without weakening
  upstream correctness or changing native components.
- Static checks against full official dashboard release assets do not prove
  their pages render or their calls work against this candidate. No local UI
  service, browser session, or synthetic Klippy integration was run.
- The synthetic surface tests cover representative functions, not a fully
  running Moonraker with a mock Klippy transport. Upload-event ordering,
  metadata parsing, filesystem symlink edge cases, and complete SQLite API
  lifecycle remain unverified.
- No obsolete vendor patch has been positively identified. The isolated patch
  series contains only the readiness change supported by source comparison.

## Proposed targeted physical acceptance (not authorized or performed)

After a Python 3.9+ target strategy and security design are reviewed separately,
first use a non-printer synthetic Klipper fixture and a distinct service/account,
paths, socket, listener, database and logs. A future owner-authorized physical
phase must then use a reversible single-runtime switch, never concurrent
Moonraker clients, and verify in order:

1. Stock firmware/configuration/service hashes and approved reference remain
   unchanged; only exact candidate-owned files exist at the reviewed prefixes.
2. One Moonraker process is active; Klippy socket ownership and native
   touchscreen, Cloud, device-manager and Creality Print discovery/communication
   are checked before exposing a dashboard.
3. Full Fluidd and Mainsail connection, authentication, object subscriptions,
   upload completion/list refresh, metadata/readiness, camera and supported
   native operations match the approved API allowlist.
4. Native CFS power-on initialization, slot presence/capacity, spool recognition,
   touchscreen data, loading/unloading/cutting/retraction/feeding/purging/
   switching, motor protection, print quality and full power-cycle recovery
   retain existing native acceptance requirements.
5. Candidate stop/rollback restores the single canonical native Moonraker and
   verifies its integrity without deleting unknown files or changing stock.

No step above has been performed in TEST 01.02.

## Files changed for this assignment

- `moonraker-candidate/README.md`
- `moonraker-candidate/build_candidate.py`
- `moonraker-candidate/moonraker-v0.11.0-upstream.tar.gz`
- `moonraker-candidate/moonraker-v0.11.0-upstream.tar.gz.sha256`
- `moonraker-candidate/moonraker-v0.11.0-stock-first-candidate.tar.gz`
- `moonraker-candidate/moonraker-v0.11.0-stock-first-candidate.tar.gz.sha256`
- `moonraker-candidate/patches/0001-preserve-native-print-readiness.patch`
- `moonraker-candidate/patches/0002-gate-host-control-endpoints.patch`
- `moonraker-candidate/tests/test_readiness.py`
- `moonraker-candidate/tests/test_offline_profile.py`
- `moonraker-candidate/tests/test_synthetic_surfaces.py`
- `moonraker-candidate/tests/.gitignore` (keeps local pytest and bytecode caches out of version control)
- `moonraker-candidate/config/offline-synthetic.conf`
- `docs/moonraker-candidate.md`
- `docs/project-knowledge/README.md`
- `docs/project-knowledge/test-register.md`
- `docs/project-knowledge/verified-findings.md`
- `docs/project-knowledge/architecture-decisions.md`
- `docs/project-knowledge/known-failures.md`
- `docs/project-knowledge/unresolved-questions.md`
