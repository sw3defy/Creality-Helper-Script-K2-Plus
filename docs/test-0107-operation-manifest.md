# TEST 01.07 operation manifest

| Scope | Authorized operations |
|---|---|
| Workspace | Reuse pinned frontend and camera dependencies. Instrument the independent camera player and relay, test lifecycle changes with Linux fixtures, and document verified results. |
| Printer | Use pinned root SSH and native HTTP reads for independent stock and readiness checks. Open one native camera source through the private workstation relay. |
| Camera faults | Close temporary workstation client connections one at a time and, if safe, together. Compare ICE, RTP, decoder and go2rtc source counters. Stop viewing if native services degrade. |
| Data handling | Retain only bounded, numeric or enumerated observations. Keep SDP, ICE addresses, recording contents, access tokens and device identifiers out of reports and Git. |
| Frontend actions | Allow native reads only. Execute upload, settings and command tests against fixtures with all external writes blocked. No print, motion or CFS commands. |
| Protected state | No printer component installation, hardware operations, native service restarts, retained bundle changes on the printer, menu unlock or executable release. |

Reuse the [pinned workstation inputs](test-0104-operation-manifest.md#reproduce-the-diagnostic).
For the focused trace set `K2_DIAGNOSTIC_EXTENDED`, `K2_RECOVERING_CAMERA`,
and `K2_CAMERA_TRACE` to `1`. The trace uses an isolated Chromium offline
window in addition to selective teardown. For owner viewing, omit the trace
flag and set `K2_OWNER_PREVIEW=1`. Keep the camera and stock outputs together
in private development storage.
