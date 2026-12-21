# Advanced Klipper Macros — feature-value assessment

This earlier assessment is retained for history. The current
[source review and proposed menu](advanced-klipper-macros-review.md) incorporates
the owner's revised Stock First policy and the completed offline Option 06.

Research only. No macro collection, menu entry, dependency or native change is
approved by this assessment. The native inventory and behavioral evidence in
project knowledge apply to the previously examined K2 build. The historical
94 macros, 89 visible and five hidden, are not a universal count. A source
comparison cannot establish current physical behavior.

## Assessment

| Candidate | Source and purpose | Native overlap / added value | Dependencies and changes | Safety and recommendation |
|---|---|---|---|---|
| A Better Input Calibration | [Klipper resonance guide](https://www.klipper3d.org/Measuring_Resonances.html), [Creality K2 source](https://github.com/CrealityOfficial/K2_Series_Klipper/tree/bc0a52078ace1e4d82995e396b38457b9f441024) | Native AUTOTUNE_SHAPERS exists. A verified independent X/Y result with guarded automatic persistence would improve the workflow | Native resonance configuration and separately owned macro registration; no extra engine | Moves and vibrates, saves settings. Dedicated Option 06 remains blocked as described in the [design](input-calibration-design.md). No native override |
| Resonance diagnostics | [Shake&Tune axes shaper](https://github.com/Frix-x/klippain-shaketune/blob/main/docs/macros/axes_shaper_calibrations.md), [vibration profile](https://github.com/Frix-x/klippain-shaketune/blob/main/docs/macros/create_vibrations_profile.md) | Rich plots can add detail beyond native calibration. Existing Option 06 already reads existing measurements | Shake&Tune needs its own Python/code integration, dependencies and result storage | Measurement moves hardware. Prefer read-only analysis of existing results first; defer a new collection engine |
| Belt resonance comparison | [Shake&Tune belt comparison](https://github.com/Frix-x/klippain-shaketune/blob/main/docs/macros/compare_belts_responses.md) | A two-belt comparison may assist mechanical diagnosis beyond a single shaper result. K2 sensor and kinematics compatibility unverified | Shake&Tune, appropriate sensor and separate configuration | Moves and vibrates hardware. Defer until build-specific source, safe procedure and value are established |
| Pressure advance calibration | [Klipper pressure advance guide](https://www.klipper3d.org/Pressure_Advance.html), [G-code reference](https://www.klipper3d.org/G-Codes.html) | Native print and slicer calibration tools already cover much of the workflow. A guided analysis might help if a specific gap is shown | Existing native commands and slicer workflow; a macro would require separately owned configuration | Requires heating/extrusion and test printing. Defer; do not automate CFS or native print preparation |
| Extrusion and material diagnostics | [jschuh filament macros](https://github.com/jschuh/klipper-macros/blob/main/filament.cfg) | Native Creality CFS and filament controls are primary. Generic load/unload wrappers offer little demonstrated benefit | No additions recommended | CFS and extrusion safety can conflict. Reject generic wrappers |
| Bed and thermal diagnostics | [jschuh bed mesh](https://github.com/jschuh/klipper-macros/blob/main/bed_mesh_fast.cfg), [heater macros](https://github.com/jschuh/klipper-macros/blob/main/heaters.cfg) | Native mesh and thermal procedures exist. Comparing already captured mesh data could add insight | Read-only existing data first. New motion or heater macros would need independent registration and review | Defer read-only comparisons until an unmet need is demonstrated; reject automatic heating, probing or tuning |
| Maintenance and troubleshooting | [jschuh status events](https://github.com/jschuh/klipper-macros/blob/main/status_events.cfg), [Klippain](https://github.com/Frix-x/klippain) | Existing Helper diagnostics and frontend status cover basic checks. A user-configured maintenance reminder may add value if print-hour data is reliable | Prefer native read-only statistics; separate owned state for reminders | Optional research only. No guessed intervals or automated maintenance actions |
| Everyday controls and prompts | [Mainsail configuration](https://github.com/mainsail-crew/mainsail-config), [Fluidd configuration](https://github.com/fluidd-core/fluidd-config) | Existing frontend panels and prompt protocol cover ordinary controls | Existing response interface where verified; no wholesale client configuration | Reuse the prompt protocol for approved features. Reject duplicate pause, resume, cancel, homing and fan macros |

[Guilouz's helper](https://github.com/Guilouz/Creality-Helper-Script) provides
useful historical examples, including its shaper workflow, but targets other
Creality models and uses configuration changes that do not establish K2 Plus
compatibility. [Official Creality sources](https://github.com/CrealityOfficial)
and the pinned K2 source above are the stronger reference. The public K2
source is not a verified match for the installed firmware. Klippain and
Shake&Tune are useful references for diagnostic concepts, not packages to
install wholesale. Review individual licenses and attribution before any
future reuse.

## Proposed organization

Keep A Better Input Calibration as its own feature when its safety conflict is
resolved. If the owner later approves additional useful macros, one optional
**Advanced Klipper Macros** group could offer individual selections for
read-only resonance analysis, belt comparison, pressure advance guidance,
extrusion diagnostics, thermal diagnostics and maintenance. These are proposed
categories, not installed features or approved menu numbers.

Start with read-only analysis of existing data if it offers a demonstrated
gap beyond Option 06. It is low complexity and can reuse existing parsers.
Belt diagnostics and pressure advance guidance are medium to high complexity
because they need build-specific safety, native state and controlled physical
acceptance. Defer them from v1.0.0. Do not add a dependency, override native
macros or change configuration without exact owner approval, ownership and
independent rollback. Never use foreign printer settings or bypass safety.
