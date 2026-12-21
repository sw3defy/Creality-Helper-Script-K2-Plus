# v95 guarded update - 21 December 2026

## Result

One authorized Option 27 Git update advanced Core 0.3.91-dev / Recovery v94 to Core 0.3.92-dev / Recovery v95. The update returned to the ready menu in **132.205 seconds** from selection. This exceeds the mandatory **30-second** maximum. The measurement includes the Git update and menu return; separate phase times were not captured in this run.

The installed component metadata matched the authorized digest. The guarded native checks passed, Klipper and Moonraker were ready, the prior and new recovery stores were present, and no transaction journal remained. Installed feature ownership states were retained. No hardware commands, native restarts, feature cycles or live backup uploads were performed. These checks do not establish native hardware behavioral parity or fresh acceptance of every add-on.

## Identity

- Source: `7a3990269eb647c75e268b1a9ad313d8a692d22e`
- Archive: `core-0.3.92-dev.zip`, 380819 bytes
- SHA-256: `f3c52a3c1cbdf21cedc75fb894ad7f7e968142294371b141de94f4858226b784`
- Component digest: `c5446e096d165bbeed0d8b901a33da8e4ceef090ba102bc823085bd3cbc2704b`

[Development release](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/releases/tag/core-v0.3.92-dev) and [essential CI](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/50749303551).

## Limits

The migration ran the installed v94 updater. The new v95 scoped verification and reduced duplicate Git hashing apply to subsequent updates. No further update was run to measure them. The internal bootstrap-to-prompt message was 3.629 s for the controller's noninteractive return; this is not a standalone measurement of the fast interactive launcher. Interactive metadata refresh was not separately tested.

The 30 s acceptance remains open. The available trace does not attribute the 132.205 s to individual phases. Keep the public installer disabled and avoid repeat installations for profiling. Live GitHub synchronization, external account pairing, normal-print Timelapse export and native HelixScreen integration retain their separate authorization boundaries.
