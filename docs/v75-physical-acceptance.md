# v75 physical acceptance - 18 December 2026

The owner authorized one direct v73 to v75 update, followed by normal Fluidd
and Mainsail updates and bounded dashboard verification. The exact approved
archive and installed component identity matched. Core 0.3.72-dev / recovery
v75 remains installed. No v74 installation or Timelapse reinstallation was
performed. No hardware commands, print, native service restart or reboot were
initiated.

## Functional results

| Check | Result |
|---|---|
| Core and recovery | PASS. Installed component identity, retained recovery manifests, unchanged approved reference and no pending transaction verified. |
| Native readiness | PASS within scope. Klipper and Moonraker reported ready. |
| Frontends and camera | PASS within scope. Fluidd 1.38.1 and Mainsail 2.19.0 updates completed. Both frontend snapshot routes returned JPEG data. |
| Timelapse navigation | PASS. An isolated headless browser opened the actual navigation and panels in both frontends. |
| Settings and authentication | PASS within scope. A Mainsail UI Save Frames change appeared in Fluidd, then was restored. Automatic capture and rendering remained enabled. Invalid authentication was rejected. |
| Option 17 | MISMATCH. The installed v75 menu still reports AVAILABLE despite the missing trusted Git dependency. No operation was attempted. The next offline candidate locks the entry and dispatch. |
| Recording, rendering, playback, download and resource consumption | PENDING. Verify during the next owner-authorized normal print; no dedicated print was started. |

## Timing

Controller launch to usable menu measured 77.840 s for core, 104.414 s for
Fluidd and 59.279 s for Mainsail. All exceed their mandatory limits of 30 s,
15 s and 15 s respectively. Core preparation took 15.288 s, including 0.976 s
of transfer. Adding the measured local preparation and core launch gives
92.152 s; this is a sum of separately measured phases, not a continuous
end-to-end measurement. No operation was repeated to improve timing.
