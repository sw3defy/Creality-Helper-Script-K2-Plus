# TEST 01.06 — Native frontend and camera readiness

The original Creality Moonraker remained authoritative. This work continued
from `e7ab895`, reused TEST 01.04–01.05 and followed the
[operation manifest](test-0106-operation-manifest.md). Both official frontend
bundles remained unchanged.

## Core update and recovery

- The core update now verifies and stages existing optional file bytes, exact
  paths, metadata, versions and enabled/disabled states alongside the core.
  The registry confines optional files to `features/<feature-id>/`. The update
  derives directory ownership from exact registered files and verifies the
  existing tree again before publication. Approved references retain their bytes.
- A protected journal binds the old and incoming directory identities to the
  atomic exchange. The recovery path verifies the previous tree before restoring
  it. A Linux fixture exited immediately after the actual exchange. The next
  update restored the prior inode, feature files and registry, and cleared the
  journal. An existing static Complete Uninstall interruption fixture also
  removed registered optional paths without removing the retained reference.
- These are offline results. Feature install, update and disable orchestration,
  active-service quiescence, and migration of an existing device's retained
  independent recovery bundle remain open. The existing Complete Uninstall
  requires matching installed and retained recovery versions. A core package
  that changes those files needs a verified migration before target adoption.

## Camera

Both unmodified clients support their official iframe camera type. The
workstation route served an independent receiver that retries signaling with a
fresh peer and detects a stalled decoder. The relay continued using the native
Creality WebRTC source and the shared bounded JPEG snapshot. No camera access
was added to native nginx, service definitions or startup.

On the owner-observed run, both browsers displayed live 1080p video throughout
the sustained window and resumed on refresh and after restarting Chromium.
One producer and two relay consumers were observed. First frame times were
4.10 s and 8.45 s. JPEGs arrived in 1.61–1.78 s. The three short concurrent
`webrtc_local` samples were 2.58–7.74% of one core and 11,800–11,988 KiB RSS
versus 1.08% and 10,772 KiB before the run. All 21 native readiness reads
passed. The owner reported live Creality Print video and normal touchscreen
operation. The owner additionally reported axis movement and homing. The
automation issued no motion or homing commands. A separate touchscreen live
video observation was not recorded explicitly.

In the signaling forced-drop runs, new WebRTC sessions reached the relay and
received SDP answers, but neither client's video returned automatically in
the observed window. Both came back on refresh. Receiving an SDP answer does
not establish ICE/media recovery. The fault is narrowed beyond a missing
browser retry; the exact cause of the media-path failure remains open.

The HTTP fragmented-MP4 trial retained the same native source and used H.264
without encoding another stream. Both frontends automatically displayed video
again after the diagnostic closed their local media transfers, and after a
three-second simulated browser network loss. Both decoded after a full
browser restart. Neither had decoded video at the ordinary refresh checkpoint
in that trial. Both sustained frame counters stalled or reset during that
trial. Two short `webrtc_local` samples reported 52.94–60.75% of a CPU core
and 17,280–20,028 KiB RSS, versus 8.80% and 11,092 KiB before the browser run.
All 16 native readiness reads passed. These results establish bounded HTTP
recovery, with sustained playback, refresh reliability and performance still
blocking production acceptance.

The official go2rtc v1.9.14 Linux ARM artifact matched the publisher release
SHA-256 and was identified as a statically linked 32-bit ARM EABI5 executable.
No target execution was attempted. The tested supervisor and still decoder
are workstation components. A confined target process, authenticated client
access, decoder dependency, storage/runtime limits and transactional recovery
remain release gates. The timing samples measure startup and snapshot delivery,
with no end-to-end video latency claim.

## Application workflows

The native HTTP-only authorization routes and reserved-path responses from
TEST 01.05 remain authoritative. No permission override was added. The
offline browser harness exercised application widgets against a fully
intercepted fixture. During exploration Fluidd's single-file shortcut sent
an upload with `print=true`. The harness refuses that request. The
upload-only widget did not become available in either synthetic fixture
under the tested setup, so the real upload-only workflow remains blocked.
This result does not establish a native upload failure. No print or
write reached the printer. Native login and authenticated reconnect, app
settings persistence, thumbnail rendering, macro grouping/visibility,
parameter behavior and verified single native dispatch remain open.

The transport-only fixture from TEST 01.05 continued to pass for both browser
origins. It does not establish that the real applications' UI workflows pass.

## Regression and disposition

- **PASS (offline):** 210 tests on Linux Python 3.9.25 and 3.15.2, BusyBox
  shell syntax and nine Node tests. No skipped tests were reported.
- **PASS (target reads):** the retained stock checker exited zero before
  and after each viewing scenario. Native Fluidd and Moonraker returned 200,
  Klipper was ready, print state returned standby and the CFS status object
  remained readable. The diagnostic listeners and per-run configurations
  were removed.
- **BLOCKED (production):** native Moonraker has confirmed transport
  differences, but the evidence does not establish that replacement is
  necessary. A replacement would need to preserve the installed firmware
  behavior, permissions, native CFS and preview parity, stock integrity and
  independently verified rollback. The candidate remains parked.

Sources include [Fluidd camera types](https://docs.fluidd.xyz/features/cameras/),
[go2rtc v1.9.14](https://github.com/AlexxIT/go2rtc/releases/tag/v1.9.14)
and the [go2rtc player protocol](https://github.com/AlexxIT/go2rtc/blob/v1.9.14/www/video-rtc.js).
