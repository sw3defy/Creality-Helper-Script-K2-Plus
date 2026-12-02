# TEST 01.05 operation manifest

| Scope | Authorized action |
|---|---|
| Workspace | Reuse pinned frontend and camera tools. Add an independent camera component, focused synthetic tests, diagnostic measurements and project knowledge. Publish verified commits to `development/stock-first`. |
| Synthetic environment | Use disposable loopback HTTP and WebSocket services, generated media and synthetic G-code. Test upload and command delivery only against these services. |
| Native inspection | Use the pinned SSH identity to read native listener state, selected source facts, service status and integrity. Forward only approved, read-only API requests. Retain sanitized outcomes without private device data. |
| Physical viewing | Use one bounded camera session from a workstation relay. Run official frontends on isolated loopback origins. Observe startup, simultaneous viewing, per-client frame progress and recovery, and sample printer resource use. Close viewers if native readiness degrades. |
| Vendor preview | The owner can observe the touchscreen and Creality Print during an agreed bounded concurrent-viewing window. This does not require motor, print or CFS commands. |
| Owned camera component | Start the pinned camera dependency with an explicit configuration in private workstation storage. Disallow RTSP, constrain API and media listeners to loopback, and shut down only the process started by the component. Never proxy Klipper or expose Moonraker write methods through the camera component. |
| Protected state | No printer file writes, package installs, stock service restarts, hardware commands, Moonraker replacement, menu unlock, public installer or release changes. Approved references, native buffers and private firmware remain outside Git. |
| Acceptance | Native ownership and independent stock verification follow the final camera test. A workstation process passing its tests does not establish an integrated printer install, update or recovery. |

Use the [pinned workstation inputs](test-0104-operation-manifest.md#reproduce-the-diagnostic)
from TEST 01.04. The optional extended mode adds bounded live performance and
interruption checks. It is separate from the offline browser fixture, which
blocks non-fixture network traffic and accepts no native origin.

```powershell
node --test frontend-diagnostics/*.test.cjs
node frontend-diagnostics/offline-browser-paths.cjs $diagnosticWorkspace $browser
$env:K2_DIAGNOSTIC_EXTENDED = '1'
node frontend-diagnostics/camera-probe.cjs $diagnosticWorkspace $nativeOrigin frontend-diagnostics/native-browser.cjs $diagnosticWorkspace $nativeOrigin $browser
Remove-Item Env:K2_DIAGNOSTIC_EXTENDED
```

In extended mode use the enrolled pinned SSH identity to collect optional
process metrics. Start vendor previews only in the confirmed concurrent
window. The interruption closes only the temporary browser camera sockets,
and the browser restart closes only the diagnostic browser process.
