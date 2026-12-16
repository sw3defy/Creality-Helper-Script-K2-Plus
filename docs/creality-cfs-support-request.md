# Creality support request — K2 Plus native CFS loading failure

**Archived, not sent (16 December 2026).** The owner reports removing stuck
white filament and the CFS returning to loaded/ready without software changes.
Retained for the incident history; do not send this as an active fault report.

**Subject:** K2 Plus firmware 1.1.8.0 — all-slot CFS loading failure and `RETRUDE_ERR2[0x14]`

Hello Creality Support,

I need help diagnosing a native CFS loading failure on a Creality K2 Plus.

**Printer and historical controller information**

- Printer firmware: 1.1.8.0.
- Historical development records from 1 December reported one connected native CFS unit as T1 with version field 1.5.3. We have not verified that this field represents the controller's currently flashed firmware, so please confirm the correct way to identify its actual running firmware and address.

**Observed behavior**

- Automatic filament loading now fails in all four slots.
- Slot 1 filament presence is detected: its CFS indicator and the touchscreen change correctly when filament is removed and reinserted.
- The feeder motor is silent when filament is reinserted into slot 1.
- During printer startup, slot 1 unexpectedly retracts filament.
- Klippy logs contain `RETRUDE_ERR2[0x14]`. Related native `key849` log entries say “retrude error, failed to exit connections” and identify slot 1A. The CFS was working earlier in development, but the exact last successful four-slot loading event is not available.

Please provide:

1. The exact meaning of `RETRUDE_ERR2[0x14]` and the related key849 event for the K2 Plus on firmware 1.1.8.0. Can this condition be latched or inhibit automatic loading across all slots?
2. One documented **non-actuating diagnostic** to report controller online/address and actual running firmware, per-slot inlet and hub/secondary sensor states, preload/load request and acceptance/result, feeder motor/driver response, and whether the fault is active or latched.
3. Confirmation of whether that diagnostic can move filament, energize a feeder, restart a service, clear state, or reboot the printer.
4. The recommended K2 Plus recovery procedure for this condition, including its exact effects and any required precautions. Please distinguish observation-only steps from actions that move filament, clear state, restart services, reboot, or update firmware.

No CFS movement, reset, firmware update, or service restart has been authorized as part of this request. We will not run undocumented controller commands or a recovery action until its effects are understood.

Thank you.
