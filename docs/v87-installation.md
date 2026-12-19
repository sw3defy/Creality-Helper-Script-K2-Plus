# v87 guarded installation

One authorized v85-to-v87 update completed on 19 December 2026. Core
0.3.84-dev / recovery v87 and the installed component digest matched the
approved candidate. Native readiness passed before and after the update.
Registered add-on versions and states were unchanged, the approved reference
was preserved, v85 and v87 recovery were retained, and no transaction journal
remained. No hardware operation or feature cycle was performed.

Source `5211d67d069e601cf32e045b019b129e0f0b5be7`; archive 360,319 bytes,
SHA-256 `63a2067a9a43420ea017bd892586ad78fec5efe4b68ecb4b49f56e06f967f180`.
Installed component digest
`870874f12fa713fa81ece9a3e331e0c7d2c79340927d82b741d3812318287c61`.

| Measurement | v85 | v87 |
|---|---:|---:|
| Local preparation | 20.181 s | 10.247 s |
| Transfer, separate | 0.771 s | 0.768 s |
| Update through ready menu | 75.811 s | 73.837 s |
| Preparation through ready menu, excluding transfer | 95.992 s | 84.084 s |

Functional installation **PASS** within this scope. Performance **FAIL**
against the 30 s maximum. The comparable total improved by 11.908 s (12.4%).
The controllers differed, so the preparation improvement cannot be attributed
entirely to the source changes. No standalone menu startup was measured.

The existing structured diagnostic records contain all eight stock phases for
both checks. These are subphases, not additional elapsed time.

| Stock phase | Before publication | After publication |
|---|---:|---:|
| Reference and firmware identity | 0.163 s | 0.036 s |
| ROM reference scope | 2.905 s | 1.454 s |
| Live native filesystem inventory | 1.543 s | 0.781 s |
| Registered native routes and presentation | 8.552 s | 1.567 s |
| Native configuration reference and calibration | 0.104 s | 0.075 s |
| Live configuration inventory | 0.420 s | 0.158 s |
| Approved inventory validation | 0.029 s | 0.003 s |
| Comparison and final identity checks | 2.651 s | 2.457 s |

The pre-publication stock guard took 16.738 s. Incoming recovery consistency
took 6.541 s, automatic preflight 1.776 s, independent recovery publication
1.420 s and scoped core publication and verification 20.755 s. Publication
includes the post-check. Concurrent native identity work took 5.880 s and
overlapped other work. The native route check remains the largest measured
pre-check subphase. Full browser, camera and hardware behavior were not retested.
