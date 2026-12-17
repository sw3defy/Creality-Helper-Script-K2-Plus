# MASTER ASSIGNMENT 05 — OrcaSlicer and CFS incident checkpoint

## Permanent performance acceptance

All future option work follows the mandatory limits in
[Master Assignment 01](master-assignment-01-performance-acceptance.md) and
AGENTS.md. Historical timing criteria below retain their original scope.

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

## Orca host-agent and native CFS workflow (offline source review, 13 December 2026)

The owner confirms the CFS filament-selection dialog was absent before upload.
This is a distinct pre-upload compatibility failure; it is not caused by the
later missing-file print-start failure.

Orca's Creality-specific agent and its Device UI use separate settings and
protocols. In the official Orca v2.5.1 source, the Creality agent probes the
printer's native `/info` endpoint by appending `/info` to its API host (an
unqualified `http://<printer-ip>` therefore uses port 80). For a CFS-capable
model, it reads native `boxsInfo` over Creality's dedicated WebSocket, uploads
to `/upload/<encoded-name>`, and its multi-color start path sends the selected
`colorMatch` list and `multiColorPrint` preparation through that native
WebSocket. The independent Device UI field may point at Full Fluidd 4408 or
Full Mainsail 4409. These source-level findings describe the official upstream
implementation; the owner's installed build identifier `02.00.00.31` has not
been mapped to an upstream Orca release.

Official PR #13291's Plater integration selects a Creality-specific send dialog
for the Creality Print host type. The dialog obtains detected model/CFS slot
data, presents the filament-to-slot choices and a calibration toggle, then
serializes the chosen rows as `colorMatch` extended information. Source shows
the upload request occurs first; only after upload succeeds does the Creality
host open its printer WebSocket (port 9999 in the PR implementation) and send
the native `colorMatch` and `multiColorPrint` preparation messages. The
spool-holder choice follows a separate `opGcodeFile` path. This is the
source-documented native workflow; no hardware workflow was executed here.

The official Moonraker agent uses a different path. In Orca v2.5.1 it can query
native Moonraker `/printer/objects/query?box` and convert reported CFS slot,
material and color fields into Orca's filament-system payload. Its inspected
print path uploads through Moonraker and starts with `SDCARD_PRINT_FILE`; no
Creality `colorMatch`/`multiColorPrint` sideband operation was found in that
agent source. Upstream issue #14191 proposed a Moonraker send dialog, mapping,
and G-code remapping. It was later closed by stale-issue automation; that
status is not an engineering rejection. A comment points to merged PR #13752,
whose K-series CFS sync and mapping workflow is gated on
`host_type=crealityprint` and uses the Creality agent. That PR is not evidence
that the generic Moonraker host in v2.5.1 presents the same send dialog or
prepares prints through the Creality path. Moonraker CFS inventory
synchronization must not be treated as proof of complete native K2 CFS
selection, mapping-transmission, or print-preparation workflow.

The previously owner-reported working profile—API host `192.168.50.247` and
Device UI `192.168.50.247:4409`—matches the Creality-agent separation: native
API host on the printer address, dashboard-only URL on 4409. Selecting the
Moonraker agent while leaving the API host unqualified instead directs its
Moonraker requests to the default HTTP port 80, not native Moonraker 7125 or a
Moonraker frontend proxy. A Moonraker agent configured for 4409 should use
Moonraker's standard routes, not Creality `/info` or `/upload` routes.

Current source confirms Mainsail 4409 forwards only the explicit Moonraker
HTTP prefixes `/printer`, `/api`, `/access`, `/machine`, and `/server`, and
tunnels `/websocket` to native Moonraker 7125. It does not proxy Creality
`/info`, `/upload/...`, or Creality's separate printer WebSocket. Full Fluidd's
4408 presentation preserves native nginx API/WebSocket locations while
replacing only the frontend document-root presentation; the camera route
transformer is constrained to the unique 4408 server block. No reviewed
implementation change routes the Creality API through either frontend port or
changes native port 80. The native API and the two dashboard routes can remain
independent; no API emulation or route expansion is justified by this evidence.

The owner-reported HTTP 404 while testing the Moonraker agent is consistent
with an API-host/agent mismatch if the Moonraker agent was pointed at bare
`192.168.50.247` (port 80), but the exact request URL/path and effective
profile at that failed attempt are unavailable. The earlier retained Orca
profile/log evidence independently recorded `printer_agent_id=crealityprint`
and Creality `/upload/...` / server-info requests returning 404 through port
4409. These are protocol-routing observations; they do not prove that native
port 80 changed. No target endpoint or printer was queried for this review.

## Native API/UI routing and file lookup follow-up (offline review, 13 December 2026)

The owner's historical working configuration is reported as the printer's
bare address in Orca's Creality API host field and the same address with
`:4409` in the separate Device UI field. No raw copy of that old profile is
retained in the repository, so this remains owner-reported history. It matches
Orca's separate `print_host` and `print_host_webui` fields: the Creality API
host drives `/info` and native Creality transfer/API operations, while
`print_host_webui` is used separately by the embedded device view. A bare HTTP
host uses port 80; the native Creality CFS workflow uses its own WebSocket on
port 9999.

The earlier inspected 4409 Orca profile with
`printer_agent_id=crealityprint` is a distinct, incorrect saved arrangement:
it sends Creality `/info` and `/upload/...` requests to the Mainsail/Moonraker
listener and receives 404. The supplied connection screenshots show a
different state again: the selected host type is Moonraker, `:4408` or `:4409`
is in the API-host field, and Device UI is empty; they record a successful
standard Moonraker connection test at that time. The later owner-reported
Moonraker-mode 404 has no preserved effective URL/path, so its precise failure
cannot be established from those screenshots.

The route source/history comparison found no change that redirects native
port 80 or replaces Creality API paths. Mainsail's independently owned listener
on 4409 forwards Moonraker's `/printer`, `/api`, `/access`, `/machine`, and
`/server` HTTP prefixes and `/websocket` to native Moonraker 7125. It does not
forward Creality `/info`, `/upload/...`, or the native Creality WebSocket.
Fluidd's 4408 presentation retains native nginx API/WebSocket locations;
Camera Support inserts only fixed camera locations in the 4408 server block.
The native Creality API host and independent Device UI therefore coexist
without any replacement Creality API or additional proxy route.

The retained Klippy log identifies the active `[virtual_sdcard]` path as
`/mnt/UDISK/printer_data/gcodes`. The failed `SDCARD_PRINT_FILE` request names
`Christmas Star - Center Pin_PLA_21m16s.gcode`; Klipper's case-insensitive
file index lookup raises `KeyError` for that name. Its error path then accesses
`self.current_file.name` even though `current_file` is `None`, which raises
`AttributeError`, becomes an internal `SDCARD_PRINT_FILE` error, and shuts
Klipper down. This is a confirmed unsafe native error-handling path; no native
firmware patch was made.

Moonraker logs the first `/server/files/upload` as HTTP 201 and the subsequent
`/printer/print/start` as HTTP 400, but do not record the first request's
multipart `root`/`path`, response body, or file-list state. A later second
upload ran Moonraker metadata processing against
`/mnt/UDISK/printer_data/gcodes` and returned 201, but Klipper was already
shutdown before that attempt. This shows the later upload's destination agrees
with Klipper's configured virtual-SD path; it does not establish where the
first upload landed or prove that file publication/indexing completed before
the first print-start command. Root cause of the initial missing index entry
remains unresolved. Do not retry print-start to investigate it.

The missing-file condition and unsafe shutdown cascade are separate findings:
the log establishes the failed lookup and native exception defect, but it
cannot distinguish an initial wrong upload root, file visibility/index timing,
or another native list-state problem. The absent post-restart logs also leave
the slot-1 CFS retraction unexplained and unlinked to the failed print start.

**Interim finding:** the most direct route to preserve the full native CFS
selection and preparation behavior is the Creality-specific agent with API
host set to the bare printer address (native port 80) and Device UI separately
set to 4409. This is source-backed and consistent with the previously
owner-reported working field layout, but not freshly verified in the installed
Orca build. Full CFS acceptance remains blocked until that exact build exposes
and completes the pre-upload selection/mapping flow, or an equivalent native
workflow is demonstrated without bypassing Creality's mapping path. Do not
substitute generic Moonraker upload success for this acceptance.

External source review: [OrcaSlicer PR #13291](https://github.com/OrcaSlicer/OrcaSlicer/pull/13291), [merged Creality K-series PR #13752](https://github.com/OrcaSlicer/OrcaSlicer/pull/13752), [v2.5.1 Creality host source](https://github.com/OrcaSlicer/OrcaSlicer/blob/v2.5.1/src/slic3r/Utils/CrealityPrint.cpp), [v2.5.1 Moonraker agent source](https://github.com/OrcaSlicer/OrcaSlicer/blob/v2.5.1/src/slic3r/Utils/MoonrakerPrinterAgent.cpp), [OrcaSlicer issue #15675](https://github.com/OrcaSlicer/OrcaSlicer/issues/15675), and [Moonraker CFS mapping issue #14191](https://github.com/OrcaSlicer/OrcaSlicer/issues/14191). These are upstream source/issue findings, not proof of the owner's installed build behavior.

## Practical local profile and read-only route diagnosis (13 December 2026)

The retained OrcaSlicer configuration currently has a machine profile with
`host_type=moonraker`, a bare printer address as `print_host`, no explicit
Moonraker port in that profile, and `:4409` as `print_host_webui`. The
application configuration header identifies OrcaSlicer 2.5.3; no executable
file version was separately verified. The local device-agent map also retains
a Creality Print entry for the bare printer address, and `last_selected_machine`
names that agent. Do not conflate this local agent-map history with the
machine preset's current `host_type`.

The 13 December application log records `MoonrakerPrinterAgent` repeatedly
failing to fetch server info with HTTP 404. It does not record the request URL,
path, or response body. The official v2.5.3 Moonraker agent source fetches
`/server/info`; with a bare HTTP host and no port, the URL resolves to the
default HTTP port 80. That source-derived route matches a direct read-only
target result: port 80 `/server/info` returned HTTP 404 with `text/html` and a
140-byte body. The local app log records only status 404, so the exact client
request is a high-confidence reconstruction rather than a captured URL.

The same local application log then records Creality's native agent requesting
`http://<printer-address>/info`, receiving model F008, and enumerating one CFS
with four loaded slots. A direct read-only target query also returned JSON 200
for port 80 `/info`. This supports the owner's prior Creality API + separate
Device UI arrangement; it does not prove a successful current Orca send-dialog
or physical print. The owner configuration was not changed.

Read-only target checks at the current standby/Ready state returned:

| Route check | Result |
|---|---|
| Native port 80 `/info` | HTTP 200 JSON; model F008 |
| Native port 80 `/server/info` | HTTP 404 HTML; 140 bytes |
| Native Moonraker 7125 `/server/info` | HTTP 200 JSON |
| Full Fluidd 4408 `/server/info` | HTTP 200 JSON |
| Full Mainsail 4409 `/server/info` | HTTP 200 JSON |
| Full Mainsail 4409 `/info` | HTTP 200 HTML frontend, not Creality API JSON |
| Moonraker `box` query | HTTP 200; connected/enabled object with T1–T4 records |
| Native Creality WebSocket port 9999 | TCP listener reachable; no control method sent |
| Native nginx syntax | `nginx -t` passed; no reload performed |

The native route split is operating as intended: port 80 serves the Creality
API, port 7125 serves Moonraker, and 4408/4409 serve transparent dashboard
Moonraker paths. A Moonraker host pointed at the bare printer address therefore
hits the Creality listener's 404 for `/server/info`. Official OrcaSlicer v2.5.3
Moonraker source also queries Moonraker's `box` object and builds a CFS tray
inventory, so generic Moonraker CFS detection exists in that source. Its local
print path uploads through Moonraker and starts with `SDCARD_PRINT_FILE`; the
Creality agent instead queries native `/info` and its native slot protocol and
constructs Creality-specific `colorMatch`/`multiColorPrint` or `opGcodeFile`
messages. Source review alone does not establish that the generic agent offers
the required pre-upload mapping dialog or equivalent native print preparation
in the owner's installed build. For the owner's reported native workflow, keep
the Creality Print agent on the bare native API address and use 4409 or 4408
only in its separate Device UI field if that pairing is available in the
selected profile. The retained local config does not prove that exact earlier
selection. A generic Moonraker agent must target Moonraker (7125 or a verified
frontend route) for `/server/info`. No Helper Script proxy or native route
change is justified by this 404. Source reviewed: [OrcaSlicer v2.5.3
Moonraker agent](https://github.com/OrcaSlicer/OrcaSlicer/blob/v2.5.3/src/slic3r/Utils/MoonrakerPrinterAgent.cpp)
and [Creality host](https://github.com/OrcaSlicer/OrcaSlicer/blob/v2.5.3/src/slic3r/Utils/CrealityPrint.cpp).

The target's current Moonraker `box` object reported connected/enabled with
four slot records. In the retained 04:17 reconnect window, Moonraker logged
Klippy connection removal at 04:17:45 and re-establishment at 04:17:47, then
an initial 503 for `/printer/objects/list` while Klippy reconnected. Klippy
records around 04:17:53–04:18:00 include CFS state/remaining-length polling
and slot-data refresh. No explicit retract/load command is captured in this
bounded window. These records do not explain the owner's observed slot-1
retraction and cannot exclude compiled native initialization behavior. No CFS
actuation was performed. The route checks are targeted live checks, not a
comprehensive stock-file hash audit.

## MA05 — repeated slot-1 CFS symptom after full reboot (13 December 2026)

**Owner-reported physical result:** after a complete printer reboot, the native
CFS initialization again pulled white filament in slot 1 (1A) completely out.
The owner also reports that inserting filament to its normal physical limit no
longer triggers automatic slot-1 loading. Slots 2–4 reportedly completed the
initialization test correctly. This establishes repeatability of the reported
slot-1 symptom across the two observed restart episodes; Codex did not actuate
the CFS or reproduce the behavior.

**Direct read-only target observations after that reboot:** Moonraker reported
`print_stats=standby`, idle timeout `Ready`, and a top-level connected/enabled
`box`. Its `box` projection gave T1 `state=connect`, `mode=0`, and
`filament_detected=None`; T2–T4 were `None`/`-1` and also had no presence value.
The native read-only `/printer/filament_state_get` endpoint returned only a T1
entry with a connection count and numeric material field. It did not expose a
per-slot presence transition or per-slot feeder-motor status. The generic
`filament_switch_sensor filament_sensor` was disabled and false; it is the
toolhead sensor, not proof about a CFS slot sensor. Native `motor_control`
reported printer motion `motor_ready=true` and `is_homing=false`, which is not
CFS feeder-motor telemetry. The native motor-error and motor-cut detail GETs
returned empty objects; their scope does not establish CFS motor health.

**Latest reboot log evidence:** Moonraker logged Klippy becoming ready at
approximately 17:30:38 local target time. The bounded Klippy startup window
contains repeated parser/Serial_485 records and seven log entries naming
`RETRUDE_ERR2[0x14]`; subsequent status logging continues to include that state
label through the later captured log tail. This is a native-reported state
label, not a decoded diagnosis. Unofficial reverse-engineered notes for a
different K1C CFS/firmware variant use a different numeric code, so those notes
are not used to interpret this target's suffix ([reference](https://github.com/tomaspakosta/k1c-cfs-klipper)).
The captured log does not establish which
initialization command, if any, caused the physical pull-out.

**Configuration and ownership scope:** targeted read-only SHA-256 comparisons
show the active `box.cfg`, `gcode_macro.cfg`, `motor_control.cfg`, and
`printer_params.cfg` match their ROM counterparts. `printer.cfg` differs, as
already recorded in prior approved-reference work; this targeted check did not
reclassify that difference or constitute a comprehensive integrity audit. No
printer file or service was changed. The reviewed Helper Script runtime path
reads native Moonraker state and no direct Helper Script CFS actuation path was
identified; indirect influence is not excluded by source review alone.

**Assessment:** repeatability after reboot makes a transient process-only
state explanation less sufficient, but does not distinguish a slot-specific
sensor, feeder/connection mechanism, native firmware/device state, persistent
state, or an indirect integration trigger. The read-only APIs do not expose
enough per-slot telemetry to determine whether slot 1's physical sensor or
feeder motor is working. Do not reset persistent state, clear an error, repeat
slot tests, load/retract filament, or use a CFS control to diagnose it. Keep
slot-1 automatic-loading acceptance blocked pending a native Creality
diagnostic or other non-actuating evidence that can distinguish sensor input
from feeder response.

## MA05 — native meaning of the CFS retract state (13 December 2026)

**Targeted native binary inspection:** read-only `strings` inspection of the
installed firmware 1.1.8.0 Creality Klipper `box_wrapper.cpython-39.so` found
the native state name `RETRUDE_ERR2`. The same compiled wrapper contains
Creality message entries key865 and key849, each worded “retrude error, failed
to exit connections.” This directly establishes the wrapper's retract/exit
failure vocabulary. It does **not** prove which key is emitted for the observed
state, what the bracketed argument encodes, or which component caused it.

Creality's [general error-code list](https://wiki.creality.com/en/printers-general-documents) separately defines FR2865 as “Feed issue,
filament failed to exit extruder.” This is consistent user-facing context, but
no available source or captured event maps the exact logged `RETRUDE_ERR2`
instance one-to-one to FR2865. A community table for a different K1C CFS and
firmware uses different numeric definitions and is not applied here.

The saved Klippy log repeatedly reports the retract state during native
Serial_485 status traffic and identifies associated T1 data as CFS. It does
not decode the bracketed argument as a slot/address, report a per-slot inlet
sensor edge or feeder-motor result, or record a specific user load/retract
command at that time. The owner's separate physical report remains the evidence
of actual slot-1 pull-out and subsequent auto-feed failure. The code names
describe a retract/exit-path condition; they do not prove an inlet-sensor
failure or explain why the CFS moved during initialization.

**Bounded diagnostic procedure:** make only a passive observation of the
current 1A LED and touchscreen slot-presence indication, comparing 1A with
slots 2–4; do not insert, push, pull, load, retract, reset or run a CFS test.
Creality's published indicator guide distinguishes normal inserted/idle,
feeder-versus-hub, and slot-plus-hub-but-printer-load-failed states by LED
pattern ([CFS workflow and status indicators](https://store.creality.com/blogs/all/creality-cfs-main-functions-and-workflow)). If 1A is displayed as empty while
filament is already physically present, the Creality regional distributor's
TL4856 support article describes the matching symptom (no automatic take-up
and an empty indication) as a worn or jammed independent inlet sensor
([support article](https://help.electusdistribution.co.nz/hc/en-us/articles/53756127416729-K2-Plus-Combo-TL4856-Filament-not-detected-by-CFS)). Its confirmation method requires moving filament and tube and its repair method disassembles the module; neither is appropriate under this no-actuation assignment. In that case, provide the logs to Creality support and request their assessment of the slot-1 inlet module and warranty guidance. If the LED/screen indicates filament, do not infer the sensor is healthy; ask support to decode the retract state and distinguish inlet, feeder/hub, and downstream path status before any movement test.

**Helper Script influence review:** observed boot links place native Klipper and
Moonraker before the independently owned Fluidd, Mainsail, and Camera services.
Reviewed Helper Script code uses Moonraker for status and web presentation and
does not issue CFS or Serial_485 commands. This weighs against an add-on startup
command causing CFS initialization, but does not exclude resource contention or
prove event causation. Native CFS initialization remains in Creality's Klipper
and device integration. No native change, service restart, or CFS actuation was
made.

## MA05 — slot-1 presence signal works, automatic feeder stays silent (13 December 2026)

**New owner-reported physical observation:** the owner manually removed and
reinserted the white filament in slot 1. Removal turned off the corresponding
CFS indicator and the touchscreen reported no filament. Reinsertion illuminated
the indicator and the touchscreen reported filament present. The owner confirms
the feeder motor was completely silent on reinsertion. These observations
support that the slot-presence/status path detects and reports those transitions
in this event. They make a completely failed inlet presence input less likely,
but do not verify its entire sensing circuit, the separate hub sensor, preload
request processing, feeder drive electronics, or forward motor operation.

Creality's K2-series instructions say to align filament with the slot tube and
push until the system pulls it, after which it should automatically load
([K2-series CFS loading instructions](https://wiki.creality.com/zh/k2-flagship-series/cfs-filament); [K2 Plus user guide](https://wiki.creality.com/en/k2-flagship-series/k2-plus)). The reported illuminated/present state with no feeder sound is therefore a failure of the documented expected loading behavior, not evidence that the slot is empty.

### What the repeated retract state does and does not establish

The compiled K2 Plus 1.1.8.0 wrapper evidence already recorded above places
`RETRUDE_ERR2` in retract/exit-path state vocabulary. The new observation does
not decode `[0x14]`, establish that this state is latched, or prove that it
suppresses the automatic-feed trigger. The same label's recurrence after a
complete reboot could be persistent state or a state newly reported/recomputed
during initialization; existing logs do not distinguish these. No available
read-only API exposes the per-slot feeder command/drive result or hub sensor
state. The owner's earlier report that startup pulled the filament out proves
only that reverse-direction movement occurred then; it does not prove the
feeder or driver can now move forward.

Creality's public feed codes provide useful *stage vocabulary*, not a mapping
for this native state: FR2835 describes the loader-to-hub segment, FR2836 the
hub-to-extruder-detector segment, and FR2865 an exit/feed failure. None of the
available official material maps `RETRUDE_ERR2[0x14]` to one of these codes or
to an autoload inhibit ([Creality general error-code list](https://wiki.creality.com/en/printers-general-documents); [FR2836 details](https://wiki.creality.com/en/printers-general-documents/FR2836)).

### Bounded diagnostic and recovery proposal — approval required before actuation

1. **Do not retry or clear the condition now.** Avoid touch-screen Load/Extrude/
   Retract, repeated insertion, a CFS test, a service restart, or a reboot. Each
   could command feeder/hub motion, and no model-specific recovery for this
   exact state has been verified.
2. **Ask Creality support for a K2 Plus, firmware 1.1.8.0-specific answer** to
   these four points: decode `RETRUDE_ERR2[0x14]`; whether that state blocks
   automatic preload; how to obtain non-actuating readings for 1A inlet state,
   hub state, preload request/feeder command, and feeder result; and the
   approved recovery sequence, including whether any “clear”, “retry”, or
   reset command moves filament. Send the existing logs and the chronology
   (reboot retraction, slot indicator/touchscreen transitions, silent feeder).
3. If support supplies a **read-only** diagnostic, capture one bounded sample
   for 1A and a known-working slot, with timestamps and the exact LED color/
   flash pattern; do not generate a new movement event to obtain it. The LED
   color and rhythm were not recorded in the owner's report, so “illuminated”
   alone cannot classify slot-versus-hub state.
4. Only after Creality identifies an approved motion-producing recovery, obtain
   separate owner approval for that exact step. If a single native load test is
   later authorized, observe the native error, 1A LED, screen state, and
   support-approved feeder/hub diagnostics; stop immediately on another
   unexpected retraction, grinding, or fault. Do not substitute generic retry,
   error-clear, or power-cycle instructions.

**Cause remains unresolved.** Current evidence shifts priority from a wholly
dead presence sensor toward the automatic activation/gating path, an unobserved
hub/secondary state, feeder command/drive, or a native persistent/runtime
condition. It cannot determine whether firmware withheld the command or the
motor path failed to execute it. The prior source review found no direct Helper
Script CFS/Serial_485 command path and showed add-on boot links after native
Klipper/Moonraker; no evidence proves an indirect Helper Script cause, and
resource influence remains unmeasured. No printer operation was performed for
this follow-up.

## P0 — owner reports all four CFS slots fail to load (13 December 2026)

**New owner-reported scope:** the owner now reports that none of the four CFS
slots can load filament. This supersedes the earlier one-slot scope for current
triage. The previous observations remain: slot 1 presence changes were shown by
its indicator and touchscreen, its feeder was silent on insertion, and it
retracted filament during two startup/recovery episodes. The owner has not
reported equivalent slot-by-slot sensor traces for slots 2–4. This is a
system-wide functional failure report, not a directly observed test by Codex.

### Read-only native integrity findings

On the current target, printer firmware sources previously checked agree on
Creality version 1.1.8.0. A focused active-versus-read-only-ROM comparison
covered the native Klipper `box` shim and compiled wrapper, serial-485 shim,
compiled wrapper and queue components, CFS firmware image files and their
version manifest, the native Klipper/Klipper-MCU/Moonraker service definitions,
and the active CFS profile `box.cfg`. Inspected content and metadata matched
their corresponding ROM copies. A direct, bounded check against the currently
installed approved schema-3 baseline found matches for each of the nine
reference entries among those 14 selected native files. The five CFS firmware
image/version-manifest paths were not entries in that approved baseline, but
their installed copies matched the corresponding ROM copies. The active
`box.cfg` matches the model/build profile under the firmware tree; it is not a
new unapproved difference. The active `printer.cfg` has a previously known
delta and five native include directives, including `box.cfg`; this assignment
did not reclassify the delta or perform a comprehensive schema-3 stock audit.
No native file was restored or changed.

The CFS image files present in the printer's ROM establish only which images
are packaged. No verified read-only interface in the retained evidence
identifies the firmware actually running on the CFS controller. A filename
search under persistent storage found the active `box.cfg` but did not prove
the absence or consistency of opaque or differently named CFS state in
databases. The full runtime/persistent-state comparison therefore remains
incomplete; no database was opened or modified for this checkpoint.

The read-only system view showed the ROM mounted read-only and UDISK mounted
read-write; no additional CFS-specific bind mount was identified. Native
`mcu_update`, `device_manager`, `klipper_mcu`, Klipper, Moonraker, and
`refresh_device_status` service definitions matched ROM. Their inspected boot
links run before the owned Fluidd, Mainsail, and Camera links. Add-on source
review found no direct CFS or Serial_485
command path. These facts weigh against direct command substitution by the
Helper Script, but do not exclude indirect CPU, memory, scheduling, network,
or startup timing influence. No resource-pressure measurement proves or
disproves such influence.

### New log correlation and limits

The current native Klippy log has two events, at approximately 18:48:56 and
18:50:52 target time, where `RETRUDE_ERR2[0x14]` is logged with native `key849`,
message “retrude error, failed to exit connections,” and values identifying
1A. This supersedes the earlier uncertainty about which message accompanied
those two particular state records. It does **not** decode the hexadecimal
argument, prove a persistent/global feed inhibit, identify the failed
connection/component, or explain the newly reported failure across all four
slots. The event is slot-1-specific while the current failure report is
system-wide. Do not infer a shared CFS fault solely from this correlation.
Raw Serial_485 payloads are intentionally omitted.

### Timeline and cause assessment

Retained records describe several Helper Script core updates and the
installation/update of Full Fluidd, Full Mainsail, and Camera Support. Camera
integration owns its route/service resources; no reviewed operation changed
native CFS configuration or CFS firmware. Native Klipper/Moonraker restarts
and a later full reboot are present in the incident chronology. The failed
Orca upload/print-start path caused a Klipper shutdown, but supplied logs do
not show a successful print start or a CFS command before that shutdown. The
first reported CFS anomaly followed service recovery; the later slot-1 symptom
recurred after full reboot; the owner now reports all slots fail to load. This
timeline raises concern about a common native CFS path but cannot establish
that Helper Script, OrcaSlicer, a restart, or a particular native operation
caused it. The exact last known all-slot successful feed test is not present
in the retained evidence; the older “slots 2–4 tested correctly” report is
not evidence that they loaded successfully in the current state.

The private chained history was inspected read-only at event-summary level:
388 rows comprise 43 `core_update`, one `core_install`, three
`feature_install`, 15 `feature_update`, one `recovery`, one
`complete_uninstall`, four `feature_recovery`, 292 `integrity_verification`,
24 `operation_failure`, one `stock_capture`, one `detected_difference`, and
two `reference_reuse` events. Those event summaries contain no explicit
references to native `box.cfg`, `printer.cfg`, CFS, or Serial_485 paths. This
is supporting evidence that the recorded lifecycle actions did not declare
direct CFS-file operations; it is not a complete per-transaction changed-path
audit and cannot exclude indirect runtime or timing effects.

Current candidates remain unresolved: shared hub/outlet feed path or drive,
shared CFS communication/controller state, native firmware gating or a
persistent/runtime inhibit, and indirect integration/resource influence.
Slot-presence signaling was observed only for 1A, so it cannot establish that
all four slot inputs or the shared downstream path are healthy. The current
native log's key849/1A event does not distinguish an absent feed command from
a command that failed to move filament.

### Safe next action — prepared, not executed

Preserve the exact post-reboot Klippy/Moonraker logs and submit them privately
to Creality support with the model, firmware 1.1.8.0, four-slot failure report,
slot-1 insertion/removal indication, silent feeder observation, and
`RETRUDE_ERR2[0x14]`/key849 timestamps. Ask support for a **non-actuating**
diagnostic that reports the shared CFS controller/bus state, each slot's
presence and feeder-command/result state, hub/outlet sensor state, and whether
the key849 condition inhibits loading; also request the exact approved
recovery procedure and a warning of any step that moves filament. Do not
clear/reset errors, run load/retract/test operations, disconnect cables,
restart services, reboot, or alter firmware/configuration while awaiting that
response. Creality's general [FR2836 guidance](https://wiki.creality.com/en/printers-general-documents/FR2836)
discusses a possible blockage between the CFS hub and extruder detector and a
hub outlet motor issue; it is a broad downstream-feed reference, not a diagnosis
of this incident or a justification to replace a part.

If support cannot exclude Helper Script influence and an isolation experiment
is warranted, prepare a separate owner-approved transaction that temporarily
disables only the three registered add-on services, preserves their files,
registries, histories, camera record, native services, and recovery bundles,
and verifies the owned service state before/after. Do not perform this now.
Read-only observation during isolation cannot prove CFS feed recovery; any
physical load test still requires Creality guidance and a separate exact owner
approval. No native restoration, uninstall, service change, reset, restart,
reboot, or movement was performed in this assignment.
