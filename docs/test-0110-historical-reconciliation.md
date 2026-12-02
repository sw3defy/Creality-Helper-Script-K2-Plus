# TEST 01.10 historical reconciliation

The acceptance scope applies to the independently served official Fluidd
v1.38.1 distribution, native Moonraker, and the new registered OpenWrt procd
lifecycle. Preserve evidence provenance and make each new physical observation
cover an outstanding workflow or an implementation change.

## Recovered records

| Record | Evidence and how to reuse it |
|---|---|
| TEST02.14, TEST02.15, TEST02.30 | **HISTORICAL EVIDENCE UNAVAILABLE.** The exact records could not be located. The old hardware-validation branch and November web UI report provide separate related evidence, without enough provenance to assign these IDs. |
| TEST03.06, TEST03.08 | **HISTORICAL EVIDENCE UNAVAILABLE.** The exact records could not be located. The November report records Mainsail promotion and operator UI observations under K2-MR-020–033. |
| MR46H, MR46L | **HISTORICAL EVIDENCE UNAVAILABLE.** The exact records could not be located. Camera and client findings below have their own traceable test IDs. |
| MR55.09A and MR55.09B | **ALREADY VERIFIED** in the accepted supervisor-supplied historical summary. Stock single-colour and multicolour printing passed 12/12 and 13/13. Original logs were unavailable for independent review. Reuse the native baseline without printing again. [Moonraker comparison](moonraker-comparison.md) |
| SR.03 and SR.04A | **ALREADY VERIFIED** on the target. Reuse the committed capture, independent stock checker and successful whole-core uninstall/reinstall evidence. SR.04A owner-observed touchscreen, Creality Print and native camera operation with the core absent. These results concern static recovery. [Test register](project-knowledge/test-register.md) |
| TEST 01.04–01.05 | **ALREADY VERIFIED** for pinned releases, the real official browsers' read-only native API connection, temperatures, macro inventory, history and refresh. Native authentication and reserved-path restrictions were observed. Fixture writes did not exercise the production UI. Prior camera and resource findings are retained under Option 05. [Compatibility matrix](native-moonraker-frontend-compatibility.md) · [Integration report](native-frontend-integration-0105.md) |
| TEST 01.06–01.07 | **PREVIOUSLY FAILED** for the early upload fixture and camera reconnect implementations. TEST 01.07 verified upload-only and single dispatch in a real-UI fixture and recovered camera playback in the revised bounded relay test. Fluidd requested metadata but did not render the embedded fixture thumbnail. Actual native writes, authentication and settings stayed open. The owner confirmed Creality Print video and that the touchscreen offers no separate camera preview. [Readiness report](native-frontend-readiness-0106.md) · [Acceptance report](native-frontend-acceptance-0107.md) |
| TEST 01.08–01.09 | **ALREADY VERIFIED** for stock Moonraker classification, earlier core migration, native procd topology, the official Fluidd asset, and the origin OPTIONS result. Native dependency classification remains a production install gate. OPTIONS did not exercise authenticated browser communication. [Test register](project-knowledge/test-register.md) |
| TEST 01.09A | **PREVIOUSLY FAILED** on the pre-install payload path and stale recovery v3 support digest. Use the fixed registry-owned payload and the v5 bundle. The procd configuration and interruption cases have offline evidence. TEST 01.10 source inspection fixed journal binding, supervised invocation matching and rollback lock reentry before physical activation. [Operation manifest](test-0109a-operation-manifest.md) |
| Hardware-validation branch `2f04320` and original Helper Script | **ALREADY VERIFIED** as historical evidence of a separate UDISK design. Its predecessor failed to promote the ROM-backed Fluidd tree with EXDEV. Reuse the evidence for private staging, atomic exchange, recoverable journal and hash verification. The current Stock First implementation already uses those mechanisms. The older scripts also implement a different install layout and startup integration, so no transplant is needed. [Historical source and changes](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/commit/2f04320590aab62d4311a11d468bff71c7df720d) |

Search scope included the local historical validation and original Helper Script
repositories, reachable Git histories, the available private development records,
and GitHub issue and project source records. Related reports do not substitute
for an unavailable exact test record.

## Minimum acceptance checks

| Proposed check | Classification and scope |
|---|---|
| Full backups, reference capture, native printing, calibration, homing, CFS operations, environment setup and camera transport | **ALREADY VERIFIED** where recorded above. Reuse the accepted baselines and keep the existing reference. No new camera installation or transport test belongs to Option 03. |
| Core update and independent recovery v5 | **TARGETED REGRESSION REQUIRED** for the new package and support bundle. Compare existing reference and baseline bytes, validate history and verify the retained checker. Reuse SR.04A for whole-core removal. |
| Production Option 03, stock Moonraker gate, hashes and registered startup resources | **TARGETED REGRESSION REQUIRED** for the new procd lifecycle. Combine production preflight, automatic first start, package and ownership verification, one process, and native service health. Use the built-in dependency check without a separate repeated source scan. |
| Macro panel parity | **TARGETED REGRESSION REQUIRED** for the installed Fluidd origin. Compare the stock and full panels to the accepted per-device 94-definition and 89-visible baseline, including visibility and exposed parameters, descriptions and defaults. Reuse the approved definitions and stock integrity checks. No independent full macro inventory or macro execution is needed. |
| State, temperatures, history and HTTP/WebSocket connection | **TARGETED REGRESSION REQUIRED** only as a combined smoke check on the installed origin. Reuse TEST 01.04 for native API compatibility. |
| Authentication and authorized reconnect | **NOT PREVIOUSLY TESTED** for the production origin. Exercise the normal UI using native authorization and observe reconnect without exposing credentials. |
| Native upload-only UI, file-change notifications, metadata and settings persistence | **NOT PREVIOUSLY TESTED** as a complete production workflow. Reuse TEST 01.07's verified upload-only UI action and comment-only fixture structure. Combine one named disposable upload with listing, notifications and metadata. Check settings across the same authorized restart window. If native authorization or parsing fails, report the actual route and outcome. |
| Thumbnail rendering | **PREVIOUSLY FAILED** in the real-UI fixture. Use the same disposable upload with a valid embedded thumbnail. Compare returned metadata and thumbnail fetch with browser rendering to locate any remaining failure. |
| Duplicate start, exit recovery, disable, reactivation and independent active-service recovery | **NOT PREVIOUSLY TESTED** on target procd. Confirm service identity from ownership, process metadata and procd state. Test only the exact add-on process. Reuse offline interruption fixtures and verify the independent recovery entry point while the add-on is unavailable. Any further recovery mutation remains subject to its production predicates. |
| Controlled reboot | **NOT PREVIOUSLY TESTED** with these startup links. One explicitly approved reboot after preceding checks pass. Combine automatic startup, single instance, stock/history, native service and read-only CFS checks with the owner’s touchscreen, Creality Print and camera observations. |
| Production Fluidd removal and reinstall | **NOT PREVIOUSLY TESTED** for this procd implementation. Verify service and exact owned startup resource removal, preserve native health, then reinstall with owner approval. Leave enabled after verification. |

During TEST 01.10, the production install committed the official distribution
in the disabled state. Automatic activation and independent recovery reporting
then exposed the installed bootstrap path and retained history initialization
defects recorded in [known failures](project-knowledge/known-failures.md).
After the corrected core migration is approved, resume at production
activation of the verified disabled feature. Reuse its existing owned
distribution and perform the remaining targeted acceptance checks.
