# Mainsail v2.19.0 offline implementation operation manifest

**Status:** offline implementation complete for NEXT ASSIGNMENT - IMPLEMENT
MAINSAIL. No Mainsail package was installed on the printer, no native service
or printer state was changed, and option 04 remains locked pending separately
authorized physical acceptance.

## Accepted evidence to reuse

- Official tag: Mainsail v2.19.0, commit
  `5fb9e77fb9f4e60cf0725d9dc7f57cf7b84bbd70`.
- Historical Mainsail UI observations and API/source comparison are recorded
  in `docs/moonraker-comparison.md`,
  `docs/native-frontend-acceptance-0107.md`, and
  `docs/native-frontend-acceptance-0109.md`. Do not repeat their accepted
  browser/camera checks.
- Current feature runtime and procd manager are Fluidd-specific
  (`features/fluidd/server.py`, `scripts/stock-first-feature-service.py`).
  The current checkout contains no `features/mainsail/` implementation.
- Historical `mainsail.sh` edits native web-serving configuration and is not
  eligible for restoration. Historical Mainsail transaction code is a
  disposable test fixture, not production lifecycle code.

## Implemented tracked file operations

| Operation | Path | Purpose and boundary |
|---|---|---|
| Add | `features/mainsail/server.py` | Serve official Mainsail distribution files with Mainsail-specific manifest/health identity and the same narrow native-auth browser bridge as Fluidd. HTTP mutation methods remain rejected. |
| Modify | `scripts/stock-first-feature-service.py` | Add exact pinned frontend profiles, Mainsail port 8090, separate procd identity/resources, the shared transaction lifecycle, service health, startup wait, and feature-specific recovery selection. The Fluidd default profile remains unchanged. |
| Modify | `scripts/stock-first-bootstrap.py` | Package the retained Mainsail server payload, exact Mainsail procd resource allowlist, and health check for active owned frontends. |
| Modify | `scripts/stock-first-recovery.py` | Route Mainsail through exact registered service shutdown and allow its owned resource removal through existing static feature transactions. |
| Modify | `scripts/integrity/stock-integrity-check.py` | Recognize only the three exact Mainsail procd resources and verify enabled/disabled resource sets. |
| Add | `tests/test_mainsail_server.py` | Synthetic secure-root tests for manifest integrity, path escape rejection, health identity, SPA bridge insertion, and HTTP write rejection. |
| Add | `tests/test_mainsail_lifecycle.py` | Synthetic tests for package layout, Mainsail service identity/resources, process health/shutdown, and registry allowlists. |
| Modify | `tests/test_stock_first_feature_service.py` and `tests/test_stock_first_recovery.py` | Add exact Mainsail recovery routing and retain Fluidd regression coverage. |
| Modify | Project knowledge and handover documents | Record offline implementation scope, test evidence, locked physical gates, and next acceptance steps. |

## External package handling

The official release archive must remain in a private local package cache,
outside Git and outside any printer path. Before implementation consumes it,
verify the archive's official release URL, tag/commit relationship, published
or independently recorded digest, file inventory, and archive path safety.
Do not treat the tag commit alone as the archive digest. Do not re-download an
already verified identical archive.

## Implementation and remaining acceptance gates

1. **PASS (offline artifact):** the private official Mainsail v2.19.0 archive
   is 3,137,812 bytes and SHA-256
   `c4d9d96f89851c6ae0709c2f20725447f3fe8c57cf193869b0083441bd93378a`,
   matching the previously recorded official release API digest. Its 200-file
   archive is handled in memory; the archive remains outside Git.
2. **PASS (offline implementation):** Mainsail uses the independent `mainsail`
   registry identity, port 8090, and exact `/etc/init.d/stock-first-mainsail`,
   `S96` and `K11` resources. It uses existing install/update/disable/remove
   transactions and the independent recovery entry point. Fluidd remains on
   its existing profile and its targeted regressions pass.
3. Reuse existing HTTP/WebSocket authentication compatibility findings; never
   fabricate identities, tokens, authorization, successful responses, or
   native readiness.
4. Keep frontend settings separate from native printer settings. Bind service
   identity and listener to exact ownership records and independent recovery.
5. Verify no operation proxies to Klipper directly or dispatches machine
   commands. Native Moonraker remains the sole command path.
6. **PASS (targeted offline):** Mainsail server/lifecycle tests pass 9/9 and
   focused Fluidd process/procd/lifecycle/recovery regressions pass 33/33.
   Full Linux WSL suite ran 272 tests: 270 passed, 2 skipped; the Python 3.15.2
   Windows subset passes 6, with 3 secure-root POSIX fixtures skipped. No
   browser, printer, physical service, or production activation test was done.
7. Physical installation, browser acceptance, reboot, and option 04 unlock
   remain separate owner-authorized gates.

Python 3.9.25 was not installed in this session, so execution on the printer's
Python 3.9 runtime remains unverified. Python 3.9 grammar parsing passed for all
seven changed Python implementation/test files. No runtime was installed to
close this gap.

This manifest is not permission to install or activate Mainsail. Physical
installation, reboot, hardware-control, and option-unlock acceptance remain
separate gates.
