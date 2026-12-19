# v80 consolidated acceptance

## Installed state

One guarded update advanced Core 0.3.73-dev / recovery v76 to Core
0.3.77-dev / recovery v80. The authorized source was
`a6a96e035dd4c975fe3544fac4f5eb4874d2f08b`. The 329,538-byte archive
matched SHA-256 `b4f83cf3a0a0134c060bee9c6b7cbb795d0db552cabf0dd06eebac6ec78e34de`
and installed component digest
`d3767592e96cf121bf4a3f19bbaade5ec9a0accebf722ef4953d9cb8964f330c`.
The approved reference and 67 earlier retained recovery manifests were
preserved. The v80 recovery is present, and no transaction journal remained.

Native Klipper and Moonraker were ready. Fluidd on 4408, Mainsail on 4409,
Camera Support and standalone Timelapse remained active. Both snapshot routes
returned JPEG data. Headless checks reached the Timelapse panels and settings
in both frontends. Automatic capture and rendering remained enabled and saved
preferences were preserved. Recording, rendering, playback and download await
a normal owner-authorized print. No dedicated print or hardware operation ran.

## Timing

| Operation | Measured scope | Result |
|---|---|---|
| Core update | 93.540 s updater launch to ready prompt over SSH; internal update 88.839 s | FAIL against 30 s |
| Local preparation | 6.276 s preparation and 9.143 s staging, including 0.798 s external transfer | Recorded separately |
| Complete envelope | At least 108.161 s local work from separately measured steps | FAIL; not a continuous end-to-end measurement |
| Standalone menu | 3.490 s shell launch to usable prompt over SSH | FAIL against 1 s |
| Option 14 Git and age | 36.703 s through menu readiness excluding confirmation wait; 39.825 s controller elapsed | FAIL against 15 s; download time was not separately measured |

No update was repeated for profiling. The working installation was retained.
The timing boundaries are recorded to avoid implying a performance pass.

## Scoped feature results

- Option 11 inspected existing native exports. No supported PSD candidates were
  found, so comparison and private report generation remain unverified on this
  device. Existing offline analysis tests cover those paths. No resonance
  measurement or parameter change was made.
- Option 14 installed the pinned private Git and age packages through the
  normal menu. Git 2.50.1 initialized a synthetic repository in the isolated
  environment. Age 1.4.0 executed. The registered static package has no running
  service. No native package manager or libraries were replaced.
- Option 17 encrypted a synthetic archive on the target. An independent
  AMD64 age installation decrypted it, verified the archive and rejected
  tampering. Option 20 imported the synthetic archive and reviewed a selected
  difference without applying it. Sensitive-content exclusion passed. Full
  Git history failed because the Git chroot lacked `/dev/urandom` during
  `fast-import`. A separate synthetic child-namespace check demonstrated that
  a read-only random-device bind permits the operation. The correction is
  offline only. A real repository, credentials and upload remain unapproved.
- Option 13 passed pinned Linux x86_64 archive verification, isolated
  installation, checking and reversible removal with synthetic settings
  preserved. A private USB library was supplied for the check. No graphical
  launch or printer connection was performed. Native touchscreen integration
  remains locked because preserving native screen and AI behavior is unproven.
- Options 15 and 16 now have reviewed ARMv7 wheel locks and materialized
  CPython 3.11 bundles. Isolated ARM emulation passed JPEG/zlib and six imports
  for each. Native authentication and managed service lifecycle are not
  accepted. No companion was installed or activated on the printer.

## Menu and recovery

01 and 02 retain stock-reference/recovery and native assessment. 03–05 and 12
remain installed. 11 and 13 are read-only tools. 14 is installed, 15–16 remain
blocked, and 17 is installed but not connected to a live repository. 19 and 20
remain available for local backup and selective review. 24–29 retain read-only
diagnostics. 31 and 32 retain guarded recovery. Retired entries remain 06–10,
18, 21–23 and 30. The installed v80 menu incorrectly showed 14 and 17 as
available; the offline candidate corrects that presentation.

No native configuration was changed, native services were not restarted, and
no print, heating, motion, CFS operation or reboot was initiated. All actual
printer configuration and user artifacts were preserved.
