# v68 physical acceptance

## Result

One guarded update installed Core 0.3.65-dev / Recovery v68 from
`860662e17a7a22d423fb5c2da501fd26405d3579`. The approved archive and installed
component digests matched. The reference manifest and all previously retained
recovery manifest identities were unchanged. The v67 and v68 recovery bundles
were verified. No checked transaction journal remained.

**Functional PASS, scoped.** The printer reported standby, native Klipper and
Moonraker were ready, and Fluidd 4408, Mainsail 4409 and Camera Support remained
active. Both normal frontend snapshot routes returned valid JPEGs. This did not
test browser playback, physical CFS operation or a comprehensive stock audit.
No feature cycles, native service restarts, reboot or hardware commands were run.

**Performance FAIL.** The installed healthy version was retained. No update was
repeated for profiling and no v69 candidate was prepared.

## Comparable timings

| Measurement | v67 | v68 | Change |
|---|---:|---:|---:|
| Preparation through ready menu, excluding transfer | 96.199 s | 97.197 s | +0.998 s |
| Internal core update | 72.107 s | 72.526 s | +0.419 s |
| Pre-publication scoped stock check | 19.946 s | 18.590 s | −1.356 s |
| Post-publication scoped stock check | 17.947 s | 17.573 s | −0.374 s |
| Combined scoped stock checks | 37.893 s | 36.163 s | −1.730 s |
| Standalone target launch through prompt | 1.310 s | 1.902 s | +0.592 s |

The 30 s core and 1 s startup limits failed. The complete envelope includes
local package preparation (0.033 s), read-only preflight (13.972 s), staged
validation/extraction (0.946 s), the immediate safety gate and update through the
ready prompt. External transfer took 0.623 s separately, for 97.820 s including
transfer. SSH update launch through the ready prompt took 76.688 s. The separate
menu instrumentation reported 0.643 s; it does not include the full launch
interval. The 1.259 s difference is not further attributed by this measurement.

## Structured stock timing evidence

Both successful checks retained all eight numeric fields with `complete=true`
in the private operation log. Values below are seconds. Phase timings are
within each check and must not be added to its wall time.

| Phase | Before publication | After publication |
|---|---:|---:|
| Reference and firmware identity | 0.112662 | 0.069251 |
| ROM reference scope | 2.766751 | 10.877989 |
| Live native filesystem inventory | 1.249073 | 0.669404 |
| Registered native routes and presentation | 10.281190 | 2.050266 |
| Native configuration reference and calibration | 0.155990 | 0.131727 |
| Live configuration inventory | 0.326897 | 0.259481 |
| Approved inventory validation | 0.014865 | 0.011882 |
| Comparison and final identity checks | 2.513118 | 2.743848 |

The largest measured phases were pre-publication route/presentation verification
and post-publication ROM scope. Their cause is not isolated by these timers.
The post-publication stock and service verification ran in parallel in 17.580 s;
its elapsed time is not additive to the 17.573 s stock check. The internal trace
also reported recovery-package consistency 5.919 s, syntax validation 4.531 s,
installed ownership 4.957 s and atomic exchange/sync 0.006 s. Firmware identity
overlapped preparation. The trace and structured fields are retained in private
operation records. No extra scans or lifecycle cycles were performed.
