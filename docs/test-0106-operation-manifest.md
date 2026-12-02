# TEST 01.06 operation manifest

| Environment | Operation and boundary |
|---|---|
| Workspace | Modify the core update and its synthetic tests, add independent camera diagnostics and update project knowledge. Publish only to `development/stock-first`. |
| Synthetic core | Use private Linux fixture installs, registered feature files, approved reference fixtures and interruption hooks. Verify file bytes, metadata, ownership, prior-tree recovery and history. |
| Browser | Run the exact official bundles. Exercise disconnects and harmless writes on isolated fixture routes. Live diagnostic routes remain read-only. |
| Target | Use pinned root SSH and native HTTP reads for independent stock integrity, service health and CFS status. Stage no production component. Close isolated viewing on degradation and verify cleanup. |
| Camera | Reuse the native WebRTC source through one authenticated loopback relay. Change only the disposable player or diagnostic transport. Fault injection must remain within the workstation. |
| Owner observation | Check touchscreen and Creality Print previews during a coordinated concurrent viewing window. No movement, CFS operation, calibration or printing. |
| Protected state | Preserve all native files, services and reference captures. Do not install an optional feature or unlock options without separate authorization. |

The browser fault modes are isolated to the diagnostic. With
`K2_DIAGNOSTIC_EXTENDED=1` and `K2_RECOVERING_CAMERA=1`, the official
frontends use the independent iframe player. Adding
`K2_CAMERA_HTTP_STREAM=1` selects the HTTP H.264 trial. Adding
`K2_OWNER_PREVIEW=1` instead provides a longer observation window, with
fault injection disabled. Use the private inputs and pinned tools from the
[TEST 01.04 manifest](test-0104-operation-manifest.md).

Run `node --test frontend-diagnostics/*.test.cjs frontend-diagnostics/*.test.mjs`
for local transport and viewer tests. The standalone
`offline-browser-paths.cjs --app-upload` mode (after the required workspace
and browser arguments) records app-widget outcomes. All requests in that
mode are intercepted. The experimental upload-and-print path returns 403.
