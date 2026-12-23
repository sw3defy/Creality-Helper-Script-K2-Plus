# Native startup and pending macro activation

The registered A Better Input Calibration, Resonance Graphs and Bed Mesh
Comparison components remain installed. Their activation is pending. Do not
reinstall or register them again.

## What startup establishes

Read-only inspection of the installed native Klipper startup path showed that
the normal Klipper service starts the native host with its configuration.
Klipper reads the configuration and loads its configured sections. A successful
startup can therefore discover the registered macros without a helper-issued
reload. It also constructs the native CFS wrapper. The wrapper is a compiled
native module, and the available evidence does not establish its mechanical
behavior during startup. The recorded startup retraction and unknown whole-unit
CFS activity remain relevant.

[Klipper's RESTART documentation](https://www.klipper3d.org/G-Codes.html#restart)
describes a host configuration reload. The
[Creality firmware guide](https://wiki.creality.com/zh/k2-flagship-series/k2-plus/k2plus-cfs-firmware-upgrade-guide)
describes a restart during firmware updating. Neither establishes that a
restart with these registrations is mechanically safe on this printer. Do not
reboot, update firmware, run self-checks or issue a raw CFS command to clear
the helper's safety gate. The helper's strict reload guard remains in place.

## After an independently required normal startup

If the owner has independently completed a manufacturer-guided startup, and
the native interface is ready with no active print, pause, probe or heating,
check the existing registered macros in Fluidd and Mainsail without invoking
them. This observation does not certify CFS mechanical inactivity.

For calibration, use **Apply or verify native configuration reload**. For each
advanced macro, select its **Reload** action. These actions check native
registration. When the expected module and macro are already present, the
action can acknowledge the pending marker under its existing guard without
sending a reload. If it asks to authorize a reload, cancel and leave the marker
pending. Do not approve a reload without a supported CFS-safe procedure and
separate consent. An unavailable or contradictory status leaves activation
unverified.

The expected names are `A_BETTER_INPUT_CALIBRATION`, `RESONANCE_GRAPHS` and
`COMPARE_BED_MESH`. Discovery alone does not establish calibration or saving.
Physical X/Y calibration requires separate authorization and clearance of the
Home-Z hold. The existing scoped-save and history mechanism preserves previous
settings. Graphs need retained spectra, and mesh comparison needs compatible
saved profiles. Neither requires new motion merely to check discovery.

## Current observation

A bounded read-only native query found Klipper ready and the print complete.
None of the three expected module/macro pairs was present in the live object
list. No reload or calibration was sent, no marker was cleared, and no frontend
discovery or physical activation was claimed. See the
[acceptance register](v110-physical-acceptance.md) for the other pending actions.
