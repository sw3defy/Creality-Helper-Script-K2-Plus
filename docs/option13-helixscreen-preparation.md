## Current decision — 18 December 2026

The v73 acceptance did not change the on-printer screen restriction. The
upstream K2 installation conflicts with native screen, camera and AI behavior.
Retain the existing separate-desktop planner and keep Option 13 locked. No
printer screen, native service or firmware changes are proposed.

# Option 13 — HelixScreen preparation

HelixScreen is an alternative touchscreen. Keep option 13 listed and locked
until its value and native behavioral parity can be established for the
verified K2 build. No installer, display takeover, service change or reboot has
been performed.

The [HelixScreen K2 guide](https://helixscreen.org/guide/install-k2/) describes
stock-firmware support and reports that its on-printer installation replaces
Creality's screen program. It also reports loss of the Creality Cloud camera
stream and replacement of Creality's AI failure detection while installed.
These are upstream statements, not measurements on this printer. They create
a Stock First safety and native-functionality conflict for the documented
installation path.

For subsequent development, first evaluate a separate-screen deployment through
Moonraker, which the [upstream project](https://github.com/prestonbrown/helixscreen)
also describes. If an on-printer mode is still considered, establish exact
service and file changes, native safety and camera preservation, independent
rollback, ownership and recovery, and a separately approved physical
acceptance procedure. Do not replace native motion, homing, CFS or safety
behavior. No automatic installation is available.

## Separate desktop path — 18 December 2026

The [upstream Linux desktop guide](https://helixscreen.org/guide/install-linux-desktop/)
documents a separate x86_64 graphical Linux application from HelixScreen 1.1,
requiring glibc 2.31 or newer, libusb and network access to Moonraker on 7125.
It also documents running the unpacked desktop archive without installation.
The desktop mode does not take over the printer's screen. Keep the printer's
native UI, camera, authentication and services unchanged.

`tools/helixscreen_remote_plan.py HOST` prints the documented launch arguments
for a bare hostname or IP address. It makes no network connection, runs no
program and accepts no credentials or arbitrary URL. The `helix-screen`
executable must already be on the separate desktop's PATH. Use a trusted
network and the native authentication mechanism; never add credentials to the
URL or broaden trusted-client settings. The command can be reviewed before use.

This is a preparation aid, not an installer or an acceptance result. Option 13
remains locked. Separate-device compatibility, native control parity, CFS and
camera behavior, resource use and authentication require a separately scoped
review and authorization before any live testing. The on-printer path remains
blocked by the upstream native-screen and AI conflicts. No printer operation
or frontend configuration was performed for this preparation.
# Current desktop installer

Option 08 retains a separate Linux x86_64 desktop path. On that computer,
with glibc 2.31 or newer and libusb-1.0, obtain
`tools/helixscreen_remote_plan.py` from the project and run
`python3 helixscreen_remote_plan.py install --download`. The tool downloads
the pinned official v1.1.4 archive in bounded chunks and checks its SHA-256
before safe extraction. Alternatively pass the downloaded ZIP to `install`.
Use `check`, `launch PRINTER_HOST` and `remove` for the local lifecycle.
Removal preserves the installation and settings under a new name. The launch
connects to native Moonraker only when explicitly invoked. No printer files or
native screen are changed. Desktop GUI and native behavioral parity remain
unverified. Historical notes below describe earlier states.
