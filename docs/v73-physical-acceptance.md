# v73 physical acceptance — 18 December 2026

The owner authorized one direct v70 to v73 update and scoped frontend and
timelapse operations. The exact [v73 package](v73-automatic-timelapse-candidate.md)
and installed component digest matched. Core 0.3.70-dev / recovery v73 is
installed. No print, motion, heating, CFS actuation, reboot or native service
restart was initiated.

## Functional outcome

| Check | Result |
|---|---|
| Core, registry, recovery, reference | PASS. Installed digest and registry structure verified; the approved reference and previous retained manifests matched the pre-update evidence. No pending journal was found. |
| Native readiness and frontends | PASS within scope. Klipper and Moonraker reported ready; Fluidd and Mainsail served their pages. The existing camera returned JPEG snapshots through both frontend routes. |
| Timelapse service | PASS within scope. Option 12 is active; automatic capture and rendering are enabled. The installed FFmpeg reported libx264 support. An invalid bearer and an unapproved origin were rejected. |
| Frontend timelapse panels | FAIL for automatic discovery. Direct panel routes loaded, but the normal navigation lacked the entry and Fluidd did not receive the projected settings. Both bridges registered their response listener after the frontend handler. |
| Settings | PARTIAL. A same-value save through the supported service API was read back from the other frontend origin and matched the private saved settings. This does not establish native UI editing or restart persistence. |
| Recording, render, playback, download, resource use | PENDING. No dedicated print was started. Verify during the next separately authorized normal print. |

An isolated headless browser intercepted the bridge in memory and registered
the listener when each relevant WebSocket was constructed. Both actual
frontends then showed Timelapse in navigation, and Fluidd displayed the
projected frame count and an EDIT control. No printer code was changed by
this experiment. The source correction is offline and requires separate
deployment authorization. Updating the two owned frontend services is needed
to load the corrected bridge after a future core update.

## Timing

| Operation | Measured | Limit | Result |
|---|---:|---:|---|
| Core internal update | 81.811 s | 30 s | FAIL |
| Core launch to ready prompt | 86.053 s | 30 s | FAIL |
| Fluidd update through menu | 96.038 s | 15 s | FAIL |
| Mainsail update through menu | 55.880 s | 15 s | FAIL |
| Timelapse install and activation through menu | 41.374 s | 15 s per operation | FAIL |
| Fluidd disable / enable | 14.656 / 31.329 s | 15 s each | PASS / FAIL |
| Mainsail disable / enable | 5.911 / 20.154 s | 15 s each | PASS / FAIL |
| Timelapse transaction / enable | 5.153 / 31.263 s | 15 s each | PASS / FAIL |

Controller launch-to-ready times were 101.062 s for Fluidd, 61.507 s for
Mainsail and 46.688 s for timelapse, including shell/connection overhead.
The core preparation took 14.397 s, including 0.629 s transfer. Preparation
plus launch was 100.450 s, or 99.821 s excluding transfer, as a measured lower
bound. The separate pre-launch safety probe and final verification were not
included in that sum. The internal menu startup timers were 0.515, 0.931 and
0.786 s. No separate shell-to-prompt startup measurement was taken. Do not
repeat installation or feature cycles for timing.

The Fluidd readiness phase took 25.253 s, Mainsail 12.997 s and timelapse
11.663 s. These phases overlap their enclosing operations. The full private
trace retains the other phase timings.
