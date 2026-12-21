# Finalized interface — offline review

The current Option 06 source adds a reversible coordinator and scoped saving.
See the [calibration design](input-calibration-design.md) and
[current preview](calibration-interface-preview.html). The older review below
describes the preceding source.

The current [calibration and menu preview](calibration-interface-preview.html)
supersedes the historical preview below. Core 0.3.101-dev / Recovery v96 is
source-only. Option 06 is blocked pending a safe native save path; see the
[functional review](final-functional-review.md) and
[calibration design](input-calibration-design.md) and
[installed-source findings](installed-input-calibration-review.md).

The [historical colored terminal renderings](interface-preview.html) show the previous menu,
every feature submenu, state variants, confirmations and result examples.
Values in the preview are illustrative. No printer was contacted.

The preceding source-only candidate was Core 0.3.100-dev with Recovery v96 unchanged.
The previous v1.0.0 draft was built from the older v99 interface and is
superseded for this review. Public installation remains disabled. No replacement
public asset has been built or deployed.

## Visible menu and dispatch

The left column is the user-facing number. The retained internal ID continues
to identify existing registry entries, feature checkouts and recovery records.

| Menu | Feature | Internal ID | Existing handler |
| --- | --- | --- | --- |
| 01 | Stock Reference & Recovery Library | 01 | `_reference_library` |
| 02 | Install / Restore Stock Moonraker | 02 | `_stock_moonraker` |
| 03 | Install / Update Full Fluidd | 03 | `_fluidd_action` |
| 04 | Install / Update Full Mainsail | 04 | `_mainsail_action` |
| 05 | Camera Support | 05 | `_camera_action` |
| 06 | A Better Input Calibration | 11 | `_calibration_menu_action` |
| 07 | Timelapse | 12 | `_timelapse_action` |
| 08 | HelixScreen | 13 | `_helixscreen_plan` |
| 09 | Entware Package Manager | 14 | `_entware_action` |
| 10 | OctoEverywhere | 15 | `_companion_action (octoeverywhere)` |
| 11 | Mobileraker Companion | 16 | `_companion_action (mobileraker)` |
| 12 | GitHub Configuration Backup | 17 | `_github_action` |
| 13 | Backup Klipper Configuration | 19 | `_config_backup_action` |
| 14 | Prepare Selective Configuration Restore | 20 | `_config_restore_review_action` |
| 15 | View Klipper log | 24 | `_tail (Klipper)` |
| 16 | View Moonraker log | 25 | `_tail (Moonraker)` |
| 17 | Show Installed Features | 26 | `_show_features` |
| 18 | Check Add-on Updates | 27 | `_modular_action / _direct_action` |
| 19 | Audit Moonraker configuration | 28 | `_moonraker_audit` |
| 20 | K2 Plus Firmware Inspector | 29 | `_firmware_summary` |
| 21 | Disable All Add-ons (Stock Mode) | 31 | `RecoveryManager.revert_to_stock` |
| 22 | Uninstall Helper Script and Restore Stock | 32 | `_uninstall_direct` |

Exit is 0 and R refreshes display-only observations. Installed and disabled
states come from the secured ownership record. An installed label does not
claim a live service health check. Unknown information stays unknown. The
existing operation guards still verify live safety and ownership before changes.

## Confirmation and results

The shared prompt is `Do you want to proceed: yes (y) / no (n)?`. Y/yes accepts, N/no
and empty input cancel, invalid input is requested again, and EOF or Ctrl+C
cancels. Confirmation flushes terminal type-ahead. Feature lifecycle operations
describe their scope before their guarded work begins. Camera operations also
identify the reversible native nginx route and Moonraker webcam record.
Native configuration restoration remains locked unless separately approved.

Success and failure labels follow verified outcomes. A cancellation does not
claim that earlier, separately approved work was undone. Interactive result
screens wait for a fresh Enter where the menu remains available.

## Release boundary

Review the source and preview before approving a replacement release asset.
Physical installation, feature cycles, native restoration, external account
pairing, private uploads and hardware operations remain outside this assignment.
