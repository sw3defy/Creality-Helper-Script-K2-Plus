# Stock First development installation and terminal UI

## Installer state

The public `helper.sh` remains a withdrawal stub. Controlled development testing
uses `development-install.sh`, which stages files under
`/mnt/UDISK/stock-first-helper`. No Creality file or service is changed. All
optional mutating menu entries remain locked pending separate validation.

On a first installation, the bootstrap checks supported model, firmware,
architecture, operating state, free storage, read-only ROM identity, protected
firmware, configuration layout, calibration structure, and native backup
inventory. It creates a private candidate, validates it against the V3.1 checker,
shows a concise local review with no hashes or hardware-address values, then asks:

```text
This will install the Creality K2 Plus Helper Script.
Do you want to proceed: yes (y) / no (n)?
```

Only `y` or `yes` approves. `n`, `no`, empty input, EOF, Ctrl+C, and invalid input
never continue. Invalid responses explain the accepted choices and repeat the
question. The candidate, firmware identity, configuration, calibration fields,
and native backup digests are computed internally and revalidated immediately
before publication. The schema-3 reference is published without replacing an
existing destination.

Subsequent startup verifies the ownership registry and runs the stock checker
before opening the menu. It reuses the already-approved baseline; it does not
regenerate it. Normal startup uses concise `[ OK ]` messages. Detailed checker
results and transaction metadata are stored under
`/mnt/UDISK/stock-first-helper-diagnostics/diagnostics/operations.log`, with
root-only permissions and bounded rotation.

Python launchers use `-B`, set `PYTHONDONTWRITEBYTECODE=1`, and disable bytecode
writing in Helper Script modules. Child integrity-check processes inherit the
setting. This prevents new `.pyc` and `__pycache__` artifacts in the installation.
For compatibility with an existing installation, layout verification accepts
only root-owned, single-link regular files with safe permissions at the two exact
adjacent legacy paths `scripts/integrity/stock-baseline.pyc` and
`scripts/integrity/stock-integrity-check.pyc`, and only when their matching source
files are present and verified by the ownership registry. No other `.pyc` file or
`__pycache__` directory is allowed. A confirmed update stages a clean replacement;
the caches remain in the recoverable previous tree through post-checks and are
removed with that tree only after successful verification. Declining leaves every
existing installation file unchanged.

## Creality preflight identity and network information

Preflight reuses the schema-3 identity model: the firmware build fingerprint
covers the verified ROM build files, kernel, architecture, and matched ROM
configuration template. The supported physical mapping is currently:

| Verified build fingerprint | Device-tree platform | OpenWrt release | ROM template | Commercial model / Creality firmware |
| --- | --- | --- | --- | --- |
| `394cf7409cbacbd84c15bd148d28c4bcf4946c6f82551070637c659f539a6407` | `sun8iw20` | `21.02-SNAPSHOT` | `F008_CR0CN240319C13` | Creality K2 Plus / `1.1.8.0` |

The OpenWrt release is checked as a separate consistency value; it is not treated
as the Creality firmware version. A `sun8iw20` device-tree value or `armv7l`
architecture alone never establishes the printer model. Initial installation
builds the identity through the existing read-only ROM and template checks. An
update uses the approved identity only after the installed stock checker passes.
Unknown fingerprints, missing or contradictory device-tree values, an unexpected
OpenWrt release, or conflicting runtime architecture or kernel fail closed.

IP address display is informational. Detection first tries per-interface IPv4
ioctl, then locally available `ip addr show`, `ifconfig -a`, or BusyBox applets.
It skips loopback, tolerates interfaces without IPv4, and returns `UNKNOWN` when
offline or when no usable address is available. It makes no network request and
never blocks a core installation or update.

## Core update

For a controlled development update, run `development-install.sh --update`.
The command verifies the installed registry and stock checker, compatibility,
storage, and the incoming source package before asking:

```text
This will update the Creality K2 Plus Helper Script.
Your existing approved stock reference will be preserved.
Do you want to proceed: yes (y) / no (n)?
```

The incoming core and registry are staged together. The approved baseline,
inventory, checksums, and candidate records are copied byte-for-byte and compared
before an atomic Linux directory exchange. The new ownership registry and stock
checker run before and after publication. The old installation remains at the
transaction path until the new installation passes verification. A failed
post-check attempts an atomic exchange back and verifies the previous installation.
Update publication fails closed unless Linux `renameat2(RENAME_EXCHANGE)` is
available. Interrupted transaction artifacts are preserved for review rather
than deleted automatically.

The source package digest binds the consent to the exact local source files, but
the development package is not signed by a release authority. This local registry
and hashes detect accidental changes; a malicious root user can change both the
program and its registry.

## Native First acceptance

**STOCK FIRST. NATIVE FIRST. ADD-ONS SECOND.** Native Creality functionality has
absolute priority for all menu options, dependencies, and future updates. Analyze
the complete change before installing a feature. Check stock integrity before and
after every install, update, and removal, and validate native runtime behavior as
well as file integrity. Prefer Creality macros, commands, and APIs. Do not replace
working native behavior with generic alternatives, alter or restore stock files
automatically, or accept an add-on that compromises native operation; redesign or
abandon it.

Future Moonraker changes require controlled acceptance of native CFS power-on
initialization, automatic filament-presence detection across every slot, native
spool recognition where supported, touchscreen filament information, filament
loading, unloading, cutting, retraction, feeding, purging and switching, motor
protection and safety behavior, and communication after a full power cycle. The
printer owner observed CFS initialization and slot checks after restoring stock;
the cause of their absence with a previous Helper Script Moonraker installation
is unknown. Passing file-integrity checks alone is insufficient. No Moonraker
change or physical validation is part of this bootstrap revision.

## Shared terminal UI

`scripts/stock-first-ui.py` centralizes the Sw3Defy control-panel design, prompt,
status, progress, and terminal detection. It uses ANSI colors only for interactive
terminals, respects `NO_COLOR` and `TERM=dumb`, and disables colors for redirected
output. ASCII dividers work in BusyBox, PuTTY, Windows OpenSSH, and legacy terminal
encodings. The menu groups the preserved options into five sections and keeps
unvalidated modifying actions locked. Read-only logs, installed-core reporting,
and firmware summary are available only after startup integrity checks.

`scripts/stock-first-dependencies.py` is a reusable testable manager for future
synthetic feature handlers. It resolves required dependencies in declaration
order, detects cycles and version or compatibility failures, leaves optional
dependencies alone, reuses healthy installed dependencies, and asks explicit
consent before dependency installation, reversible repair, or update. No actual
unvalidated feature handler is registered or enabled.

Future feature code must use the shared confirmation, dependency, progress,
integrity guard, transaction, ownership, and diagnostic mechanisms. If a feature
needs a protected Creality-file change, development stops at the documented
blocker until the owner separately approves a reviewed design.

## Next physical validation steps

No physical validation was performed for this revision. The offline Python
compatibility check used the available Linux CPython runtime, not the printer's
Creality Python build; other firmware and architecture combinations remain
unvalidated. Before controlled testing,
the project owner should approve a maintenance window, confirm the printer is idle,
check a fresh offline copy of the approved baseline and private configuration
backup, then run only the development entry point. Validate Yes and No flows,
startup checker output, read-only menu navigation, update acceptance with both
legacy caches present, byte-for-byte preservation after No, clean migration after
Yes, and rollback using a recoverable UDISK copy. Confirm no `.pyc` or
`__pycache__` artifacts are generated through repeated startup and update. Confirm
stock integrity and native CFS initialization, slot presence detection, spool and
touchscreen information, filament operations, movement, homing, calibration, fan
selection, motor protection, camera operation, and Creality Print connectivity
remain intact. Do not enable optional features during this core/UI validation.
