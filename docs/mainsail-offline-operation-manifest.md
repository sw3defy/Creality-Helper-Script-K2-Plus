# Mainsail v2.19.0 offline implementation operation manifest

**Status:** preparation only. No Mainsail package, runtime, native service, or
printer state was changed in TEST 01.10B. Option 04 remains locked.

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

## Proposed tracked file operations

| Operation | Path | Purpose and boundary |
|---|---|---|
| Add | `features/shared/static_frontend.py` | Own common manifest validation, immutable asset serving, SPA fallback, and narrowly scoped native-auth bridge injection; no Moonraker proxy or machine-operation dispatch. |
| Add | `features/mainsail/server.py` | Bind the shared server to the Mainsail manifest, identity, release version, and isolated listener. Keep official Mainsail distribution bytes unmodified; serve any approved compatibility script separately. |
| Modify | `features/fluidd/server.py` | Move only shared transport helpers into the shared module while retaining Fluidd v1.38.1 response, routes, bridge behavior, and manifest compatibility. Require existing Fluidd regression parity. |
| Modify | `scripts/stock-first-feature-service.py` | Add a distinct Mainsail service identity, port, process identity, dependency checks, and exact procd resources without allowing a Fluidd process or registry record to stand in for Mainsail. Preserve existing Fluidd behavior. |
| Modify | `scripts/stock-first-bootstrap.py` | Include only exact, independently owned Mainsail runtime payload paths in the development package. Preserve approved baselines and existing registered features. |
| Modify if required | `scripts/stock-first-recovery.py` | Add only exact Mainsail service-resource handling if current generic recovery cannot already validate, disable, and remove it. Never broaden accepted paths. |
| Add | `tests/test_mainsail_server.py` | Synthetic tests for package manifest integrity, path/symlink rejection, HTTP/SPA behavior, no write methods, authentication bridge identity/error preservation, and duplicate/ambiguous request behavior. |
| Modify | `tests/test_stock_first_feature_service.py` | Add isolated Mainsail start/stop, dependency wait, duplicate-instance, port-collision, update, disable, and recovery cases; rerun Fluidd regressions. |
| Modify | `docs/project-knowledge/test-register.md` and relevant architecture/failure records | Record implementation and test provenance. Keep option 04 locked until separate physical acceptance. |

## External package handling

The official release archive must remain in a private local package cache,
outside Git and outside any printer path. Before implementation consumes it,
verify the archive's official release URL, tag/commit relationship, published
or independently recorded digest, file inventory, and archive path safety.
Do not treat the tag commit alone as the archive digest. Do not re-download an
already verified identical archive.

## Required implementation gates

1. Establish the exact official archive identity and Mainsail static layout
   from existing records or the local verified package cache.
2. Reuse existing HTTP/WebSocket authentication compatibility findings; never
   fabricate identities, tokens, authorization, successful responses, or
   native readiness.
3. Keep frontend settings separate from native printer settings. Bind service
   identity and listener to exact ownership records and independent recovery.
4. Verify no operation proxies to Klipper directly or dispatches machine
   commands. Native Moonraker remains the sole command path.
5. Run isolated offline regressions before any browser test. No production
   activation or target access is part of this manifest.

This manifest is not permission to install or activate Mainsail. Physical
installation, reboot, hardware-control, and option-unlock acceptance remain
separate gates.
