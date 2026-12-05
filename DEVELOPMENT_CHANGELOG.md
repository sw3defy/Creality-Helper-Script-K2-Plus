# Development changelog

## 0.3.19-dev — 5 December 2026

- Recovered the original Helper Script's K2 Plus camera source from historical
  `scripts/camera.sh` and its `#format=creality` correction. The owned go2rtc
  package now uses the native `webrtc_local` relay through loopback port 8000,
  while keeping go2rtc's API on loopback port 1984. No camera engine or official
  frontend was replaced. Two focused Python 3.15.2 configuration regressions
  pass. Target execution, authenticated browser media, snapshots, reconnection,
  and resource acceptance remain unverified; Option 05 stays blocked.

## 0.3.17-dev — 5 December 2026

- Added exact registered procd resources for Camera Support to the V3 integrity
  checker's allowlist. Target evidence showed the first activation failed its
  post-enable stock check because only Fluidd and Mainsail were recognized;
  the camera init service and boot links were rejected. Together with the
  0.3.16-dev recovery ordering correction, this enables a safe retry. Added a
  regression that accepts only the three exact camera service paths. Recovery
  support advances to v22. Physical camera startup and browser acceptance are
  pending.

## 0.3.16-dev — 5 December 2026

- Corrected interrupted procd recovery so it restores only the active service
  resources recorded in the ownership registry before validating/publishing a
  rollback, then removes those exact resources after the disabled registry is
  committed. This fixes a camera enable rollback that previously stranded an
  active registry and pending journal. Added a camera regression reproducing
  missing registered init and boot-link files. Recovery support advances to
  v21. Physical recovery, camera startup, browser streaming, reconnection, and
  resource acceptance remain pending.

## 0.3.15-dev — 5 December 2026

- Corrected Option 05 webcam registration for the installed Creality Moonraker
  API, which stores webcam records by name and omits upstream `uid`, `enabled`,
  and `extra_data` fields.
- Camera disable/removal now removes only the exact registry-owned native row;
  interrupted recovery leaves the feature disabled and reconciles the row by
  native name/fields. Recovery support advances to v20 and can clean the exact
  legacy pending transaction created by the 0.3.14 attempt.
- Target migration, go2rtc execution, browser streaming, reconnection, and
  resource acceptance remain pending Linux CI and physical verification.

This log records verified development milestones on `development/stock-first`.
It is not a public release history. Executable publication and public
installation remain disabled.

## 2026-12-03

- Corrected the production menu dispatcher so Option 04 invokes the existing
  Mainsail v2.19.0 lifecycle, reports installed/healthy status from its exact
  4409 service profile, and uses the existing native-stock preflight and
  recovery transaction. Advanced the next core package to 0.3.8-dev so it is
  distinct from the already installed 0.3.7-dev package. Target deployment
  remains pending owner approval; no printer was contacted.
- Revised the physical acceptance procedure to install Mainsail first on 4409
  while leaving the current 4408 presentation untouched. Any required
  core/recovery migration, Fluidd route mutation, removal, or reboot needs
  separate approval. Current source uses retained recovery store v9; the last
  recorded target state was v8 and requires a live read-only check after the
  owner approves printer contact.
- Verified Actions run 47186300940 on commit
  `50ecb786515ed5976c28965dbae75fd75fb9b473`: Python 3.9.25 and 3.15.2 each
  passed all 293 regression tests with no skips.

- Implemented offline integration of the reversible Full Fluidd presentation
  on the existing native nginx listener at port 4408. The feature transaction
  publishes a reference-bound native/public tree descriptor; the owned service
  waits for native Moonraker/nginx readiness, verifies the route, and restores
  native Fluidd during disable, update, removal, core update, and recovery.
- Corrected canonical tree digest ordering and an omitted HTTP client import.
- Expanded synthetic regression coverage for ownership, service health,
  recovery, mount restoration and disabled-feature behavior.
- The target-side nginx/procd/filesystem acceptance remains pending. Printer
  operations are suspended under the unresolved motion-incident safety hold.
- Added a development-only GitHub Actions regression workflow for Python
  3.9.25 and 3.15.2. It runs only for the development branch and does not
  publish packages or releases.
- Full Fluidd (4408), Full Mainsail (4409), and native Moonraker (7125) remain
  the current port requirements. Historical native Fluidd 8090 and legacy
  Full Fluidd 8088 instructions are superseded.

- Final rerun: 154/154 focused tests passed; the full suite ran 291 tests with 289 passed and 2 Node-dependent skips on both Linux Python 3.9.25 and 3.15.2.

- Added and passed two synthetic port regressions, including a concurrent-listener integration check for Fluidd 4408, Mainsail 4409 and Moonraker 7125.

- Removed the Fluidd helper's implicit 8088 default; it now requires an explicit isolated listener port.
