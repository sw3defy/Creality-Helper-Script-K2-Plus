# Creality K2 Plus — Helper Script

## Development update — 13 December 2026

**Core performance acceptance and OrcaSlicer compatibility investigation.** On the project K2 Plus the installed development baseline is **core 0.3.54-dev / recovery v57**, with Full Fluidd 1.38.1 (4408), Full Mainsail 2.19.0 (4409), camera/go2rtc 1.9.15 and authoritative native Moonraker (7125). The accepted physical core update reached its ready interactive menu in **112.989 seconds** (PASS against 120-second maximum; 30-second preferred goal not yet met). Mandatory operation-scoped pre/post native stock checks consumed **53.906 seconds** combined and remain protected.

**Menu startup:** two standalone launches took **3.415 s** (above the 3-second maximum) and **2.603 s** (PASS); this variance is not yet explained by controlled cold/warm measurements. The installed menu correctly showed firmware build `PHYSICALLY VERIFIED` against the approved reference, printer `STANDBY`, CFS `1 CONNECTED` with capacity `4`, and stock integrity `NOT AUDITED`. The latter refers to the current **comprehensive** audit; successful operation-scoped checks are not equivalent.

**Source-only improvement (not yet installed):** a validated historical integrity-record line now includes past result, recorded scope, and UTC timestamp, without treating historical records as live safety guards. Older records with unknown scope remain labeled `UNKNOWN`. Source commit [56b6724](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/commit/56b672464299a45a3b97e4a63231d2402ed8f1f8) passed 498 tests under both supported CI Python jobs; final [handover commit 50aaea9](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/commit/50aaea9011e8ebd22bc7796848a7dc9e05e31f1d) passed [Actions run 49037477856](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/49037477856).

**OrcaSlicer upload 4409:** installed Orca build metadata `02.00.00.31` has a saved connection with `printer_agent_id=crealityprint`. Retained logs show Creality-specific requests returning HTTP 404 through the Moonraker-backed Mainsail route. Standard Moonraker file uploads through both 4408 and 4409 passed prior tests. The likely correction is to select Orca's built-in **Moonraker** agent for the Mainsail connection; this remains an **unverified client-side UI change and upload-only retest**. No Orca profile, printer or native service was changed. Do not start a print solely for this check.

**Camera:** simultaneous advancing video in both dashboards and working snapshots were previously verified; native Creality Print camera was separately confirmed by the owner. After the latest core-only update, both snapshot routes returned valid JPEGs but live video was not freshly watched.

**Boundaries:** Public installers/executable releases remain disabled; old installer support is discontinued. Home-Z safety hold and model-specific validation requirements remain. Broader release acceptance, startup consistency and Orca client upload acceptance are pending. No release date is announced.

**STOCK FIRST. NATIVE FIRST. ADD-ONS SECOND. ALWAYS REVERSIBLE.**

## Earlier development update — 12 December 2026

**Major milestone: both full dashboards and native Creality Print now have working camera feeds.**

On the project K2 Plus (firmware 1.1.8.0), the owner has opened the installed 0.3.49-dev menu. Options 03 Full Fluidd (4408), 04 Full Mainsail (4409), and 05 Camera Support are installed. Native Moonraker remains authoritative on 7125. Headless browser checks demonstrated advancing live video in both dashboards simultaneously and working snapshot endpoints. The owner separately confirmed native Creality Print and its camera feed still work. Mainsail's default mobile layout hides the camera widget; desktop dashboard video was verified.

[Camera evidence commit](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/commit/790a218adc4cef3d8aaffab64389b3a55f774ec4) and [CI run](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/48925363942) (reported passing both Python jobs).

**Work in progress:** menu opening took approximately seven seconds by owner observation (internal metadata 1.243 s, rendering 0.018 s). The reported core update of 166.432 s exceeded the 120 s limit; Mainsail update of 101.537 s exceeded the 60 s limit. Existing preferred targets remain unchanged. Restore missing printer state, CFS presence/capacity, firmware build validation and stock integrity metadata without weakening checks or slowing startup unnecessarily. Remaining optional features and OrcaSlicer compatibility require separate validation.

Camera functionality is accepted for the tested configuration, not fleet-wide release acceptance. Public installation and executable releases remain disabled; legacy support is discontinued. Home-Z safety hold remains in place. No release date is announced.

**STOCK FIRST. NATIVE FIRST. ADD-ONS SECOND. ALWAYS REVERSIBLE.**

### Architecture

Full Fluidd 4408, Full Mainsail 4409, native Moonraker 7125. Native Fluidd must be restored on its original route when Full Fluidd is removed. Camera support is independently owned Option 05. Native firmware, macros, services, CFS and recovery protections retain priority.

### History and links

The project retains earlier hardware-validation and maintenance records as dated evidence. Legacy menu numbers, ports 8088/8090, and instructions to edit native nginx, firmware, macros, or printer configuration are superseded and must not be used for deployment.

- [Current development Wiki](https://sw3defy.github.io/Creality-Helper-Script-Wiki-K2-Plus/)
- [Development branch](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/tree/development/stock-first)
- [Historical pull request #7](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/pull/7) — retained as historical review; not a release channel.

**STOCK FIRST. NATIVE FIRST. ADD-ONS SECOND. ALWAYS REVERSIBLE.**
