# Remaining physical acceptance — 0.3.107-dev

The [v106 register](v106-physical-acceptance.md) remains the physical baseline.
Its 11 scoped passes are reused. The prior uninstall and fresh installation are
complete and must not be repeated. The owner reported successful prints after
the earlier homing incident. Home-Z remains held. No calibration or CFS motion
was performed in this assignment.

## Corrections and evidence

- Option 06 uses Klipper's native macro response action instead of the missing
  `RESPOND` command. The preparation and prompt are separate macros so the
  confirmation token is created before it is read. Native registration, reload
  and motion each require their own applicable approval.
- Option 07 checks the installed Klipper's read-only command help and object
  list. The reviewed native `gcode` object has no `commands` status field.
  Help is not a complete list of undocumented commands. Exact configuration
  conflicts and native source identities are checked separately.
- Option 15 initializes its Git checkout from the pinned, matching historical
  fallback before advancing to the published restore release. The fallback lacks
  `respond_only`. Review is read-only and native restoration remains separately
  approved. No backup or native configuration was restored here.
- Seventeen focused Linux checks passed on synthetic fixtures. These establish
  source behavior only. The physical checks below remain pending. Recovery v99
  is retained. Each native registration also retains its exact independent
  feature recovery source. If the selected checkout is unavailable, remove the
  exact registration through that retained entry point before using the older
  stock checker, which cannot interpret the newer calibration block. A native
  reload remains separately authorized.

## Acceptance register

| Option | Current evidence and remaining work |
|---|---|
| 01 Stock Reference & Recovery | PASS, scoped v106 evidence reused. |
| 02 Stock Moonraker | PASS, original stock assessment; no restoration. |
| 03 Full Fluidd | PASS, managed installation and listener. |
| 04 Full Mainsail | PASS, managed installation and listener. |
| 05 Camera Support | PENDING OWNER ACTION, exact nginx and webcam changes. Verify streams and snapshots after approval. |
| 06 A Better Input Calibration | PENDING OWNER ACTION, corrected offline. Exact native registration and reload need approval. Motion remains held. |
| 07 Advanced Klipper Macros | PENDING OWNER ACTION, command discovery corrected offline. Exact native registration and reload need approval. |
| 08 Timelapse | PENDING PHYSICAL ACCEPTANCE, requires Camera Support. Recording and export await a normal authorized print. |
| 09 HelixScreen | PENDING PHYSICAL ACCEPTANCE, independent desktop only. Native touchscreen and AI integration remain unverified. |
| 10 Entware | PASS, private dependencies verified. |
| 11 OctoEverywhere | PENDING OWNER ACTION, cloud pairing and credentials. |
| 12 Mobileraker | PENDING OWNER ACTION, pairing and notifications. |
| 13 GitHub Configuration Backup | PENDING OWNER ACTION, private repository and credentials. No upload authorized here. |
| 14 Configuration Backup | PASS, one private archive verified. |
| 15 Selective Configuration Restore | Scoped PASS for private backup selection and comparison on 1.1.1. Native application remains pending exact approval. |
| 16 Klipper Log | PASS, bounded read-only log. |
| 17 Moonraker Log | PASS, bounded read-only log. |
| 18 Installed Features | PASS, registry display. |
| 19 Check Add-on Updates | PASS, scoped Git release resolution. |
| 20 Audit Moonraker Configuration | PASS, read-only topology. |
| 21 Firmware Inspector | PASS, observed native identity. |
| 22 Stock Mode | PENDING PHYSICAL ACCEPTANCE, reliable CFS inactivity evidence required. |
| 23 Complete Uninstall | PENDING PHYSICAL ACCEPTANCE for the final version. Prior-version removal passed and is not repeated. |

The prior register contains measured times and the limits of each scoped pass.
This review did not repeat installations, hardware actions, cloud pairing or a
comprehensive audit. Public installation remains disabled.

## Guarded update and restore review

The direct Git transaction selected 0.3.107-dev / v99 and reached the menu in
19.922 seconds. This excludes the earlier failed release-list request, which
timed out before any transaction. Live native pre- and post-checks passed.
The independently selected config-restore 1.1.0 initialized from the matching
fallback and fast-forwarded successfully. Its first private comparison stopped
before publication because the native configuration has no `[respond]` section.
No native configuration was written.

The 1.1.1 feature correction treats an absent section as the native default for
comparison. It refuses to add a section or set a value where none exists. The
focused synthetic check passed. The guarded feature update and one private
comparison then succeeded. No native restore was applied.

Input Shapers 2.2.0 and Advanced Macros 1.1.0 were independently selected in
10.058 s and 10.100 s. Registration and native reload remain subject to exact
approval. No motion or calibration was initiated. A final scoped check reported
Klipper ready, Moonraker connected, and no direct, refresh or restore transaction.
