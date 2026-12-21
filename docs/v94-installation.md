# Core 0.3.94-dev direct Git update

**Observed 21 December 2026 during the single authorized Option 27 update.**

| Item | Result |
| --- | --- |
| Prior core | 0.3.93-dev |
| Selected core | 0.3.94-dev |
| Selected commit | `9750466d20c2225b1b41155273eb178106fb13e6` |
| Recovery | v96, unchanged |
| Approved component digest | `b000cbcbf79bc9a0d8cc0b0dc8fc97cc4b4f090892f22d3a2270c75129896956` |
| Selection through ready menu | 47.751 s |
| Core update maximum | 30 s — **failed** |

The direct Git update completed and returned to a usable menu. The approved
revision and component digest matched. The guarded native file boundary passed.
Read-only post-checks observed Klipper ready with print state standby and
Moonraker returning HTTP 200 on native port 7125. No direct Git transaction or
feature refresh remained. Recovery v96 was not changed. No feature lifecycle,
motion, CFS operation, heating, reboot, or repeated update was performed.

## Available timing evidence

| Elapsed segment | Time |
| --- | ---: |
| Option 27 selection through final release confirmation | 7.347 s |
| Final confirmation through next ready-menu prompt | 40.404 s |
| Complete selection through ready menu | **47.751 s** |

These are elapsed partitions. The current operation did not retain individual
timings for release resolution, live native checks, Git fetch, checkout,
publication, durable writes, post-checks, or launcher/menu startup. The source
and these timings do not establish which inner phase caused the overrun. No
code correction is claimed. Do not repeat this update solely for profiling.

The 0.2 s navigation and 1 s startup limits were not separately measured during
this operation. Other unchanged features were not retested. The physical
readiness observations above are limited to the reported native endpoints and
state fields, not complete native behavioral-parity acceptance.
