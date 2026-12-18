# Core 0.3.68-dev / Recovery v71 candidate

## Scope

Option 12 uses the previously developed passive timelapse component and the
existing camera snapshot bridge. Option 27 remains the read-only add-on update
checker. Option 13 remains locked because the native touchscreen and AI
behavior have not been established for the alternative screen.

The shared feature transaction installs one owned component file in a disabled
state. Activation separately describes the exact native configuration suffix,
component link and Moonraker restart for confirmation. Capture remains off
until explicitly enabled in the frontend. The component does not send G-code,
change macros, or modify the camera or authentication policy.

The private receipt records the original configuration and metadata. The
stock checker recognizes only the exact receipt-bound suffix and link, with
the original configuration matching the approved reference. Disable restores
the original bytes and removes the link. Revert to Stock disables timelapse
before other add-ons; Complete Uninstall requires it to be disabled and removes
the registered component. Captured frames and exports remain in the private
timelapse data directory for the owner.

## Recovery and deployment boundary

The v71 recovery support includes the coordinator, component and file
transaction. Existing v70 and earlier bundles remain immutable and are checked
against their historical file set. A pending timelapse receipt blocks core
updates and other lifecycle operations. Independent recovery can restore the
original configuration and reconcile the feature state after separate consent,
using the verified retained transaction implementation.
An ambiguous native service operation is never automatically repeated.

The review archive is published under `candidate-packages/` after the source
commit passes the existing CI workflow. Its source commit, size, SHA-256 and
component digest are recorded in the publication checkpoint. Candidate archives
are excluded from subsequent Git archives to avoid recursive packaging.

Activation requires an exact approved native configuration and loader, a
verified native Moonraker init definition with a demonstrated bytecode-write
policy, and a live safe-state check. The currently inspected native CFS
interface does not establish a reliable operation-idle state. The live gate
therefore remains fail-closed until that evidence is available. The native
loader, init behavior, effective configuration and frontend operation have not
been verified on the printer. Do not treat this candidate as physically
deployable or accepted until those gates are resolved.

No printer was contacted. Physical installation, native configuration changes,
service restarts, video streaming and performance acceptance require a
separate authorized assignment. The 15-second feature and 30-second core limits
remain unmeasured on the printer.
