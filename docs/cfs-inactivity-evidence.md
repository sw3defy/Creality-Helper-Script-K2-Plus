# CFS inactivity: evidence and remaining gate

The [native startup review](native-startup-activation.md) explains why a normal
startup can load registered macros while leaving CFS mechanical safety
unestablished. It documents conditional verification without initiating a
reload.

The installed recovery adapter queries the native Klipper status interface and
accepts CFS only when `cfs_activity` is verified `idle` for strict operations. Its native `box`
mapping currently returns `unknown`; the recorded target evidence exposes
connectivity and slot metadata. See the [recovery source](../scripts/stock-first-recovery.py)
and [recorded native review](stock-reference-library.md#database-and-native-evidence).
This follow-up used source records and published documentation only. No printer
operation or controller command was performed.

## What the evidence establishes

- [Creality's CFS workflow](https://store.creality.com/blogs/all/creality-cfs-main-functions-and-workflow)
  describes a steady white slot light as normal idle with filament inserted.
  A breathing white light indicates printing. The guide also describes
  buffer-driven feeding independently of a print task. The slot light does not
  establish that every feeder, hub and buffer is inactive or that no operation
  is queued.
- A [third-party protocol review](https://github.com/grant0013/K2-OpenKlipper/blob/main/docs/CFS-PROTOCOL.md)
  distinguishes an idle load/unload engine from an armed steady-feed state.
  This is evidence from a custom implementation, not a supported native API
  contract for the installed Creality build. Its state or raw commands cannot
  be substituted for the native interlock.
- The existing native `box` observations do not expose a verified
  mechanical-inactivity predicate. No supported operator procedure was found
  that establishes the complete interlock. Native readiness and slot lights
  are useful context and cannot alone authorize a reload or Stock Mode.

## Narrow request for Creality

For the K2 Plus native firmware and CFS controller build, ask Creality to
confirm a supported read-only indication of mechanical inactivity covering
pre-feed, load/unload, hub and buffer-assisted feed, including queued or
autonomous operations. Ask whether a documented operator procedure can
establish and maintain that state without actuating filament, and whether the
steady-white indication covers the whole unit or only a slot. Request the
signal's exact semantics and when it becomes invalid. Share build information
privately if support requests it.

If Creality confirms a supported procedure or interface, evaluate it against the
existing fail-closed gate before any native reload or Stock Mode. Recheck
native print, pause, probe and readiness state immediately before an authorized
operation. Keep the Home-Z hold and separate calibration authorization active.
No manual confirmation is converted into an invented `idle` value.

## Operation-specific correction

Core 0.3.109-dev uses the existing static predicate for non-actuating
Stock Mode and approved configuration-file restoration. It does not assert CFS
inactivity. Both Klipper macro reload paths require the strict predicate because
native configuration loading constructs the CFS wrapper and its mechanical
behavior is unverified. The guarded core update installed 0.3.109-dev without
reloading Klipper. No physical Stock Mode or restore acceptance followed.

## Native reload procedure boundary

Klipper documents [`RESTART`](https://www.klipper3d.org/G-Codes.html#restart)
as a host configuration reload and internal reset. It does not clear MCU errors
or load new software. The installed native source review also found that loading
the configuration constructs the Creality CFS wrapper. Upstream documentation
does not establish the wrapper's mechanical behavior on this build. The prior
native source finding and unknown CFS state therefore still block this reload.

Before a future authorized reload, obtain a Creality-supported way to establish
whole-unit inactivity or a documented maintenance procedure covering CFS
initialization. Recheck live print, pause, probe and Klipper readiness, retain
the exact registered configuration and rollback, and obtain the applicable
reload consent. Verify the registered macros without starting calibration.
Physical calibration requires separate authorization and clearance of Home-Z.
No raw CFS command or invented idle value satisfies the gate.
