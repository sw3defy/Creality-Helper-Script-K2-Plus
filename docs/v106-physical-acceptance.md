# Final physical acceptance — 0.3.106-dev / recovery v99

## Result

**Partial. Public release remains disabled.** The installed core is 0.3.106-dev /
v99, running from the managed Git checkout. Complete Uninstall of the previous
installation succeeded, followed by a fresh guarded bootstrap and direct Git
setup. The approved stock reference and independent recovery were retained.
The final read-only check found Klipper ready, print standby, idle-timeout ready,
Moonraker responding, Fluidd 4408 and Mainsail 4409 responding, and no pending
transaction. This is scoped readiness evidence, not comprehensive behavioral
parity or proof of mechanical CFS inactivity.

The owner reported several successful prints without recurring homing errors.
No print, calibration, motion, CFS actuation, reboot or new native-service reload
was initiated. The Home-Z hold remains. Earlier explicitly approved native camera
and Fluidd restoration applied only to the previous uninstall. No new native
configuration changes were made in this run after fresh installation.

## Timings

Times through the ready menu include the actual operation and exclude owner
confirmation waits. External elapsed times are listed where separately captured.
These are observations, not repeated benchmarks.

| Operation | Measured | Result |
|---|---:|---|
| Previous complete uninstall and owned Git cleanup | 640.369 s external; 442.57 s removal phase | PASS functionally, timing exceeds limit |
| Fresh bootstrap | 166.231 s external; 161.250 s internal | PASS functionally, exceeds 60 s |
| One-time Git setup | 48.428 s external; 44.421 s through menu | PASS functionally |
| Fluidd installation | 82.319 s through menu | PASS functionally, exceeds 15 s |
| Mainsail installation | 57.850 s through menu | PASS functionally, exceeds 15 s |
| Private Entware Git/age setup | 46.189 s external; 41.858 s through menu | PASS functionally, exceeds 15 s |
| Private configuration backup | 11.193 s external; 5.210 s through menu | PASS |
| Stock Moonraker assessment | 187.536 s through menu | Original stock verified, no restore; exceeds normal health limit |
| Selective restore review | 5.215 s through menu | FAIL before native write |

Observed menu startup was approximately 0.960–1.955 s through prompt across the
sessions. Internal menu rendering was 0.004–0.015 s. No separate timing run was
performed. Progress and completion were displayed for the successful guarded
operations; the selective review displayed the error. No claim is made for
unexecuted lifecycle paths or every terminal environment.

## Option register

The numbers below are the current visible menu. PASS covers only the stated
scope. Pending rows have no new physical acceptance. Historical evidence remains
in the [previous register](v104-physical-acceptance.md).

| Option | Version / state | Result and native preservation | Remaining scope |
|---|---|---|---|
| 01 Stock Reference & Recovery | Retained schema-3 reference, v99 | PASS, reused byte-for-byte; scoped reference and recovery checks passed during bootstrap and Moonraker assessment | No separate repeat audit |
| 02 Stock Moonraker | Native API 1.0.5 | PASS, original stock and verified; no replacement | Native version was unavailable; destructive restoration not exercised |
| 03 Full Fluidd | 1.38.1 active | PASS, managed installation and listener; native tree retained | Browser behavioral parity and earlier accepted panel evidence remain separate |
| 04 Full Mainsail | 2.19.0 active | PASS, managed installation and listener | Browser behavioral parity and earlier accepted panel evidence remain separate |
| 05 Camera Support | Not installed | PENDING OWNER ACTION, exact nginx route and owned Moonraker webcam registration need approval | Native change, reload, browser streaming and snapshots not performed |
| 06 A Better Input Calibration | Not registered | FAIL, native response prompts are not configured | Home-Z hold, native prompt prerequisite, exact registration/reload and separately authorized motion remain open |
| 07 Advanced Klipper Macros | Not registered | FAIL, native command-availability guard queries a field absent on this Klipper | Read-only registration plans exist; correct the guard before considering exact native registration and reload approval |
| 08 Timelapse | Not installed | PENDING OWNER ACTION, requires active Camera Support | Verify settings and normal authorized print recording/export after camera approval |
| 09 HelixScreen | Desktop workflow only | PENDING PHYSICAL ACCEPTANCE, setup guidance displayed; native screen untouched | Separate Linux desktop installation, authentication and behavior unverified; native touchscreen integration remains locked |
| 10 Entware | 1.0.0 installed | PASS, private Git/age packages verified; native packages unchanged | Shared private Git runtime installed for direct updates |
| 11 OctoEverywhere | Not installed | PENDING OWNER ACTION, install also activates the cloud-connected service | Separate cloud authorization and private native API credential if required |
| 12 Mobileraker | Not installed | PENDING OWNER ACTION, install also activates the cloud-connected service | Separate pairing and notification authorization |
| 13 GitHub Configuration Backup | Not connected | PENDING OWNER ACTION, guided private-repository workflow retained | Owner supplies repository and credentials privately; live upload requires approval |
| 14 Configuration Backup | Private archive created | PASS, one complete private backup verified; no restore | Archive and user data preserved |
| 15 Selective Configuration Restore | Core fallback 1.0.0; feature 1.1.0 published | FAIL, review stopped before native writes | Fallback lacks the `respond_only` argument; Git initialization rejected the differing bundled feature baseline. Native restore requires a separately approved exact change |
| 16 Klipper Log | Available | PASS, actual bounded log displayed read-only | No native changes |
| 17 Moonraker Log | Available | PASS, actual bounded log displayed read-only | No native changes |
| 18 Installed Features | Core 0.3.106-dev | PASS, installed registry and active frontend states displayed | Registry status is not a full runtime audit |
| 19 Check Add-on Updates | Git runtime 2.50.1 | PASS, published Fluidd and Mainsail versions resolved | No unrelated feature updates performed |
| 20 Moonraker Configuration Audit | Available | PASS, read-only topology displayed | No native configuration changed |
| 21 Firmware Inspector | K2 Plus 1.1.8.0, armv7l | PASS, current native sources cross-checked | No firmware change |
| 22 Stock Mode | Not run on fresh install | PENDING PHYSICAL ACCEPTANCE, native adapter cannot establish CFS mechanical inactivity | Fail closed; do not infer inactivity from connectivity or loaded filament |
| 23 Complete Uninstall | Previous 0.3.99-dev installation removed | PASS for prior uninstall; fresh-version uninstall PENDING PHYSICAL ACCEPTANCE | Previous removal and Git cleanup verified; fresh cycle awaits remaining add-ons and independent guard |

## Blockers and next actions

- Camera requires an exact owner-approved, reversible change to the native
  nginx route and an owned Moonraker webcam record. Validate nginx before reload;
  preserve original bytes/metadata and restore only the registered change on
  failure or removal. No native Moonraker restart is required.
- Calibration needs native response prompts and separate native registration,
  reload and hardware clearance. Do not start calibration or clear Home-Z based
  on successful prints alone.
- Advanced macro registration plans are read-only. The installed Klipper does
  not expose the `gcode.commands` status field expected by the current guard.
  Its correction must establish command availability safely before native writes.
- Selective Restore needs a compatible Git baseline migration and the current
  review implementation. The initializer refused the mismatch safely. Do not
  bypass the guard or replace native configuration to force a pass.
- Use existing evidence for native parity. Registration, source checks and HTTP
  readiness do not establish complete frontend or hardware behavioral parity.
- Stock Mode requires a supported CFS inactivity signal. Complete Uninstall
  separately requires all add-ons disabled and its own live safety checks.

No public installer, stable release, external account connection or private
backup upload was enabled. HFR remains 2/3 because the test assignment is
incomplete.
