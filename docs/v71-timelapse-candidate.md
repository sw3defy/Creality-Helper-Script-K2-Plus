# Core 0.3.68-dev / Recovery v71 candidate

## Published review package

| Identity | Value |
|---|---|
| Source commit | `e74ce7728e47f59ac2778a2a94ec917ac8489308` |
| Archive | `candidate-packages/core-0.3.68-dev-e74ce7728e47f59ac2778a2a94ec917ac8489308.zip` |
| Size | 253,898 bytes |
| SHA-256 | `e4f2d8786baee80d3a5b4fa99d57673b624049f67b1491ac019a5336c0e9829f` |
| Component digest | `29b51a4e1650d7ee0c3b00a6ca4c399c99ca9d6b3cc34544f1a90cb01f5155a0` |
| CI | [50253346733](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/50253346733), 612 tests passed on Python 3.9.25 and 3.15.2 |

The archive contains 30 mapped source components and the development and
disabled public entry points. All mapped bytes matched the committed blobs.
The existing package validator, syntax checks and LF checks passed for the
20 recovery-support components. Device-specific references and recovery
bundles are not included or replaced by this archive.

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
