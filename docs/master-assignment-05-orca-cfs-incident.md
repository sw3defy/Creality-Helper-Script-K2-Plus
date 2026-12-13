# MASTER ASSIGNMENT 05 — OrcaSlicer and CFS incident checkpoint

**Status:** investigation in progress. This document records the current
evidence boundary; it is not acceptance of Orca printing or CFS behavior.

## CFS slot-1 event after restart

The owner reports that after an OrcaSlicer print-start failure shut Klipper
down, the owner restarted Klipper and Moonraker. During the subsequent native
CFS initialization test, white filament in slot 1 was pulled completely out
of the CFS; slots 2–4 tested correctly. This is owner-reported physical
evidence, not a result observed by Codex. No further CFS movement or fault
reproduction is authorized by this assignment.

The supplied `moonraker.log` and `klippy (3).log` cover the failed print-start
and end at approximately 04:13:55 on 13 December 2026. They contain no
post-restart startup sequence or slot initialization test. Thus they cannot
confirm the reported retraction, identify which component commanded it, or
establish the slot state before or after restart. The logs show periodic native
`GET_BOX_STATE` polling before the incident, but no logged CFS actuation in
that interval. A polled status is not a movement command or proof of slot
mapping.

Previously collected stock-source review places CFS initialization in the
Creality-owned device-manager/Klipper integration and compiled box wrapper;
native Moonraker exposes the generic Klipper `box` status object but no
separate Moonraker CFS initializer. The available editable shim and compiled
symbol strings do not expose the per-slot initialization call order or prove
whether service restart invalidates/rebuilds slot mapping. This historical
reference evidence is reused, not freshly collected, and is insufficient to
compare the reported slot-1 result with a known-good post-restart sequence.

## Relationship to the OrcaSlicer failure

Moonraker logged Orca identification and HTTP 201 for the file-upload request,
followed by HTTP 400 for `/printer/print/start`. Klippy's first failure was a
case-insensitive virtual-SD file-list lookup `KeyError` for
`Christmas Star - Center Pin_PLA_21m16s.gcode`; its error path then dereferenced
`current_file` while it was `None`, emitted an internal `SDCARD_PRINT_FILE`
error, and shut down. Before this request, the logged `print_stats` state was
`standby` with an empty filename. A second upload and print-start request was
logged after Klippy was already shut down.

These records show that the requested file was absent from Klippy's indexed
virtual-SD file list when the first print-start command was processed. They do
not reveal the upload multipart `root`/`path`, response body, exact file
publication timing, or whether the uploaded entry was present in the G-codes
root. Therefore the upload destination mismatch remains a plausible
file-lookup cause, not a proven one. The failed request did not reach a
successful print start; the available log contains no evidence that print-start
G-code or its CFS selection/movement routines ran. This weighs against a direct
causal path from that failed request to retracting slot 1, but does not explain
the later restart-time behavior.

## Cause assessment

| Candidate | Evidence and status |
|---|---|
| Native Creality firmware/CFS initialization | The event was reported during the native CFS initialization test after restart. This makes initialization a temporal context, not a verified cause. The post-restart logs and exact command trace are absent. **Unresolved.** |
| Failed Orca print-start workflow | The file lookup failed before a successful print start; no print-start G-code/CFS operation is evidenced. A direct causal link is **not supported** by the supplied logs. |
| Klipper shutdown and subsequent recovery | The failed request shut Klipper down; the owner later restarted both services. The supplied logs stop before recovery, so no recovery-time CFS command or effect is captured. **Unresolved.** |
| Stale filament/active-slot/print state | No contemporaneous before/after snapshot of native `box`, active tool/slot, filament sensors, upload metadata or transaction state is available. The pre-failure periodic `box` polling does not record enough to establish a stale mapping. **Unresolved.** |
| Helper Script integration | The reviewed Helper Script runtime CFS path reads native Moonraker `box` status and summarizes it; the frontend servers transparently forward native Moonraker requests. No direct CFS write/actuation path was identified in the reviewed integration. This does not exclude an indirect contribution or unreviewed native behavior. **No direct evidence of Helper Script causation.** |
| Mechanical or filament-sensor issue | Only slot 1 was reported affected, but there is no inspection or sensor trace. **Unresolved; not diagnosed.** |

Do not attribute the incident to any candidate without the missing post-restart
evidence. Do not clear, remap, load, unload, test, or otherwise actuate CFS as
part of this investigation. Preserve the native motor/sensor safety behavior.

## Evidence needed to continue

The smallest useful follow-up is the complete post-restart Klippy and Moonraker
logs, including service startup through the CFS initialization test, plus any
already-collected read-only native status snapshot immediately before and
after that test. Preserve originals privately; redact credentials, device
identifiers, network addresses, filament/RFID values, and raw CFS payloads
before any public record. Do not generate new state by restarting services or
running CFS actions.

For the file lookup, retain the upload request's multipart `root` and `path`,
its response body, and a read-only file-list/metadata result for the exact
uploaded filename. Do not start a print to test the correction.

No printer contact, file change, service operation, CFS movement, or test
reproduction was performed for this checkpoint. The Home-Z safety hold and all
existing motion restrictions remain active. See the project test register for
the associated evidence classifications and the pending next step.
