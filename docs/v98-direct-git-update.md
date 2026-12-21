# Core 0.3.98-dev direct Git update

One owner-authorized v96-to-v98 update selected
`641afdbabfeb8612b80a23978d47ec3a7c8ab29c`. The installed component digest
matched `6b0a70b6ccbe57e37be9e25c739a90f57a22cded544326289f27ffd5fb181221`.
Recovery v96 is unchanged. The menu returned successfully and no pending
transaction remained.

| Measurement | Result |
|---|---:|
| Complete operation through ready menu, confirmation waits excluded | 36.205 s |
| External selection through ready menu, including prompts | 40.953 s |
| Final confirmation through ready menu | 31.140 s |
| Menu startup after update | 1.412 s |
| Core update maximum | 30 s — FAIL |
| Menu startup maximum | 1 s — FAIL |

The installed v96 updater drove this operation. Its phase timings were:

| Phase | Seconds |
|---|---:|
| Update modules | 2.578 |
| Release resolution | 2.482 |
| Git runtime verification | 0.958 |
| Live native pre-check | 6.963 |
| Checkout precheck | 0.186 |
| Git fetch | 2.747 |
| Release verification | 8.283 |
| Git objects and checkout | 2.303 |
| Storage synchronization | 0.014 |
| Changed files and receipt | 0.148 |
| Live native post-check | 4.855 |
| Transaction overhead | 0.348 |

The largest measured transaction costs were release verification and the
two live native checks (11.818 s combined). The phases do not cover the
entire menu-to-ready interval. The v98 updater itself has not performed a
subsequent update. No extra update was run for measurement.

The guarded native pre/post checks passed. Read-only post-checks found
Klipper and Moonraker ready, print standby, idle timeout ready, no pause or
manual probe, and no pending transaction. CFS activity was unknown in the
native status interface. This is scoped protection evidence, not physical
CFS, camera or motion acceptance. No feature cycle, hardware operation,
native service restart, full audit or regression suite ran.

Functional installation **PASS**. Performance **FAIL**. Keep the healthy
v98 installation and Recovery v96. Public installation remains disabled
pending owner release approval.
