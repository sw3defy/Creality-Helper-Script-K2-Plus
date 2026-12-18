# Core 0.3.75-dev / recovery v78 — functional completion review

The installed baseline remains Core 0.3.73-dev / recovery v76. The v77
candidate was never installed. This consolidated candidate is offline only.
No printer access, native modifications, hardware actions, account creation,
external printer exposure or public installer release were authorized.

## Consolidated candidate identity

- Source `eba98185edf03f403cdf5af200196d746272139e`
- Archive `core-0.3.75-dev-eba98185edf03f403cdf5af200196d746272139e.zip`
- Size 289,842 bytes
- SHA-256 `bc424a18e4195273ea59f5943d1cb030fbf439b697dc2a5f0f0a027bdeb6144f`
- Component digest `0ed4f3d6bb344a0f4ff85544ddf9c41064112468aa902f41a45749c353f3346e`
- Archive CRC, LF source, shell/Python syntax, component digest and all 25
  recovery-support entries passed the offline package check.
- [CI 50317475544](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/50317475544)
  passed 656 tests on each supported Python version. No physical deployment
  or performance acceptance is implied.

## Option 20

The private review now includes a bounded text diff per selected file, or
hash/size summaries for binary and large files. The original Option 19 archive
and live files remain unchanged during review. A separately approved exact
build/path/current-hash/requested-hash pair is required for application. The
production allowlist is empty. Motion, CFS, safety, calibration and printer
configuration targets remain excluded. No native target has been approved.

The transaction writes a durable private rollback journal before publishing
files individually. It checks the current bytes and metadata, preserves
ownership, permissions and modification time, and verifies all selected files
before completing. An interruption can be resumed from the independently
verified recovery bundle. Recovery restores only an exact prior or requested
state and stops on a third state. Other operations are blocked while the
journal is pending. A safe native activity check is required for application
and rollback; the currently inspected CFS interface does not establish a
verified idle predicate. Native application therefore remains blocked. No
service restart or configuration reload is performed. Multi-file publication
is not atomic as a group. Preserve the journal and review if recovery is blocked.

Application and independent rollback also recheck the live ROM build fingerprint,
native firmware version and supported device identity against the approved build.
A changed or unverifiable build blocks mutation and preserves a pending journal.
The v78 recovery bundle includes the backup, restore and build-verification support. Retained
v77 and earlier bundles keep their original exact inventories. Synthetic
Linux tests exercise approval, protected targets, interrupted publication and
rollback, unrelated changes, and v77 migration. No live restore was tested.

## Menu review

| Options | Evidence and state |
|---|---|
| 01 | Stock reference and recovery library available from prior accepted scope. |
| 02 | Native Moonraker assessment is read-only. Restoration remains gated. |
| 03–05 | Fluidd, Mainsail and camera were physically checked within the v76 scope. No new cycles. |
| 06–08 | Previously owner-approved retirements. |
| 09 | Native pause and CFS workflows exist. A manual M600 workflow would require separately verified heating, motion and CFS behavior. Remains locked. Retirement may be considered only with owner consent. |
| 10 | Previously owner-approved retirement. Native meshing and purge remain unchanged. |
| 11 | Native SHAPER_CALIBRATE exists. Additional belt and graph workflows lack verified hardware prerequisites. Remains locked. Any retirement requires owner consent. |
| 12 | Standalone capture and rendering default on for new settings. Saved settings are retained. Both panels and settings passed the v76 scope. Real recording, export, playback and resource use await a normal authorized print. |
| 13 | HelixScreen remains planned and locked. Its upstream K2 guide reports stock screen, camera and AI changes. Separate desktop planning remains available. |
| 14 | Entware remains locked. No retained feature currently justifies installing a system package manager. Upstream generic installation creates /opt and describes startup integration. Architecture, storage and isolation would require a specific dependency case. |
| 15 | OctoEverywhere offers remote access, notifications and AI monitoring through a Moonraker companion. Upstream's Creality installer lists Python, pip and Pillow and includes package installation. Native K2 compatibility, account authorization, outbound access, credential handling, resource use and independent recovery remain unverified. Keep locked. |
| 16 | Mobileraker Companion provides mobile notifications by listening to Moonraker events. Upstream documents Python, root installation and Debian/K1 testing, with manual service setup on other systems. K2 service/dependency compatibility, notification credentials, outbound access and resource use remain unverified. Keep locked. |
| 17 | Private local Git bundles are implemented offline. No trusted target Git dependency has been established. No remote or upload is configured. |
| 18 | Previously owner-approved retirement. |
| 19 | Private current-configuration backup passed the recorded v70 physical check. Existing archives remain user data. |
| 20 | Private comparison and exact-policy transaction implemented offline. Native apply remains blocked as described above. |
| 21–23 | Previously owner-approved retirements. |
| 24–25 | Existing bounded, redacted local log viewers remain read-only. |
| 26 | Displays recorded owned-feature state. Live health is a separate check. |
| 27 | Opt-in read-only public release comparison for supported installed add-ons. No installation. |
| 28 | Read-only bounded Moonraker configuration topology audit. |
| 29 | Native firmware and build-reference inspection. Unknown identities remain unknown. |
| 30 | Previously owner-approved retirement. |
| 31–32 | Existing guarded Revert to Stock and separately confirmed Complete Uninstall remain available. Registered owned resources only are removed; approved references and user backups are preserved. No new physical recovery was performed. |

No additional option was retired. Recommendations require owner consent.

## Upstream references

- [Klipper command reference](https://www.klipper3d.org/G-Codes.html#shaper_calibrate)
- [HelixScreen K2 guide](https://helixscreen.org/guide/install-k2/)
- [Entware generic installer](https://github.com/Entware/installer.sh/blob/master/generic.sh)
- [OctoEverywhere Klipper companion](https://octoeverywhere.com/companion)
- [OctoEverywhere installer](https://github.com/QuinnDamerell/OctoPrint-OctoEverywhere/blob/master/install.sh)
- [Mobileraker Companion README](https://github.com/Clon1998/mobileraker_companion/blob/main/README.md)

Upstream descriptions were reviewed on 18 December 2026. They do not establish
physical K2 compatibility. No accounts, services or dependencies were installed.
Mandatory timing limits remain open for the eventual consolidated physical
acceptance. This assignment did not include dedicated performance work.
