# Option 12 — Standalone timelapse in the frontend panels

Core 0.3.70-dev / recovery v73 supplies an independently owned passive service.
It uses the existing Camera Support snapshot source and reads native print
status. It does not load a Moonraker component, edit native configuration,
restart native services, or send G-code. The blocked v71 native-loader design
and its package remain historical records.

The Fluidd and Mainsail Helper Script server bridges expose the existing
frontend timelapse panels only after the standalone service responds to an
authorized capability request. The bridges map timelapse settings, status,
events, exports and owned file access to that service. Other requests continue
to native Moonraker unchanged. This is a frontend compatibility layer, not
official Moonraker Timelapse or a replacement for it. No frontend release
files are edited. The separate viewer at port 4411 also lists generated files.

## Behavior and limits

- New installations enable automatic capture and rendering by default. Saved
  user choices, including disabling capture, persist across restarts and updates.
  The service observes an idle/completed state followed by a new print. It does
  not join a running print or continue after an unknown state or failure.
- Time-based capture uses the fixed existing camera snapshot. Intervals,
  frame rate and storage limits are bounded. Video rendering and frame archives
  are configurable. The service checks for the libx264 H.264 encoder in
  `/usr/bin/ffmpeg` at startup. Without it, capture remains available, frames
  are preserved and rendering reports the limitation. No encoder is installed.
- No layer-synchronized motion, parking, retraction, macro changes or native
  camera changes are performed. Captured frames and exports are private and
  remain after feature removal or Complete Uninstall.
- The service validates native user credentials or the actual TCP peer against
  native trusted-client policy. It ignores forwarded identity headers. Browser
  bridge access is restricted to literal IPv4 HTTP origins on the same host
  at ports 4408 and 4409. Native authentication policy is unchanged. Other
  hostnames, HTTPS and external reverse proxies are not supported by this
  bridge. Native settings outside the passive subset remain blocked.
- The native frontend panels and complete printing workflow have **not** been
  accepted on the printer. Actual target FFmpeg, native authorization response
  shapes, browser behavior and resource consumption require controlled physical
  acceptance. Offline fixtures do not establish live compatibility.

## Separately authorized physical acceptance

1. Verify the approved package identity, installed baseline, stock reference,
   retained recovery and live idle/safety predicates with the normal updater.
   Preserve all existing data. Stop on any failed guard.
2. Update the core with the guarded updater. Update the already installed
   Full Fluidd and Full Mainsail through their normal menus using the existing
   pinned frontend packages. This is necessary to install the changed owned
   server bridges; a core update alone does not replace them. Stage the
   existing pinned archives at the paths used by the normal menus. Each
   frontend update briefly stops and restores its own service and route.
   Verify native services and the existing Camera Support remain healthy.
3. Install and enable Option 12 with Camera Support active. Verify capture and
   automatic rendering are enabled by default and that user changes persist.
   Verify both native
   frontend timelapse panels appear, settings persist, unauthorized access is
   rejected, and no pending transactions remain. Capture and export require a
   separately authorized normal print; no print or motion is initiated by
   this procedure. Verify actual frames, MP4 playback/download and resource
   use only under that authorization.
4. On failure, stop and use the normal guarded Option 12 disable/removal.
   Keep the prior core and recovery bundles for a separately reviewed guarded
   rollback if the frontend bridge also needs reverting. Revert to Stock disables Option 12
   before Camera Support; Complete Uninstall removes only registered owned
   resources. Preserve private recordings and all user files. Do not remove
   Camera Support while Option 12 is active.

All lifecycle operations retain the shared ownership, transaction and
independent recovery guards. No physical deployment is authorized here.
