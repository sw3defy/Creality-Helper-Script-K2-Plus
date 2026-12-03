# TEST 01.10B — Native versus Full Fluidd behavioral matrix

## Scope and evidence

This matrix compares the tested stock Creality Fluidd build
`v1.30.0-f3e4ac3` with official Full Fluidd `v1.38.1` against the same native
Creality Moonraker/Klipper stack. The accepted native release comparison found
153/153 files identical to the official upstream release at commit
`f3e4ac3c5c795051af26c6d195b6fd768c1e8906`; it found no Creality-specific
Fluidd package patch. The full frontend was installed as an independently
owned add-on. Existing native API, browser, macro, service, and reboot results
are reused from the test register; no movement behavior was retested.

The December 3 Home-Z incident is owner-reported physical evidence corroborated
by the supplied Klipper log. No UI command trace identifies which client or
request caused the Klipper error. Therefore this matrix does not attribute the
incident to Full Fluidd, the authorization bridge, the native touchscreen, or
the service manager.

## Behavior matrix

| Behavior/state | Stock Fluidd v1.30.0-f3e4ac3 | Full Fluidd v1.38.1 | Parity result and evidence boundary |
|---|---|---|---|
| Native API startup and printer status | **PASS (historical target observation)** | **PASS (target/browser and after controlled reboot)** | Both use the native Moonraker service. Full Fluidd displayed native readiness, state, and temperatures after reconnect. No stock service was replaced. |
| Native macro discovery and visible names | **PASS (accepted baseline)** | **PASS (accepted target observation)** | The visible list matched at 89 names; the native inventory remains 94 definitions with five hidden. This establishes names/visibility for the tested device, not motion outcomes. |
| Macro parameter/default details | **PARTIAL** | **PARTIAL/PASS for focused inspected macro** | Existing acceptance includes one focused parameter/default display; full description/default parity for every macro was not retested in this incident assignment. No macro was executed. |
| Full macro definitions, grouping, and semantics | **UNKNOWN in this incident review** | **UNKNOWN in this incident review** | Existing name parity does not prove complete definition, grouping, caller, or side-effect parity. Original native definitions remain authoritative and unchanged. |
| Motion command dispatch path | **Native touchscreen request traced for incident** | **Source-reviewed forwarding only** | Native touchscreen/master-server logged `G28 Z` and the same-ID resend after its first error. Full Fluidd/bridge motion behavior was not involved in that touchscreen dispatch; offline exactly-once tests do not establish physical homing parity. |
| Home-Z / unexpected preliminary movement | **Owner-reported abnormal rearward move; later normal sequence followed** | **PARTIAL (native request trace now available)** | `master-server` records touchscreen Home-Z as `G28 Z` and resends the same script/request ID after the first error; the Klipper override then retries homing. Rearward `BOX_*` targets occur later in the successful override after XY homing. This explains a post-XY rearward leg, not the owner's earlier pre-fault movement. The retry trigger and first movement's cause remain unknown; physical motion is blocked. |
| Homing when axes are unhomed, partly homed, fully homed, released, or faulted | **UNKNOWN** | **UNKNOWN** | No state-by-state frontend comparison was performed. Keep physical motion acceptance blocked until the native fault is resolved and a later controlled test is authorized. |
| Motor protection and native fault propagation | **Native Klipper reports fault; command origin unresolved** | **UNKNOWN parity** | Supplied log contains native X position-tracking and Y no-trigger errors. The bridge preserves native HTTP auth errors; it does not mediate hardware RPC. No evidence shows any layer weakened motor protection. Runtime protection behavior has not been independently re-tested. |
| CFS startup and native readiness | **PASS (owner report after reboot)** | **PASS only for coexisting read-only status/reconnect** | Owner reports native CFS self-test completed. This is not CFS mechanical acceptance and does not establish parity for filament operations. No CFS motion command was issued by the agent. |
| Calibration and native configuration | **Not modified by this assignment** | **Not modified by this assignment** | Read-only checks confirmed Moonraker serves the same `/mnt/UDISK/printer_data/config/` files that Klippy loads: active `printer.cfg` plus its five support includes. The five support files match the selected F008 ROM template byte-for-byte; their June mtime equals the ROM files and BusyBox image-build timestamp. Active `printer.cfg`'s main body matches the approved working snapshot and native SAVE_CONFIG backup; its ROM delta is generated SAVE_CONFIG content, with no detected homing, movement, or motor-protection setting changes. No calibration change or restoration occurred. File integrity does not prove event-time runtime state. |
| Printing and recovery | **Historical native results reused** | **No print/recovery operation in this assignment** | No print, recovery, install/remove, or service operation was performed. Existing native print/recovery acceptance remains separate; no new parity claim is made. |
| Startup/reconnect after reboot | **No new stock comparison** | **PASS (target/browser after approved reboot)** | The owned Fluidd instance automatically started once and the browser reconnected without manual refresh. This is lifecycle acceptance, not proof of motion parity. |

## Compatibility bridge and service audit

The browser bridge keeps a per-WebSocket in-memory session map. Its explicit
route table is limited to Moonraker authorization methods. It converts the
socket URL to the same-origin HTTP base, forwards the original request
parameters to native HTTP, carries native access token/API key only in request
headers, returns the native result/error with the original JSON-RPC ID, and
does not log credentials. It does not retry failed requests. Native WebSocket
traffic outside that table is sent unchanged. The offline synthetic fixture
checks exactly-once pass-through for simulated `G28` and print requests and
out-of-order completion correlation for two authorization requests. This does
not replace an actual protocol trace or physical command acceptance.

Audit detail: the bridge captures the native access token/API key only from
`server.connection.identify`, stores it in a per-socket `WeakMap`, and places
it on the corresponding native HTTP request. A new WebSocket has no inherited
bridge session until the frontend identifies again; there is no disk or
cross-session credential store. Native HTTP rejection responses retain their
error code/message; a transport/JSON failure returns a 502-class error rather
than success. No password or token logging was found. Fetch has no explicit
application timeout/abort; if the socket closes before the HTTP result,
delivery is dropped. The bridge does not retry or replay the pending request.
Frontend-level retries after reconnect are outside this source fixture and
were not traced in the real browser.

The independently owned procd service launches the Fluidd static HTTP server.
It does not connect to Klippy, issue G-code, alter macro variables, home or
move axes, modify motor parameters, or change native service definitions/order.
It waits for its documented readiness checks and is supervised with bounded
restart behavior. No incident-time CPU/memory sample or Serial_485 load
measurement exists, so service-load interference is not excluded by resource
measurement. Existing camera process/resource measurements describe another
test scope and are not attributed to this event.

## Serial_485 log observations

Read-only parsing of the owner-supplied 59,114,034-byte log attachment found
333,325 lines spanning 00:00:00 through 12:03:10 on 2026-12-03. The literal
`Serial_485` marker occurred 32,910 times (about 45.52 marked lines per active
minute across 723 minutes). The supplied log also contains 32,908 occurrences
of the literal zero-buffer pattern, 250 buffer/message-length records, and 18
`Socket Closed` occurrences. These counts describe the supplied attachment,
not distinct physical faults, packet loss, or a hardware failure rate. The
native X/Y error records occur at 11:51:25–11:51:29. The corresponding minute
contains 61 marked Serial_485 lines; nearby minutes contain 43–52, while an
earlier 11:46 minute contains 103. Thus the log establishes temporal overlap
and frequent background messages, but no unique incident-time spike or causal
direction. The private prior logs were not re-downloaded or compared in this
assignment; cross-session frequency and component-level transport attribution
remain unavailable. The private stock-reference checksum index lists native
Klipper paths `extras/serial_485.py` and `extras/serial_485_wrapper.cpython-39.so`;
the corresponding source/binary was not opened or executed for this review.
That inventory identifies a native Serial_485 implementation in the stock
build, but does not map these log lines to a particular MCU, motor, CFS action,
or packet failure.

## Competing explanations — evidence only

| Hypothesis | Supporting evidence | Contradictory/limiting evidence | Assessment |
|---|---|---|---|
| Full Fluidd incompatibility | Full Fluidd was installed before the reboot and an owner-tested motion event occurred afterward. | Owner identifies the action as native touchscreen Home-Z. No Fluidd request trace ties a command to the event; same native backend was healthy/readable after boot. | **Unproven; no causal attribution.** |
| Authorization bridge defect | The bridge is an additional client-side code path and has not been protocol-traced during the event. | It intercepts only explicit `access.*` requests; motion RPC is passed to native WebSocket unchanged, with no retry path. The synthetic fixture now checks this boundary. | **No motion-path defect found in source; incident causation unproven.** |
| Add-on service interference | An independently owned service was running; no incident-time performance sample exists. | Its source serves static assets/HTTP only and does not contact Klippy or alter native configuration/service order. | **Not indicated by code; resource-mediated effects not measured.** |
| Runtime inconsistency | Native Klipper logged axis errors; hash equality alone cannot establish runtime state. | No direct runtime-state diff or trace around the command is available. The approved stock checker passed post-reboot; target was otherwise reported ready. | **Unresolved.** |
| Native homing/protection fault | Owner observed unexpected rearward motion/grinding; Klippy logged X tracking `key789` and Y no-trigger, while native touchscreen logs show CM2789-X. | The earlier CM2728-X recollection is not present in the event logs. Initial move's exact command/coordinate and runtime motor state remain unknown. | **A native motion fault is established; its underlying cause is not.** |
| Serial_485 communication fault | Many Serial_485 buffer/parser messages overlap the broader log window and event minute. | Similar messages are frequent across the 12-hour attachment; event minute is not the highest observed and no packet/MCU attribution or causal trace exists. | **Possible contributing signal only; causation not established.** |
| Mechanical resistance | Owner reports motor grinding and the printer's X-axis resistance warning. | No physical inspection or isolated mechanical measurement was performed; none is safe under this assignment. | **Plausible but unverified.** |

## Result and safe next action

The incident's software, communication, and mechanical root cause remains
**UNKNOWN**. No confirmed Helper Script defect was identified, so no production
code correction was justified. The only code change for this assignment is an
offline synthetic test fixture. Printer access for this assignment remained
read-only. Physical homing, movement, printing, Fluidd removal/reinstall,
service restart, and reboot remain blocked until the owner resolves the native
fault using Creality guidance and a subsequent assignment separately
authorizes any physical acceptance.

## Fault-code labels and extruder-path review

- **Native Klippy evidence:** at 11:51:26.888, `motor_control_wrapper`'s
  `key789` report carries `values:["x"]` and the message “position tracking
  error too large.” The nearby motor status exchange is for X/Y controller
  addresses `0x81`/`0x82`. This is positive evidence of an X-axis tracking
  fault, not evidence of an E-axis fault.
- **Native mapping and official code meaning:** `master-server` maps `key789`
  to numeric code 2789; the touchscreen log records `CM2789-x` with the X-axis
  resistance message. This confirms `key789` → CM2789-X. It conflicts with the
  owner's earlier `[CM2728-x]` recollection; no CM2728 event appears in the
  reviewed logs. Creality's [CM2789 entry](https://wiki.creality.com/en/printers-general-documents/CM2789)
  defines generic movement-direction resistance, not an extruder clog. The
  reported Creality Print extruder/blockage description is inconsistent with
  that definition and the native X-specific display record; its UI source is
  unknown.
- **E-axis evidence:** no explicit `G1 E`, `G92 E`, extruder position-tracking
  error, or extruder motor-release message occurs in the reviewed incident
  interval. The owner confirms no filament was loaded and Home-Z was the only
  manual request. The Klippy log does not record every native command, so this
  is not proof that no compiled extension internally requested E movement.
- **Home-Z dispatch and call order:** the native touchscreen logged a single
  `gcode/script` request `G28 Z`, followed by the same request ID/script again
  after the first error. No separate pre-XY `BOX_*` or `PRES_CHECK` dispatch is
  logged. With X/Y unhomed, the visible native override calls Y and X homing
  in order before it calls `BOX_GO_TO_EXTRUDE_POS`, `PRES_CHECK`,
  `BOX_NOZZLE_CLEAN`, and reset `PRES_CHECK`. The first Y attempt failed and
  cannot reach this block. A newly inspected native `homing.py` preamble is a
  separate conditional exception: a nested original `G28 Y` calls
  `LEAVE_FLUSH_AREA` before homing if the native flushing-sign guard is true;
  that routine forces `stepper_y` +100. The ROM-matching CoreXY transform maps
  this to logical X +50/Y -50, front-right if motors follow commands; it is
  not logical Y +100 or a source-supported rearward explanation. This source
  route is not shown to have run in the incident because its expected log
  marker is absent and event-time guard state is unavailable. The touchscreen's logged `G28 Z` is not evidence that
  it sent a wrong command; this conditional path belongs to the stock native
  G28 implementation reached by the nested Y-home request. Native
  `HomingMove` also suppresses its missing-endstop error when the compiled
  PRTouch status reports detection suspended; the status semantics are opaque,
  so universal trigger-before-positioning behavior remains unverified. The
  incident's first Y attempt did log the no-trigger error. The box wrapper's
  compiled set/reset/has APIs reference a marker path under UDISK; its current
  path is absent, but CFS/startup initialization and reboot clearing are
  unknown. `FORCE_MOVE` bypasses normal homing/range checks, and exact
  motor-protection semantics during that forced move are not established.
- **Configured rearward targets:** ROM-matching `box.cfg` gives
  `extrude_pos_x=133`, `extrude_pos_y=378`; Y spans -6.2 at the front home to
  400 at the rear. The target is therefore a rearward destination from a
  smaller Y. The silicone-wiper fields specify X=160..170,Y=374; the separate
  purge sweep uses X=135..160,Y=378. Klippy logs `PRES_CHECK` success, and
  touchscreen telemetry reaches Y=345 during the successful retry before
  later reporting XY=175/175 at Z home. This supports a rearward pre-Z routine
  leg after XY homing, but not the reported initial rearward move before the
  first motor error. Exact BOX interpolation and E-axis behavior remain
  unknown because implementations are compiled extensions.

This evidence distinguishes a **fault-label discrepancy** from **motor
control**. The native touchscreen actually logged CM2789-X; the earlier
CM2728-X recollection is not supported by that incident log. Creality Print's
extruder wording is inconsistent with native X-axis evidence, but does not
demonstrate that the display caused incorrect motor control. `BOX_GO` is
configured to move toward the rear, but the first failed homing attempt cannot
reach it through the visible override. The origin of the pre-fault movement,
the native retry policy, and opaque extension details remain unresolved;
physical motion acceptance remains blocked. The original G28 handler also
contains the conditional `LEAVE_FLUSH_AREA` preamble described above, which
can move one CoreXY motor before homing when its guard is active. Its configured
projection is frontward/rightward, not rearward. The incident log lacks its
expected execution marker, so the origin of the pre-fault movement and the
native retry trigger remain unresolved.

## External firmware and direction-report review (read-only)

The third-party [F008 configuration reference](https://usegnu.net/2026/05/25/creality-k2-plus/)
publishes the same `LEAVE_FLUSH_AREA` `FORCE_MOVE STEPPER=stepper_y DISTANCE=100`
and shows
the visible Z-home override sequencing Y and X homing before the later BOX/PRES
calls. This is corroboration of a published F008 configuration transcription,
not an independently verified historical image or evidence that the route ran
during this incident. The page does not disclose the `flushing_sign` setter,
resetter, or persistent-flag behavior.

The [versioned extracted-firmware project](https://github.com/Guilouz/Creality-K2Plus-Extracted-Firmwares)
advertises source/filesystem diffs through 1.1.4.8, but the reviewed 1.1.0.65
change set does not include the homing implementation needed to establish when
the stepper_y pre-home move or flag lifecycle changed. The [official Creality K2
Klipper source](https://github.com/CrealityOfficial/K2_Series_Klipper)
describes Creality-specific changes to Klipper; the public releases page
exposed V1.1.3.13 with generic update notes and no named motor-direction fix.
The official [K2 Plus download page](https://www.creality.com/download/creality-k2-plus-cfs-combo)
displayed V1.1.4.11 when reviewed. These records do not specify which retail
versions have the alleged direction bug or an official fixed release.

The independent [K2-OpenKlipper project](https://github.com/grant0013/K2-OpenKlipper)
describes an open K2 Klipper stack and related motor/CFS work; it is not the
stock implementation and does not establish a stock firmware fix.

The [K2 Plus thrashing forum report](https://forum.creality.com/t/creality-k2-plus-thrashing/45217)
contains one owner's account of wrong-way homing more often when the toolhead
started in the rear half and reduced, but continuing, thrashing on an
unspecified beta that the poster said was not officially released. A separate
[K2 Pro 1.1.7.0 report](https://forum.creality.com/t/k2-pro-cy2577-y-axis-failure-y-movement-motor-tracking-error-firmware-1-1-7-0/54592)
describes Y tracking/home failures while treating firmware and hardware as
possible causes. A [K2 Plus 1.1.4.11 report](https://forum.creality.com/t/k2plus-issues-since-last-firmeware-upgrade/48424)
describes a user's X/Y motor-pin swap workaround. None provides controlled
cross-version evidence or an authoritative fix; the workaround is not
approved and must not be copied.

**Commanded motor displacement and carriage response are distinct.** The
stock macro can command positive travel on one CoreXY motor when the opaque
flush flag is true; configured kinematics project this as X +50/Y -50. The
expected INFO marker was absent in the retained incident interval and the
historical flag is unknown. An owner-observed rearward movement is not
explained by that command under the configured transform. No synchronized
command/step/encoder evidence establishes whether another rearward command was
sent or a motor physically responded in the wrong direction.
Firmware-version attribution, flag lifecycle across releases, the beta build
identity, and any official fix remain UNKNOWN. Physical movement remains on
safety hold.

## `has_flushing_sign()` purpose and verification boundary

The installed `box_wrapper.cpython-39.so` contains the method names
`set_flushing_sign`, `reset_flushing_sign`, and `has_flushing_sign`, plus the
path `creality/userdata/config/flushing_sign`. The configured path was absent
in the read-only inspection; the exposed Moonraker `box` status has no flag
field. These strings and the UDISK path strongly suggest a stored marker, but
the compiled implementation was not available to prove it is file-backed or
to show exact set/reset callers. The actual physical condition it represents,
whether a sensor contributes to it, and whether CFS startup validates or clears
it remain UNKNOWN. If it is stored at that UDISK path and not cleared, it can
survive power loss; that conditional persistence is an inference, not a
verified lifecycle.

Creality's public K2 `homing.py` labels the guard's action `# leave flush
area`; it does not define the physical area or explain why +100 is required.
The active/ROM macro has no start-position, endstop, or area-clearance check.
Its direct motor move is not an independent physical clearance verification.
No CFS startup/clear event appears in the retained logs, which do not expose
the compiled method's internal operations. The path's current absence only
establishes its current filesystem state, not the historical flag value.
