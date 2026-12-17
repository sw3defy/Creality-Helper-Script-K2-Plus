# Creality K2 Plus — Helper Script

## Development update — 17 December 2026

**Core 0.3.60-dev / Recovery v63 is installed on our K2 Plus test printer.** Full Fluidd (1.38.1, port 4408), Full Mainsail (2.19.0, port 4409) and Camera Support (Option 05, go2rtc 1.9.15) are all active. Native Moonraker remains authoritative on port 7125. The latest controlled acceptance verified the approved installed component digest, preserved recovery v61–v63 and the stock reference, native readiness, dashboard connectivity, working JPEG snapshots on both frontend ports and no pending transaction. Earlier browser testing demonstrated simultaneous live video in both dashboards; the owner also confirmed the native Creality Print camera. Live playback was not re-tested during v63 acceptance.

### Faster installation and maintenance

The development priority is now **reducing the duration of every installation, update and feature lifecycle operation**, not merely passing the previous generous limits. The former preferred times are becoming mandatory maximums.

| Operation | Latest measured time | New maximum |
|---|---:|---:|
| Main menu startup | 3.061 s | 1 s |
| Core update through ready menu | 121.530 s | 30 s |
| Camera disable | 44.641 s | 15 s |
| Camera activation | 58.415 s | 15 s |
| Fluidd disable / activate (v61) | 19.060 / 50.518 s | 15 s each |
| Mainsail disable / activate (v61) | 10.604 / 33.577 s | 15 s each |

Core timing excludes initial package transfer (0.782 s) and the earlier pre-transfer gate; the internal updater took 108.363 s. Camera activation improved from 96.479 s on v62 to 58.415 s on v63. The new requirements also cover first core installation (60 s), submenu opening and return to menu (0.2 s each), and all ordinary feature install, activate, deactivate, update, repair and removal actions (15 s each). These are **development acceptance requirements, not achieved performance claims**. External downloads/transfers and user confirmation delays should be reported separately; local preparation, verification, installation and returning to a usable prompt must be measured. Integrity, ownership, native behavior, rollback and health checks must not be bypassed for speed.

The latest source candidate passed **529 automated tests on each of Python 3.9.25 and 3.15.2** ([CI](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/49917695290)); [physical acceptance record](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/commit/2313428c36a48f2a2e4b79d3aa40084ea8bef16f). Performance acceptance remains open. Next: optimize the shared installation and verification paths before moving on to Option 06.

**OrcaSlicer:** the owner confirmed the working configuration on the project printer uses the **Creality Print host type** with the printer address and **Mainsail as the Device UI on port 4409**. This supersedes the earlier unverified suggestion to switch the native upload host to Moonraker. Broader compatibility testing is still pending.

**Public installation and executable releases remain disabled.** Legacy script support is discontinued; there is no release date. The existing Home-Z safety hold and model-specific validation requirements remain in place.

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
