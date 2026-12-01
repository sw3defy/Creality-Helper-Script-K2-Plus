# Creality and upstream Moonraker comparison

Status: research only. No Moonraker, service, printer configuration, or physical printer was changed. This report does not authorize implementation or deployment.

Research date: 2026-12-01. The comparison uses the firmware 1.1.8.0 private stock archive locally, public upstream source snapshots, the repository's recorded physical observations, and official project documentation. Private archives and Creality source remain outside this repository.

## Executive findings

- The closest public upstream source snapshot is Moonraker v0.8.0, tag commit [`d549af915fe50c2e274dc99ac0b772ae0276646e`](https://github.com/Arksine/moonraker/commit/d549af915fe50c2e274dc99ac0b772ae0276646e). Normalized line-ending comparison gives a 0.938 mean and 0.977 median line-sequence similarity across the 49 native Python source paths compared. This is strong evidence for a v0.8-era source base, but not proof that this exact commit is the fork point: the packaged stock tree has no usable `.git` metadata or `.version` file.
- The latest stable tagged upstream release found is v0.11.0, commit [`985c1d0bbeb90bc057d34a232c9dc3b05e0c6c8d`](https://github.com/Arksine/moonraker/commit/985c1d0bbeb90bc057d34a232c9dc3b05e0c6c8d). Upstream `master` is a newer moving branch, not a released version; it was at `6a4006717457dd2162eace93324608e6878d5dbb` during this review. The official release page is [Moonraker Releases](https://github.com/Arksine/moonraker/releases).
- The native Moonraker source contains no Creality CFS/`box` component or Creality-specific CFS endpoint. The physically verified `/printer/objects/query?box` call is the generic Moonraker printer-object query. The `box` object and CFS macros are in Creality's native Klipper tree/configuration. This localizes CFS state and behavior to Klipper and native macros, while leaving touchscreen/app-server callers and timing interactions incompletely mapped.
- The native service order starts device manager, then Klipper MCU, Klipper, Moonraker, and the Creality app service. This supports the conclusion that the CFS power-on behavior is not implemented by a Moonraker-specific CFS module. It does not prove that a previous Moonraker replacement could not have affected timing or client interactions, and the prior missing-initialization observation remains correlation rather than established causation.
- The latest stable frontend releases verified from their official repositories are Fluidd 1.38.1 (tag commit `8823798fbd0e8dda5e1353b6beabef6024940717`) and Mainsail 2.19.0 (`5fb9e77fb9f4e60cf0725d9dc7f57cf7b84bbd70`). No newer stable release tag was present as of this review. Their source calls APIs absent from Creality's native Moonraker, so “the dashboard opens” is not full compatibility.
- Recommendation: preserve the single native Moonraker process and develop version-pinned, source-audited frontend adaptation plus narrowly scoped independent extensions. Keep unsupported configuration, service, machine-update, queue-mutation and destructive database controls unavailable. Do not run a second Moonraker against the printer or replace the active runtime without a separately authorized design and validation.

## Scope, evidence, and confidence

### Materials reviewed

1. `stock-active-os.tar.gz` and `stock-rom.tar.gz` from the local private backup directory. Only the Moonraker source/configuration, relevant Klipper CFS source/configuration, and service scripts were selectively read or extracted into a temporary directory. The originals were not modified. The `stock-udisk.tar.gz` archive did not supply additional Moonraker source.
2. Public upstream source snapshots for v0.7.1, v0.8.0, v0.9.0–v0.9.3, v0.10.0, v0.11.0, a pre-application-refactor revision, and current `master`. Comparison was local; no Creality material was uploaded.
3. The local `K2-Fluidd-Hardware-Validation` repository and its history, including K2-MR-007–017, K2-MR-020–033, and the duplicate-process recovery, camera, Timelapse, fan-slider, file-preprocessing, and transaction reports. These records were reviewed, not re-executed.
4. The private firmware 1.1.8.0 archive, read-only, including native Moonraker source/configuration/services and the bundled Fluidd 1.30.0 installation. No archive or Creality file was modified or copied into this repository.
5. Supervisor-supplied historical acceptance results for MR54.01, MR55.08D.4/.5, MR55.09A/.09B and MR55.10C.1/.10D.1/.10D.2. The summary is recorded below as supplied; its original test logs were not independently reproduced in this assignment.
6. Public Moonraker source tags and official Fluidd v1.30.0 (`f3e4ac3c5c795051af26c6d195b6fd768c1e8906`), Fluidd 1.38.1, and Mainsail 2.19.0 source tags. Frontend API calls were inspected in the tagged source trees; official GitHub release assets and tags were checked.

### Historical acceptance and provenance

The following are supervisor-supplied historical results and are not represented as newly reproduced here:

| Record | Supervisor-supplied result | Evidence treatment in this report |
|---|---|---|
| MR54.01 | Native homing, 9/9 PASS | Accepted as a historical native baseline; no web-frontend homing sequence repeated |
| MR55.08D.4 | Native Moonraker exposes CFS information through the `box` printer object | Consistent with the native source and documented generic `printer.objects.query` path; the supplied test record itself was not re-run |
| MR55.08D.5 | Native firmware-version detection and independent CFS presence/capacity classification implemented | Consistent with the current bootstrap and tests; runtime detection was not repeated on a printer |
| MR55.09A / MR55.09B | Native single-colour 12/12 PASS; native multicolour 13/13 PASS | Historical printer acceptance only; not evidence of Fluidd/Mainsail control-path parity |
| MR55.10C.1 | Stock integrity verification PASS | Historical result; no physical integrity scan performed in this assignment |
| MR55.10D.1 | Native power cycle, touchscreen, CFS initialization, slot recognition, Creality Print and camera, 8/8 PASS | Historical native integration result; no printer was contacted |
| MR55.10D.2 | Installed Stock First Helper Script startup and integrity verification PASS | Historical installed-core result; not an optional-feature or dashboard acceptance result |

The local validation repository independently contains reports for K2-MR-007–017 (Moonraker health, file upload and object-preprocessor correction) and K2-MR-020–033 (Fluidd/Mainsail staging and UI checks). Those reports say Fluidd 1.38.1 promotion failed with `EXDEV` on the merged ROM/overlay directory, while Mainsail 2.19.0 promotion and user-observed camera, macro-list, console and Timelapse interface checks passed. They also explicitly leave macro execution, printing, installed-UI rollback and power-loss recovery unverified. A separate local recovery report documents that duplicate unsupervised Moonraker processes produced address-in-use errors; the verified recovery restored the single canonical procd process. These are prior recorded results, not tests run again here.

The repository search recovered these focused records, but not a complete raw MR01–MR43 packet or an accepted Moonraker database migration result. In particular, the local migration test is a read-only configuration/include planner, not a database migration. The v0.8-to-v0.11 database change below is therefore source analysis, not a claim that data migration was previously validated.

### Ancestor identification

Version identification from the packaged Moonraker directory itself is unavailable: the extracted tree contains neither `.git` nor `.version`. Moonraker's own version utility normally prefers Git metadata and then a `.version` file, so a Python runtime version or folder name would not establish the Moonraker version.

The v0.8.0 snapshot is the best match among the sampled upstream revisions. Relative to that snapshot, the native tree has 49 Python source files, 48 shared paths, 4 source files identical after line-ending normalization, 44 shared paths with source differences, one native-only path (`utils.py`), and eight upstream-only paths. The normalized mean and median similarity scores are 0.938 and 0.977. Later upstream versions have substantially more layout and source divergence. Confidence: **high for “v0.8-era is the closest sampled public upstream source”; medium for v0.8.0 being the exact immediate ancestor; no proof of exact commit ancestry**.

### Source file inventory against v0.8.0

The following are all 44 shared Python paths with content differences (line endings normalized):

```text
app.py
components/announcements.py
components/authorization.py
components/button.py
components/data_store.py
components/database.py
components/dbus_manager.py
components/extensions.py
components/file_manager/__init__.py
components/file_manager/file_manager.py
components/file_manager/metadata.py
components/gpio.py
components/history.py
components/http_client.py
components/job_queue.py
components/job_state.py
components/klippy_apis.py
components/ldap.py
components/machine.py
components/mqtt.py
components/notifier.py
components/octoprint_compat.py
components/paneldue.py
components/power.py
components/proc_stats.py
components/secrets.py
components/shell_command.py
components/simplyprint.py
components/template.py
components/update_manager/__init__.py
components/update_manager/app_deploy.py
components/update_manager/base_config.py
components/update_manager/base_deploy.py
components/update_manager/git_deploy.py
components/update_manager/update_manager.py
components/update_manager/zip_deploy.py
components/webcam.py
components/wled.py
components/zeroconf.py
confighelper.py
eventloop.py
klippy_connection.py
moonraker.py
websockets.py
```

Identical after LF normalization: `components/__init__.py`, `thirdparty/__init__.py`, `thirdparty/packagekit/__init__.py`, and `thirdparty/packagekit/enums.py`.

Native-only source path: `utils.py` (upstream v0.8 uses the `utils/` package layout). Upstream-only paths: `__init__.py`, `__main__.py`, `assets/__init__.py`, `components/sensor.py`, `loghelper.py`, `server.py`, `utils/__init__.py`, and `utils/source_info.py`. These are packaging/layout differences as observed; they do not establish that the functionality was removed from Creality's product.

At the top-level class/function unit, 77 units differ across 30 shared paths. The exact changed-unit inventory (a unit is listed when its normalized class/function body differs, is added, or is removed) is:

The companion [symbol delta index](moonraker-v080-symbol-delta.md) lists all 514 changed/added/removed top-level and nested `class`/`def` blocks across those 30 files. It contains only filenames and symbol names, not source. Its indentation-based block extraction is a review index; module-level statements and decorator-only changes are not represented, and it is not a semantic AST proof.

| Source path | Changed top-level classes/functions |
|---|---|
| `app.py` | `MoonrakerApp`, `WelcomeHandler` |
| `components/authorization.py` | `Authorization` |
| `components/database.py` | `MoonrakerDatabase`, `NamespaceWrapper` |
| `components/dbus_manager.py` | `DbusManager` |
| `components/extensions.py` | `ExtensionManager`, `UnixSocketClient` |
| `components/file_manager/file_manager.py` | `BaseFileSystemObserver`, `FileManager`, `INotifyHandler`, `InotifyNode`, `InotifyObserver`, `InotifyRootNode`, `MetadataStorage`, `NotifySyncLock` |
| `components/file_manager/metadata.py` | `extract_ufp`, `process_objects`, `Simplify3D` |
| `components/gpio.py` | `GpioEvent` |
| `components/http_client.py` | `escape_query_string`, `HttpClient` |
| `components/job_queue.py` | `JobQueue` |
| `components/klippy_apis.py` | `KlippyAPI` |
| `components/machine.py` | `BaseProvider`, `InstallValidator`, `Machine`, `SupervisordCliProvider`, `SupervisordProvider`, `SystemdCliProvider`, `SystemdDbusProvider` |
| `components/mqtt.py` | `MQTTClient` |
| `components/paneldue.py` | `PanelDue` |
| `components/power.py` | `GpioDevice`, `HomeAssistant`, `HomeSeer`, `HTTPDevice`, `HueDevice`, `KlipperDevice`, `Loxonev1`, `PowerDevice`, `PrinterPower`, `Shelly`, `SmartThings`, `Tasmota`, `TPLinkSmartPlug` |
| `components/shell_command.py` | `ShellCommand`, `ShellCommandError`, `ShellCommandFactory`, `ShellCommandProtocol` |
| `components/simplyprint.py` | `PrintHandler`, `SimplyPrint`, `WebcamStream` |
| `components/template.py` | `JinjaTemplate` |
| `components/update_manager/app_deploy.py` | `AppDeploy` |
| `components/update_manager/base_deploy.py` | `BaseDeploy` |
| `components/update_manager/git_deploy.py` | `GitDeploy`, `GitRepo` |
| `components/update_manager/update_manager.py` | `AptCliProvider`, `CommandHelper`, `PackageDeploy`, `PackageKitProvider`, `UpdateManager` |
| `components/update_manager/zip_deploy.py` | `ZipDeploy` |
| `components/webcam.py` | `WebcamManager` |
| `components/wled.py` | `WLED` |
| `confighelper.py` | `ConfigHelper` |
| `eventloop.py` | `EventLoop` |
| `klippy_connection.py` | `KlippyConnection` |
| `moonraker.py` | `main`, `Server` |
| `websockets.py` | `BaseSocketClient`, `BridgeSocket`, `JsonRPC`, `WebRequest`, `WebSocket`, `WebsocketManager` |

Examples of likely platform adaptations visible in these differences include the file watcher implementation and machine service providers. The source delta also contains normal intervening upstream changes. Without Creality's exact fork history, the 44 changed files cannot all be reliably classified as intentional Creality patches versus cherry-picks, backports, or upstream drift. This report therefore treats the list as the complete observed delta against the nearest sampled release, not as a claim that every line is a Creality-authored modification.

### Semantic AST review and runtime-relevant differences

Python 3.15.2 parsed the 49 native `.py` files from the private archive and the corresponding Moonraker v0.8.0 tag. The comparison matched class methods by qualified name, stripped source locations, annotations, and leading docstrings, then compared method bodies and call signatures. It found 174 shared method-body differences, 28 signature-only differences, 86 native-only methods, 120 upstream-only methods, and one native-only source module (`utils.py`). These counts are a screening result, not a count of Creality-authored changes: upstream drift/backports and the unproven fork point remain confounders. The table below records the runtime-relevant behavior found by reviewing the changed methods; unrelated type/API refactors are not presented as Creality patches.

| Source and symbols | Native behavior vs upstream behavior | Dependencies and Creality effect | Fluidd/Mainsail effect | Preservation decision and evidence |
|---|---|---|---|---|
| `components/machine.py`: `Machine.component_init`, `_handle_service_request`, native `SupervisordProvider`, `InstallValidator` | Native provider contains supervisor-based service/reboot handling and passes service properties into status collection; upstream v0.8 uses its own provider implementations. Native service allowlisting and installation checks also differ. | OpenWrt/procd service layout, native Moonraker config, and provider selection. The archived config sets the machine provider to `none`, so these actions are not enabled by that config. | Dashboard service/reboot controls depend on machine provider APIs and service names; they cannot be assumed to work against the stock provider setting. | Preserve the canonical native service/config and provider selection. Adapt or disable machine controls. Source: archived `components/machine.py`, `moonraker.conf`; local procd recovery report. Exact provider selected on every build is not inferred. |
| `components/file_manager/file_manager.py`: `INotifyHandler`, `NotifySyncLock`, `FileManager.component_init`, `register_directory`, upload/finalize/notification methods | Native uses a Creality-tree `INotifyHandler` with a sync lock to coordinate upload writes and file-list events. Upstream v0.8 uses `InotifyObserver`/`BaseFileSystemObserver` and schedules notifications differently. Native upload completion waits for the synchronized file-list event before returning. | Linux inotify, event-loop callbacks, native registered roots, and current upload paths. Differences affect when a client sees a finished upload and metadata. | A frontend may show stale files or report completion differently if the backend watcher/event order changes; common file endpoints still exist. | Preserve until upload, metadata and list-refresh equivalence is proven on synthetic fixtures and a controlled target. The local K2-MR-009–017 report covers a specific upload correction, not equivalence of the two watcher implementations. |
| `components/file_manager/file_manager.py` and `components/file_manager/metadata.py`: `FileManager._process_uploaded_file`, `_finish_gcode_upload`, `extract_ufp`, `process_objects`, `Simplify3D.parse_*` | Native changes path/link handling and object preprocessing/metadata parsing relative to v0.8. For example, native processing does not resolve a symlink with `realpath` before the final move; upstream v0.8 does. Native upload events use `NotifySyncLock`. | Native G-code directories, symlink/overlay behavior, Creality slicer headers, and `enable_object_processing`. Archived stock config has object processing disabled. Historical K2-MR-007 enabled it in an overlay config; K2-MR-010–017 corrected a preprocessor that emitted legacy `DEFINE_OBJECT`/`START_CURRENT_OBJECT`/`END_CURRENT_OBJECT` instead of Klipper's registered `EXCLUDE_OBJECT_*` commands. | Upload/list/metadata/thumbnail and object-exclusion UI can degrade even while upload succeeds. UI version alone cannot repair missing or incompatible metadata. | Preserve native path and metadata behavior unless a specific file-operation test proves equivalent. Keep object-exclusion processing a separately owned, reviewed setting/module; never replace native Klipper macros. Evidence: native source, archived config, local K2-MR report. |
| `components/klippy_apis.py`: `KlippyAPI.start_print`, `query_objects`, `subscribe_objects`, `run_gcode`, print lifecycle wrappers; `klippy_connection.py`: readiness and subscription methods | Standard generic Klipper methods are present in both. Native `start_print` waits for Klippy to start before sending `SDCARD_PRINT_FILE`; upstream v0.8 makes that wait conditional. Query/subscription differences are primarily sentinel/signature plumbing; no native CFS-specific query endpoint was found. | Klippy host API and readiness, printer objects and native macro registration. | Current frontends use these generic calls for printer state, subscriptions, G-code, print lifecycle and macro commands. The native `box` object is returned through ordinary object query/subscription. | Preserve readiness and event behavior. Map UI actions to existing Creality macros where needed; do not introduce substitute movement, fan or CFS macros. Evidence: AST body diff, 88 native literal endpoints, supervisor-supplied MR55.08D.4/.5 and physical baseline records. |
| `components/database.py`: `MoonrakerDatabase._get_impl`, `get_item`, `NamespaceWrapper`; database component/schema | Native and v0.8 use database schema version 1 and LMDB. Native sentinel/access method changes are visible; v0.11 changes the provider/schema to version 2 with SQLite and migration/backup APIs. | LMDB data file, namespace contents and v0.11 migration code. Frontend UI settings and history are per-instance data. | Fluidd and Mainsail read/write their own database namespaces; a new independent database starts without prior UI state/history unless separately migrated. | Do not point another Moonraker at the native database or run v0.11 conversion on it. Use a separate database and an independently reviewed, namespace-specific export/import only if needed. No accepted prior migration result was found locally. |
| `components/update_manager/update_manager.py`: `UpdateManager.__init__`, `_handle_update_request`; native install/update deployment methods | Native v0.8-based source omits the upstream `/machine/update/refresh` route and adds a Klippy-printing guard around update requests. v0.11 adds further update/system actions and API surface. | Machine provider, package manager, Git repositories, Python environments, service validators and stock configuration. Historical live records observed that update actions may be absent from the exposed API even though update-manager code is installed. | Both current frontends expose update pages and issue machine-update calls; missing routes produce unavailable update features. | Keep stock update actions disabled/locked. Never add a proxy that makes core, Klipper, package or firmware updates appear safe. Evidence: native source route scan, stock config/provider, local K2-MR live report. |
| `components/webcam.py`: `WebcamManager._handle_webcam_test`; `components/http_client.py`: native `escape_url` | Native camera URL test escapes the URL before the request; v0.8 code passed the unescaped snapshot URL. Webcam metadata APIs are generic; neither source captures video. | Existing camera daemon, nginx/go2rtc routes, URL encoding and saved webcam records. | Camera cards need both a valid frontend URL and a live external stream. Local K2-MR-020–033 records report camera display on Mainsail 2.19.0, but Fluidd 1.38.1 was not promoted because the merged overlay refused directory rename. | Preserve existing camera services, injected frontend blocks and routes byte-for-byte. Adapt the UI only against the pinned source; do not replace camera or Moonraker configuration. |
| `components/authorization.py`, `websockets.py`, `app.py`: auth, JSON-RPC, socket preparation/identification, `ASSET_PATH`, `RESERVED_ENDPOINTS`, `register_remote_handler`, `WelcomeHandler`; `klippy_connection.py`: upstream `RESERVED_ENDPOINTS` | Many AST bodies and route/asset-registration constants differ, but the route scan found no native-only Creality endpoint and no verified custom CFS auth protocol. The native auth configuration is less restrictive than common upstream examples (`force_logins` is disabled and trusted-network access is configured). | Native LAN/CORS boundary, trusted-client ranges, session/JWT behavior, frontend origin, static asset root and endpoint-registration collision rules. | Browser connection can succeed while a frontend feature later fails; endpoint/asset differences may affect optional panels, but exact browser-visible impact is unresolved. | Preserve the stock network/auth boundary and route/asset topology; do not weaken it to satisfy a frontend. Treat exact auth/session/endpoint-collision behavior as unresolved, not as a confirmed incompatibility. |
| `components/announcements.py`, `button.py` (`SENTINEL`), `data_store.py`, `file_manager/__init__.py`, `history.py`, `job_state.py`, `ldap.py`, `notifier.py`, `octoprint_compat.py`, `proc_stats.py`, `secrets.py`, `zeroconf.py`, `components/update_manager/__init__.py`, `components/update_manager/base_config.py` | These paths differ in the source inventory, but the method-level AST pass found no changed method bodies for this group. Differences are at imports, declarations, or module/class constants. No additional native-only route was found. | Optional announcement feeds, DB/history/data store, hardware button handling, LDAP, notifications, process stats, secret storage, discovery, legacy OctoPrint compatibility and update component registration. | UI history, announcements, system stats, connection discovery and optional integrations may observe these services; exact source-level constant/import effects are not proven to alter Fluidd/Mainsail behavior. | Preserve native declarations and dependencies. Classify their exact import/constant effect as unresolved; do not claim these are confirmed Creality behavior changes absent vendor fork history. |
| `components/power.py`, `components/shell_command.py`, `components/extensions.py`, `components/mqtt.py`, `components/paneldue.py`, `components/simplyprint.py`, `components/wled.py`, `components/gpio.py`, `components/dbus_manager.py`, `components/template.py`, `confighelper.py`, `eventloop.py` | AST changes include third-party integrations, power, process/shell, extension transport, parsing and platform helpers. No source evidence links these changes to the native CFS `box` object or establishes that each is intentionally Creality-authored. | Optional integrations, OS tools, Python dependency versions, external daemons and event ordering. | Some may affect external clients or optional controls; none is a prerequisite for the basic generic Fluidd/Mainsail object-query and print API path. | Preserve native code and do not infer safe substitutability. Disable optional UI controls if their backend provider/dependency is absent. Further attribution needs Creality fork history and per-component runtime evidence. |

No CFS-specific Moonraker component, endpoint, macro, initializer or notification was found. That is a confirmed negative result within the archived Python source/configuration inspected, not proof that no proprietary client has undocumented timing dependencies.

### Endpoints and notifications

The route-string inventory found 88 native literal endpoints. All are also present in v0.8.0; **no native-only Creality endpoint was found**. Compared with v0.8.0, these routes exist upstream but not in the native tree:

```text
/machine/update/refresh
/server/files/metascan
/server/files/thumbnails
/server/files/zip
/server/job_queue/jump
/server/logs/rollover
/server/sensors/info
/server/sensors/list
/server/sensors/measurements
```

Compared with v0.11.0, the native tree also lacks later upstream endpoint families:

```text
/connection/register_remote_method
/machine/peripherals/{canbus,serial,usb,video}
/machine/td1/{data,reboot}
/machine/update/{rollback,upgrade}
/server/analysis/{dump_config,estimate,process,status}
/server/connection/identify
/server/database/{backup,compact,restore}
/server/spoolman/{proxy,spool_id,status}
/server/websocket/id
/server/zeroconf/ssdp
```

The route-string scan found no extra native route relative to v0.8.0. Literal route enumeration does not enumerate every method accepted by generic JSON-RPC handlers.

Native notification event names are the standard server, file-manager, job-queue, history, webcam, announcements, authorization, power, process-statistics, button, machine, and update-manager families. The native source does not register upstream's `authorization:user_logged_out`; v0.11 adds spoolman notifications (`spoolman:active_spool_set`, `spoolman:spoolman_status_changed`). Both native and upstream expose `/websocket` and `/klippysocket` transport handlers by the compared versions. No CFS notification family was found. CFS status is obtained by polling/subscribing to the ordinary Klipper object status through Moonraker.

## Functional and architectural differences

### Configuration and security

The stock `moonraker.conf` contains the standard server, file-manager, database, data-store, machine, authorization, OctoPrint compatibility, and history sections. Its operational choices are device-specific: object processing is disabled; upload queueing is disabled; machine-provider/service/config validation is disabled; forced logins are disabled; and trusted local-network/CORS allowances are configured. These settings are not a safe template for a generic Linux host. The trust allowances and lack of mandatory login increase the importance of keeping the service on the intended local network and of preserving Creality's actual network boundary.

The authorization code is structurally close to upstream v0.8.0. The evidence supports configuration divergence more clearly than a custom Creality authentication protocol. Current upstream documents token/JWT authentication and login controls; do not infer that a newer default is active in the Creality config. See [Moonraker authentication API](https://moonraker.readthedocs.io/en/latest/external_api/authentication/) and the [configuration reference](https://moonraker.readthedocs.io/en/latest/configuration/).

### Database

Native Moonraker and v0.8.0 both report database schema version 1 and use the older LMDB-oriented provider. v0.11.0 reports schema version 2 and adds a SQLite provider/conversion and backup/restore/compact APIs. Database files and settings are instance-specific state. A second Moonraker must not point at or migrate the native database; compatibility or schema conversion is not established by this source comparison.

### Dependencies

The native runtime path identifies Python 3.9. The v0.8.0 upstream requirements pin older dependencies (including Tornado 6.2, LMDB 1.3, `inotify-simple` 1.3, `paho-mqtt` 1.6, and `dbus-next`). v0.11.0 has newer bounded ranges and additions such as `python-periphery` and `importlib_metadata`, plus `dbus-fast` and updated versions for several libraries. The private archive establishes the runtime/source layout, not a complete authoritative manifest of every installed native package version. Do not replace or upgrade the Creality virtual environment based on upstream requirements.

### Service management and startup

The stock OpenWrt init order recorded in the archive is:

```text
device_manager (START=15)
klipper_mcu (START=54)
klipper (START=55)
moonraker (START=56)
app (START=99)
```

The Klipper service launches Creality's Klipper Python environment and active printer configuration. Moonraker starts afterward using its separate Python 3.9 environment, listening on the stock HTTP port. The app/device-manager services are separate service units. This confirms service ordering but not the exact internal IPC calls between the touchscreen, app-server, device manager, and Moonraker. No service changes or restarts were performed.

## Native integration dependency map

| Native function | Evidence-based owner/interface | Moonraker relationship | Confidence / limit |
|---|---|---|---|
| Printer state, print jobs, temperatures, G-code, generic Klipper status | Klipper host API and standard Moonraker HTTP/WebSocket/Unix-socket bridge | Moonraker exposes generic Klipper APIs and object status | High for the standard path; a full touchscreen call graph was not available |
| CFS `box` state, material metadata, slots, cutter position, CFS macros | Creality Klipper `box.py`, `auto_addr`/filament-rack support and native config/macros; physical `box` object response independently verified | Standard `/printer/objects/query` and status subscriptions transport the native object; no Moonraker CFS plugin or macro found | High for object ownership and API path; opaque MCU/CFS firmware internals were not inspected |
| CFS boot initialization and filament checks | Native Klipper/MCU object and native Creality startup/macro path are the leading code locations | Moonraker starts after Klipper in the recorded init order; it can still affect clients/timing but no Moonraker CFS initializer exists in source | Medium; no causation conclusion for the prior regression |
| Touchscreen/UI | Creality app service starts after Moonraker; proprietary app/device manager code is separate from Moonraker tree | May use Moonraker APIs, but exact caller and endpoint set were not established from the available source | Low/unknown; not guessed |
| Creality Print and Cloud | Standard Moonraker APIs and separate Creality services may both participate | No proprietary Creality Print/Cloud Moonraker endpoint was identified in the source comparison | Incomplete: no packet trace and no complete proprietary client source |
| Camera streaming | Separate camera service/daemon provides streams; Moonraker's webcam component stores/exposes camera metadata | Moonraker manages webcam configuration, not video capture/streaming | High for upstream architecture; exact Creality camera service linkage remains to be mapped |
| Native device manager/app-server | OpenWrt init services `device_manager` and `app` | Independent services in startup topology | Their full API/IPC behavior is not established by this Moonraker source review |
| Motor protection and safety behavior | Native Klipper configuration/macros, MCU firmware, and hardware protections | Moonraker can forward commands but is not the implementation of the physical safety logic | High-level separation; exact proprietary controller implementation is opaque |

Moonraker's official overview describes it as a web server exposing APIs to applications and communicating with Klippy over a Unix-domain socket. The official [external API introduction](https://moonraker.readthedocs.io/en/latest/external_api/introduction/) describes HTTP/JSON-RPC and WebSocket methods/notifications. This matches the observed native `box` query without implying Creality-specific Moonraker code.

### CFS observation: cause assessment

Supervisor-supplied MR55.10D.1 reports that native power-cycle, touchscreen, CFS initialization, slot recognition, Creality Print and camera all passed 8/8; MR55.08D.4 confirms `box` exposure. Separately, earlier history reported missing CFS initialization after a prior Helper Script Moonraker installation and recovery after stock restoration. The archived source has no Moonraker CFS initializer, and Klipper starts before Moonraker, so a Moonraker-only replacement is not established as the cause. Changes to Klipper config/macros, service startup/timing, duplicate clients, or other installation changes remain possible. The old installation's synchronized file/service diff and boot logs were not recovered. Causation remains **unresolved**; the supplied later pass is retained as historical evidence, not used to erase the earlier observation.

## Fluidd and Mainsail compatibility matrix

Versions reviewed: native Fluidd **v1.30.0-f3e4ac3** ([official source commit](https://github.com/fluidd-core/fluidd/commit/f3e4ac3c5c795051af26c6d195b6fd768c1e8906), [release](https://github.com/fluidd-core/fluidd/releases/tag/v1.30.0)); official Fluidd **1.38.1** ([source tag](https://github.com/fluidd-core/fluidd/tree/v1.38.1), [release](https://github.com/fluidd-core/fluidd/releases/tag/v1.38.1)); official Mainsail **2.19.0** ([source tag](https://github.com/mainsail-crew/mainsail/tree/v2.19.0), [release](https://github.com/mainsail-crew/mainsail/releases/tag/v2.19.0)). Official release lists and tags were checked on 2026-12-01; no later stable tags were present. The tagged source shows frontend method requirements; historical K2-MR-020–033 records cover only the earlier specific staged/live UI checks described above.

The native Fluidd `.version` and `release_info.json` report base version **1.30.0**. The browser footer's full identifier is **v1.30.0-f3e4ac3**: the deployed JavaScript sets version `1.30.0`, hash `f3e4ac3`, then renders both values. The official upstream `v1.30.0` release commit is `f3e4ac3c5c795051af26c6d195b6fd768c1e8906`. TEST 01.03 compared the official release asset against the live package: all 153 files match by SHA-256, with zero missing, extra or differing files. Thus the installed Fluidd bundle is the unmodified official upstream build; no Creality-specific code patch or disable guard was found inside it. The owner separately reported physically seeing this exact footer.

Native integration resides outside the bundle. The printer's nginx serves `/usr/share/fluidd` on port 4408, proxies `/websocket` and API routes to native Moonraker on port 7125, and maps four `/webcam*` paths to local MJPEG backends. Preserve that Creality-owned routing and camera integration. The official v1.30.0 source contains call sites for generic printer objects, print lifecycle, G-code, files and database namespaces, plus optional update-manager, device-power, peripheral, Timelapse, job-queue, file metadata scan/zip, logs rollover, sensors, webcam, Spoolman and connection-identification APIs. Source call sites do not prove that native providers support them or that the UI hides them. No complete panel-by-panel rendered-state audit was performed. For Stock First, explicitly adapt the frontend to keep unsupported and unsafe controls unavailable; do not assume Creality disabled them in the stock bundle. Timelapse and machine/provider operations remain separate dependencies.

| Capability | Native interface and frontend requirement | Classification / effect |
|---|---|---|
| Printer object queries | Generic `printer.objects.list`, `printer.objects.query`, `printer.objects.subscribe` are supported by native Moonraker and upstream. The `box` object is supplied by Creality Klipper. | **Supported natively.** Both frontends can request generic objects. CFS meaning requires the separate row below. |
| WebSocket notifications | Native JSON-RPC/WebSocket transports and standard print/file/history notifications exist; no CFS-specific notification was found. Newer `authorization:user_logged_out`, websocket ID/identify and component notifications differ by version. | **Supported with frontend adaptation.** Use supported standard events and query state when an optional newer notification is absent. |
| G-code execution | `printer.gcode.script` is a standard API in native and upstream. | **Supported natively, with operation-specific safety controls.** A generic console is unrestricted G-code capability; do not enable it as a consequence of API parity. |
| Native macro execution | Frontends list native G-code commands and submit scripts; Moonraker forwards to Klipper. | **Supported with frontend adaptation.** Buttons must call verified Creality macros as-is. Do not introduce alternate movement, CFS or fan macros. |
| Homing and movement | Generic G-code and endstop APIs exist; current frontends also generate direct `G28`, `G1`, `QUAD_GANTRY_LEVEL` and related commands. | **Supported with frontend adaptation.** Keep native homing semantics; disable/remap generic jog/level buttons unless their exact commands are approved. MR54.01 is supervisor-supplied native homing evidence, not a frontend control test. |
| Temperature controls | Klipper heater/toolhead object status and G-code API are generic. | **Supported with frontend adaptation.** Preserve native temperature targets and safety macros; test each UI path before exposing write sliders. |
| Native fan controls | Frontends can bind sliders to exposed Klipper objects or send G-code; Creality `M106`/`M107` owns P0/P2, Qmode and minimum-speed handling. | **Unresolved.** The local fan-slider audit says a macro button is not proof that the slider calls `M106`; exact build object/command mapping and all speeds need targeted validation. Do not replace macros or expose direct pins. |
| CFS status | `box` state/capacity is a generic Klipper object; no standard Fluidd or Mainsail CFS model exists. | **Requires an independent extension or frontend adaptation.** Display only verified state, connected units and slot capacity; no loaded-filament inference, identifiers, initialization or motion. MR55.08D.4/.5 are supervisor-supplied historical findings. |
| Filament load/unload/cut/retract/feed/purge/switch | These behaviors belong to native CFS objects and Creality macros; UI G-code submission is generic. | **Supported with frontend adaptation; runtime acceptance unresolved.** Wire only to native macro names and retain interlocks. Supplied print passes do not individually prove every UI-triggered operation. |
| File listing, download, move, copy, delete, directory operations | Common file-manager APIs exist. Current clients also use `server.files.metascan`, `server.files.thumbnails`, `server.files.zip`, and other newer endpoints absent from the native literal route set. | **Supported with frontend adaptation.** Basic browsing/transfer has native routes; thumbnail, batch metadata and zip views may fail or need a read-only extension. Never grant broad paths. |
| G-code upload and metadata | Native upload and metadata processing exist; native file watcher synchronizes file-list notification with upload. Stock config disables object processing. | **Supported with frontend adaptation.** Upload succeeds but previews/metadata/object-exclusion behavior can differ. Preserve native watcher and metadata parsing; object processing is a separately owned, reviewed setting. |
| Print history | Native history API and DB component exist; current frontends use history list/job/totals and database namespace APIs. | **Supported natively for existing history APIs.** Newer fields and destructive reset/delete calls need compatibility and explicit safety review. |
| Print start, pause, resume, cancel | Native `printer.print.*` APIs exist. Native `KlippyAPI.start_print` waits for Klippy start, unlike v0.8's conditional wait. | **Supported natively at API level; full frontend equivalence unresolved.** Supervisor MR55.09A/.09B are native print acceptance, not proof every web control path was exercised. Preserve wait and Creality pause/resume behavior. |
| Emergency stop | `printer.emergency_stop` is a standard endpoint exposed by both frontend source trees. | **Supported natively at API level.** Keep the emergency action visible and direct; no new stop semantics are proposed. This analysis did not trigger it. |
| Configuration viewing | Common file/config listing APIs exist, subject to configured roots. | **Supported with frontend adaptation.** Restrict display to approved roots and preserve includes/ownership; stock integrity is not changed by viewing. |
| Configuration editing, SAVE_CONFIG and reload | Frontends expose edit/save/restart flows through file and Klipper APIs. | **Incompatible with Stock First as generic UI write access.** Do not expose protected Creality config/macros; any native calibration serialization requires its separate approved validator and workflow. |
| Database namespaces | Native generic database get/post/delete APIs and schema v1 are present. Fluidd/Mainsail keep UI state in namespaces. | **Supported with frontend adaptation.** Keep one native LMDB store; use explicit namespaces. v0.11 SQLite schema v2/backup/restore/compact is not a drop-in native database replacement. |
| Camera and webcam configuration | Moonraker webcam metadata/test APIs are distinct from the external camera stream. Native installation contains Fluidd 1.30.0 assets and Creality camera service/routes. | **Supported with frontend adaptation.** Mainsail 2.19 camera display was supervisor/user-observed in K2-MR-020–033; Fluidd 1.38.1 was not installed due `EXDEV`. Preserve camera script, nginx, go2rtc and injected blocks exactly. |
| Timelapse | Mainsail source calls `machine.timelapse.*`; the component is an independent `moonraker-timelapse` extension plus Klipper macros/FFmpeg/camera. | **Requires an independent extension.** UI visibility is not print-safety acceptance. Prior records identify `PAUSE_BASE`/`RESUME_BASE` behavior; no new Timelapse print was run. |
| Object exclusion | Klipper's `exclude_object` object/macros are native. G-code preprocessing requires compatible metadata/parser behavior. | **Supported with frontend adaptation plus the separately owned metadata processor.** Historical K2-MR-010–017 corrected a preprocessor's legacy command output; preserve native macros and test output before queue/start. |
| Job queues | Native queue component/API exists, but stock queueing is disabled by configuration; latest UIs call queue status and mutation methods. `/server/job_queue/jump` is absent from the native route set. | **Status supported; queue mutations incompatible until separately accepted.** Do not change stock queue defaults or auto-start behavior for frontend parity. |
| Machine and service information | `server.info`/Klipper status are available; machine provider is `none` in archived config and service/config validation is disabled. Upstream v0.11 has extra peripheral/service APIs. | **Read-only server status supported; machine service actions incompatible with the archived stock setup.** Show unavailable rather than fabricating service data or changing provider. |
| Authentication | Native config uses trusted local-network/CORS policy and does not force login. Current frontends use WebSocket/HTTP authentication flows. | **Supported with frontend adaptation.** Retain native trusted-network boundaries; do not broaden them to make a frontend connect. Exact current firmware frontend handshake remains source-level unless in prior recorded UI results. |
| Update management | Frontends call `machine.update.*`; native code/config/provider does not expose all v0.11 update methods, and the stock environment is OpenWrt/procd. | **Incompatible with Stock First.** Hide/lock Moonraker, Klipper, system, package and firmware update actions; do not proxy them into stock. |
| Analysis, sensors, peripherals and Spoolman | Current frontend source calls optional `server.analysis.*`, `server.sensors.*`, `machine.peripherals.*`, and `server.spoolman.*`; these are absent, later-added, external or optional components. | **Requires independent extension only for a specifically approved optional feature; otherwise show unavailable.** Never map Spoolman state onto Creality-native CFS recognition. |

Current Fluidd/Mainsail source includes optional calls that are not in native Moonraker. The known absent upstream method families include `/server/files/metascan`, `/server/files/thumbnails`, `/server/files/zip`, `/server/job_queue/jump`, `/server/logs/rollover`, `/server/sensors/*`, newer `/machine/peripherals/*`, `/server/analysis/*`, `/server/connection/identify`, newer database backup/restore/compact methods, `/server/spoolman/*`, and newer update-manager actions. These missing methods affect their associated pages/actions; they do **not** prove that basic status, CFS object query, native macro, or print APIs fail. Tagged frontends call several of these from optional pages, so compatibility requires disabling those controls or supplying reviewed extensions, not just observing a successful socket connection.

## Architecture alternatives

Memory/CPU/storage requirements for a second runtime were not measured. The upstream Python environment, dependencies, database, logs, service, port and Klippy connection are additional resource/security surfaces. The private archive shows a native Python 3.9 Moonraker environment; the desktop development Python results do not establish printer runtime compatibility.

| Alternative | Benefits | Gaps and dependencies | Security, resource and native-function risks | Assessment |
|---|---|---|---|---|
| **A. Native Moonraker with unmodified upstream frontends** | Keeps the native server, services, DB and configs; lowest deployment complexity. Most standard Klipper APIs are shared. | No native CFS UI semantics; missing newer API families yield unavailable controls; stock settings disable object processing, machine provider and queue behavior. Existing private camera integration depends on frontend build details. | Frontends expose unrestricted G-code, config, queue, service, camera, Timelapse and update actions; default UI affordances can outstrip stock policy. | Useful baseline only; not full compatibility. Pin exact frontend builds and hide unsupported/unsafe controls. |
| **B. Native Moonraker with adapted frontends** | Best alignment with the objective: retain one native Moonraker and adapt UI calls/controls to native APIs and macros. Can preserve Fluidd/Mainsail panels that fit the actual backend. | Requires maintaining pinned frontend source patches, a tested build pipeline, explicit API allowlists, native fan/motion mapping, CFS display, metadata and camera integrations. Upstream updates require re-audit. | No second Python runtime or Klippy client. Main risk is frontend private API drift and accidental exposure of unsafe actions. | **Recommended UI architecture**, paired with only the independent extensions in C below. No implementation authorized here. |
| **C. Native Moonraker with independent compatibility extensions** | Can fill safe, well-defined gaps without replacing native Moonraker or touching stock files. Reuses native Klippy connection and CFS object. | Proposed independently owned pieces: (1) read-only CFS status adapter for `box`; (2) frontend/API shim for safe file thumbnail/metascan/zip reads if needed; (3) owned G-code metadata/preprocessor adapter for verified `EXCLUDE_OBJECT_*`; (4) frontend camera adapter that consumes existing stream URLs; (5) native macro/control mapping in adapted UI. Each needs exact ownership, bounded paths, authentication and release-pinned tests. | Additional code, Python dependencies and API surface. Do not implement proxies for service, update, config-write, destructive database or power APIs. Never write into Moonraker's private DB or install a second Klippy client as an “extension.” | Appropriate only for individually reviewed safe gaps. It is not a permanently read-only whole UI: approved print controls can remain, but each must route to native behavior and pass acceptance. |
| **D. Independent upstream Moonraker with untouched Creality Klipper/macros/config** | Newer Moonraker may match current frontend API expectations and includes new optional components. It can still query generic Klipper objects when the native object/API exists. | Requires a compatible Python/dependency environment, separate config/data/LMDB-or-SQLite DB, listener/port, OpenWrt-compatible process/service management and explicit Klippy socket setup. Same-port concurrent launch conflicts; separate-port dual-client support and resource limits are not established. Reusing the stock DB/config would risk migration/path/security changes. | A second runtime adds memory/storage/CPU, exposed endpoints, auth/CORS, logs and recovery burden. A replacement changes actual runtime even if original files remain. The duplicate-process incident proves same-port competition occurred; it does not prove a distinct-port second Moonraker is impossible. | **Research only; not authorized to activate or replace.** Requires isolated non-printer compatibility testing and separate approval. |

### What would break with upstream Moonraker and completely untouched Creality Klipper?

The source evidence does **not** support saying that the native CFS `box` object or Creality macros inherently break. Generic upstream object queries/subscriptions and G-code APIs are present; the native CFS object is supplied by Klipper, and no Moonraker-specific CFS initializer was found. Supervisor-supplied MR55.08D.4/.5 and the historical native tests support that separation. A previous CFS power-on regression under an earlier Helper Script installation remains correlation; its exact config/service/timing cause is unresolved.

Specific known incompatibilities are narrower:

1. If a second Moonraker starts on the stock listener, it conflicts with the canonical listener. The local historical recovery report observed duplicate processes and address-in-use errors. A distinct listener was not tested.
2. With the archived native config unchanged, object preprocessing is disabled, the machine provider is `none`, and job queueing is disabled. Upstream alone does not change those facts or supply Creality's fan/CFS semantics.
3. If upstream v0.11 is used with current Fluidd/Mainsail, methods absent from native source become available, but provider/API behavior still does not match Creality's OpenWrt service layout. Conversely, when the frontend talks to native Moonraker, its unsupported newer endpoints remain unavailable.
4. Replacing the backend changes confirmed file-watcher, upload-notification, metadata/parser, symlink/path and print-start readiness behavior. The exact user-visible regression for each is not established by the code diff alone; those behaviors must be compared before accepting a replacement.
5. Reusing the native DB with a newer SQLite/schema-v2 Moonraker would cross a real format/schema boundary. Do not share or migrate it as part of this design.

Therefore, “what specifically breaks” is: same-port dual launch; optional frontend pages whose APIs are missing on the chosen backend; and stock-disabled service/queue/object-processing features remaining disabled. No evidence establishes that an otherwise isolated upstream Moonraker necessarily breaks native CFS initialization, standard Klipper macro execution or physical printing. Those latter outcomes remain unresolved without controlled, authorized tests.

## Targeted implementation and acceptance plan

No implementation or physical test is authorized by this report. Supervisor-supplied and local historical results are baselines; do not repeat MR54.01, MR55.09A/.09B, MR55.10C.1/.10D.1/.10D.2 or K2-MR-007–033 just to recreate evidence. Any later test requires its own scope and must target the specific new/changed behavior:

1. Offline: pin the exact Fluidd/Mainsail release source; enumerate every called API against the native source; build feature guards for unsupported methods; review generated assets, private camera hooks, object metadata and all command-producing controls. Use the Python AST comparison as a regression inventory, not as proof of semantics.
2. Offline: use synthetic Klipper/Moonraker fixtures to verify native macro mapping, safe file response adaptation, CFS redaction/unknown states, current DB namespace compatibility, auth fail-closed behavior, and no fabricated machine/service/update state. Validate no changes to native configs, macros, Moonraker files, data or service definitions.
3. If separately authorized for a printer, use read-only browser/API checks first: both dashboards connect to the one native Moonraker; listed objects/status update; unsupported methods are hidden and do not generate mutating calls; inspect native CFS summary and camera without exposing identifiers or credentials.
4. Physical follow-up is limited to controls changed or newly exposed by the UI: native fan slider commands at agreed safe settings, individual native filament operations only if the feature is in scope, and targeted camera/Timelapse behavior only if those integrations changed. Reuse existing print, homing, CFS, camera and stock-integrity acceptance records; repeat a completed physical test only when the change analysis documents why that exact test is affected.
5. Any future backend alternative D requires a separate isolated fixture (not the printer): distinct listener, data directory/database, logs, service manager and Klippy endpoint; prove one process at a time or explicitly test concurrency away from hardware, and never point a test at the stock DB/config. No production service replacement, second live Klippy client, or native-file change is included here.

## Remaining uncertainties

- The exact upstream fork commit is unknown because packaged source metadata is absent. v0.8.0 is a nearest sampled source ancestor, not a proven Git parent.
- The local recovery found focused K2-MR-007–017 and K2-MR-020–033 reports, but not a complete raw MR01–MR43 packet or accepted database migration result. Supervisor-supplied MR54/MR55 summaries are separately identified above; they are not independent reproductions.
- Some changed lines may be normal upstream changes rather than Creality-authored patches. No vendor fork history was available to attribute each line.
- The full proprietary touchscreen/app-server/device-manager/Creality Print/Cloud call graph was not available. No network trace was taken.
- The previous CFS initialization regression's cause remains unproven; prior config/macro/service changes from that installation were not provided for diff.
- Exact native installed dependency versions, memory headroom, CPU overhead, and free-storage budget have not been measured. Source-tree byte sizes do not estimate installed runtime cost.
- Compatibility of every Fluidd 1.38.1 or Mainsail 2.19.0 panel/action with native Moonraker has not been physically tested. Source/API gaps are identified; prior Mainsail observations do not equal full feature acceptance, and Fluidd 1.38.1 promotion was blocked by the merged-filesystem `EXDEV` result.
- Concurrent Moonraker support and shared Klipper socket behavior are not established as safe. No concurrent-client experiment was run.
- The opaque MCU/CFS firmware safety implementation was not inspected.

## References

- [Moonraker v0.8.0 source tag](https://github.com/Arksine/moonraker/tree/v0.8.0)
- [Moonraker v0.11.0 source tag](https://github.com/Arksine/moonraker/tree/v0.11.0)
- [Moonraker releases](https://github.com/Arksine/moonraker/releases)
- [Moonraker external API overview](https://moonraker.readthedocs.io/en/latest/external_api/introduction/)
- [Moonraker component model](https://moonraker.readthedocs.io/en/latest/components/)
- [Moonraker configuration reference](https://moonraker.readthedocs.io/en/latest/configuration/)
- [Moonraker webcams API](https://moonraker.readthedocs.io/en/latest/external_api/webcams/)
- [Moonraker job history API](https://moonraker.readthedocs.io/en/latest/external_api/history/)
- [Moonraker job queue API](https://moonraker.readthedocs.io/en/latest/external_api/job_queue/)
- [Moonraker update manager API](https://moonraker.readthedocs.io/en/latest/external_api/update_manager/)
- [Fluidd 1.38.1 release](https://github.com/fluidd-core/fluidd/releases/tag/v1.38.1)
- [Mainsail 2.19.0 release](https://github.com/mainsail-crew/mainsail/releases/tag/v2.19.0)
- [Moonraker Timelapse project](https://github.com/mainsail-crew/moonraker-timelapse)
