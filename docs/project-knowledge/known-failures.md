# Known failures and recovery findings

Updated 2026-12-01. “Known” includes resolved historical defects so they are not
reintroduced. A resolved defect is not evidence that the broader feature is
accepted.

| Failure / issue | Status and evidence | Guardrail |
|---|---|---|
| Duplicate Moonraker processes and address-in-use errors after a legacy startup replacement. | Historical printer recovery report records canonical procd service restored and a normal reboot with one healthy process. | Never start Moonraker with the extension-only config, replace the service link, or kill processes indiscriminately. |
| Fluidd UI directory promotion failed with `EXDEV` on a merged ROM/overlay filesystem. | Historical K2-MR-020–033 report; protected fingerprints/camera endpoints remained intact. | Do not retry whole-directory rename; require a separately reviewed overlay-safe design. |
| Earlier option-1 reinstallation and owned-removal regressions. | K2-MR-068 initially 21/23; later offline lifecycle changes and 25/25, then 38/38 reported in successive records. | Preserve chronology; use current code tests and exact archives; offline success is not printer power-loss validation. |
| Commit marker rename followed by directory sync failure. | Offline fault injection reproduced the ordering issue; retry was hardened and verified in a disposable fixture. | Do not claim real power-loss durability on the printer. |
| Windows-generated archive shell line endings differed from Git blobs. | Corrected archive report records exact Git archive bytes, LF verification and shell/import checks. | Validate the exact archive bytes; do not normalize after the fact and claim the original payload passed. |
| Pending firmware label `1.2.3.4-pending` was accepted by a broad version regex. | Corrected by shared validator and regression test in commit history; primary/secondary policy preserved. | Do not present pending OTA target as installed; retain targeted regression assertion. |
| ShellCheck SC1007 on `CDPATH=`. | Existing DEV-ENV-03B report verified the idiom's behavior under BusyBox `ash`; no behavior change was made. | Keep the intentional portable idiom unless a semantics-preserving correction is proven. |
| Timelapse/clog causation is uncertain. | Historical investigation found configured `PAUSE_BASE`/`RESUME_BASE`, but no proof that Timelapse caused clogs. | Do not claim causal link or repeat completed prints without a change-specific rationale. |
| Fan-slider command mapping is unknown. | Existing design report explains that macro buttons do not prove slider command paths. | Do not add direct-pin or generic fan overrides; inspect the exact frontend command and native object first. |
| Legacy Moonraker activation designs altered native config/startup or used broad replacement behavior. | Original Helper Script history and reviews document prior installers, rollbacks and risks. | Historical implementation is not automatically reusable; no stock/native modification without a separately approved exact exception. |
| Moonraker v0.11.0 is not Python 3.9 compatible by declared project metadata. | uv dry-run with the installed Python 3.9.25 reports the upstream requirement `>=3.10`; no package install was attempted for this interpreter. | Do not infer native deployability from Python 3.15.2 desktop tests. A Python 3.9 port needs a separate reviewed engineering effort. |
| Upstream v0.11.0 pytest harness did not initialize `base_server` under the temporary current test environment. | With pytest-asyncio 1.5.0, upstream `EventLoop.reset()` requested a running loop from a synchronous fixture; test infrastructure also expects an external Klipper source tree for integration tests. | Record the blocked test; do not claim the full Moonraker suite passed. Candidate-specific synthetic readiness tests are isolated from this fixture. |

No failure in this table is being re-run as part of knowledge consolidation.
