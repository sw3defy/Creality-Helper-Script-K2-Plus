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

Native `SAVE_CONFIG` calibration changes do not require baseline regeneration.
The V3.1 checker keeps the approved schema-3 reference unchanged, validates the
`printer.cfg` main body against that printer's ROM template, and accepts only
the documented input-shaper, Creality address/cutter, and bed-mesh profile
serialization. A valid calibration byte delta is reported separately from
unexplained stock/configuration changes. Timestamped native printer backups
must also pass strict structure, content, timestamp, ownership, permissions,
and link checks. Structural validity does not authenticate Creality provenance.
See [baseline validation](stock-baseline-generator.md#runtime-calibration-aware-integrity)
for the exact accepted schema and limitations.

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

Device detection and compatibility validation are separate. The detector
collects the schema-3 ROM build fingerprint, configuration template family,
runtime architecture and kernel, device-tree hardware platform, OpenWrt release,
network address, and native printer state. The official
[Creality K2 Series Klipper configuration tree](https://github.com/CrealityOfficial/K2_Series_Klipper/tree/main/config)
contains the F008, F012, and F021 native configuration families; the F008
[configuration identifies itself as F008](https://raw.githubusercontent.com/CrealityOfficial/K2_Series_Klipper/main/config/F008_CR0CN240319C13/printer.cfg).
The verified F008 template maps to Creality K2 Plus. Other recognized family
codes are reported with their code and are not given an unverified commercial
model name. The device-tree value `sun8iw20` and architecture `armv7l` are
hardware facts, not unique model identifiers.

The core compatibility policy is separate from build test history. Core install
requires the verified F008/K2 Plus ROM configuration family, OpenWrt as the OS
family, a consistent runtime architecture, a safe native operating state, the
read-only ROM and native configuration checks, adequate storage, and Linux
transaction primitives. It does not require the development printer's exact
build fingerprint, OS release, calibration, serial number, network settings, or
CFS setup. The per-printer schema-3 reference is generated from that printer's
own ROM and configuration after validation and approval, then preserved
byte-for-byte on core updates.

`VERIFIED_FIRMWARE_BUILDS` records physical test history separately. It currently
contains one verified model, firmware, and build record:

| Verified build fingerprint | Model code | Device-tree platform | OpenWrt release | ROM template | Creality firmware |
| --- | --- | --- | --- | --- | --- |
| `394cf7409cbacbd84c15bd148d28c4bcf4946c6f82551070637c659f539a6407` | F008 | `sun8iw20` | `21.02-SNAPSHOT` | `F008_CR0CN240319C13` | K2 Plus `1.1.8.0` |

That row records prior physical verification; it is not an installation
allowlist. The native Creality `/etc/ota_bin/get_ota_current_version.sh` source
in the [extracted stock firmware reference](https://github.com/DnG-Crafts/K2-Firmware/blob/main/CR0CN240110C10/etc/ota_bin/get_ota_current_version.sh)
reads `fw_printenv version`. The bootstrap invokes that fixed native tool first,
directly without a shell or network, and strictly parses its result. It
cross-checks the top-level string field `sys_version` in
`/mnt/UDISK/creality/userdata/config/system_version.json`. That field and its
string type were inspected from the private 1.1.8.0 stock backup; the native
touchscreen, JSON value, and U-Boot value agreed on that printer. The version
file's `fw_version` field is not used as the system release. A valid primary
version is always displayed even when the secondary JSON or previously
verified build disagrees; disagreement produces a separate warning. A native
version differing from the previously verified build is marked untested. If the
primary query is unavailable, a valid `sys_version` is used with a warning. The
exact-build record is the last fallback and never overrides a live native
source. The stock update helper
keeps `version` distinct from its `swu_version`, `swu_mode`, and `swu_next`
update-control variables. Creality's [K2/CFS upgrade guide](https://www.creality.com/blog/k2-series-cfs-firmware-upgrade-guide)
documents the touchscreen's version-check flow. Klipper `M115`, Moonraker, MCU,
and CFS firmware versions are not substituted for the overall Creality system
release. A different F008 firmware build can pass core technical checks; the
installer warns that it has not been physically tested. Actual incompatibility,
unsafe operating state, or failed integrity/transaction checks still block
before consent. Features keep independent compatibility decisions and remain
locked until separately validated.

Initial installation creates a device-specific reference from the current
read-only ROM and native configuration. On normal startup, the verified installed
checker validates stock before the menu opens. For a core update, the bootstrap
first verifies the installed ownership registry, every registered file hash,
secure metadata, and the approved reference bundle without running the old
checker against live stock. It then verifies and syntax-checks the fixed incoming
package components and uses the incoming checker to validate live stock against
the existing approved reference. This lets a corrected checker replace an older
checker that rejects a newly supported native calibration format, while stock
integrity remains mandatory. A failed incoming check blocks before confirmation.
Unknown model family,
non-OpenWrt host, contradictory device-tree values, inconsistent runtime
architecture, or unsupported core transaction primitives fail closed. An
unavailable device-tree path, network address, or both the native firmware
version and verified-build fallback are shown as `UNKNOWN` when the remaining
model and core prerequisites are verifiable.

For a one-time physical source check, run
`sh scripts/diagnostics/native-firmware-version.sh` from a read-only shell
session. The [diagnostic script](../scripts/diagnostics/native-firmware-version.sh)
prints the native getter source, secondary `sys_version`, current `version`
variable, boot partition, OTA target/control variables, and update progress
without changing firmware, services, or files. It does not query
Klipper, Moonraker, MCU, or CFS version fields as the printer firmware version.

IP address display is informational. Detection first tries per-interface IPv4
ioctl, then locally available `ip addr show`, `ifconfig -a`, or BusyBox applets.
It skips loopback, tolerates interfaces without IPv4, and returns `UNKNOWN` when
offline or when no usable address is available. It makes no network request and
never blocks a core installation or update. Detection and compatibility are run
again on startup and update; the menu shows the observed OS and hardware platform
alongside model, native model family, Creality firmware, architecture, address,
operating state, firmware test status, and CFS status.

### CFS hardware detection

The official [F008 stock configuration](https://raw.githubusercontent.com/CrealityOfficial/K2_Series_Klipper/main/config/F008_CR0CN240319C13/box.cfg)
includes native `[box]`, `[filament_rack]`, and `[auto_addr]` sections. The
bootstrap queries the verified read-only endpoint
`http://127.0.0.1:7125/printer/objects/query?box` using Moonraker's documented
[`printer.objects.query` API](https://moonraker.readthedocs.io/en/latest/external_api/printer/).
It interprets only `T<number>` entries and returns a small summary; the raw
object is never logged or persisted.

A connected unit must have `state=connect`, `type=CFS`, a valid CFS firmware
version, and slot arrays whose matching length gives capacity. The recorded
physical K2 Plus response has T1 connected with four slots; T2 through T4 match
the native unused sentinel (`state`, filament, and type set to `None`, version
and mode `-1`, and four `-1` material/color entries). Unused entries are not
counted. Each T entry is evaluated independently, so multiple connected units
need not be sequential. Disabled CFS, disconnected units, contradictory fields,
unknown states, a missing `box` object, and communication failure remain
distinguishable. A missing object or failed request is `UNKNOWN`, never proof of
absence; `box.enable` alone is not connection evidence.

The physical connected unit reported `filament_detected=None`, so filament
presence is not inferred from that field or from material/color metadata. The
menu reports connected unit count and slot capacity only; it does not display a
loaded-filament count. Serial numbers, UUIDs, RFID identifiers, and raw CFS
payloads are not displayed or logged. CFS detection is read-only and its failure
does not block unrelated core installation or update.

## Core update

For a controlled development update, run `development-install.sh --update`.
The command verifies installed ownership and secure metadata, package syntax and
fixed-component integrity, compatibility and storage, then validates live stock
with the incoming checker before asking:

```text
This will update the Creality K2 Plus Helper Script.
Your existing approved stock reference will be preserved.
Do you want to proceed: yes (y) / no (n)?
```

Declining leaves every installed file and approved reference unchanged. After
approval, the incoming core and registry are staged together. The approved baseline,
inventory, checksums, and candidate records are copied byte-for-byte and compared
before an atomic Linux directory exchange. The new ownership registry and stock
checker run on the staged tree, and the installed checker is verified again after
publication. The old installation remains at the transaction path until the new
installation passes verification. A failed post-check attempts an atomic exchange
back and verifies the previous installation with the same incoming stock rules.
Update publication fails closed unless Linux `renameat2(RENAME_EXCHANGE)` is
available. Interrupted transaction artifacts are preserved for review rather
than deleted automatically.

The incoming checker is executable code. It is considered eligible for this
migration only after the bootstrap has verified the fixed component set, safe
ownership, link counts and permissions, strict syntax, and unchanged package
digest across preflight, confirmation and staging. The digest binds the transaction
to the exact source files and detects races; it does not authenticate their author.
The current development package has no signed release manifest and the bootstrap
does not independently prove publisher identity. The operator must use an
owner-controlled source tree and verify its expected commit or package digest
through a trusted channel before transfer. Arbitrary code in an arbitrary source
directory is not a trusted package. The local registry and hashes detect
accidental changes; a malicious root user can change both program and registry.
Normal startup and feature-specific integrity guards continue to use the installed
checker; this migration path applies only to a core update.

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
encodings. The menu groups the preserved options into six sections and retains
options 0–29. Option 30 routes to the standalone Stock First recovery module.
That module is available separately from the menu and does not call Moonraker or
a frontend. Recovery currently fails closed on this target because a native CFS
mechanical-idle signal has not been verified. See the [recovery design and
offline evidence](stock-first-recovery.md). Read-only logs, installed-core
reporting, and firmware summary are available only after startup integrity
checks.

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
