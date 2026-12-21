# Current navigation

The [current interface](interface-finalization.md) displays 21 for Stock Mode
and 22 for Complete Uninstall. Both retain separate confirmations using
`Do you want to proceed? (y/n):`. The historical design below retains its
original numbering and wording.

# Stock First recovery design and offline verification

## Current recovery navigation

Use **21 — Disable All Add-ons (Stock Mode)** to disable registered add-ons
while retaining their installed components. Use **22 — Uninstall Helper Script
and Restore Stock** for separately confirmed removal of verified owned files.
Both preserve the stock reference and independent recovery. Existing safety,
ownership and native verification gates remain in force. Each operation explains
its scope and asks `Do you want to proceed? (y/n):`.

The design and test records below describe the historical implementation and
retain the option numbers used at the time.

Updated 2026-12-02. This document describes the independently owned recovery
code and its limits. For the physical SR.04A outcome, see the
[test register](project-knowledge/test-register.md#test-sr04a--recovery-independence).

## Required behavior

Menu option 01 opens the Stock Reference & Recovery Library. Option 02 performs
a read-only native Moonraker assessment; restoration remains locked until the
database, dependency, independent recovery, transaction, and CFS safety gates
pass. Options 03–05 are reserved for Full Fluidd, Full Mainsail, and Camera
Support and remain locked until their own acceptance. Menu option 31 is
**Revert to Stock Creality**. Menu option 32 is **Complete Uninstall**, offered
only after Stock recovery is verified. The Revert confirmation is:

```text
This will revert your printer to Stock Creality operation.
Your printer settings, calibration and personal files will be preserved.
Do you want to proceed: yes (y) / no (n)?
```

Complete Uninstall requires its own separate confirmation. Revert leaves
the core recovery path installed and requires every registered optional feature
to have a verified disable handler. Complete Uninstall is permitted only after
all optional features are disabled. The current registry supports only the core;
there are no production feature handlers. An active unrecognized feature fails
closed.

## Independent Complete Uninstall recovery

The root-only library stores versioned independent bundles at
`stock-reference/approved-recovery-vN/<identity>/`. The original v1 bundle is
retained byte for byte when feature-aware v2 support is published. Each bundle
contains the original approved schema-3 bundle, retained review files, and a
manifest of hashes and firmware identity. The same directory holds
the independent recovery engine, bootstrap support, terminal UI, V3.1 checker,
and reference/history code. These resources survive Complete Uninstall with
the immutable ROM and working snapshots and the private history.

Run the retained `scripts/stock-first-recovery.py` with the native Python
interpreter and `-B --verify` (put `-B` before the script path and `--verify`
after it) to verify the retained environment and live stock. To continue an
interrupted Complete Uninstall, use `--resume` in place of `--verify`, from the
identity directory bound to the pending journal. Resume requires the existing
static safety checks and separate confirmation. The journal records unlink
intent before each removal and validates the expected remaining owned paths.
It is removed after final checks and the history event.

If publication is interrupted before the atomic rename, the installed bundle
remains the source of truth. A retry stages another verified copy. Unpublished
private directories left by a process or power interruption are excluded from
selection and retained for review. A published entry is verified on retry.

## Code and file-operation manifest

Development source components copied to the exact owned core paths:

| Source | Installed Helper Script path | Purpose |
|---|---|---|
| `scripts/stock-first-recovery.py` | `scripts/stock-first-recovery.py` | Standalone recovery engine; no Moonraker or frontend import. |
| `scripts/stock-first-recovery.sh` | `bin/stock-first-recovery.sh` | Direct recovery launcher, separate from the development menu. |
| `scripts/stock-first-menu.py` | `scripts/stock-first-menu.py` | Routes options 31/32, offers the read-only option-02 assessment, and blocks ordinary actions when startup integrity fails. |
| `scripts/stock-first-ui.py` | `scripts/stock-first-ui.py` | Reserves option 01 for the library, assigns options 02–05 to Moonraker, Fluidd, Mainsail, and Camera, continues existing options 06–30, and reserves 31/32 for recovery. Historical test IDs are unchanged. |
| `scripts/stock-moonraker.py` | `scripts/stock-moonraker.py` | Compares the active native Moonraker source and runtime against the approved ROM reference without mutation. |
| `moonraker-candidate/moonraker-v0.11.0-source-manifest.json` | `references/moonraker-v0.11.0-source-manifest.json` | Exact code hashes for recognizing the pinned upstream v0.11.0 distribution; it does not install or activate that candidate. |
| `scripts/stock-first-reference.py` | `scripts/stock-first-reference.py` | External library manifests, transactional capture, consistent LMDB snapshot, history, and export primitives. |
| `scripts/stock-first-bootstrap.py` | `bin/stock-first-bootstrap.py` | Registers exact core ownership and publishes the versioned independent recovery bundle. |

The ownership registry and exact file hashes are created and checked by the
existing bootstrap. Runtime recovery reads the native approved schema-3 stock
reference and registry; it does not restore stock, calibration, CFS, networking,
print history, or G-code. Unknown files, symlinks, altered owned files, an
unrecognized active feature, and tolerated but unowned legacy bytecode block
Complete Uninstall. Only positively registered files can be removed.

## Stock Reference & Recovery Library

The external library lives at `/mnt/UDISK/stock-reference/`, outside the Helper
Script installation, and survives Complete Uninstall. First bootstrap asks
separate consent, verifies the mounted ROM tree and creates one immutable
identity-keyed reference before publishing Helper Script files. It stores ROM
and active snapshots separately, recording file metadata, symlink targets,
SHA-256 hashes, scope paths and a private chained history. It checks free space,
copies to a private staging tree, verifies source-to-copy content, journals
the stage path, and publishes only after validation. A retry removes only an
interrupted stage named in the validated capture journal. Existing references
are verified and reused; they are never overwritten.

The active snapshot covers `/etc`, executable/library trees, Klipper, Moonraker,
Fluidd and nginx assets, native application assets under `/usr/share`, Python
runtime paths, opkg package inventory under `/usr/lib`, printer configuration,
and the LMDB database under `printer_data`. It excludes virtual and runtime
trees, G-code and logs, and does not recurse through UDISK. The separate
library document records the exact selected roots and coverage limits. Database
copy uses the installed py-lmdb `Environment.copy()` method, which its official
documentation describes as a consistent environment copy. The native printer
reported py-lmdb 0.97 and an available `Environment.copy` method. No database
copy was executed on the printer. The method opens a read-only LMDB handle; LMDB
may write transient reader-lock metadata, so physical capture still requires a
controlled acceptance run. External export copies to a private, identity-named
directory and verifies before publication; removable-media export has not been
tested.

The private ROM macro inventory contains 94 definitions; five names begin with
`_`. Official Fluidd documentation says underscore-prefixed macros are hidden
automatically, leaving 89 visible macros. This accounts exactly for the
historical native Fluidd report of 89 uncategorized macros, so the five-count
difference is expected hidden internal macros, not missing native definitions.
The exact native Fluidd assets were previously verified identical to the
official v1.30.0 release; that comparison was not repeated here. Preserve native
descriptions, groups, and parameters; add no generic macro conflicts. Mainsail
macro organization still needs its own pinned-build source verification.

The Complete Uninstall transaction verifies the retained recovery bundle,
writes a root-owned journal with the registry
snapshot and exact file manifest, and removes registered files in a recorded
order. It retains the registry and recovery module until other registered files
are removed. It verifies stock integrity, native service presence, and idle
state before reporting success. On a journaled interruption it validates the
manifest and resumes from the committed cursor and recorded unlink intent.
Missing future files or reappeared earlier files fail closed. Cleanup removes
only the registered paths and known empty install directories. The independent
verifier bundle remains available.

## Independent idle and native checks

The recovery module queries Klipper's local read-only Unix socket using only
`objects/query`. It requests bounded print, pause, probe, Klipper, and CFS
connectivity fields. The response is reduced in memory to allowlisted state
values; raw CFS data and identifiers are not emitted. Recovery requires ready
Klipper, an inactive print/pause/probe state, an idle timeout state, and a
verified idle indication for every relevant hardware subsystem. It also checks
the required native Creality service processes. Recovery does not call
Moonraker, Fluidd, Mainsail, G-code, or a hardware command.

The read-only TEST 01.03 inspection found that the native `box` status provides
connectivity and slot metadata but no verified mechanical-busy/idle indicator.
The reviewed compiled CFS wrapper contains operation methods, but no reliable
idle field or state pattern was independently verified. Therefore the recovery
gate classifies CFS activity as `UNKNOWN` and blocks both levels before consent
or mutation on this K2 Plus. A connected/standby value is not proof that CFS
motors are idle. This is a genuine physical-use blocker, not a passed recovery
operation.

## Offline test evidence

The new synthetic test module covers framed read-only Klipper API transport,
response sanitization, print/pause/probe/CFS fail-closed gates, refusal of an
unhandled feature, rejection of unowned bytecode, refusal before consent when
CFS is unknown, and a simulated interruption followed by journal-based
completion using root-owned synthetic files.

Results on a Linux ext4 working copy with root-owned fixtures:

| Check | Result | Boundary |
|---|---|---|
| Recovery-focused tests, Python 3.15.2 | PASS 8/8 | Synthetic API/socket, menu routing, gate, ownership and injected interruption fixtures. |
| Complete unittest suite, Python 3.15.2 | PASS 176/176 | Offline synthetic project tests; not target runtime or physical acceptance. |
| Recovery-focused tests, Python 3.9.25 | PASS 8/8 | Same fixture scope. |
| Complete unittest suite, Python 3.9.25 | PASS 176/176 | Offline synthetic project tests; not target runtime or physical acceptance. |
| Printer recovery / physical idle gate | BLOCKED | No verified native CFS mechanical-idle source; no recovery action was run. |

TEST SR.01 then added reference capture, integrity, difference detection,
history, menu and uninstall-preservation cases. The full current suite passed
191/191 under Ubuntu WSL Python 3.14.4 on Linux ext4. The new implementation
sources parsed under Python 3.9 grammar and Python 3.15.2; the BusyBox recovery
launcher passed `ash -n`. These results do not replace the earlier historical
Python 3.9.25/3.15.2 run, establish this change's Python 3.9 runtime behavior,
or establish target ARMv7 execution. The cached ARMv7 Python image currently
fails with `exec format error` in Docker.

These tests verify code paths and simulated interruption behavior only. They do
not establish target-specific Dropbear/Python compatibility, power-loss
durability, recovery during a real update/candidate failure, native print
quality, or physical recovery success.

## Remaining work before physical recovery acceptance

- Identify and independently verify a read-only native CFS operation-idle
  indicator or safe native interlock that prevents recovery during all CFS
  motor operations. Until then, both recovery levels must remain blocked.
- Audit the complete target runtime dependencies and test the recovery launcher
  on the printer's Python 3.9.12/BusyBox environment without mutation.
- Exercise failed installation/update and interruption recovery from a copied
  UDISK fixture, including the final cleanup boundary and preserved unknown
  artifacts.
- Obtain a separate physical acceptance assignment. Verify preservation of
  live calibration, CFS/network settings, print history and G-code, and native
  service/integrity results without factory reset or stock restoration.

No native Creality files, services, Fluidd files, nginx configuration, or
printer settings were changed for this implementation.
