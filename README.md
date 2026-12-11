# Creality K2 Plus Helper Script — Stock First development

## Current development checkpoint — 11 December 2026

**Master Assignment 02 is active.** The owner authorized a controlled core
update; motion, homing, heating, calibration, printing, CFS actuation, firmware
changes, and reboot remain prohibited. Commit `b520d5f` passed CI on Python
3.9.25 and 3.15.2 and was installed as core `0.3.33-dev` / recovery `v35`.
The update preserved the approved reference and passed its operation-scoped
live, staged, and post-publication integrity checks, but took 198.346 seconds
(208.803 seconds through the ready menu), exceeding the 120-second maximum.
Target menu measurements were startup/metadata 0.891 s, render 0.035 s,
Fluidd submenu/return 0.192/0.022 s, and installed-feature display 0.008 s.
Mainsail and Camera health actions took 4.182 and 4.324 s; Fluidd health took
5.101 s and exceeded the 5-second maximum by 0.101 s. A focused corrective
candidate (`0.3.34-dev` / recovery `v36`) removes one duplicate post-check
ownership pass, removes a duplicate Klipper readiness request from frontend
health, and adds target phase timing for the unmeasured update work. It is not
yet published or deployed. Its final consolidated Ubuntu WSL/Python 3.14.4
suite passes 442 tests with four existing Node-dependent skips (24.199 s).
GitHub CI, package identity, and corrected target measurements remain pending.
These are printer measurements; workstation tests do not establish target
performance.

Earlier 0.3.33-dev candidates were safely stopped before publication after
live stock checks exceeded 120 seconds. The accepted scoped-check correction
from commit `b520d5f` was subsequently installed and measured as summarized
above. Historical attempts and their distinct outcomes remain in the project
test register; workstation timings do not establish printer performance.

The dated 9 December status below is historical; its source version and
deployment checkpoint have been superseded.

## Historical development status — 9 December 2026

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
