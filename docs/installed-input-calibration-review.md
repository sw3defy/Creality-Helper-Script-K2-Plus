# Installed input calibration review

This is the historical read-only review. The subsequent
[owned coordinator](input-calibration-design.md) avoids the native global save.
The installed printer was not changed and physical acceptance remains pending.

## Result

The read-only review of the installed Klipper source found independent X/Y
measurement and native per-axis shaper selection. The default `SHAPER_CALIBRATE`
path applies and saves the results automatically through `CXSAVE_CONFIG`, without
requesting a Klipper restart. This differs from the earlier assumption that a
separate save or restart was needed.

The native command cannot provide the requested isolation and validation
guarantee through a surrounding macro. Option 06 remains blocked for execution,
and the Home-Z motion hold remains active. No calibration was run.

## Installed source findings

These observations concern the on-disk source on the reviewed device. The
running Klippy entry point and source timestamps were checked read-only. This
does not prove which bytecode the running process loaded or establish behavior
on another build. The private installed-source review retains the file identities.

- `extras/resonance_tester.py`, `_run_test` and `cmd_SHAPER_CALIBRATE`, measure
  each requested axis. With no `AXIS`, X and Y have separate sample sets.
  Missing valid samples raise an error. Y-only mode intentionally copies its
  result to X, so it is unsuitable for independent calibration.
- `extras/shaper_calibrate.py`, `find_best_shaper`, `apply_params` and
  `save_params`, select and apply each axis using the native fitting logic and
  place the selected type and frequency in the native configuration state.
  The outer command processes axes in sequence and calls `CXSAVE_CONFIG` after
  that loop. A failure during the loop can leave an earlier axis applied in
  memory. The command exposes no caller checkpoint to validate both results
  before its save.
- `configfile.py`, `PrinterConfig`, builds the save from its shared autosave
  state. `CXSAVE_CONFIG` can strip duplicate entries from included files and
  rewrite them before publishing the main configuration. It has no
  section-scoped save argument or pre-save callback. It does not use the
  restart behavior of standard `SAVE_CONFIG`.
- `extras/auto_addr_wrapper.py` has a native path that sets configuration and
  invokes `CXSAVE_CONFIG` when its address table changes. `gcode.py` also
  exposes a command path outside the ordinary script mutex. This shows a
  possible source of other native save activity, not evidence that it occurred
  during calibration. An empty pending-change check before the command cannot
  guarantee that unrelated changes or included-file rewrites are excluded.

The [earlier public-source comparison](https://github.com/CrealityOfficial/K2_Series_Klipper/tree/bc0a52078ace1e4d82995e396b38457b9f441024)
remains useful historical evidence, but the installed resonance and shaper files
differed from that public revision.
The reviewed configuration-saving source matched it. No native file, setting,
service or hardware state was changed in this review.

## What remains necessary

A wrapper can check readiness and pending changes before invocation, but it
cannot validate both results or limit the native save once the command starts.
Post-save inspection cannot undo an unrelated write safely. A supported native
interface that validates both results and scopes persistence, including include
conflicts and concurrent changes, would close this gap. A separately reviewed,
owned coordinator using native fitting routines would also need a proven
transaction and recovery contract for those same boundaries. Neither is
implemented or approved for this device. Do not override native commands or
modify protected Klipper files to simulate that contract.

Keep the 22-option menu and existing read-only analysis. Resolve the save
boundary and the motion hold before enabling calibration. Any native registration
and physical calibration require their own explicit approval. Moonraker restore
and native selective restore remain separately blocked.
