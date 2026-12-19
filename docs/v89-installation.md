# v89 guarded installation

One authorized direct update from Core 0.3.85-dev / recovery v88 installed
Core 0.3.86-dev / recovery v89. Source
`f84fdc3bf7f073bbe04c1569ed5d5d0cc9480ede`. The 362,019-byte archive matched
SHA-256 `91924ee5ed3df3802a9e598ac8a0f83b56817332b558afb882de1a36089fbce6`.
The installed core files matched component digest
`a1e29708743922ee4aa5dca387ff47b7c1649f18122c49dbe2268bfb90521b0a`.

The normal modular core updater ran once after the live safety gates passed.
Native Klipper/Moonraker readiness passed, registered add-on records and the
approved reference were unchanged, v88 and v89 recovery remained present, and
no transaction journal remained. No feature reinstallations, hardware actions
or additional tests were performed. The updater displayed the ready menu.

| Measurement | Observed |
|---|---:|
| Local preparation, including live preflight and staging | 19.347 s |
| External transfer, separately | 0.825 s |
| Updater launch through first ready menu | 79.939 s |
| Preparation through ready menu, excluding transfer | 99.285 s |
| Including transfer | 100.110 s |

The updater reported 15.523 s for core/recovery preparation, 18.193 s for
operation-scoped live stock integrity, 1.372 s for independent recovery
publication and 19.233 s for scoped core publication and verification.
These internal phases are not additive to the complete elapsed time. The menu
reported 1.060 s from its own startup boundary through the prompt. No separate
startup benchmark was run. The detailed trace is retained privately.

Functional installation **PASS** within this scope. Performance **FAIL**
against the mandatory 30-second core update limit. The healthy installation
was retained without a repeat attempt.
