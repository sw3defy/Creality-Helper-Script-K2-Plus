# v88 guarded installation

One authorized direct migration from Core 0.3.84-dev / recovery v87 to
Core 0.3.85-dev / recovery v88 completed on 19 December 2026.

Source `02351fdf6043a6887f4558a1e2f35d87d2194f8f`. The 360,075-byte archive
matched SHA-256 `b248a1e73ad794b0d8f14cba94ceefeb2dbc74a4f982d6017fe6d8af3d1c17f9`.
The installed component files matched digest
`6f79a2705223963a8ad59ae4e1a54b363a915270c121bbe022f5ec5052304c61`.

The guarded update passed its scoped native protection checks. Native
Klipper/Moonraker readiness passed, registered add-on versions and states
were unchanged, the approved reference was unchanged, and recovery v85,
v87 and v88 remained present. No transaction journal remained. No feature
cycles or hardware operations were performed.

The automatically refreshed menu showed the installed version, firmware
1.1.8.0, architecture armv7l, last-observed STANDBY and one connected CFS
with capacity four. Firmware build validation was identified as cached.
Stock integrity correctly displayed NOT AUDITED at startup. The recovery
labels were “Disable All Add-ons (Stock Mode)” and “Uninstall Helper Script
and Restore Stock”. No standalone startup or browser acceptance was run.

| Measurement | Observed |
|---|---:|
| Local preparation, including live preflight and staging | 10.075 s |
| External transfer, reported separately | 0.978 s |
| Guarded updater launch through first ready menu | 120.446 s |
| Preparation through ready menu, excluding transfer | 130.521 s |
| Including transfer | 131.499 s |

Functional installation **PASS** within this scope. Performance **FAIL**
against the mandatory 30-second core update limit. The installation was
retained without a repeat attempt.

The updater recorded 33.580 s for operation-scoped live stock integrity,
22.165 s for concurrent core/recovery preparation, 7.345 s for incoming
recovery consistency and 66.374 s for scoped core publication and
verification. Concurrent native firmware identity took 5.550 s and
independent recovery publication took 1.426 s. These phases can overlap
and must not be added as independent elapsed times. Detailed output is
retained privately. No additional audits or regression runs were performed.
