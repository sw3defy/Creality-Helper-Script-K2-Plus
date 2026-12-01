# Architecture decisions

Updated 2026-12-01. These decisions implement the permanent Stock First policy.

| Decision | Basis | Consequence |
|---|---|---|
| Keep the single native Creality Moonraker process and canonical service/configuration. | Historical duplicate-process incident; native source/service review. | Do not replace Moonraker, run a second server, alter native service scripts or redirect startup. |
| Preserve Creality Klipper, macros, configuration, CFS and print sequence. | Historical native homing, CFS, single/multicolour print and power-cycle reports; project permanent rules. | Use only generic read/query and verified native behavior; no generic movement, homing, fan, calibration or filament macros. |
| Keep unsupported/unsafe UI actions unavailable. | Native source/API comparison and stock settings. | Do not proxy service, firmware/system update, machine configuration, destructive DB or queue mutation endpoints. |
| Keep core install and optional features separate. | Current Stock First transaction/ownership model. | Add-on files need exact ownership, deterministic dependency checks, integrity validation and verified rollback; unvalidated menu entries remain locked. |
| Build an isolated, independently owned candidate from pinned upstream Moonraker v0.11.0 for compatibility research. | Revised TEST 01.02 owner direction; existing v0.8/native-v0.11 semantic comparison is the baseline. | Candidate stays offline and must not replace, run beside, or connect to native Moonraker. Track vendor changes as required Creality, upstream, normal development, platform adaptation, obsolete, or unresolved. |
| Preserve and compare Creality-specific behavior explicitly before calling a candidate compatible. | Native source/service review, historical reports, and unresolved Creality Print discovery evidence. | Do not remove/replace behavior merely because upstream has an equivalent; do not claim Creality Print or other native client compatibility until its call paths are evidenced. |
| Keep candidate runtime, dependencies, configuration, database, logs, and ownership separate from native Creality paths. | Stock First integrity/ownership rules and upstream schema incompatibility (native LMDB/schema 1 versus upstream SQLite/schema 2). | No shared database, config, sockets, service registration, or package ownership. Candidate patch series and operation/dependency manifest are review artifacts only. |
| Treat frontend builds as compatibility clients, not authorization to expose unsafe APIs. | Official Fluidd/Mainsail method use and the project's native-function preservation requirements. | Prioritize safe read/status, file, upload, metadata, readiness, camera, and lifecycle compatibility; unsupported machine, firmware-update, configuration-write, or destructive controls remain unavailable. |
| The earlier standalone Moonraker Agent implementation strategy is superseded. | Revised TEST 01.02 strategy selected before implementation acceptance; the transient adapter was removed during controlled cleanup. | Preserve source comparisons and reusable tests; do not continue frontend-specific agent adapters in this assignment. |

These decisions do not constitute printer acceptance or authorize deployment.
