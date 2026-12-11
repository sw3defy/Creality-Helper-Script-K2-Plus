# Creality K2 Plus Helper Script — Stock First development

## Current development checkpoint — 11 December 2026

**Master Assignment 02 is active.** The owner authorized controlled core
performance acceptance with motion, heat, CFS actuation, firmware changes, and
reboot still prohibited. The 0.3.33-dev/v35 update has not been installed: two
attempts were safely canceled before mutation after live stock checks took
255.868 s and 255.010 s. Source tracing found repeated full reference-library
verification in the routine presentation check. An offline-tested scoped
correction is now under review; no target timing has yet been established with
it. The target remains on the last verified 0.3.31-dev/v33 state until a new
package passes CI and fresh preflight.

The active development branch contains an offline core architecture redesign
Published source at `50bc90b` is core 0.3.33-dev / recovery v35 and its Actions
run `48776944361` passed on Python 3.9.25 and 3.15.2. The offline architecture
uses metadata-only menu startup, scoped feature checks, feature-only journaled
transactions, and feature-tree relocation during core update. The owner has
authorized physical performance acceptance. Two target update checks using
that earlier package took 255.868 s and 255.010 s and were safely canceled
before mutation. The current uncommitted correction keeps the live native
integrity checks but avoids rehashing the full captured reference library on
routine update checks; it still needs publication, CI, package verification,
and target measurement. See the project test register. Workstation timings do
not establish printer performance.

The dated 9 December status below is historical; its source version and
deployment checkpoint have been superseded.

## Development status — 9 December 2026

**Public installation and release remain disabled.** The active branch is
`development/stock-first`. No unfinished executable code has been merged into
`main`. Do not use cached or historical installers.

The current repository source identifies itself as `0.3.23-dev`; this is not
evidence that the same package is installed on the printer. For the latest
target observation, physical acceptance, and motion-incident hold, consult
[`agent-handover.md`](agent-handover.md) and the project test register.

## Current architecture

- Original Creality Moonraker remains authoritative on **7125**.
- Full Fluidd v1.38.1 uses **4408** in the development architecture, through
  the existing native nginx listener. Disabling or removing its reversible
  route must restore access to native Fluidd on 4408.
- Full Mainsail v2.19.0 uses **4409** in the development architecture.
- Creality Print keeps its original communication paths. Native touchscreen,
  macros, CFS, calibration, camera services, and motor protection retain
  priority.
- Camera Support is a separate Option 05. Its source now includes a narrowly
  scoped, reversible native nginx route transaction for Fluidd 4408, tracked
  by the feature registry and independent recovery. This is offline source
  readiness only; the owner-authorized route has not yet been applied on the
  printer. Physical camera acceptance remains incomplete.

Full Fluidd and Full Mainsail have prior physical installation and passive
browser evidence recorded in project knowledge. They are not blanket-accepted
for every workflow. Option 05's service has been observed installed, but live
camera rendering in both frontends remains unverified. A source-level
credential-handoff defect has been corrected offline; physical/browser
verification remains pending. The Home-Z motion incident remains unresolved
and continues to block physical motion and printing acceptance. Optional
features are not prerequisites for native printing.

The development menu now provides a bounded read-only Moonraker configuration
topology audit and redacts common credentials and private network identifiers
before showing the last 50 Klipper or Moonraker log lines. Its firmware
inspector reports the detected native version separately from build validation
and keeps that version visible when reference details are unavailable. These
are source and offline fixture results only; the audit does not validate config
semantics, service runtime, or physical behavior.

The Option 05 go2rtc configuration now reuses the historical native K2 camera
source through loopback port 8000 with Creality's `format=creality` handling.
The go2rtc API remains bound to loopback. This is an offline configuration
correction; target live-camera acceptance remains pending.

The camera viewer now requests an authenticated parent handoff without relying
on referrer data and detects video stalls for bounded automatic reconnection.
The offline candidate also provides a same-host, session-protected snapshot URL
from an advancing WebRTC frame, allowing the native webcam record to advertise
a snapshot endpoint to both frontends. Focused offline tests pass. Whether the
installed frontends provide a credential in every native authorization mode,
and target streaming/snapshot rendering, remain unverified; Option 05 is not
accepted. The Fluidd 4408 nginx route has focused transaction, exact-integrity,
and independent-recovery coverage. The owner has authorized the exact route
change and nginx reload, but it remains uninstalled while camera activation
recovery is corrected; native Moonraker remains unchanged.

## Historical verification on 3 December

- Latest full GitHub Actions regression: **293/293 passed, no skips** on both
  Python 3.9.25 and 3.15.2, run 47186300940 for commit
  `50ecb786515ed5976c28965dbae75fd75fb9b473`. The earlier local 291-test WSL
  result below is retained as historical environment evidence.
- Focused Fluidd/Mainsail route and lifecycle suite: **154/154 passed** on Python
  3.15.2, including actual bind mounts in an isolated Linux test environment.
  Two Linux integration tests verified simultaneous synthetic listeners for
  Fluidd on 4408, Mainsail on 4409, and Moonraker on 7125, and verified that the
  isolated Fluidd helper requires an explicit test port.
- The two WSL skips require Node.js; the six-test Fluidd authentication bridge
  suite passed on Windows Python 3.15.2 with Node.js 26.13.1.
- These are offline results. They do not prove target compatibility, native
  nginx integration, automatic reboot startup, or frontend behavioral parity.
- The subsequent Home-Z investigation remains unresolved. Physical motion and
  print acceptance remain suspended; see the current handover and test register.

## Stock First rules

Preserve original Creality firmware, configuration, calibration, native
services, macros, CFS, and recovery behavior. Prefer separately owned,
reversible add-ons. A justified camera-related nginx change must be narrowly
owned, transactional, integrity-checked, recoverable, and separately approved
before physical application. Keep verified and historical evidence distinct
in the [project knowledge](docs/project-knowledge/README.md).

The separate [Web Wiki](https://sw3defy.github.io/Creality-Helper-Script-Wiki-K2-Plus/)
contains current public status and historical guidance. Historical pages may
not describe the active development architecture; check their status notices
before following any operation.
