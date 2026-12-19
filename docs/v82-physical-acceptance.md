# v82 bounded physical acceptance

## Result

Core 0.3.79-dev / recovery v82 was installed in one guarded update from v80. The installed component digest matched the authorized candidate. The updater completed its scoped stock checks, retained the approved reference and reported no pending transaction. Native Klipper, Moonraker and required native processes were ready at the final observation. Recovery v80 and v82 directories were present. This was not a comprehensive new stock audit.

## Options 15 and 16

The pinned OctoEverywhere and Mobileraker payloads were installed as independently owned, disabled features. The target Python interpreter ran and a read-only native Moonraker request succeeded without a new credential. Native configuration was not changed. The normal activation path connects to an external service, so activation, cloud pairing, notifications and physical boot recovery were not performed. Direct API readiness does not prove a running companion session. The shared lifecycle and recovery implementation remains available.

## Option 17

A synthetic, sanitized configuration snapshot was committed to private Git history and read back through the corrected namespace. No actual printer configuration, credentials or remote repository were used. The check took 12.466 seconds.

## Timing

| Operation | Measured | Limit | Result |
|---|---:|---:|---|
| Updater launch to ready menu | 95.070 s | 30 s | FAIL |
| OctoEverywhere scoped transaction | 85.058 s | 15 s | FAIL |
| Mobileraker scoped transaction | 85.140 s | 15 s | FAIL |

Target archive extraction and verification took 2.440 s; external transfer took 1.720 s. Companion preparation plus installation took 186.325 s and 177.684 s respectively, including pinned downloads and staging. The companion transactions were measured through completion outside the interactive menu, so menu-return timing remains unverified. The updater's internal total was 90.377 s. No operations were repeated to improve the measurements.

## Performance evidence for the next phase

The companion scoped transactions spent 63.373 s and 60.046 s in staging and
durable snapshots, then 19.430 s and 19.113 s in scoped post-verification.
The staging code copies and synchronizes individual payload files. The timings
do not isolate synchronization from copying or hashing. Review this path first
while preserving transaction durability and exact ownership checks.

The v80 archive was 329,538 bytes and v82 was 1,912,062 bytes. The two bundled
ARMv7 native wheels account for 1,569,057 compressed bytes, approximately 99%
of the 1,582,524-byte increase. They are pinned companion dependencies. This
inventory did not benchmark or change the package.

## Remaining boundaries

The installed add-ons and native services were preserved. No hardware commands, print, reboot, cloud activation or live configuration upload were requested. Native HelixScreen integration remains locked, and Timelapse recording and export await a normal authorized print. Public installation remains disabled.
