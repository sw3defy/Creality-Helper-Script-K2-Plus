# A Better Input Calibration

Status — **blocked for installation and execution**. The Home-Z motion hold
remains active. Option 06 retains the existing read-only measurement analysis
and provides a read-only native-source compatibility review. It does not
install a macro or change printer configuration.

## Why the automatic save cannot be safely wrapped

The [public Creality K2 Klipper source at bc0a520](https://github.com/CrealityOfficial/K2_Series_Klipper/tree/bc0a52078ace1e4d82995e396b38457b9f441024)
contains the following behavior:

- [resonance_tester.py](https://github.com/CrealityOfficial/K2_Series_Klipper/blob/bc0a52078ace1e4d82995e396b38457b9f441024/klippy/extras/resonance_tester.py)
  calculates both axes when no axis is specified. Its Y-only path copies the Y
  result to X. It calls CXSAVE_CONFIG internally after setting the results.
- [shaper_calibrate.py](https://github.com/CrealityOfficial/K2_Series_Klipper/blob/bc0a52078ace1e4d82995e396b38457b9f441024/klippy/extras/shaper_calibrate.py)
  supplies the axis settings.
- [configfile.py](https://github.com/CrealityOfficial/K2_Series_Klipper/blob/bc0a52078ace1e4d82995e396b38457b9f441024/klippy/configfile.py)
  handles CXSAVE_CONFIG by writing pending changes and processing included
  configuration. A wrapper cannot inspect the results or pending changes
  before that internal save. Standard SAVE_CONFIG also saves pending changes
  and normally restarts Klipper.

The public source is not proof of the installed 1.1.8.0 implementation. The
menu compares the three on-disk files to the pinned public source only when
the user requests this read-only review. A match reports the conflict; a
mismatch remains unknown. Neither result authorizes motion or installation.
The existing Creality AUTOTUNE_SHAPERS and native configuration are untouched.

## Installation design after the blocker is resolved

The intended unique macro name is A_BETTER_INPUT_CALIBRATION. Before enabling
it, establish the exact installed native source and supported no-save behavior
or obtain a separately approved, documented native solution. Confirm the
verified accelerometer, independent X/Y results, safety conditions and conflict-
free macro inventory. No native override, second calibration engine or
automatic acceleration changes are acceptable.

The managed macro file and exact include registration would use the existing
ownership, durable transaction, backup and independent recovery mechanisms.
Record original bytes and metadata and obtain separate approval for the exact
native registration and physical calibration. Preserve prior shaper settings.
Require no unrelated pending changes before starting. Validate both independent
results and restrict pending changes to the expected input_shaper fields before
the supported save. Allow the native restart, verify persisted values and
readiness, and report actual results. On failure or cancellation, do not save;
restore only the registered prior shaper state through the guarded recovery
path. Never overwrite unrelated calibration, CFS or user configuration.

The [Klipper resonance guide](https://www.klipper3d.org/Measuring_Resonances.html),
[G-code reference](https://www.klipper3d.org/G-Codes.html),
[command templates](https://www.klipper3d.org/Command_Templates.html) and
[configuration reference](https://www.klipper3d.org/Config_Reference.html)
describe the upstream workflow. The Creality fork must be verified separately.
The [Fluidd](https://docs.fluidd.xyz/features/macros/) and
[Mainsail](https://docs.mainsail.xyz/overview/features/macro-prompts) prompt
mechanisms provide the intended interface, with [Moonraker](https://moonraker.readthedocs.io/en/latest/external_api/printer/)
delegating native commands. No frontend files need modification.

## Non-installable prompt source

This design example deliberately refuses to start. It is not registered or
installed and must not be used as a calibration implementation. The eventual
Start action requires the safety and save gates described above and a verified
native response module and frontend prompt support.

```ini
[gcode_macro A_BETTER_INPUT_CALIBRATION]
description: A Better Input Calibration
gcode:
  RESPOND TYPE=command MSG="action:prompt_begin A Better Input Calibration"
  RESPOND TYPE=command MSG="action:prompt_text This measures X and Y, moves and vibrates the printer, then saves and restarts Klipper."
  RESPOND TYPE=command MSG="action:prompt_button Cancel|_SW3DEFY_ABIC_CANCEL|secondary"
  RESPOND TYPE=command MSG="action:prompt_button Start calibration|_SW3DEFY_ABIC_START|primary"
  RESPOND TYPE=command MSG="action:prompt_show"

[gcode_macro _SW3DEFY_ABIC_CANCEL]
gcode:
  RESPOND TYPE=command MSG="action:prompt_end"

[gcode_macro _SW3DEFY_ABIC_START]
gcode:
  {action_raise_error("Calibration is blocked until native save and safety checks are verified")}
```

See the [illustrative interface](calibration-interface-preview.html) and
[functional review](final-functional-review.md). Physical verification and
native configuration registration require separate authorization.
