# Option 12 — Moonraker Timelapse

The subsequent [v71 integration](v71-timelapse-candidate.md) supersedes the
offline-only lifecycle status below. Physical activation remains gated.

## Status

The passive component and file transaction are implemented in
`features/timelapse/` and tested with synthetic Linux fixtures. They are
development source only. The menu remains locked and no package, native file,
service or printer has been changed. Integration with the shared ownership
registry, independent recovery and authorized service lifecycle is still
required before a deployable candidate can be prepared.

## Value and compatibility

Fluidd and Mainsail expose timelapse settings, frame status and rendering through
Moonraker's optional component endpoints. The native K2 build's equivalent
capture capability has not been established. If a working native component is
present, retain it and assess reuse before considering installation. The
proposed component adds time-based capture and optional video or frame export
using the existing fixed camera bridge. It does not provide layer-synchronized
capture, nozzle parking, retraction, or native print preparation. Those
capabilities require other integrations and are outside this scope.

The component registers the standard settings, last-frame, render and
save-frames endpoints and read-only file roots. Requests use the native
Moonraker endpoint authorization. Only bounded passive settings are writable.
The component reads `print_stats` and fetches JPEGs from the fixed local
`k2plus` camera route. It never issues G-code, changes macros, or changes the
native printing workflow. It starts only after observing an idle or completed
state followed by a new print. An unknown state, camera failure or restart
prevents capture for the current print. Captures are opt-in and disabled by
default. Existing user webcam records are untouched.

Frames and exports remain in a separate private data directory after removal.
Limits cover image size, frame count, free space and rendered output size.
Rendering requires a verified executable FFmpeg with H.264 support; the
component does not install it. Failed exports retain their partial files and
never overwrite prior outputs. Physical CPU, storage and camera coexistence,
frontend controls, and Creality Print behavior remain unverified.

## Native loading and rollback

Moonraker normally loads an optional component named `timelapse` from its
component package when a `[timelapse]` section is present. The proposed
transaction records original configuration bytes, permissions, ownership,
timestamps and extended attributes, then adds a precise section and an exact
link to the owned component. Removal restores the recorded original and removes
only that link. A durable private receipt supports retrying interrupted file
restoration. Unknown changes fail closed. No existing module or section is
adopted or overwritten.

The offline lifecycle controller requires explicit authorization and live
preflight callbacks before changes and before each reload. It commits only after
native verification and retains the receipt until restoration is verified.
Failed activation rolls back the exact staged files. If native restoration
cannot be verified, the receipt remains for authorized recovery. No default
service runner is provided.

The actual native loader path, all included configuration sections, bytecode
write policy, filesystem behavior and installed component identity must be
verified on the target. In particular, importing through a symlink must not
create a `__pycache__` file in the native tree. The transaction accepts these
preconditions only from a future verified controller. It performs no service
restart. A future integration must journal and verify the native reload and
health checks, register the exact native modification and recovery assets, and
support disable, removal and independent recovery. The existing native
Moonraker configuration and authentication policy must otherwise remain intact.
Any physical native change or Moonraker reload needs exact owner authorization.

## Sources

- [Moonraker Timelapse](https://github.com/mainsail-crew/moonraker-timelapse)
  documents the upstream component and macro-based approach. Its component
  invokes G-code for setup and hyperlapse, so that behavior was not imported.
- [Mainsail settings interface](https://github.com/mainsail-crew/mainsail/blob/v2.19.0/src/store/server/timelapse/actions.ts)
  and [Moonraker component loading](https://github.com/Arksine/moonraker/blob/v0.8.0/moonraker/server.py)
  establish the upstream interface. The installed Creality implementation
  still requires compatibility verification.
