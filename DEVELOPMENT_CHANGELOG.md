# Development changelog

This log records verified development milestones on `development/stock-first`.
It is not a public release history. Executable publication and public
installation remain disabled.

## 2026-12-03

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
