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

No physical validation was performed for this revision. Before controlled testing,
the project owner should approve a maintenance window, confirm the printer is idle,
check a fresh offline copy of the approved baseline and private configuration
backup, then run only the development entry point. Validate Yes and No flows,
startup checker output, read-only menu navigation, update acceptance and rollback
using a recoverable UDISK copy. Confirm stock integrity and native CFS, movement,
homing, calibration, fan selection, motor protection, camera operation, and
Creality Print connectivity remain intact. Do not enable optional features during
this core/UI validation.
