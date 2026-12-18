# Consolidated v70 update candidate

Historical candidate record. The [v70 physical report](v70-physical-acceptance.md)
supersedes the pending deployment and timing statements below.

The single prepared candidate is Core `0.3.67-dev` / Recovery `v70`. It has not
been deployed. The last reported installed baseline is Core `0.3.66-dev` /
Recovery `v69`; live state has not been queried in this assignment.

| Identity | Value |
|---|---|
| Source commit | `cc38b70026c0c2cc62b38432919ac27d4363076b` |
| Archive | `core-0.3.67-dev-cc38b70026c0c2cc62b38432919ac27d4363076b.zip` |
| Size | 229,555 bytes |
| SHA-256 | `75bbfaa74b668817cec7bd6931115f58d64091cb264776276c942247072cdd6a` |
| Component digest | `7abf06644cdd78ea6de0854e7284614b6af780a55b27d9e9aaeba65fc7b69815` |
| CI | [50161641315](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/50161641315), 577 tests passed on each supported Python version |

The archive contains the 27 mapped source components and the development and
public entry points. All 17 recovery-support components are included and their
metadata and syntax passed the existing package validator. The component digest
uses the updater's canonical sorted source-path and SHA-256 records. The ZIP
was produced from the source commit with Git archive, disabling automatic CRLF
conversion. All mapped bytes matched the committed blobs.

The v69-to-v70 synthetic migration check passed. The normal updater creates the
actual device-specific v70 recovery bundle from the existing approved reference
on the printer. The archive contains recovery support, not a fabricated device
reference or a replacement for retained bundles. Existing recovery versions and
the approved stock reference must remain intact. The v70 source was previously
unpackaged and uninstalled; only the archive identified above is this candidate.

## Scope and evidence

Option 10 is retired alongside the prior approved retirements. Option 19 remains
an offline private configuration backup, and Option 13 remains listed and locked.
Native meshing and purging are unchanged. No claim is made that native behavior
matches the third-party KAMP implementation. No native files or services were
modified, and no printer was contacted.

Three focused Ubuntu tests passed for menu numbering and v69-to-v70 recovery.
The archive also passed source, syntax, metadata, component and recovery-support
checks. Physical operation and the mandatory 1 s menu, 0.2 s navigation, 15 s
feature, 30 s update and 60 s first-install limits remain unverified for this
candidate. A separate owner authorization and the live safety gates are required
before deployment.

## Remaining options

Option 09's legacy single-spool workflow moves and heats hardware and has no
verified safe native equivalence. Option 11's additional belt and graph workflows
lack model-specific evidence. Option 12's timelapse integration remains unproven
and its historical installer changes native configuration. These options remain
locked. Option 13 is retained as an alternative touchscreen. Continue in menu
order when a distinct capability and safe implementation scope are established.
