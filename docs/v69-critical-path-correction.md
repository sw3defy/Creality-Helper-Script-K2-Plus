# Measured critical-path correction

## Evidence and boundaries

The retained v68 physical report records 97.197 s from preparation through the
ready menu, excluding 0.623 s of transfer. The internal update took 72.526 s.
Standalone launch through the prompt took 1.902 s, including 0.643 s reported
by the menu timer. The remaining 1.259 s is outside that timer and has no
measured attribution. See [v68 acceptance](v68-physical-acceptance.md).

| Scoped stock phase | Before publication | After publication |
|---|---:|---:|
| ROM reference scope | 2.767 s | 10.878 s |
| Registered routes and presentation | 10.281 s | 2.050 s |
| Live native inventory | 1.249 s | 0.669 s |
| Comparison and final identity | 2.513 s | 2.744 s |
| Entire scoped check | 18.590 s | 17.573 s |

These are nested phase durations. The post-publication stock and service checks
overlapped for 17.580 s; their durations cannot be added. Both stock checks
together took 36.163 s. The retained internal trace also reports 5.919 s for
recovery consistency, 4.531 s for syntax validation and 4.957 s for installed
ownership. Firmware identification overlapped preparation. The separate
acceptance controller reported 13.972 s of read-only preflight, 0.946 s of
staging and 0.033 s of local preparation. Those checks include independent
acceptance work and are not all part of the ordinary updater.

## Source review

- The scoped ROM path checks the read-only mount and its mount information.
  An identifiable read-only ROM permits reuse of the approved firmware
  reference and the verified nginx scope. If that identity is unavailable,
  the checker falls back to collecting the ROM roots. The trace does not show
  whether the fallback occurred after publication. The 10.878 s phase alone
  cannot distinguish traversal, hashing, storage contention or scheduling.
- Fluidd presentation verification checks the approved ROM tree, the native
  view and the active presentation, as applicable. It validates mount bindings
  and the reference manifest. The existing transaction cache reuses hashes only
  for unchanged open-file identities on the same mount; it still checks live
  directory membership and file metadata. An initially uncached pass followed
  by reuse can explain part of the route reduction. The trace does not prove
  that explanation or quantify it.
- The post-publication service probe overlaps the stock check. Previously each
  feature worker loaded the same bootstrap independently. Its CPU and storage
  load could affect the stock phases, but the trace does not establish
  causation. Native route checks also load the mount and reference helpers and
  inspect mount information. No native service was changed for this review.
- The source and ownership paths repeated directory and component metadata
  checks. The update already hashes the incoming components and binds the
  result to a live tree identity. The corrected path rechecks that identity
  after preflight, verifies layout from the ownership snapshot, and avoids
  rereading non-code files for syntax checks. Ordinary and recovery paths still
  perform their applicable checks.
- Startup uses the site-disabled Python launcher, then loads the menu and UI,
  checks installed metadata and renders the prompt. Menu rendering previously
  flushed every line. The body and prompt now each flush once, with the body
  flush included in the render timer. The ready timestamp is recorded after
  the prompt flush. The original trace does not isolate shell launch,
  interpreter startup, imports, scheduling or prompt detection.

## Focused offline measurements

Ubuntu WSL, x86-64, Python 3.14, warm temporary filesystem. These are medians,
not printer measurements. The compared operations used identical fixtures.

| Operation | Prior | Corrected |
|---|---:|---:|
| Layout and identity, 865 files, 7 alternating runs | 0.005557 s | 0.004375 s |
| Source verification, 26 components, 7 alternating runs | 0.123326 s | 0.119482 s |
| Three concurrent bootstrap loads vs one shared load, 7 alternating runs | 0.073576 s | 0.023855 s |
| Synthetic process launch to menu prompt, 15 alternating runs | 0.010993 s | 0.010532 s |

The layout fixture verifies the same resulting identity. The source fixture
compares the same recovery metadata and rechecks the source identity. The
service fixture checks one load instead of three, while the actual feature
profiles and live health probes remain separate. The menu measurement omits
the target shell, installed registry and networked diagnostics. It does not
establish a target startup improvement. A separate synthetic parallel tree
scan was slower than serial scanning, so parallel traversal was not adopted.

Focused Linux tests cover the changed paths, tampering, migration from v68,
and menu output. The full local suite and physical tests were not repeated.
The existing GitHub regression workflow supplies consolidated coverage.

## Critical-path budget

The only measured complete target envelope remains 97.197 s. No physical
savings are claimed for this candidate. The two sequential stock checks alone
took 36.163 s, already 6.163 s beyond the entire 30 s limit. The internal
update contains a further 36.363 s outside those two checks. This difference
is a boundary calculation, not a sum of the overlapping phase timers.

The corrected tree walk, source checks and bootstrap imports reduce duplicate
work. The post-publication health work overlaps stock verification, so its
fixture saving is not an additive update-time saving. The measured offline
gains cannot justify a 30 s target estimate on ARMv7. A safe next step would
need evidence separating ROM fallback, presentation hash reuse, filesystem
latency and CPU contention during a necessary authorized operation. No new
physical profiling is authorized here. Until that evidence exists, budget the
full observed 97.197 s and treat both the 30 s update and 1 s startup as
unmet. Keep the two independent live stock checks and all recovery guards.

## State

Core 0.3.66-dev / recovery v69 is an offline candidate. Core 0.3.65-dev /
recovery v68 remains installed. No printer contact, installation, feature
cycle or hardware operation occurred. The candidate does not change the
stock checker, native files, service definitions or camera transport.
