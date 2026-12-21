# Advanced Klipper Macros — owner review

This is a source review and proposal. No new macro, service, dependency or
printer change is installed by this review. Option 06 remains the dedicated
A Better Input Calibration feature. Its Home-Z hold, registration and physical
acceptance gates remain in force.

## Stock First decision

Stock First preserves native functionality. A necessary native configuration,
macro or software change can be appropriate when it is narrowly scoped,
compatible, documented and reversible with ownership, backup and recovery.
Prefer the simplest compatible approach. Protect Creality Print, CFS, the
touchscreen, cameras, Moonraker and all hardware safety behavior. Review and
approve the exact change before physical application. Existing motion and
calibration holds remain in force.

## Recommendations

| Proposed macro | Added value and native comparison | Scope and limits |
|---|---|---|
| Resonance Graphs — recommend for approval | Existing Option 06 fits and saves shapers. Graphs of retained, matching X/Y measurements can show peaks and help interpret the result. Creality's public `INPUTSHAPER` performs calibration and a global save. | A read-only macro would select a verified existing dataset and render graphs in an owned output location. Reuse the bounded CSV parser. Show a clear missing-data error; never start a sweep or delete data. Verify a safe frontend-accessible output route and dataset retention before implementation. A small owned renderer may be needed. |
| Bed Mesh Comparison — recommend conditionally | Native leveling and saved mesh profiles exist in the public K2/Klipper sources. Comparing two already saved profiles can show changes over time. | A read-only macro may report differences only when the native status exposes comparable points, bounds and units. Reject missing or incompatible profiles. No probing, profile loading or saving. Confirm the installed build exposes the required data before implementation. No additional probing dependency. |
| Belt Resonance Comparison — defer | Creality's public `BELT_TENSION` uses native belt-model commands and can clear mesh and release motors. A paired frequency-response plot answers a different diagnostic question. | Guilouz and Shake&Tune use diagonal excitation and graph processing. This requires motion, compatible sensors and build-specific validation. Home-Z hold prevents physical acceptance. Consider only after separate safety review. |
| Fixed-Frequency Vibration Diagnostics — defer | Guilouz's `EXCITATE_AXIS_AT_FREQ` can help locate a vibration, but it can home and excite the machine. Native resonance testing already provides frequency controls in the public source. | No automatic homing or unbounded excitation. Need a specific unmet diagnostic need, safe limits and separate authorization. |
| Pressure Advance Calibration — defer | Klipper documents `SET_PRESSURE_ADVANCE` and `TUNING_TOWER`; slicers already guide calibration prints. | A wrapper would add heating, extrusion and print requirements. Retain the native/slicer workflow until a concrete gap is established. |
| Maintenance Status — defer | A status display could be useful if native counters and thresholds are reliably exposed. Public K2 variants include `MAINTENANCE_ITEM` and `MAINTENANCE_ITEM_PARAM`. | Avoid duplicating native reminders or inventing usage totals. Reuse native data if verified; otherwise an owner-configured, separately stored reminder needs a distinct value case. |

## Proposed submenu

After owner approval and compatibility review, group only the selected macros
under **Advanced Klipper Macros**. The proposed sequence is

1. Resonance Graphs
2. Bed Mesh Comparison
3. Back to main menu

These are proposed entries, not installed or approved commands. Preserve the
existing main-menu numbering until the owner approves placement. Use the shared
confirmation and colors. Read-only actions must describe their scope and report
missing data honestly. Retain independent removal and recovery.

## Sources and compatibility

- [Guilouz's actual macro definitions](https://github.com/Guilouz/Creality-Helper-Script/blob/b46787a61b3ce2f04ec04d115a73a46c26814057/files/improved-shapers/improved-shapers.cfg)
  include `TEST_RESONANCES_GRAPHS`, `BELTS_SHAPER_CALIBRATION` and
  `EXCITATE_AXIS_AT_FREQ`. They can home, change fan targets and delete output.
  The [installer](https://github.com/Guilouz/Creality-Helper-Script/blob/b46787a61b3ce2f04ec04d115a73a46c26814057/scripts/improved_shapers.sh)
  edits native macros; the [plotting script](https://github.com/Guilouz/Creality-Helper-Script/blob/b46787a61b3ce2f04ec04d115a73a46c26814057/files/improved-shapers/scripts/calibrate_shaper.py)
  imports NumPy and Matplotlib. Do not copy its platform-specific dependencies
  or changes into the K2 installation.
- [Shake&Tune belt comparison](https://github.com/Frix-x/klippain-shaketune/blob/354ee4be6db218715239f7b9411c2c37fdea23dd/docs/macros/compare_belts_responses.md)
  and [vibration profiles](https://github.com/Frix-x/klippain-shaketune/blob/354ee4be6db218715239f7b9411c2c37fdea23dd/docs/macros/create_vibrations_profile.md)
  are references for diagnostics. They require their own measurement and
  processing infrastructure. A full installation is not proposed.
- [Public K2 macro definitions](https://github.com/CrealityOfficial/K2_Series_Klipper/blob/bc0a52078ace1e4d82995e396b38457b9f441024/config/F008_CR0CN240319C13/gcode_macro.cfg)
  show the named input-shaper, belt and maintenance behavior. The public
  [resonance tester](https://github.com/CrealityOfficial/K2_Series_Klipper/blob/bc0a52078ace1e4d82995e396b38457b9f441024/klippy/extras/resonance_tester.py)
  and [bed mesh implementation](https://github.com/CrealityOfficial/K2_Series_Klipper/blob/bc0a52078ace1e4d82995e396b38457b9f441024/klippy/extras/bed_mesh.py)
  provide source-level context. Public source does not establish installed
  behavior. The previously recorded 94-macro inventory applies to its reviewed
  build only. No new inventory or printer access occurred.
- [Klipper pressure advance](https://www.klipper3d.org/Pressure_Advance.html),
  [bed mesh](https://www.klipper3d.org/Bed_Mesh.html) and
  [resonance guide](https://www.klipper3d.org/Measuring_Resonances.html)
  describe upstream behavior. The [scoped calibration design](input-calibration-design.md)
  and [existing analysis](../scripts/stock-first-shaper-analysis.py) remain unchanged.

## Configuration and dependencies

The recommended read-only commands would be separately named owned macros or
an owned Klipper command with a thin macro entry point. Register only the exact
include and any necessary owned module after reviewing the actual native build.
Use the existing backup, ownership and recovery mechanisms. Store generated
artifacts separately from native configuration and preserve them on removal.
Check native command collisions, path confinement, data size and provenance.
No native macro replacement, broad shell execution, automatic motion or full
Shake&Tune dependency is proposed. If the native data or a safe output route is
unavailable, report the limitation and keep that macro unimplemented.

## Remaining locked functionality

- **Native Moonraker restoration.** Reuse the [stock classifier](stock-moonraker-restoration.md)
  and verified device-specific ROM source. A targeted restoration may be
  appropriate for proven damage after identifying the full runtime, dependencies,
  service configuration and database compatibility. Preserve live user data,
  authentication and camera settings; prepare an independently recoverable
  transaction and verify native readiness and behavior. The retained upstream
  v0.11 candidate has separate Python and Creality integration gaps and is not
  a stock replacement. A healthy native service needs no restoration. Idle and
  explicit exact-change approval remain mandatory.
- **Selective configuration restore.** Existing [restore code](../scripts/stock-first-config-restore.py)
  prepares reviews and has a guarded transaction, but its production exact-byte
  approval list is empty. Define a narrow non-safety target policy with a
  verified build, validated content and dependencies, exact current/desired
  identities, private backup, conflict detection and rollback. Obtain approval
  for each native change. Preserve unrelated settings; never use a full archive
  to overwrite live calibration, motion, CFS or safety state.
- **HelixScreen.** Retain the [separate desktop path](option13-helixscreen-preparation.md).
  The documented on-printer takeover affects native screen, camera and AI
  behavior. A native integration needs a demonstrated coexistence and recovery
  plan before approval. Desktop GUI and native control parity remain unverified.

The owner may approve individual proposed macros for offline implementation.
That approval does not authorize printer contact, registration, reload or motion.
