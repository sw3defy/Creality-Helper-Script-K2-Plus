# Option 06 - historical Fans Control Macros development

**Retired by owner decision.** The offline planner and its exclusive tests were
removed. Their original implementation and results remain in Git at
`4225c93487aeb8c690c8a1e78932faf88f8e7c34`. Native M106/M107 and the existing
frontends remain unchanged. No fan commands were sent and no deployment was
performed. The proposed presets and saved-state restoration were convenience
planning with no demonstrated unmet need. The exact frontend slider mapping
remains unverified. The sections below describe the historical implementation.

## Scope

Functional v69 acceptance permits offline development. The installed v69
baseline is healthy within its verified scope; performance limits remain unmet.
Option 06 is not installed or physically accepted. No fan commands were sent.

## Implementation

`features/fans/control.py` provides a pure planner for named helper-side fan
presets and save/restore. It returns bounded native M106/M107 command strings
for channels 0 and 2, using the native minimum-speed mapping. It excludes
channel 1, chamber heating, automatic fans and direct pin commands. It rejects
an invalid or changed supplied identity, incomplete values, active Qmode and
outputs that cannot be represented through the native command. The caller must
independently verify that identity against the approved live reference. It never connects to a
printer or executes a command. No stock macro, configuration or native file is
modified. These helper-side plans do not register new Klipper macros.

The original Helper Script at `2cc1e1b9bc72bb9a4caa7a11ca7867df3c5f1cb7`
used `scripts/fans.sh` to add a configuration include, write direct pin controls,
add chamber heating controls and restart Klipper. Those operations are not
reused. The native F008 source already implements M106/M107 and Qmode handling.
The planner uses their native interface without replacing those definitions.

Public source reviewed at [Creality F008 macro definitions](https://github.com/CrealityOfficial/K2_Series_Klipper/blob/bc0a52078ace1e4d82995e396b38457b9f441024/config/F008/gcode_macro.cfg)
and [F008 output definitions](https://github.com/CrealityOfficial/K2_Series_Klipper/blob/bc0a52078ace1e4d82995e396b38457b9f441024/config/F008/printer.cfg).
This source supports the offline model. It does not prove the installed
firmware's live fan definitions or physical behavior.

The [existing CI workflow](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/50104972798)
passed 576 tests on both supported Python versions. The six focused planner
tests passed separately on Ubuntu. No physical fan test ran.

## Remaining integration and acceptance

The shared menu, ownership, lifecycle and recovery do not yet install or expose
this planner. Before integration, verify the live native model/build and exact
approved macro/output definitions. Use the existing native readiness and
ownership guards, authenticated Moonraker interface, serialized transactions
and explicit user confirmation. Recheck native state before each operation.
Dispatch each approved native command once, stop on any error or ambiguous
response, and never retry automatically. Do not add a native config include or
modify stock macros. Physical fan behavior requires separate owner approval.
