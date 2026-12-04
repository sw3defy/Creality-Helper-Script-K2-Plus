# TEST 01.10A — Mainsail native API proxy correction (4 December 2026)

## Root cause

The installed Full Mainsail 2.19.0 server on port 4409 served static SPA content
for Moonraker paths and `/websocket`. Requests such as `/server/info` and
`/printer/info` returned the Mainsail HTML document with HTTP 200, and the
WebSocket route did not reach Moonraker. Mainsail correctly derived its
connection origin from port 4409, but that listener had no native Moonraker
forwarding. This was the direct cause of the “Cannot connect to Moonraker” page.

## Correction

The independently owned Mainsail server now forwards the supported native
Moonraker HTTP route prefixes to `127.0.0.1:7125` and tunnels `/websocket`
including the HTTP upgrade and bidirectional frames. It preserves client
authentication, origin, request identifiers, native responses and errors, and
does not retry or replay requests. Static frontend routing remains in the same
service. No native nginx, Moonraker, Klipper, Creality, or Fluidd files were
changed.

The server health endpoint now depends on successful read-only native API
health queries. Option 04 dispatch refreshes frontend health after lifecycle
actions so it does not leave a stale `AVAILABLE` label.

## Evidence

| Check | Result | Scope |
|---|---|---|
| Focused offline regression | **PASS: 19/19** on Python 3.15.2 and 3.9.25. Includes HTTP/WebSocket forwarding, auth/origin preservation, exactly-once forwarding, synthetic native API responses, health checks, and menu status refresh. | Synthetic/local tests; no target behavior implied. |
| Production update | **PASS:** the production Option 04 update completed and the ownership state was verified. The installed server SHA-256 matched the reviewed core payload (`7e96872b5a9b8f11fb091818a4b6b9a8bc1b1f13548edd845571ba6621077a64`). | No native service or native file was changed. |
| Target HTTP routing | **PASS:** port 4409 `/server/info`, `/printer/info`, and `/printer/objects/list` returned Moonraker JSON. `/healthz` returned healthy. Native Moonraker 7125 and Fluidd/native routing on 4408 returned HTTP 200. | Read-only checks. |
| Target WebSocket | **PASS:** a read-only WebSocket client through 4409 received `server.info` (Klippy connected/ready), `printer.info` (ready), and `printer.objects.list` (143 objects, including 94 native macro objects). | No G-code or hardware-affecting method was sent. |
| Official Mainsail browser | **PASS within observed scope:** the separate Codex in-app browser loaded the Full Mainsail dashboard; it displayed standby state, live temperatures, file metadata, and native macros. | No movement, homing, heating, calibration, printing, or CFS action was used. This is not complete Mainsail feature acceptance. |
| Native/Fluidd non-regression | **PASS within observed scope:** Moonraker 7125 and the API route on 4408 remained healthy during/after Mainsail update. Stock integrity passed in the production menu preflight/update checks. | No full Fluidd workflow was repeated. No reboot was performed. |

The menu's post-action read-only status refresh then stalled in kernel I/O wait
while scanning the captured reference filesystem. It held no transaction lock
or recovery journal after the successful update. Only that completed menu/check
process was terminated; Mainsail's independently supervised service remained
healthy. An earlier unrelated interactive bootstrap process had no operation
lock and was left untouched because its ownership/purpose was uncertain.

## Files and limitations

The implementation/test changes in this checkpoint are in
`features/mainsail/server.py`, the feature lifecycle/bootstrap/recovery/mount
modules, the menu dispatcher, and their focused regression tests. This report
records target evidence. Existing unrelated working-tree edits were preserved.

Mainsail native API connectivity is verified. Full application acceptance,
automatic startup across a physical reboot, broad upload/settings/history
workflow acceptance, and camera acceptance remain separate checks. No target
compatibility is inferred from desktop tests alone.
