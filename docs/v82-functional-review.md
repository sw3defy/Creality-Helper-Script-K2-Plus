# Core 0.3.79-dev / recovery v82 functional review

This is an offline candidate. The owner-reported installed baseline remains
0.3.77-dev / v80. No printer connection, account provisioning, or deployment
was performed. The public installer remains disabled.

## Candidate identity

- Source `6ab993ea3cac27e37ec40da4c13acc219180d1c3`
- Archive `core-0.3.79-dev-6ab993ea3cac27e37ec40da4c13acc219180d1c3.zip`
- Size 1,911,892 bytes
- SHA-256 `bd8b0cc949652cad2f85d2ccd458831bdda27903423877691a4fbdb37d1c74ff`
- Component digest `d8eca8458a37d803734c67ca240bf90c14b705a56b1470dff2293009b7d6dbe8`

The archive passed ZIP, mapped component, source syntax and recovery metadata
validation in Linux. The migration rules preserve v80 and any v81 bundle.
Live target compatibility remains subject to the normal guarded updater.

## Managed companions

Options 15 and 16 now stage pinned OctoEverywhere and Mobileraker source,
CPython and wheel inputs into independently owned feature trees. Installation,
activation, deactivation, update and removal use the shared ownership,
transaction and procd lifecycle. The two services have distinct boot resources.
Only the selected feature is changed. The private companion state directory is
separate from the installed payload and is preserved on removal so credentials
and user state are not silently destroyed. Native Moonraker, Klipper, their
configuration, and the stock reference are not modified.

Installation requires the verified ARMv7 glibc runtime and network access to
the pinned upstream artifacts. If native Moonraker does not accept a read-only
local request, setup can accept a hidden native API key. The key stays in
root-only state outside the payload and is excluded from process arguments and
service output. Neither feature changes native authentication or creates an
account. Enabling a companion connects it to the respective external service;
the menu requests consent first. Cloud pairing and notification delivery still
require user-side acceptance. A running process and native API readiness do
not establish cloud pairing.

## Evidence and limits

The previously recorded ARMv7 import and JPEG results are reused. The four
focused Linux tests cover pin/resource agreement, archive path safety, private
state preservation and streamed transaction integrity. Previously retained
archives were used to confirm runtime and source extraction. The full local
regression suite and emulated benchmarks were not repeated. The existing CI
workflow provides consolidated regression coverage.

Real target installation, service boot/recovery, cloud pairing, notifications,
and the 15-second lifecycle and 5-second health limits remain unverified.
Options 11–14, 17, 19 and 20 retain their existing acceptance boundaries.
The v81 private Git random-device correction is included. Live GitHub backup
requires the user's separate repository and authorization. Timelapse recording
and export await a normal authorized print. Native HelixScreen integration
remains locked. No additional menu options were retired.

For physical acceptance, separately authorize the exact candidate and verify
the native idle and integrity gates first. Exercise only Options 15 and 16,
including native authenticated readiness, service start/stop, recovery and
their external pairing where applicable. Check native service health without
hardware actuation. Record actual durations and any unverified conditions.
