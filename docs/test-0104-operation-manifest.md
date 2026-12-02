# TEST 01.04 operation manifest

| Scope | Authorized action |
|---|---|
| Workstation | Download the exact official Fluidd and Mainsail assets, verify the previously recorded digests, and run fresh browser profiles on two loopback origins. |
| Native API | Forward only explicitly allowed reads to the existing native Moonraker origin. Refuse HTTP mutations and unapproved JSON-RPC methods locally, including unrecognized requests and batches. Keep feature and hardware commands out of the native target. |
| Camera | Read existing native nginx routes and camera process counters. Try the native stream and snapshot routes first. If they fail, a single temporary workstation go2rtc process may open the already documented Creality camera viewing connection using media signaling only. Bind its API and browser listener to loopback. A separate fixture mode may provide an official webcam record to the browsers without storing it on the target. |
| Target | Use pinned root SSH for bounded read-only inspection. No printer-side frontend files, proxy, packages, startup hooks, or configuration changes are required for workstation browser validation. |
| Data and cleanup | Use ephemeral browser state. Retain sanitized method names and outcomes, aggregate counters and test results. Keep responses, frames, private paths, credentials and identifiers out of Git. Close browsers and workstation listeners at the end of each run. |
| Production | Retain native Moonraker as the authoritative service. Keep the upstream candidate and optional menu locks. A production gap fix requires a separate ownership and recovery review. |

## Reproduce the diagnostic

In a private workstation directory, verify the release archives, extract each
archive into `fluidd/` or `mainsail/`, and install the pinned Node diagnostic
dependencies there. Run the scripts from the repository root with a local
Chromium-based browser executable and the explicitly authorized native origin.
Keep output and target credentials or addresses in private storage.

| Input | SHA-256 |
|---|---|
| Fluidd v1.38.1 distribution | `eea2b7e95dbe4b1ddec4fc97547a36fd8aeac411070ad86f6cd77d67ddb57bc6` |
| Mainsail v2.19.0 distribution | `c4d9d96f89851c6ae0709c2f20725447f3fe8c57cf193869b0083441bd93378a` |
| go2rtc v1.9.14 Windows AMD64 archive | `dd4167d75cb04abe618855b7c71f8658bd009f60c1a71835d134d2c11c939907` |
| FFmpeg 8.1.2 Windows essentials ZIP | `db580001caa24ac104c8cb856cd113a87b0a443f7bdf47d8c12b1d740584a2ec` |

```powershell
npm --prefix $diagnosticWorkspace install --save-exact playwright-core@1.58.2 ws@8.19.0
node --test frontend-diagnostics/read-policy.test.cjs
node frontend-diagnostics/native-api.cjs $nativeOrigin
node frontend-diagnostics/native-browser.cjs $diagnosticWorkspace $nativeOrigin $browser
node frontend-diagnostics/camera-probe.cjs $diagnosticWorkspace $nativeOrigin frontend-diagnostics/native-browser.cjs $diagnosticWorkspace $nativeOrigin $browser
```

For the last command, place `go2rtc.exe` under `camera/` within the private
directory and `ffmpeg.exe` directly in that directory. Optionally point
`K2_DIAGNOSTIC_SSH_KEY` at the enrolled workstation identity to collect native
process counters through SSH with the existing host-key pin. Run only on an
authorized target. This bench setup is restricted to loopback and uses an
IPv4 native origin. It has no production authentication or deployment role.
