# Creality K2 Plus — Helper Script

## Development status — 8 December 2026

**Public installation and executable releases are disabled.** Do not run legacy installer commands or treat current development work as a production release. Existing installations are not automatically changed.

### Stock First architecture

- Preserve original Creality firmware, Moonraker, Klipper, macros, configuration, calibration, CFS, motor protection, services, touchscreen behavior, and Creality Print communication.
- Keep independently owned features removable and recoverable. Never silently modify or restore native files.
- Current port requirements: Full Fluidd **4408**, Full Mainsail **4409**, native Creality Moonraker **7125**.
- When Full Fluidd is disabled or removed, native Fluidd must be restored on its original 4408 route; native Fluidd has no separate port allocation.
- Camera integration is a separate feature under Option 05.

These are architectural requirements, not a declaration of physical feature acceptance.

### Current development evidence

**Development update — 8 December 2026**

Full Fluidd (4408) and Full Mainsail (4409) have demonstrated concurrent operation with Creality Print during an extended native print, as reported on 6 December. Broader acceptance remains pending.

Option 05 camera source integration is complete: the candidate core 0.3.22-dev / independent recovery v24 retains the proven Creality go2rtc source, restricts camera access, supports existing trusted clients without mandatory user accounts, and integrates reversible nginx routing on 4408 and 4409. Native Moonraker source, configuration and trust policy remain unchanged in the proposed correction. [CI run 48143001613](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/48143001613) passed 385 tests on each of Python 3.9.25 and 3.15.2; the [published checkpoint](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/commit/008b9e87fe9710b172c4f31a966dc15e4d6afd33) also passed CI.

Physical acceptance is still pending. The next step is read-only target nginx inspection and exact route-diff review before deployment approval. Live video, snapshots, reconnect, simultaneous viewing, resource use and Fluidd camera profile persistence remain unverified. The OrcaSlicer upload HTTP 404 on Mainsail 4409 is queued for correction after camera acceptance; Fluidd upload remains unverified. Option 06 has not started. The Home-Z incident cause remains unresolved; physical motion testing remains suspended.

Legacy support is discontinued. Public installation and executable releases remain disabled; no release date is announced. Thank you for your patience and contributions.

### History and links

The project retains earlier hardware-validation and maintenance records as dated evidence. Legacy menu numbers, ports 8088/8090, and instructions to edit native nginx, firmware, macros, or printer configuration are superseded and must not be used for deployment.

- [Current development Wiki](https://sw3defy.github.io/Creality-Helper-Script-Wiki-K2-Plus/)
- [Development branch](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/tree/development/stock-first)
- [Historical pull request #7](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/pull/7) — retained as historical review; not a release channel.

**STOCK FIRST. NATIVE FIRST. ADD-ONS SECOND. ALWAYS REVERSIBLE.**
