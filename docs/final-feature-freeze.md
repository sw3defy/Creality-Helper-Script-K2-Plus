# v1.0.0 feature freeze

## Progress-display candidate

Core 0.3.104-dev / Recovery v97 retains the frozen 23 options and direct Git
architecture. The shared display reports completed stages and measured file
counts, with 100% reserved for successful completion. The
[physical register](v104-physical-acceptance.md) records acceptance separately.
The public installer remains disabled.

## Published candidate

[Core 0.3.103-dev / v96](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/releases/tag/core-v0.3.103-dev)
is pinned to `94f5167572c3bfddeb41d2f88903c67e8b45192f`. The consolidated component
digest is `c0b95774a6ea8366b6745fb866d570c7c347a652f943a27f846e6f31043bab24`.
The generated manifest archive is 445,268 bytes with SHA-256
`dac0152bf682710c2da21cb16e2ef018f2d331939b4c78ec792b0f958b02edfd`.
The release is Git-only and has no installer archive asset. The three changed
component tags point to the same source commit.

[Essential CI](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/51019890087)
passed. [Web Wiki deployment](https://github.com/sw3defy/Creality-Helper-Script-Wiki-K2-Plus/actions/runs/51020310283)
passed. The full regression job was skipped.

Core 0.3.103-dev / Recovery v96 is the consolidated offline candidate. The
owner-reported installed baseline remains 0.3.99-dev / v96. Direct Git is the
update mechanism. The public installer remains disabled. No printer connection,
native change, service restart or hardware operation occurred in this assignment.

The [23-option preview](final-feature-interface-preview.html) shows layout only.
Runtime values are detected and refreshed on the printer. Visible numbers are
independent of the persistent internal IDs.

## Completed in source

- Option 06 retains the existing scoped calibration coordinator and save path.
  Successful future calibrations also retain separate X/Y spectra when available.
- Option 07 manages Resonance Graphs and Bed Mesh Comparison independently.
  Both use the shared exact-block registration and recovery journal. Graphs use
  retained spectra and produce separate SVGs. Mesh comparison uses existing
  native profiles with identical coordinates and parameters and writes a private
  numerical result. Neither command moves the printer or changes calibration.
- Option 02 can restore verified original Moonraker Python source files when
  the device-specific approved reference and read-only ROM agree. It preserves
  configuration, databases, authentication, camera settings and native service
  definitions. It stops and starts only Moonraker after confirmation and retains
  an independent rollback journal. Unsupported differences fail closed.
- Option 15 provides selective restore. The supported native setting is
  `[respond] default_type` in the primary configuration, projected from a
  selected backup and restricted to the verified native ROM value. Other native
  changes remain subject to exact build/path/byte approval. Unrelated settings
  are preserved. Reload is a separate operation.
- Stock Mode and Complete Uninstall account for both advanced registrations.
  Native reload and physical verification remain separate authorizations.
- Option 09 retains the independently supported Linux desktop HelixScreen
  workflow. On-printer touchscreen and AI coexistence are unverified and remain
  unavailable.

## Remaining acceptance

The [physical register](final-physical-acceptance.md) distinguishes source
implementation, historical evidence and unverified behavior. The owner must
separately authorize the exact deployment, native changes and any physical
operations. Home-Z remains held. No calibration, CFS actuation or print is
authorized by this candidate. No public installer or stable asset is enabled.

The [native restoration guide](native-restoration.md) describes the supported
scope and failure handling. The [advanced macro guide](advanced-klipper-macros.md)
describes invocation and data retention.
