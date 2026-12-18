# v70 physical acceptance

The owner confirmed physical idle and authorized one update to Core
0.3.67-dev / Recovery v70. The installed v69 baseline passed the live native
readiness and transaction gates. The approved archive and its 27-component
digest matched. The normal guarded updater completed once.

## Functional result

The installed component digest matched `7abf06644cdd78ea6de0854e7284614b6af780a55b27d9e9aaeba65fc7b69815`.
Klipper and Moonraker reported ready. Fluidd 4408 and Mainsail 4409
responded and both normal snapshot routes returned JPEG data. The approved
reference digest matched its pre-update value, v69 and v70 recovery manifests
were present, and no checked transaction journal remained. This was a scoped
health check, not a new streaming or comprehensive stock audit.

The normal menu omitted retired options 06, 07, 08, 10, 18, 21, 22, 23 and 30.
Options 13, 19, 31 and 32 remained listed. One Option 19 backup completed.
The archive passed ZIP, manifest and per-file hash checks for 22 files.
The archive and directory permissions were 0600 and 0700 respectively, with
root ownership. No configuration restore was performed.

The controller's case-sensitive success-banner check incorrectly stopped its
post-update sequence after the updater printed its uppercase banner.
Read-only installed-identity and health checks confirmed the completed update
before the single backup test. No second update was attempted. The exact
controller-wide preparation-to-prompt elapsed value was lost at that point.
The controller's temporary staging was subsequently verified against all 29
archive files and removed.

## Performance result

| Measurement | v69 | v70 | Decision |
|---|---:|---:|---|
| Internal core update | 65.130 s | 69.962 s | FAIL, 30 s limit |
| Standalone target launch to prompt | 1.221 s | 0.871 s | PASS, 1 s limit |
| Scoped stock pre-check | 16.722 s | 18.986 s | Measured |
| Scoped stock post-check | 15.484 s | 15.815 s | Measured |
| Option 19 through menu | Not measured | 7.843 s | PASS, 15 s limit |

The updater reported 72.298 s from its startup timer through the first ready
prompt. This is a lower bound for the complete preparation-to-ready interval;
it excludes local archive verification, live preflight and transfer/staging.
Transfer and staging together took 2.063 s, including 0.409 s of target
extraction. The complete envelope cannot be reported precisely because the
controller stopped before emitting it. It already exceeds 30 s by the measured
lower bound. The two sequential stock checks totalled 34.801 s. No repeat
installation was performed to obtain another measurement.

The functional result is accepted within the scoped checks above. Core
performance failed. No motion, heating, homing, CFS actuation, printing,
reboot, feature lifecycle cycle or additional regression suite was performed.
