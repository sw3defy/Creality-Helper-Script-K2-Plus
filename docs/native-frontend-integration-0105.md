# TEST 01.05 — Native frontend and camera integration

Native Creality Moonraker API 1.0.5 remains the authoritative service for
official Fluidd v1.38.1 and Mainsail v2.19.0. This test extends
[TEST 01.04](native-moonraker-frontend-compatibility.md) under the
[operation manifest](test-0105-operation-manifest.md). It reused the pinned
bundles and historical deployment and camera reports. The native Fluidd
release comparison and original native camera route survey were not repeated.

## Compatibility findings

| Area | Outcome |
|---|---|
| Fluidd user and user-list WebSocket calls | Native source explicitly registers both routes as HTTP only, explaining the native -32601 responses. A translation would need the same authenticated identity and token semantics for HTTP and WebSocket. The read-only diagnostic has no such equivalence and keeps the original response. |
| Mainsail directory HTTP/JSON-RPC 403 | Both transports denied `config_examples` and `docs`. Direct HTTP on printer loopback classified both as reserved. Native source checks reserved paths during directory reads. `gcodes`, `config` and `logs` all succeeded, so no change is needed for routine discovery of those roots. Preserve the native denials. |
| Settings and persistence | The prior live test's setting writes were policy refusals in the diagnostic; native write behavior remains unknown. A browser transport fixture persisted a setting across reload. This does not establish that either application's real setting workflow is compatible. |
| Upload, file notifications and thumbnails | Native source registers a file-list notification. The synthetic browser transport test uploaded harmless text, received one fixture notification and decoded a fixture PNG. Both official bundles were loaded, with the transactions driven by the test. Actual app UI write workflows and native upload/file-change behavior remain unverified. |
| Native macro controls | Reuse the native inventory of 94 macros and five underscore-prefixed entries. A synthetic browser request with a parameter was dispatched once to an authenticated fixture; the unauthenticated attempt was refused and never dispatched. The test does not establish real macro groups, per-client visibility, or hardware command behavior. |
| Authentication and connection recovery | Read-only dashboard connections recovered on page refresh. Native credential, expired-session and authenticated reconnect behavior still require a test on a fixture with equivalent native authorization. The camera relay's own loopback credential protects media access only. |
| Native MJPEG | nginx proxies the four routes to ports 8080–8083. None was listening in the live target socket table. The native WebRTC service on port 8000 was listening. This explains the previously observed 502s without inferring that the native camera failed. |

No runtime authentication or file-access shim was justified by these results.
The authentication transport difference is real. A production solution would
need provenance for the native identity across the WebSocket and HTTP
request and must preserve native rejections. Native settings writes, uploads,
and hardware commands were not attempted.

## Camera component and performance

The separately supervised workstation camera process receives the native
Creality WebRTC stream once. Official client camera surfaces consume the
original H.264 stream through go2rtc without a video re-encode. The diagnostic
injects a known test camera record only after Moonraker returns a successful
empty webcam list. It keeps both official bundles unmodified.

The repackaged relay verifies both executable digests, starts with a private
per-run configuration and constrains API, TCP and UDP media to loopback.
Only four required backend routes are enabled. A per-run credential is
required even on loopback and stays on the server side. The supervisor stops
its own process and removes its exact configuration. There is no native
nginx or startup dependency. The relay is a workstation candidate.

The native H.264 stream has no usable direct JPEG endpoint in the existing
relay. Both browsers did generate a 1920 × 1080 JPEG from already decoded
video using canvas. That can avoid a separate decode for an in-browser still,
but it does not supply the standard HTTP snapshot URL used by unmodified
frontends. The component retains a single, bounded, on-demand FFmpeg decode
with a one-second shared cache for that URL. It returns an error when the
decode fails.

In the first extended live run both browsers decoded about 15 frames per
second over six successive 10-second windows, with one source and two
consumers. Time from page navigation to first decoded frame was about 7.5 s
in Fluidd and 8.6 s in Mainsail. Both decoded the shared JPEG about 1.65 s
after requesting it. In short target samples, `webrtc_local` rose from 1.70%
to 2.90% of one core and from 10,772 to 11,800 KiB RSS. Process counts were
steady, and 23 native readiness checks passed. These measurements vary from
TEST 01.04 and do not establish end-to-end image latency or a production upper
bound. Both browsers resumed playback after refresh and both failed to
resume automatically in the bounded signaling interruption test.

The final authenticated relay run again reported one producer and two
consumers. All six client frame windows advanced, both browsers displayed
1080p snapshots in 1.49–1.65 s, and both decoded video after fully restarting
the browser process. First-frame times were 3.58 s and 8.33 s. Three short
`webrtc_local` samples during playback reported 2.56–3.73% of one core and
11,800 KiB RSS, versus 1.39% and 10,772 KiB before the browser run. All 24
readiness checks passed. Both clients again failed the automatic camera
signaling recovery test.

## Acceptance and recovery

The workstation prototype was exercised separately from the Helper Script
install. Its private config and process are scoped to one run. The accepted
core ownership and reference history verified after the final sustained test.
The installed approval matched the retained copy and the independent checker
exited zero. Native Fluidd and Moonraker returned 200, Klipper was ready, the
printer reported standby, and the CFS status object remained readable. The
diagnostic listeners and private per-run configuration were removed. The
printer's registry contains no new optional feature.

The offline core regression suite passed 208/208 on each of Linux Python
3.9.25 and 3.15.2, and the archived shell sources passed BusyBox syntax
validation. Six focused Node tests passed. A separate local test against the
pinned go2rtc executable verified a 401 without the media credential, a 200
with it, a 404 for the disabled configuration endpoint, and idempotent
supervisor cleanup.

Production lifecycle integration remains blocked. An accepted target package
needs a deployment model for the relay, verified authentication and camera
reconnection, and an exact ownership manifest. Install, update and disable
then need journaled acceptance with independent recovery and history before
Complete Uninstall can cover the component. The current core publishes a
core-owned registry on update. It needs a reviewed feature-preservation
transaction before an optional package can survive a core update. Merely
adding an ownership entry would leave that path unverified.

Vendor preview coexistence requires observing touchscreen and Creality Print
while both official frontends are actively viewing. Native status checks and
the camera source working during the browser run do not establish that the
vendor previews work concurrently.

Primary references include the [Moonraker file API](https://moonraker.readthedocs.io/en/latest/external_api/file_manager/),
[Moonraker authorization](https://moonraker.readthedocs.io/en/latest/external_api/authorization/),
[go2rtc WebRTC](https://go2rtc.org/internal/webrtc/) and
[go2rtc v1.9.14 snapshot requirements](https://github.com/AlexxIT/go2rtc/blob/v1.9.14/internal/mjpeg/README.md).
