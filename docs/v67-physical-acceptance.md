# v67 physical acceptance

## Result

One guarded update installed Core 0.3.64-dev / Recovery v67 from
`959cff35b1ec9a13d5ac5f617a1979add96cc6fa`. The approved archive and installed
component digests matched. The reference manifest and retained recovery
manifest identities were unchanged, and the new v67 recovery bundle verified.
Native Klipper and Moonraker were ready. Fluidd, Mainsail and Camera Support
remained active, the frontend endpoints responded, and both normal frontend
snapshot routes returned valid JPEGs. The checked transaction journals were
absent. The printer reported standby.

Functional acceptance passed for these checks. This did not test browser
playback, mechanical CFS activity or a comprehensive stock audit. No feature
cycles, hardware commands, native restarts or reboot were performed.

## Performance

| Measurement | v66 | v67 | Result |
|---|---:|---:|---|
| Complete preparation through ready menu, excluding transfer | 123.907 s | 96.199 s | FAIL, 30 s maximum |
| Internal core update | 97.103 s | 72.107 s | FAIL |
| SSH launch through ready menu | 101.875 s | 76.055 s | FAIL |
| Standalone target launch through prompt | 1.101 s | 1.310 s | FAIL, 1 s maximum |
| Pre-publication scoped stock check | 20.649 s | 19.946 s | 0.703 s less |
| Post-publication scoped stock check | 28.852 s | 17.947 s | 10.905 s less |
| Combined scoped stock checks | 49.501 s | 37.893 s | 11.608 s less |

The complete envelope improved by 27.708 s (22.36%). The internal update
improved by 24.996 s. The v67 transfer took 0.711 s separately, making the
observed preparation-through-menu envelope approximately 96.910 s including
transfer. Local package preparation took 0.032 s, read-only preflight 13.835 s,
and staged validation/extraction 0.504 s. The immediate activity gate and
controller/SSH overhead are included in the complete envelope.

The post-publication stock and service check ran in parallel in 17.951 s.
The trace has no second registered-service verification after that branch,
unlike the 8.754 s duplicate in v66. The service-only elapsed time is not
separately established. The concurrent firmware identity check took 5.661 s
and overlapped syntax and recovery preparation. Do not sum overlapping timers.
Incoming recovery consistency took 6.258 s and syntax validation 4.251 s.
The menu's internal startup timer reported 0.647 s, which omits launch
overhead and does not establish a pass.

## Remaining measurement gap

The stock checker collected subphase timings in memory, but the operation
logger truncated each captured stdout value to 1,000 characters before the
timings at its end were retained. Read-only inspection of the two relevant
log entries found no stock subphase times. The totals above are measured,
but filesystem traversal, metadata, hashing and parsing cannot be separately
attributed from this run. Do not repeat the scan or update for profiling.

The two live stock passes alone exceed the 30 s budget by 7.893 s. A practical
next correction is to retain bounded, numeric subphase timings as structured
diagnostic fields, separate from truncated checker output. Evaluate further
stock-path changes only against that evidence. Also measure launch overhead
before changing menu rendering. No new candidate is prepared here.
