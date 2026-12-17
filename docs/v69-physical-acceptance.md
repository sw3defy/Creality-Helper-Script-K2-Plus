# v69 physical acceptance - 17 December 2026

One authorized v68 to v69 update completed. The approved 223,564-byte archive
and 26-component digest matched before transfer. The normal updater performed
its live safety, stock, ownership and recovery checks. Native state was standby.
No hardware operation, service restart outside the updater, feature cycle or
reboot was requested.

## Functional acceptance - PASS within scope

Core 0.3.66-dev / recovery v69 installed with component digest
`7891d008be296284d0cc336e62e48a53c58a76e0b7c22268c672f9bfa7133e1c`.
Native Moonraker and Klipper reported ready. Fluidd 4408, Mainsail 4409 and
Camera Support were active and responsive. Both normal frontend snapshot routes
returned valid JPEGs (82,656 and 82,860 bytes). The approved reference and all
previously retained recovery manifest identities were preserved. The v69
recovery verified; no checked transaction journal remained. No streaming,
frontend lifecycle or CFS test was repeated.

## Performance acceptance - FAIL

| Measurement | v68 | v69 |
|---|---:|---:|
| Preparation to first ready menu, excluding transfer | 97.197 s | 90.448 s |
| Internal update | 72.526 s | 65.130 s |
| Standalone target launch to prompt | 1.902 s | 1.221 s |
| Pre-publication scoped stock check | 18.590 s | 16.722 s |
| Post-publication scoped stock check | 17.573 s | 15.484 s |
| Combined sequential stock checks | 36.163 s | 32.206 s |

Transfer took 0.727 s separately. The SSH launch to ready menu took 69.118 s.
The complete update improved 6.749 s (6.94%) and standalone startup improved
0.681 s (35.8%). Both still exceed the mandatory 30 s and 1 s limits.
The internal menu timer was 0.638 s. The acceptance controller retained its
transfer staging after the first ready prompt. The unique copy was subsequently
checked against the approved archive and removed in 0.530 s. This cleanup is
outside the 90.448 s envelope, so the strict cleanup-through-ready interval was
not measured. The observed lower bound already fails the 30 s limit. Retain
the healthy installation without retrying for timing. No v70 candidate is implied.

Both structured records were complete with return code 0. Values below are
nested phase durations, so they must not be added to the enclosing checks.

| Stock phase | Before publication | After publication |
|---|---:|---:|
| ROM reference scope | 2.410543 s | 8.831311 s |
| Approved inventory validation | 0.007423 s | 0.002963 s |
| Comparison and final identity checks | 1.642291 s | 1.947210 s |
| Live configuration inventory | 0.493683 s | 0.150324 s |
| Live native filesystem inventory | 1.186636 s | 1.086575 s |
| Native configuration reference and calibration | 0.169157 s | 0.116432 s |
| Reference and firmware identity | 0.145322 s | 0.050663 s |
| Registered native routes and presentation | 9.846684 s | 2.764295 s |

Other measured phases included incoming recovery consistency 6.439 s, syntax
validation 4.254 s, installed ownership 5.650 s and automatic preflight 0.989 s.
Native firmware identity 5.204 s overlapped preparation. The post-publication
stock/service interval was 15.488 s. Atomic exchange and parent sync took 0.005 s.
The trace does not establish why ROM and route costs shifted. Keep the two
live checks and do not infer further savings from overlapping phases.

Evidence comes from the guarded updater, its structured private operation log,
and bounded post-checks. The approved package was not rebuilt or changed.
