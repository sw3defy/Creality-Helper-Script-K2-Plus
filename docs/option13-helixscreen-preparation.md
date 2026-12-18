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
