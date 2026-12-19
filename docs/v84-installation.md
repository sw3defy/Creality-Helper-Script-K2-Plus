# v84 guarded installation

The owner authorized one direct update from Core 0.3.79-dev / recovery v82 to
Core 0.3.81-dev / recovery v84. The normal guarded updater completed and
returned to the menu. The installed component registry digest matched the
authorized candidate. Native Klipper/Moonraker readiness and the live
non-printing safety gate passed before and after. Registered feature versions
and states were unchanged. The v82 and v84 recovery directories were present
and no transaction journal remained.

| Measurement | Result |
|---|---:|
| Updater launch to ready menu | 202.083 s |
| Local preparation and staging | 16.406 s |
| External transfer | 0.751 s |
| Preparation plus update, excluding transfer | 218.489 s |

The 30-second core update limit was exceeded. The working installation was
retained without a retry. Menu startup and feature lifecycle timings were not
separately measured. No additional tests, audits, feature cycles, hardware
operations, or new candidate were run.

Source: `5629f5eee1879de1624d2a81b3cecfbab9c2fec9`  
Archive SHA-256: `466fbee4bbbed2b876bdd89f9cd03fe571dcb3b18bdf0f5733eb35272a1c3c79`  
Component digest: `1d612ce755df0f7895e8dfa7eedd40191335ba0c251625615321f8c46e0cdf68`
