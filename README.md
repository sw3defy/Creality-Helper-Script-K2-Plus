# Creality K2 Plus — Helper Script

## Development status — 3 December 2026

**Public installation and executable releases are disabled.** Do not run legacy installer commands or treat current development work as a production release. Existing installations are not automatically changed.

### Stock First architecture

- Preserve original Creality firmware, Moonraker, Klipper, macros, configuration, calibration, CFS, motor protection, services, touchscreen behavior, and Creality Print communication.
- Keep independently owned features removable and recoverable. Never silently modify or restore native files.
- Current port requirements: Full Fluidd **4408**, Full Mainsail **4409**, native Creality Moonraker **7125**.
- When Full Fluidd is disabled or removed, native Fluidd must be restored on its original 4408 route; native Fluidd has no separate port allocation.
- Camera integration is a separate feature under Option 05.

These are architectural requirements, not a declaration of physical feature acceptance.

### Current development evidence

The next development core package is `0.3.8-dev`; it fixes the Option 04 Mainsail menu dispatch so it reaches the existing independently owned Mainsail v2.19.0 lifecycle on port 4409. This code has not been installed on the printer. GitHub Actions run [47186300940](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/47186300940) passed all 293 tests on Python 3.9.25 and 3.15.2 with Node.js and no skips. Earlier focused Fluidd route/lifecycle evidence remains 154/154. These offline checks do not establish compatibility with the printer's nginx worker, OpenWrt filesystem/overlay, procd, native runtime behavior, or physical startup.

Historical physical tests of the printer, Full Fluidd, camera, CFS and recovery remain historical evidence; they do not accept the current frontend route implementation. An unresolved Home-Z motion incident has suspended physical motion testing. Mainsail target preflight/install is pending explicit owner approval; Full Fluidd target acceptance, native behavioral parity, and Camera Option 05 acceptance remain pending or blocked.

### History and links

The project retains earlier hardware-validation and maintenance records as dated evidence. Legacy menu numbers, ports 8088/8090, and instructions to edit native nginx, firmware, macros, or printer configuration are superseded and must not be used for deployment.

- [Current development Wiki](https://sw3defy.github.io/Creality-Helper-Script-Wiki-K2-Plus/)
- [Development branch](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/tree/development/stock-first)
- [Historical pull request #7](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/pull/7) — retained as historical review; not a release channel.

**STOCK FIRST. NATIVE FIRST. ADD-ONS SECOND. ALWAYS REVERSIBLE.**
