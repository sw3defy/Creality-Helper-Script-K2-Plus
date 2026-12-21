# A Better Input Calibration

Core 0.3.102-dev introduces an offline implementation for Option 06. It is not
installed on the printer. Native registration, reload and physical calibration
require separate authorization. The Home-Z safety hold remains active.

## Workflow

The [owned coordinator and macro source](../scripts/stock-first-input-calibration.py)
provides `A_BETTER_INPUT_CALIBRATION` to both frontends. Its native response
prompt offers Cancel and Start calibration. Start consumes a short-lived,
single-use confirmation. The coordinator uses the reviewed Klipper resonance
tester for separate X and Y samples and the native shaper fitting implementation.
It validates both results before applying or saving either result. It never
calls SHAPER_CALIBRATE or CXSAVE_CONFIG.

The reviewed native source identities and loaded method checks restrict execution
to the supported build. Firmware, native configuration precedence, existing
homing, idle/print/pause/probe/heater state, travel bounds and acceleration limits
are checked. Only XY movement is permitted by the bounded native interface.
There is no automatic homing or acceleration increase. Unsupported source,
missing status, configuration conflicts or an unresolved motion hold stop the
operation. The separate motion-clearance record is not created by this feature.
It requires independent resolution and authorization of the Home-Z incident.

## Scoped persistence and recovery

Only these four fields are written to the native SAVE_CONFIG block.

```ini
[input_shaper]
shaper_type_x: <validated X type>
shaper_freq_x: <validated X frequency>
shaper_type_y: <validated Y type>
shaper_freq_y: <validated Y frequency>
```

The values above are placeholders. The coordinator preserves other bytes,
comments conflicting main-file fields in the native format, rejects conflicting
includes, and checks native precedence. A shared exclusive lock, private durable
journal, same-filesystem atomic exchange, metadata preservation and read-back
verification protect the write. A changed file or include stops the transaction.
The prior runtime values and successful result are retained in private history.
Restoring a history entry is separately confirmed and changes the same four
fields without movement. A conflict with the current values stops restoration.
The stock checker accepts a disabled shaper only when the exact four settings
match a verified private prior-history record.

The registered exception consists of the exact block in
`/mnt/UDISK/printer_data/config/printer.cfg`, the exact Klipper extras module
link, and the separately owned private module and recovery copy. The menu shows
the block and paths before consent. The existing private configuration backup
runs before registration. The stock checker accepts only the registered block
and link, with verified ownership. No Klipper, Moonraker or frontend source is
replaced. The module link and config change require separate owner approval.
Native reload is a separate action and can initialize hardware or CFS.

After an interruption, use the exact retained `recovery-<sha256>.py --recover`
entry in the private calibration directory. If the managed checkout is
unavailable, the same verified entry supports `--remove-registration` for the
exact registered block and link. Both require confirmation and native idle
state. Neither restarts services. If native state is unavailable or files conflict, preserve the
journal and request a separately authorized native recovery review. Verify
runtime state before any further calibration. Uninstall removes the exact
registered block and link, retains saved shapers and history, and requires a
separately approved native reload. Revert to Stock and Complete Uninstall stop
until this registration and reload are resolved.

## Menu and acceptance

Option 06 installs or updates the owned coordinator, displays history, restores
a selected previous result, and removes its registration. The reload action
reports pending native state. Status indicates registration, not physical
calibration readiness. The public installer remains disabled.

Offline Linux fixtures cover scoped writes, invalid or incomplete results,
conflicting writes, interrupted recovery, registration/removal and stock-checker
serialization. They do not prove native runtime compatibility, frontend prompt
behavior or physical motion safety. Before physical acceptance, separately
resolve the Home-Z incident, verify the exact supported native build and
authorize the exact registration and native reload. Obtain separate approval
for the physical calibration. Verify independent X/Y results, persistence after
a separately authorized reload, native behavior and restoration. Stop on any
unexpected motion or native safety error.

The [installed-source review](installed-input-calibration-review.md) records why
the global native save cannot provide this scope. The
[interface preview](calibration-interface-preview.html) is illustrative.
