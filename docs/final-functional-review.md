# Final functional requirements review

The Option 06 source-only correction is described in the
[calibration design](input-calibration-design.md). The installed baseline remains
0.3.99-dev / v96. Native registration, reload and physical calibration are pending
separate authorization. Other blocked features still need their own resolution
or an owner decision before a final public release.

Source-only review of the 22 visible options. The menu maps to stable internal
IDs for ownership and recovery. The installed printer remains 0.3.99-dev /
Recovery v96. The 0.3.101-dev / v96 source changes have not been deployed.
The [physical register](final-physical-acceptance.md) separates earlier
observations from unverified behavior. A subsequent [installed-source review](installed-input-calibration-review.md)
used read-only access without starting calibration.

| No. | Original requirement | Implemented and reviewed | Classification |
|---|---|---|---|
| 01 | Manage stock references, verification and independent recovery | Approved schema-3 library, scoped and comprehensive checks, retained recovery and history | Complete within approved scope |
| 02 | Install or restore native Moonraker when needed | Read-only native assessment; no verified restoration source and live safety path for automatic replacement | Blocked |
| 03 | Independently install, update, enable, disable and remove Fluidd on 4408 | Owned presentation and lifecycle, native Moonraker 7125 | Complete within approved scope; prior scoped evidence |
| 04 | Independently manage Mainsail on 4409 | Owned presentation and lifecycle, native Moonraker 7125 | Complete within approved scope; prior scoped evidence |
| 05 | Live streams and snapshots in both frontends without replacing native camera | Managed camera bridge and authenticated routes; native source retained | Complete within approved scope; prior scoped evidence |
| 06 | Native independent X/Y calibration, automatic safe save and frontend confirmation | Owned coordinator, scoped save and menu implemented offline; native runtime and physical acceptance pending | Source implementation complete; physical safety hold |
| 07 | Automatic capture, rendering, settings, playback and export in both frontends | Standalone Timelapse, capture/render defaults on, panels and settings retained | Physical acceptance pending for actual recording/export |
| 08 | Usable HelixScreen installation within approved scope | Separate Linux x86_64 desktop installer, checker, launcher and reversible detachment; native screen stays locked | Complete within approved desktop scope; GUI/print parity pending |
| 09 | Private Entware and supported packages | Independently owned package environment, pinned Git and age where selected | Complete within approved scope |
| 10 | OctoEverywhere setup, service lifecycle and removal | Pinned independently managed companion; target runtime and native communication verified while disabled | Physical activation/pairing pending |
| 11 | Mobileraker setup, service lifecycle and removal | Pinned independently managed companion; target runtime and native communication verified while disabled | Physical activation/pairing pending |
| 12 | Private GitHub setup, readable history, scheduling and selective recovery | Guided token setup, visibility checks, selected readable text, separately encrypted recovery, local history and scheduling | Physical live sync pending; limits below |
| 13 | Complete supported private Klipper backup | Independent local archive with manifest and integrity verification | Complete within approved scope |
| 14 | Compare and selectively restore configuration safely | Verified archive review and selection; native apply remains gated by exact-target policy | Physical native apply blocked pending approval and verified policy |
| 15 | View Klipper log | Bounded read-only native log view with redaction | Complete within approved scope |
| 16 | View Moonraker log | Bounded read-only native log view with redaction | Complete within approved scope |
| 17 | Show installed features and versions | Secure registry presentation, state and version; live health is not implied | Complete within approved scope |
| 18 | Check and independently update core and features | Direct pinned Git fetch/fast-forward, owned component checkouts and rollback | Complete within approved scope; no new feature update exercised |
| 19 | Audit native Moonraker configuration | Read-only configuration inspection; no native modification | Complete within approved scope |
| 20 | Inspect printer, hardware, firmware and supported build | Native version sources, separate approved build validation and observed platform; unknown facts stay unknown | Complete within approved scope; reference-derived model labeled |
| 21 | Disable all add-ons while preserving data and installation | Guarded stock-mode recovery and ownership-based disable | Complete within approved scope; no new physical cycle |
| 22 | Remove only owned resources and verify native recovery | Separately confirmed uninstall, durable independent recovery and exact owned Git cleanup | Complete within approved scope; physical uninstall not repeated |

## Boundaries and missing functionality

- Option 06 has an offline owned coordinator. The native command's shared save
  remains unsuitable for scoped persistence. See the
  [installed-source findings](installed-input-calibration-review.md) and
  [implementation](input-calibration-design.md). Physical acceptance is pending.
- Option 02 cannot safely replace a healthy or unverified native installation.
  Option 14 cannot apply arbitrary native files. Separate approval and proven
  source, exact-target, safety and recovery gates are required.
- Option 07's panels and default settings were observed historically. Actual
  recording, rendering, playback and export during a normal authorized print
  remain unverified. No test print is authorized here.
- Option 08 supports a separate Linux x86_64 desktop, glibc 2.31 or newer and
  libusb-1.0. The pinned download is optional and verified. Offline archive
  installation is verified, but graphical launch and native control parity
  remain unverified. Native touchscreen integration conflicts with camera and
  AI behavior and stays locked.
- Options 10 and 11 were installed disabled. A native read-only API response
  does not establish a paired cloud session, notifications or physical boot
  recovery. External activation requires separate authorization.
- Option 12 readable history is restricted to explicitly selected supported
  text and conservative secret screening. It is not a full private backup.
  Encrypted recovery excludes unsupported data and suspected secrets. Use
  Option 13 for the full supported local archive. Live GitHub synchronization
  and real credentials remain separately authorized.

## User-facing changes

The menu retains 01–22 and stable internal IDs. Option 06 provides the owned
calibration lifecycle and history. Option 08 gives
an executable desktop installation path, including an explicit pinned
download. The startup display refreshes automatically after observations and
queues an R refresh during an existing read. Reference-derived model and build
information are labeled as such. Printer and CFS status are read-only
observations, never authority for a hardware operation. See the
[interface preview](calibration-interface-preview.html) and
[Advanced Klipper Macros assessment](advanced-macro-assessment.md).
