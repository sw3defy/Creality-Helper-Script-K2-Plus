# K2 Plus Helper Script maintenance reference

**Unreleased maintenance candidate**

Code reference: [`db6d6b8`](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/tree/db6d6b84a9982c5da4a4e89dadeb34e683087827). Public installation remains suspended. Older installations can differ in both menu numbering and file contents. This page describes the candidate for review and does not authorize installation.

## Menu reference

| Option | Action in the candidate |
| --- | --- |
| 0 | Exit. In the Remove menu, return to the main menu. |
| 1 | Moonraker Extensions. Verify a corrected installation or enter the guarded activation workflow. Fresh activation and owned removal still require hardware validation. |
| 2 | Fluidd. Install, update, repair and restore refuse, including direct calls. Existing Fluidd is normally served on port 4408. |
| 3 | Update an existing Mainsail installation on port 4409 with the pinned v2.19.0 archive. Fresh installation, nginx repair and removal remain outside the supported path. |
| 4 | Existing Camera Support for Fluidd and Mainsail. Its implementation is preserved. Removal is blocked. |
| 5 | Fans Control Macros. Install and removal blocked. Use the original Creality fan behavior. |
| 6 | Useful Macros. Install and removal blocked pending stock and CFS compatibility. |
| 7 | Save Z-Offset Macros. Install and removal blocked pending probe and ownership validation. |
| 8 | M600 Filament Change. Install and removal blocked pending stock PAUSE and CFS validation. |
| 9 | KAMP. Install and removal blocked. Existing adaptive macros and object processing must be reviewed before changes. |
| 10 | Improved Shapers Calibrations. Install and removal blocked pending firmware command and ownership validation. |
| 11 | Moonraker Timelapse. Install and removal blocked. The earlier clogging incident does not establish causation. |
| 12 | HelixScreen. Install, update and removal blocked. Any future approved installation requires advance notice, separate reboot approval and a mandatory controlled reboot. First startup may take longer. |
| 13 | Entware. Bootstrap and automatic removal blocked. `/opt` can be shared with HelixScreen and unrelated software. |
| 14–16 | OctoEverywhere, Mobileraker Companion and Git Backup. Unavailable. |
| 17 | Open the Remove menu. Its feature numbers 1–13 match the main list. The guarded Moonraker removal checks ownership, registry and active dependencies. Other removal entries remain blocked. |
| 18–19 | Configuration backup and bulk restore. Both blocked while durable archival and recovery are reviewed. Keep existing backups. |
| 20–22 | Standalone restarts of Klipper, Moonraker and nginx. Blocked. |
| 23–24 | Read the last 50 lines of the Klipper or Moonraker log from `/mnt/UDISK/printer_data/logs`. A missing or unreadable log is reported. |
| 25 | Show installed feature markers. A marker alone cannot establish a version, active configuration or ownership. |
| 26 | Read-only add-on update audit. Compares available upstream release metadata and local evidence without installing updates. |
| 27 | Read-only Moonraker configuration and startup audit. |
| 28 | Read-only K2 Plus Firmware Inspector. Output goes to the terminal. Review it for sensitive information before sharing. |
| 29 | Separate Safe Update Manager. Blocked. The allowlist, pin and rollback prototype is for offline tests only. Leave native Moonraker Update Manager disabled. |

## Installation, updates and backups

The normal Helper Script path is `/mnt/UDISK/helper-script` and its launcher is `helper.sh`. The candidate's whole-tree bootstrap refuses to install. For offline review of a trusted staged tree, use `sh install-maintenance.sh --check-option1 TREE` from the candidate source. This checks shell syntax and the Option 1 Python import closure. A physical deployment requires a pinned and independently reviewed allowlist plus explicit owner approval. The [existing deployment proposal](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/blob/db6d6b84a9982c5da4a4e89dadeb34e683087827/docs/moonraker-option-1-final-safety-review.md) retains its original, separately identified implementation pin.

Option 1 is gated to board `CR0CN240110C10` and firmware `1.1.5.5` in the candidate. It requires writable, correctly mounted ext4 UDISK, sufficient space, canonical procd Moonraker startup, ready Klipper, and an idle printer with an empty queue. The stock entrypoint is `/etc/init.d/moonraker` with `/etc/rc.d/S56moonraker` pointing to it. Keep native Update Manager disabled. Adopted corrections remain user-owned. Owned removal preserves original and inverse backups and refuses when KAMP or Timelapse is registered or active.

Moonraker transaction backups and journals are under `/mnt/UDISK/helper-backups`. Preserve the original bytes, ownership, modes, manifest hashes and recovery records on persistent storage. Keep an independent copy of essential configuration and backup manifests. For a failed approved code deployment, restore only verified allowlisted files from the reviewed backup. When a journal, file identity, or fingerprint is ambiguous, preserve the evidence and stop. A failed service health check may allow read-only recovery classification, while live recovery still requires healthy idle services and applicable dependency checks.

The Mainsail updater uses the official `v2.19.0` release archive with SHA-256 `c4d9d96f89851c6ae0709c2f20725447f3fe8c57cf193869b0083441bd93378a`. It stages files, preserves recognized camera blocks byte for byte, checks the served page and camera endpoint, and retains the original directory at `/usr/share/mainsail.previous-helper` on success. An existing backup, ambiguous camera block, invalid UTF-8, tagged archive mismatch or failed service preflight blocks the update. Fluidd's ROM-backed overlay directory can refuse directory rename with EXDEV. The disposable test prototype has no menu route. The controlled prior Mainsail observation applies only to the tested environment.

Independent review withheld acceptance of the candidate. In particular, the Mainsail rollback after a failed post-publication health check needs additional safeguards against independent edits and failed restoration. Preserve the active directory and any retained backup if this occurs. [Technical review](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/pull/7#issuecomment-7249190236)

## Troubleshooting and compatibility

- **Unknown firmware or storage:** Preserve the current installation. Do not substitute a similar K2 model, bypass the firmware gate or stage backups on the system partition.
- **Missing object processing:** Review Option 27 and effective Moonraker settings. Keep the canonical startup and avoid adding recursive includes. Inspect whether the expected `EXCLUDE_OBJECT_DEFINE`, `EXCLUDE_OBJECT_START` and `EXCLUDE_OBJECT_END` commands are registered.
- **Camera issues:** Verify the existing route and stream separately from the web UI. Preserve the injected blocks, nginx configuration, go2rtc configuration and watchdog. Web UI byte preservation does not prove the browser's private frontend APIs remain compatible.
- **Legacy installations:** Keep the stock CFS cutter calibration, stock macros, fan commands, screen and boot services. An unknown marker or a file difference is a review issue. Avoid automatic stock macro renaming, bulk restoration, firmware changes, factory resets and hard resets.
- **Offline evidence:** At the code reference above, seven Docker suites passed with one explicit same-mount overlay skip. The fixtures do not establish physical printing, CFS, camera delivery on other firmware, reboot persistence or all power-loss scenarios. See the [validation matrix](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/blob/db6d6b84a9982c5da4a4e89dadeb34e683087827/docs/master-validation-matrix.md) and [hardware validation and rollback review](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/blob/db6d6b84a9982c5da4a4e89dadeb34e683087827/docs/master-release-readiness-review.md).
