# Creality native motion incident report (draft)

**Purpose:** concise technical summary for Creality support. This report is a
draft for the owner to submit; it has not been sent to Creality.

## Observed incident

After a printer reboot, the owner confirmed all axes were unhomed. The only
manual request was Home-Z from the native touchscreen. The owner observed an
additional rearward head movement before the ordinary X/Y/Z homing sequence,
then grinding and a native motor-resistance/motor-released alert. The printer
subsequently completed the normal X/Y/Z homing sequence. No filament was
loaded. The printer is not being moved or tested again as part of this
investigation.

## Evidence from retained logs and source

- The touchscreen/master-server recorded Home-Z as `G28 Z`. It resent the
  same script with the same request ID after the first error. This proves a
  second dispatch, but the reason for retry (timeout, response failure, or UI
  policy) is unknown.
- At the first override invocation Klipper recorded X as unhomed. In the
  visible native override, `_HOME_Y` is the first axis-homing helper and calls
  `G28 Y`. The configured Y endstop is at its minimum, so the intended
  direction for that homing leg is logical negative Y, toward the printer
  front. This is not a trace of the earlier extra rearward physical movement;
  the log does not identify that movement's first motor command.
- The stock CoreXY transform is `X=(stepper_x+stepper_y)/2`,
  `Y=(stepper_x-stepper_y)/2`. A pure logical Y-negative move at constant X
  therefore requires opposite motor-coordinate changes (`stepper_x` negative,
  `stepper_y` positive). This is a kinematic command expectation, not evidence
  of electrical step direction or actual motor response; configured polarity,
  driver state, wiring and physical feedback are not available in the log.
- The first homing invocation logged a Y no-trigger error and an X position-
  tracking error. Native homing error handling calls `motor_off()` and
  propagates the failure; the Cartesian motor-off handler clears the reported
  homed-axis state. Thus the failed request changed Klipper's motor-enable and
  homing state before the later retry. The record does not show whether
  controller/encoder state was reset or synchronized.
- After the X tracking error, the incident log records a `stepper_y` force move
  of 0.010 at 11:51:26.983 and `motor_check_protection_after_home
  MOTOR_CLEAR_ERR_WARN_CODE NUM=0 DATA=5` at 11:51:26.994. The failed G28
  response followed at 11:51:29.060. This is post-error handling and cannot
  explain the earlier rearward movement; available source does not establish
  the cleanup command's exact controller effect.
- The later same-ID dispatch was a new G28 execution and the retained log
  records the subsequent homing sequence completing. No synchronized
  per-motor step/dir trace, encoder samples, or controller-ready handshake
  is retained to compare the failed attempt with the successful retry.
- Klipper reached its normal `ready` state after reboot, but that only
  establishes host-side Klipper readiness. It does not prove that each motor
  controller was initialized, ready, synchronized, or tracking correctly at
  the first move. The existing `FORCE_MOVE` controller-readiness guard is a
  separate direct-stepper path and does not prove readiness for normal G28.
- The X tracking error is evidence that native monitoring reported an X
  position discrepancy. It does not establish that the X motor physically
  reversed, which motor caused the observed rearward carriage movement, or
  whether the discrepancy preceded the extra movement.

## Historical comparison and limits

Supervisor-supplied MR54.01 reports 9/9 successful native homing checks, but
the raw startup and motor traces are unavailable. An older retained log has a
repeated G28 dispatch but does not tie that retry to a successful homing trace.
The incident's later successful retry is useful evidence that behavior changed
between the two executions, but it does not isolate which internal state or
initialization step differed.

No confirmed cause can be assigned from the available evidence. In
particular, the logs do not distinguish a wrong or unexpected command from a
correct command followed by an incorrect motor/controller response. The
conditional `LEAVE_FLUSH_AREA` path has a missing expected execution marker,
and its `stepper_y` motor delta maps frontward/rightward under the recorded
CoreXY transform if the motor responds correctly; it is therefore not a
supported explanation for the observed rearward direction.

## Questions for Creality

1. Can Creality retrieve the exact G-code and per-motor command sequence for
   the first Home-Z request and the same-ID retry, including motor enable,
   direction, step count, and encoder/position-tracking samples?
2. What native initialization or synchronization is required after reboot
   before the first CoreXY move, and which logs confirm that both X/Y motor
   controllers completed it?
3. What is the intended handling when Y homing fails to trigger and X reports
   a position-tracking discrepancy? Which motor and homing states are cleared
   before a retry, and is controller/encoder state reinitialized?
4. Does the X tracking alert prove a measured physical position mismatch, and
   can Creality correlate it with the owner's reported initial rearward move?
5. Why did the native touchscreen/master-server resend the same `G28 Z`
   request ID, and can the first execution result or transport response be
   recovered?

## Scope and safety

This analysis reused retained logs, configuration/source comparisons and
historical summaries. No printer access, movement, service operation,
configuration change, or native-file change was performed for this report.
Physical homing remains suspended pending Creality's diagnosis and a separate
explicitly authorized acceptance assignment.
