# Final physical acceptance — current run

Starting installation 0.3.99-dev / v96. The owner reported several successful
prints since the homing incident. Home-Z remains held. No hardware motion,
calibration, CFS actuation or reboot is authorized by this assignment.

The installed Timelapse disable failed after procd stop returned because the
exact supervised process was still exiting. The existing journal restored the
active state. The captured diagnostic took 413.659 s through the ready menu,
including rollback. This is a failure, not an accepted lifecycle timing.

The 0.3.105-dev / v98 candidate adds the existing bounded shutdown wait to
Timelapse before the unchanged exact process guard. The independent v96 bundle
remains untouched. Two focused offline shutdown tests passed. Physical
acceptance remains pending.

The owner approved restoring the exact registered camera nginx route with
validation and nginx reload, removing the registered Helper Script webcam
through Moonraker, and restoring the registered Fluidd presentation. Preserve
the registered rollback data. No native Klipper or Moonraker restart is approved.

The installed direct Git updater rejects a recovery-version change. The final
migration is a fresh bootstrap after managed uninstall. For the one installed
Timelapse disable, a process-local bounded wait may precede the existing guard
inside the normal lifecycle transaction. It changes no installed code and the
original guard, journal, rollback and ownership checks remain in force.

## Acceptance register

The approved current interface has 22 visible entries. The older 23-entry list
includes Advanced Klipper Macros, which has no separate visible entry in this
interface. Its requested behavior remains pending owner review. Internal IDs
remain unchanged. Do not mark an offline result as physical acceptance.

| Visible | Feature | Current result |
|---|---|---|
| 01 | Stock Reference & Recovery Library | Pending physical acceptance |
| 02 | Stock Moonraker assessment | Pending physical acceptance, restoration gated |
| 03 | Full Fluidd | Pending fresh installation |
| 04 | Full Mainsail | Prior disable PASS, 43.222 s, fresh installation pending |
| 05 | Camera Support | Pending restoration and fresh installation |
| 06 | A Better Input Calibration | Pending owner action, Home-Z held, motion and native changes gated |
| 07 | Timelapse | Prior disable FAIL, correction pending physical acceptance, print capture/export pending |
| 08 | HelixScreen | Independent desktop pending, native integration gated |
| 09 | Entware | Pending fresh installation |
| 10 | OctoEverywhere | Local acceptance pending, account pairing requires owner |
| 11 | Mobileraker | Local acceptance pending, pairing and notifications require owner |
| 12 | GitHub Configuration Backup | Setup and live private upload require owner |
| 13 | Configuration Backup | Pending private backup |
| 14 | Selective Configuration Restore | Review pending, native apply requires owner |
| 15 | Klipper log | Pending read-only display |
| 16 | Moonraker log | Pending read-only display |
| 17 | Installed features | Pending read-only display |
| 18 | Add-on updates | Pending scoped check |
| 19 | Moonraker audit | Pending read-only display |
| 20 | Firmware inspector | Pending read-only display |
| 21 | Stock Mode | Requires verified CFS mechanical inactivity |
| 22 | Complete Uninstall | Requires disabled add-ons and separate confirmation |

All pending entries have unmeasured times. Native preservation, progress and
functional results are recorded only for operations actually observed. See the
previous register for historical evidence and actual installed-version details.
## Managed uninstall recovery

The owner-approved camera and Fluidd route restorations completed through their
guarded lifecycle operations. Camera disable took 95.417 s through the ready
menu, Fluidd 55.164 s, and the earlier Mainsail disable 43.222 s. The Timelapse
disable completed with a process-local bounded shutdown wait and the original
guard, taking 24.791 s internally and 47.157 s externally without a menu return.
These exceed the 15 s feature limit. The source correction is included in v105.

Complete Uninstall passed its initial native, ownership, recovery and stock
checks, then exposed a journal scalability defect. The original implementation
rewrote a 2.23 MB journal twice for each of 4,289 registered files. It was
interrupted at a durable cursor to avoid excessive writes. A narrowly scoped
resume tool retains the original journal and checks, with a durable sidecar
covering at most 128 registered unlinks. The independent recovery bundle and
registered Git cleanup remain required. Physical completion is recorded
separately when observed. Four synthetic focused checks passed offline.

The first fresh bootstrap stopped before publication because it looked only
for its own recovery version. The retained v96 bundle was independently
verified by the incoming checker and remained untouched. The v106 correction
selects and verifies the latest older retained bundle for reference reuse,
then publishes the new recovery version separately. Complete Uninstall
verified stock and native services and completed the registered Git cleanup.
Its external duration was 640.369 s, including checks and recovery startup.
The removal stage reached 4,289 registered files in 442.57 s.
