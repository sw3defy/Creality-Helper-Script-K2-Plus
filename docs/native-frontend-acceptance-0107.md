# TEST 01.07 — Stable camera and native frontend acceptance

This assignment continued from `57b42be` under the
[operation manifest](test-0107-operation-manifest.md). Frontend builds and
native Creality services remained unchanged.

## Camera failure and selected architecture

The original viewer tore down a working peer when its signaling socket went
away. Its next peer received an SDP answer but stayed in ICE `checking`,
with no selected candidate pair, inbound RTP packets, or decoded frames.
After a selective Fluidd disconnect, the same source producer's counters and
Mainsail's decoded frames kept increasing. That separates this browser-to-relay
ICE failure from loss of the native producer or an H.264 decoder stall.
During repeated retries, the relay temporarily reported up to five consumers
for two clients. The pinned go2rtc source ties removal of a WebRTC consumer to
peer closure. The trace did not establish the underlying ICE implementation
defect. A local TCP-only candidate test did not establish initial video.

Keep the native H.264 source and the shared WebRTC relay. The official iframe
camera configuration uses an independent player that keeps a working media
peer if only signaling closes. Actual peer failure or a frame stall after
playback causes the player to close its local peer and reinitialize its own
document. Reload waits for the browser to come online when it reports being
offline. The official dashboard stays open and the snapshot path continues
using the shared bounded still decoder.

## Bounded physical verification

| Test | Result |
|---|---|
| Signaling-only drop | Both feeds kept advancing in the same peer generation. Relay consumer count remained at two. |
| One peer replaced | Fluidd recovered without a dashboard refresh, while Mainsail's original connection and video continued. |
| Both peers replaced | Both recovered without a dashboard refresh. The two consumers were re-established and both ICE pairs carried RTP and decoded frames. |
| Simulated network interruption | A three-second Chromium offline window with forced peer teardown recovered automatically when online. Both decoded again within five sampled intervals. This was isolated to the diagnostic browser. |
| Owner-coordinated viewing | Fluidd and Mainsail both advanced 1920 × 1080 frames in six successive observation windows. The owner confirmed Creality Print live preview and confirmed that this stock touchscreen has no preview option. |
| Snapshot, refresh and browser restart | Both decoded 1080p JPEGs, made in 1.42 s and 4.10 s. Both displayed moving video after their ordinary refresh and a full Chromium restart. |
| Resource and native checks | One source and two consumers during viewing. The single native `webrtc_local` process sampled at 10.12–15.62% of one core and 13,776–15,832 KiB RSS, versus 10.24% and 12,536 KiB before the owner window. The trace's separate pre/post samples were 6.37% and 3.06%. All 22 readiness reads passed in the owner window. The retained checker, native Fluidd, Moonraker, and read-only CFS status passed after each run. |

These are short native process samples, with no measured worst case or
qualification of the workstation relay on the printer. The high-load HTTP
fragmented-MP4 result from TEST 01.06 remains rejected for production.

## Application workflows

Fluidd's official drag-and-drop handler and Mainsail's official File UI each
submitted one upload-only request and displayed the file. The fixture supplied
listing and a file-change notification with all writes intercepted locally.
Fluidd requested metadata once. An embedded thumbnail did not render in
either observed view. Each official console dispatched the synthetic command
with its parameter exactly once. These observations qualify the client
actions against the fixture, with native end-to-end behavior still open.

The native authorization and filesystem limits remain unchanged. The
user-management HTTP-only routes and reserved native directory denials were
preserved. Full native authentication and reconnect, settings persistence,
thumbnail rendering, macro visibility/grouping and parameter behavior,
and exactly-once dispatch through the real native UI remain unverified.

## Optional feature lifecycle

The dormant-file transaction has an exact feature namespace, root-owned
staging, a dedicated journal, atomic exchange, stock/native gates and chained
history. Package paths and bytes are validated before confirmation. Before
publication, the currently installed tree and the staged ownership manifest
must both verify. The independent recovery entry point can restore the prior
tree after interruption. Unknown files block removal. Offline fixtures
exercised interrupted install, update and removal, reference-byte preservation,
and existing interrupted core update recovery.

The transaction stages features in a disabled state. It has no production
menu caller. Runtime activation, service quiescence and the active-to-disabled
transition still need a validated handler for the camera component. Existing
devices require a separately verified migration to matching retained recovery
support before they can use the new transaction. No retained device bundle or
installation was changed in this assignment.

## Verification

The Linux core tests passed 211/211 on Python 3.9.25 and 3.15.2. BusyBox
shell checks and 11 Node tests passed with no skips. The [test register](project-knowledge/test-register.md)
records the remaining coverage. No result established a need to switch to
upstream Moonraker.

Implementation references include [go2rtc v1.9.14 WebRTC signaling](https://github.com/AlexxIT/go2rtc/blob/v1.9.14/internal/webrtc/webrtc.go)
and [Fluidd's file upload control](https://github.com/fluidd-core/fluidd/blob/v1.38.1/src/components/widgets/filesystem/FileSystemAddMenu.vue).
