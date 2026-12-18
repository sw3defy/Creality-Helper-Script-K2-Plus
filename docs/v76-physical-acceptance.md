# v76 physical acceptance — 18 December 2026

One authorized update from Core 0.3.72-dev / recovery v75 to Core
0.3.73-dev / recovery v76 completed. The approved archive and installed
component digest matched. The approved stock reference and retained recovery
manifests were preserved. No pending transaction remained.

| Check | Result |
|---|---|
| Native readiness | PASS within scope. Klipper and Moonraker reported ready. |
| Fluidd and Mainsail | PASS within scope on 4408 and 4409. Both camera routes returned JPEG data. |
| Timelapse | PASS for both actual frontend panels and read-only settings. Automatic capture and rendering remained enabled. |
| Option 17 | PASS. The installed menu reports LOCKED. |
| Component updates | Offline changed-file and recovery tests passed. No changed bridge required a physical update, so the changed-bridge path remains unverified on target. |
| Recording and export | PENDING. Capture, rendering, playback, download and resource consumption await the next owner-authorized normal print. |

## Timing

Controller launch to usable menu took 88.707 s, failing the 30 s limit.
The comparable v75 launch took 77.840 s, an increase of 10.867 s.
Standalone shell launch to prompt over SSH took 1.265 s, failing 1 s.
The internal menu timer was 0.452 s; the difference includes transport and
launch overhead and cannot be attributed solely to the interpreter.

Preparation took 10.532 s, including 0.652 s transfer. The sum of local
preparation and controller launch is 98.587 s. It is a lower bound because
separate live preflight and orchestration were not timed continuously.
Do not treat this sum as a complete end-to-end measurement.

The internal updater reported 84.398 s. Nested phase timings included live stock
checks of 19.227 s before and 8.754 s after publication, recovery-package
consistency 6.785 s, syntax validation 4.911 s, installed ownership 5.563 s,
and registered Fluidd stop 2.613 s. Starting and checking registered services
took 9.809 s. The separate unaffected-service verification took 5.329 s;
individual readiness timings overlap the service phases and must not be added.

The Fluidd stop was selected because the shared service entry point changed.
The v75-to-v76 source diff changed lifecycle update methods and helpers, not
the supervisor entry point. The current impact map conservatively treats the
whole file as a runtime dependency. A future change can separate runtime and
management code, but no unverified exemption was introduced. Stock checks
remain live and mandatory.

No feature lifecycle cycles, hardware commands, print, native restart or reboot
were initiated for this acceptance.
