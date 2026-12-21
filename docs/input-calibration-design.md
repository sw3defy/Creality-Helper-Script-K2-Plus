# A Better Input Calibration

Status — **blocked for installation and execution**. The Home-Z motion hold
remains active. Option 06 retains the existing read-only measurement analysis
and provides a read-only native-source compatibility review. It does not
install a macro or change printer configuration.

## Installed native workflow

The [installed-source review](installed-input-calibration-review.md) confirms
separate X/Y samples and native per-axis fitting. The default native command
applies results and calls CXSAVE_CONFIG automatically without requesting a
restart. Y-only mode copies Y to X. The installed resonance and shaper sources
differ from the earlier pinned public source.

The native save uses shared autosave state and can rewrite included files.
There is no section-scoped save or checkpoint between the command's result
processing and save. An initial empty-pending check cannot guarantee that
other native activity will not add changes. A wrapper cannot guarantee
validation of both axes before saving or exclusion of unrelated changes.
The installed-file review is device-specific and does not establish loaded
bytecode or physical calibration acceptance.

The menu's on-demand comparison against pinned public files remains a
read-only comparison. A mismatch does not imply the installed source has been
reviewed on another device. Neither outcome authorizes motion or installation.

## Installation design after the blocker is resolved

The intended unique macro name is A_BETTER_INPUT_CALIBRATION. Before enabling
it, establish a supported scoped persistence and validation contract for the
installed source or obtain a separately approved, documented solution. Confirm the
verified accelerometer, independent X/Y results, safety conditions and conflict-
free macro inventory. No native override, second calibration engine or
automatic acceleration changes are acceptable.

The managed macro file and exact include registration would use the existing
ownership, durable transaction, backup and independent recovery mechanisms.
Record original bytes and metadata and obtain separate approval for the exact
native registration and physical calibration. Preserve prior shaper settings.
Require no unrelated pending changes before starting. Validate both independent
results and restrict pending changes to the expected input_shaper fields before
the supported save. Verify persisted values and readiness, and report actual results. The reviewed
CXSAVE_CONFIG does not request a restart. On failure or cancellation, do not save;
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
  RESPOND TYPE=command MSG="action:prompt_text This measures X and Y, moves and vibrates the printer, and may save settings."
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
