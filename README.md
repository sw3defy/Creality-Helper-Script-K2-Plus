# Creality K2 Plus — Helper Script

## Development status — 11 December 2026

**Public installation and executable releases are disabled.** Do not run legacy installer commands or treat current development work as a production release. Existing installations are not automatically changed.

### Stock First architecture

- Preserve original Creality firmware, Moonraker, Klipper, macros, configuration, calibration, CFS, motor protection, services, touchscreen behavior, and Creality Print communication.
- Keep independently owned features removable and recoverable. Never silently modify or restore native files.
- Current port requirements: Full Fluidd **4408**, Full Mainsail **4409**, native Creality Moonraker **7125**.
- When Full Fluidd is disabled or removed, native Fluidd must be restored on its original 4408 route; native Fluidd has no separate port allocation.
- Camera integration is a separate feature under Option 05.

These are architectural requirements, not a declaration of physical feature acceptance.

### Current development evidence

**Development update — 11 December 2026**

Full Fluidd (4408) and Full Mainsail (4409) have demonstrated concurrent operation with Creality Print during extended printing. Broader acceptance remains pending.

The owner reports that core 0.3.31-dev / recovery v33 is installed, Mainsail live camera preview works after repair, and native Creality camera access remains functional. Fluidd camera preview and automatic dashboard integration are not accepted. The core update took approximately 22 minutes and camera repair approximately 45 minutes after confirmation; these timings are unacceptable.

**Development priority: complete core architecture redesign.** Physical installations, updates and repairs are suspended until performance is corrected and the owner authorizes validation. The new shared transaction engine must use scoped verification, feature-specific staging, reusable recovery assets, real progress reporting and targeted tests without compromising native behavior or independent recovery.

Performance targets (preferred / maximum, excluding external download and user input time): startup 1/3 seconds; submenu and return 0.2/1 seconds; install/update/repair 15/60 seconds; core update 30/120 seconds; first installation including stock reference 60/120 seconds. These are requirements, not achieved benchmarks. Physical acceptance remains pending.

Camera dashboard integration, OrcaSlicer upload compatibility and remaining menu options follow the redesign. Home-Z remains unresolved and motion testing suspended. Legacy support is discontinued; public installation and executable releases remain disabled. No release date is announced. Thank you for your patience and contributions.

### History and links

The project retains earlier hardware-validation and maintenance records as dated evidence. Legacy menu numbers, ports 8088/8090, and instructions to edit native nginx, firmware, macros, or printer configuration are superseded and must not be used for deployment.

- [Current development Wiki](https://sw3defy.github.io/Creality-Helper-Script-Wiki-K2-Plus/)
- [Development branch](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/tree/development/stock-first)
- [Historical pull request #7](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/pull/7) — retained as historical review; not a release channel.

**STOCK FIRST. NATIVE FIRST. ADD-ONS SECOND. ALWAYS REVERSIBLE.**
