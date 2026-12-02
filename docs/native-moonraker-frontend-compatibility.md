# TEST 01.04 — Native Moonraker compatibility

The verified target ran native Creality Moonraker API 1.0.5. Official Fluidd
v1.38.1 and Mainsail v2.19.0 were exercised in fresh Edge profiles on separate
workstation loopback ports. Both used the same native Moonraker through the
read-only diagnostic relay. Native Moonraker remains authoritative. The
upstream replacement candidate and the six ARMv7 wheel investigations are
parked, with the candidate files retained.

The native Fluidd v1.30.0-f3e4ac3 comparison was reused from the accepted
153/153 file result. Prior camera records established the Creality WebRTC
source and go2rtc integration. Historical approaches that modified nginx,
startup or frontend assets were excluded. The named TEST02.30, TEST03.06,
MR46H and MR46L records could not be located in the accessible project and
local reference material searched. No new conclusion is attributed to them.

## Compatibility matrix

| Capability | Fluidd v1.38.1 | Mainsail v2.19.0 | Native response and limits |
|---|---|---|---|
| HTTP and WebSocket startup | PASS | PASS | Native server info and connection identification succeeded. Both dashboards mounted and received status notifications. |
| State and temperature subscriptions | PASS | PASS | Native subscribe returned 143 recognized objects, including temperatures and print statistics. Both dashboards displayed state and temperatures. |
| Browser refresh | PASS | PASS | Both dashboards remounted without a persistent disconnected state. Forced network loss and automatic retry timing were outside this check. |
| Native readiness | PASS for observation | PASS for observation | Klippy reported ready, print state standby and idle timeout Ready. This does not establish physical idle or print-start acceptance. |
| Macro discovery | PASS for inventory | PASS for inventory | Native API returned 94 macro objects, including five underscore-prefixed entries. Both rendered a macro panel. Fluidd requested G-code help and native Moonraker reported 234 described commands. Per-macro parameter handling, UI grouping and the five visibility behaviors were not individually verified. |
| File listing | PASS for the tested reads | PARTIAL | Dedicated native G-code list returned four entries. Fluidd also received 11 entries from a general file-list request. Mainsail's files page mounted. Some directory calls returned native 403, while other calls succeeded. The specific denied roots were not captured in sanitized output. |
| File metadata and thumbnails | Metadata API PASS, thumbnails unverified | Metadata API PASS, thumbnails unverified | All four existing G-code metadata requests returned 200. None included thumbnail references, so thumbnail rendering was not tested. |
| Upload, file changes and print controls | BLOCKED for live validation | BLOCKED for live validation | The diagnostic refuses writes. Synthetic policy tests cover refusal. Official browser upload handling and hardware execution were not demonstrated. |
| Print history | PASS for list and totals | PASS for list and totals | Native returned history and totals to both clients. The Mainsail history page also mounted. Editing, deletion and exports were not verified. |
| Frontend settings | PARTIAL | PARTIAL | Native Fluidd namespace and a stored item were readable; native Mainsail namespace was absent and item lookup returned 404. Both tried to write settings during startup; those requests were refused locally. Persistence and migration remain unverified. |
| Authentication | INCOMPATIBLE for two WebSocket calls; full flow unverified | Full flow unverified | Fluidd received native JSON-RPC -32601 for `access.get_user` and `access.users.list`. Related HTTP reads returned 200, but semantic and authorization equivalence was not established. The diagnostic uses the workstation's existing network access and does not forward credentials. |
| Camera discovery and native MJPEG | FAIL | FAIL | Native webcam list returned zero records. Existing native nginx routes `/webcam/`, `/webcam2/`, `/webcam3/` and `/webcam4/` each returned HTTP 502 for both streaming and snapshot requests. |
| Camera startup, live playback and refresh via the diagnostic fixture | PASS | PASS | Both official clients decoded advancing 1920 × 1080 frames from the live native Creality feed. Both decoded live video again after refreshing. |
| Snapshot via the diagnostic fixture | PASS | PASS | Both browsers decoded a 1920 × 1080 JPEG generated from the real stream. The relay's direct JPEG endpoint returned 500, so the diagnostic used one shared bounded FFmpeg decode for overlapping snapshot requests. Native MJPEG snapshot remains unavailable on the tested routes. |
| Simultaneous viewing | PASS for both official browsers | PASS for both official browsers | A single workstation go2rtc process served one source producer and two browser consumers. This demonstrates concurrent use of the native camera source. Native touchscreen and Creality Print previews were not independently observed during the same session. |

Both browser runs recorded four page errors per client in the summarized
evidence. The raw errors were not retained in the report, and their cause and
user-facing effect remain undetermined. Local policy refusals are distinct
from native HTTP or JSON-RPC errors.

## Native camera resource sample

The three-second samples compare pre-browser activity after the media readiness
probe with both browsers actively decoding video. CPU is expressed as a
percentage of one target core. RSS is per process group, including shared pages.

| Target process | Count before / during | CPU before / during | RSS KiB before / during |
|---|---:|---:|---:|
| `cam_app` | 1 / 1 | 0.49% / 0.26% | 16,272 / 16,272 |
| `webrtc_local` | 1 / 1 | 16.74% / 58.51% | 13,840 / 12,848 |
| `webrtc` | 1 / 1 | 0% / 0% | 3,332 / 3,332 |
| `nginx` | 2 / 2 | 0% / 0% | 5,112 / 5,112 |

No target go2rtc, MJPEG streamer or camera watchdog process was detected.
The WebRTC CPU increase warrants checking sustained load and coexistence
with vendor previews before production acceptance. The measurements do not
isolate the incremental cost of each browser.

## Camera diagnostic and lifecycle

Use the [operation manifest](test-0104-operation-manifest.md) for boundaries.
The optional camera fixture supplies a webcam entry using the frontend's
official camera support after an actual successful empty webcam-list response.
It does not change the native database or edit either official frontend.
The native `/call/webrtc_local` camera route remains the video source. The
fixture delivers the actual stream and generated still, with separate evidence
for what native Moonraker returned. The local process exits with the test.

A production camera solution still needs its authentication model, independent
ownership, runtime lifecycle and recovery verified. The diagnostic is not in the
Helper Script package and optional features remain locked. Other behavior
observed here requires no demonstrated production shim. Evaluate settings
persistence and path permissions with synthetic fixtures before proposing any
extra state. Do not mask native authorization errors or route write operations
through this diagnostic. Hardware commands must remain native and need their
own acceptance.

Post-test checks passed on the target. Core 0.3.1-dev ownership verified, the
private reference manifest matched its history records, and the installed
approval bundle matched the independent retained copy. The independent stock
integrity checker exited zero. Native Moonraker and native Fluidd returned
HTTP 200, Klipper remained ready, print state remained standby, and the native
CFS status object remained readable. The CFS check did not initiate or verify
mechanical operations.

Official references include [Fluidd v1.38.1](https://github.com/fluidd-core/fluidd/releases/tag/v1.38.1),
[Mainsail v2.19.0](https://github.com/mainsail-crew/mainsail/releases/tag/v2.19.0),
[Fluidd camera configuration](https://docs.fluidd.xyz/features/cameras/),
[go2rtc v1.9.14](https://github.com/AlexxIT/go2rtc/releases/tag/v1.9.14).
