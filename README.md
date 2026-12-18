# Creality K2 Plus — Helper Script

## Development update — 18 December 2026

**Core 0.3.67-dev / Recovery v70 is installed on our K2 Plus test printer.** The controlled update preserved the approved stock reference and retained recovery bundles. Native Klipper/Moonraker readiness, Full Fluidd (1.38.1, port 4408), Full Mainsail (2.19.0, port 4409) and Camera Support (Option 05, go2rtc 1.9.15) passed scoped functional checks, including JPEG snapshots on both dashboard ports. Native Moonraker remains authoritative on port 7125. Earlier browser testing demonstrated simultaneous live video in both dashboards, and the owner confirmed native Creality Print camera access. Live playback was not repeated for the v70 update.

### Performance progress

| Operation | Measured on v70 | Mandatory maximum | Result |
|---|---:|---:|---|
| Standalone menu startup | 0.871 s | 1 s | PASS |
| Option 19 configuration backup | 7.843 s | 15 s | PASS |
| Core update (internal) | 69.962 s | 30 s | FAIL |

The complete update time was not retained due to a controller reporting error; the internal update alone exceeded the limit. The reporting defect has been corrected offline. The previous v63 menu startup was 3.061 s. The remaining mandatory limits are 0.2 s for submenu opening and return, 15 s for each ordinary feature install/activate/deactivate/update/repair/remove, 60 s for first installation and 5 s for health checks. Earlier feature lifecycle timings remain historical; these limits are not blanket acceptance claims. We continue to improve shared performance without bypassing integrity, authentication, ownership or recovery safeguards.

### Features and roadmap

| Option | Current development status |
|---|---|
| 03 Full Fluidd | Installed and functionally verified within the tested scope |
| 04 Full Mainsail | Installed and functionally verified within the tested scope |
| 05 Camera Support | Installed; earlier live-video evidence and current snapshot checks |
| 19 Configuration backup | Physically tested: private archive, verified hashes and permissions; no restoration performed |
| 27 Add-on update checker | Read-only implementation passes offline tests; target network compatibility pending |
| 12 Timelapse | Lifecycle and independent recovery developed offline in v71; native loader/configuration compatibility prevents activation. A separate passive approach is being evaluated. |
| 13 HelixScreen | Separate-desktop launch planner developed offline; on-printer integration remains locked to preserve the original screen and native AI functionality. |

Redundant options 06, 07, 08, 10 (KAMP), 18, 21, 22, 23 and 30 have been retired without renumbering the remaining menu options or removing native functionality. Our goal is meaningful additional functionality, not duplicated native features. Revert to Stock (31) and Complete Uninstall (32) remain essential.

The unreleased **Core 0.3.68-dev / Recovery v71** review candidate has not been installed. The latest development checkpoint passed **616 tests on each of Python 3.9.25 and 3.15.2** ([CI](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/50255384238)). Offline tests do not establish physical acceptance. [v70 acceptance report](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/blob/development/stock-first/docs/v70-physical-acceptance.md) · [Development checkpoint](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/commit/4037aabe08b6bd35c1e7025a976ca4e7719c0d53).

**OrcaSlicer:** the owner-confirmed working configuration on the project printer uses the **Creality Print host type** with the printer address and **Mainsail as Device UI on port 4409**. Broader compatibility remains pending.

**Public installation and executable releases remain disabled.** Legacy script support is discontinued. No release date is announced. Model-specific validation and the existing motion safety hold remain in place.

**STOCK FIRST. NATIVE FIRST. ADD-ONS SECOND. ALWAYS REVERSIBLE.**

### Stock First architecture

- Preserve original Creality firmware, Moonraker, Klipper, macros, configuration, calibration, CFS, motor protection, services, touchscreen behavior, and Creality Print communication.
- Keep independently owned features removable and recoverable. Never silently modify or restore native files.
- Current port requirements: Full Fluidd **4408**, Full Mainsail **4409**, native Creality Moonraker **7125**.
- When Full Fluidd is disabled or removed, native Fluidd must be restored on its original 4408 route; native Fluidd has no separate port allocation.
- Camera integration is a separate feature under Option 05.

These are architectural requirements, not a declaration of physical feature acceptance.

### History and links

The project retains earlier hardware-validation and maintenance records as dated evidence. Legacy menu numbers, ports 8088/8090, and instructions to edit native nginx, firmware, macros, or printer configuration are superseded and must not be used for deployment.

- [Current development Wiki](https://sw3defy.github.io/Creality-Helper-Script-Wiki-K2-Plus/)
- [Development branch](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/tree/development/stock-first)
- [Historical pull request #7](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/pull/7) — retained as historical review; not a release channel.

**STOCK FIRST. NATIVE FIRST. ADD-ONS SECOND. ALWAYS REVERSIBLE.**
