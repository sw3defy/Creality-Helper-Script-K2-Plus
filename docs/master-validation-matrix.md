# Maintenance master validation matrix

Independent acceptance remains withheld. A refusal test verifies that a blocked action leaves its fixtures intact. It provides no evidence for an implemented installer, updater or remover. See the [corrective review report](corrective-offline-validation.md) for provenance and pin audit results.

| Area | Evidence and current gate | Remaining dependency and next action |
| --- | --- | --- |
| Bootstrap | The old moving-branch whole-tree overlay is refused. Staged Option 1 validation remains available. | Complete a reviewed pinned allowlist deployment plan. Whole-tree mixed-version replacement and uninstall remain blocked. |
| 1 Moonraker | Implemented lifecycle exercised offline, including interruption and canonical procd checks. The exact new proposed archive passed Linux shell and import checks without normalization. The old generated archive failed due to CRLF. | Independently review the [new archive proposal](option1-offline-archive-candidate.md) and narrow deployment scope. Original deployment pin unchanged. |
| 2 Fluidd | All mutations blocked. Disposable Linux fixtures cover real cross-device refusal and a test-only index-last prototype, retained old assets, readable mode, interrupted publication and hash-checked rollback. | Same-mount lower-backed kernel overlay fixture unavailable under fixed isolation. Production recovery and hardware remain blocked. |
| 3 Mainsail | All mutations refuse before I/O. A test-only Linux transaction passes HTTP-failure rollback, ownership, no-clobber, recovery and evidence-retention cases. Existing dashboards and read-only status remain available. | Review integration, filesystem support, interprocess quiescence, actual HTTP health checks, power-loss behavior and unresolved journal handling before enabling a route. |
| 4 Camera Support | Existing integration and routing protected. Exact updater transplant covered offline. | Keep the production integration unchanged. Verify later frontend compatibility on approved hardware. |
| 5 Fans | Direct install/removal refuse. | Map sliders onto verified stock macros. Test wrong pins, CFS fan behavior and migration ownership. |
| 6 Useful Macros | Direct install/removal refuse. | Check full stock/user include graph and preserve macro namespace. |
| 7 Save Z-Offset | Direct install/removal refuse. | Check stock probe and persistence behavior before an approved calibration test. |
| 8 M600 | Direct install/removal refuse. | Verify stock PAUSE/RESUME and CFS interaction on firmware fixtures before hardware. |
| 9 KAMP | Direct install/removal refuse. | Require effective Moonraker and registered EXCLUDE_OBJECT commands, plus no adaptive macro ownership conflict. |
| 10 Improved Shapers | Direct install/removal refuse. | Verify stock command names, accelerometer capability and rollback. |
| 11 Timelapse | Direct install/removal refuse. Legacy path would add component/macros and restart services. | Verify ownership, park/restore motion, camera and CFS before any approved controlled comparison. |
| 12 HelixScreen | Direct install/removal refuse. Fixture checks mandatory reboot and longer first startup notice. | Verify stock touchscreen recovery and request separate reboot approval in hardware phase. |
| 13 Entware | Install/remove refuse, with shared `/opt` called out. | Verify trusted bootstrap and per-package ownership. |
| 14 OctoEverywhere | Unavailable routes return failure without registry access. | Design external service authentication and cleanup with fake endpoints. |
| 15 Mobileraker | Unavailable routes return failure without registry access. | Verify authenticated local Moonraker prerequisites and credential storage with fixtures. |
| 16 Git Backup | Unavailable routes return failure without registry access. | Define explicit path exclusions for credentials and private configs, then test against a disposable repository. |
| 18–22 backup/restore and service tools | Config backup, restore and standalone restart routes refuse. The old backup path deleted retained backups and lacked durable verification. | Design an archival workflow with explicit ownership, durable integrity and recovery. Service work needs separate approval. |
| 23–28 inspection tools | Log and registry views are informational. The update checker compares upstream metadata without mutation. The firmware inspector emits a read-only inventory. | Verify unavailable tool and output error handling in the menu fixtures. Keep secrets and private logs out of reports. |
| 29 Safe Update Manager | Menu remains disabled. Offline prototype accepts only a pinned fixture add-on, refuses core and pending journals, and rolls back after verification failure. | Production allowlist and exact ownership, service and recovery semantics require review. Native updater remains disabled. |

The current scope uses disposable fixtures only. No printer access or release approval is implied.

### Lifecycle completion criteria for refusal-only features

An installer or remover is implemented when it has a usable route, identifies installed and user-owned state independently from flags, validates exact prerequisites and supported firmware, preserves unrelated stock paths, journals changes and verified backups, and has passed success, repeat, interrupted and rollback cases. Domain-specific blockers in the table still apply. Refusal fixtures demonstrate containment. Prototype fixtures establish particular mechanisms in a disposable filesystem. A production rollout also requires independent review, exact-payload and environmental validation, and applicable hardware approval.

### Cross-feature fixture coverage

The mixed-installation scenario keeps Mainsail, Camera Support and a local registry record byte-for-byte while blocking Moonraker removal for KAMP and Timelapse in sequence. It also refuses removal when active Timelapse remains after the marker is gone. Disposable stock, camera and startup files are compared by the lifecycle harness. Removing dependencies in that scenario is simulated, since their production lifecycle actions remain blocked. Shell syntax and production Python 3.9 grammar are checked. The fixed runtime is Python 3.12, so firmware-specific imports and runtime behavior under the printer's Python remain unverified.

### Timelapse controlled comparison draft

An earlier print incident does not establish that Timelapse caused a clog. In a separately approved hardware phase, compare repeated, paired prints from the same G-code and material at controlled environmental and thermal settings. Keep camera streaming, CFS state, slicer settings and firmware fixed. Toggle only the reviewed Timelapse capture behavior between arms. Log park/restore events, extrusion interruptions and first observed under-extrusion or jam symptoms. Stop on abnormal motion, extruder behavior, thermal deviation or CFS fault. Review the G-code and macro event timelines before attributing any difference.
