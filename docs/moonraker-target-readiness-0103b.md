# TEST 01.03B — Option 02 Moonraker target readiness

This assignment starts from accepted core commit
`5246476314c3c9a432823de4d9850d0d3129f85f`. The candidate remains upstream
Moonraker v0.11.0 at `985c1d0bbeb90bc057d34a232c9dc3b05e0c6c8d`. Rebuilding
the two-patch candidate reproduced source archive SHA-256
`6fc8123c5da4a0c47857b837d5a4efb6f06e2272f3f1198cce834f1635387dfd`.
Neither the readiness default nor the default-off host-control patch changed.

## Recovered evidence

- TEST 01.01A–C and 01.02 provide the native/upstream comparison and selected
  candidate. TEST 01.03 provides native service, socket, camera and API evidence.
  SR.01–SR.04A establish the reference and the core recovery lifecycle.
- The available K2-MR-007–017 reports cover upload, metadata and object
  preprocessing. K2-MR-020–033 cover limited UI, camera and macro-list checks
  and record the earlier Fluidd promotion failure. MR54.01 and MR55 results
  remain supervisor-supplied native baselines. The remaining requested MR
  identifiers lack a complete, independently traceable evidence packet in the
  recovered repositories. No tests were repeated to fill those historical gaps.
- The community reference uses separate Entware Python 3.11 and has an ARMv7
  wheel build recipe. Its service installer rewrites native init and startup
  paths and its wheel recipe obtains the Entware installer over HTTP without
  a content pin. These are historical leads. The original 3.11.4 binary,
  checksum, and complete build and license record were not recovered. The
  historical Entware executable and venv paths inspected on the printer were
  absent. [Python's release record](https://www.python.org/downloads/release/python-3114/)
  lists 3.11.4 as superseded by 3.11.18.

## Native reference comparison

Read-only inspection verified the installed core ownership, current stock
integrity, captured identity and manifest digest, private history chain, and
the installed approval files against the permanent retained bundle. The
following selected files matched the live system, committed ROM, committed
working snapshot and, for the code files, the captured manifest:

| Scope | Match |
|---|---:|
| Native Moonraker captured regular Python/shared-object files | 49/49 |
| Native Klipper captured regular Python/shared-object files | 174/174 |
| Selected executable and init files | 8/8 |

The eight files cover the Moonraker, Klipper, device manager, app and mDNS init
scripts, plus the device manager, mDNS and native Python executables. Native
Moonraker reported API 1.0.5 and Klippy ready. CFS reported connected. The
approved classifier still has no verified mechanical idle state.

## Runtime and dependency boundary

Pinned [Astral Python Build Standalone release](https://github.com/astral-sh/python-build-standalone/releases/tag/20261201),
`cpython-3.11.18+20261201-armv7-unknown-linux-gnueabihf-install_only_stripped.tar.gz`,
SHA-256 `e73a52cfa215fff9bd5ea03cbce445887288b901d7d0e15b8a9a176a4eb67cf9`.
The digest matched the official release asset and GitHub verified one build
attestation for the asset. ELF inspection found ARM EABI5, the hard-float
loader `/lib/ld-linux-armhf.so.3`, and glibc symbol requirements through 2.17
across the executable and shared objects. The target's recorded glibc is 2.29.
The [upstream Python release](https://www.python.org/downloads/release/python-31118/)
is a security maintenance release. A deployable distribution still needs
a dependency security review and complete third-party license inventory,
including the compiled libraries, CPython's notices and Moonraker's GPL-3.0
source and patch obligations. This diagnostic transfers the pinned archives
privately to the owner's device.

The hashed upstream lock selects 33 packages for Linux ARMv7 CPython 3.11.
A lock tag check found 27 compatible wheel entries and six unavailable for
the selected manylinux glibc ceiling of 2.29:
`dbus-fast 5.0.22`, `MarkupSafe 3.0.3`, `Pillow 12.3.0`, `PyYAML 6.0.3`,
`streaming-form-data 2.1.0`, and `Tornado 6.5.8`. All six have pinned source
archives. The hash-enforced binary-only download also stopped at
`dbus-fast`. Resolving these needs a pinned ARMv7 wheel build with compatible
glibc and a loader/import audit of the resulting wheel set, even for
dependencies with upstream pure-Python build options. The Docker ARMv7
Debian smoke failed at container entry with `exec format error`.

The diagnostic package consists of the pinned runtime archive, the
reproducible candidate source archive, and `moonraker-candidate/probe_armv7.py`.
The probe checks both archive digests, extracts the interpreter and selected
standard library under a fresh private directory and runs only the bounded
self-test. The candidate code is compiled to in-memory code objects for
syntax validation. No candidate module is imported in this target test.
This package does not contain a complete ARMv7 Moonraker dependency set.

The outer diagnostic archive reproduced SHA-256
`9e807933f8b717abdaa73e83d3070e7b1a76fa20a3beff70bc6f1d385f8cfd21`
in two builds. To reproduce it, place the pinned runtime archive (named
`cpython-3.11.18-armv7.tar.gz`), candidate archive and probe in a fresh
directory, then run:

```sh
chmod 600 cpython-3.11.18-armv7.tar.gz moonraker-v0.11.0-stock-first-candidate.tar.gz probe_armv7.py
sha256sum cpython-3.11.18-armv7.tar.gz moonraker-v0.11.0-stock-first-candidate.tar.gz probe_armv7.py > SHA256SUMS
chmod 600 SHA256SUMS
tar --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner -cf - \
  cpython-3.11.18-armv7.tar.gz moonraker-v0.11.0-stock-first-candidate.tar.gz \
  probe_armv7.py SHA256SUMS | gzip -n > k2-0103b-armv7-diagnostic.tar.gz
```

The first printer probe timed out while extracting the complete interpreter
distribution. The corrected probe selected only the interpreter and required
standard library under a fresh directory. On the physical printer it reported
`armv7l`, Python 3.11.18, OpenSSL 3.5.10, SQLite 3.54.1 and zlib 1.4.
The in-memory SQLite, TLS context, zlib round trip and pointer width checks
passed. It parsed 92 candidate Python files. There was no candidate process
listening, no native Klipper connection, and no database migration.
The confirmed partial extraction from the timed-out attempt was removed. The
successful interpreter tree, both archive inputs, and the two versions of
the probe script remain in the private UDISK diagnostic stage. The stage is
separate from the installed core and registry.
Post-probe checks confirmed that only the core was registered, native stock
integrity passed, the approved files and capture manifest matched SR.04A,
Moonraker reported Klippy ready, native Fluidd returned HTTP 200, and CFS
connectivity and capacity matched the recorded values.

The candidate tests passed 13 tests and five subtests on Windows-hosted Ubuntu
WSL Python 3.15.2. The core suite separately passed all 208 tests on each of
Linux Python 3.9.25 and 3.15.2. BusyBox syntax checks passed for the archived
core shell files. These are separate from physical interpreter execution.

## Compatibility, lifecycle and activation gates

| Required behavior | Evidence and remaining gate |
|---|---|
| Creality Print discovery and upload | Native mDNS and proprietary service paths are preserved. Older upload and metadata checks are bounded to their reported cases. The earlier Creality Print failure persisted after restoring stock Moonraker. Its root cause and the exact client discovery and upload exchange remain unverified. |
| Readiness and native macros | The readiness patch is unchanged. The synthetic Unix transport test checks discovery descriptions and exact command passthrough to a fixture across two successive socket connections. Native Klipper still owns all 94 definitions, including five hidden definitions. Real native reconnect and each selected frontend's rendered macro routing still need evidence. |
| Touchscreen and camera | SR.04A owner checks passed with the core absent. Native Fluidd routing and the separate Creality service topology are established. These results do not establish candidate compatibility. Retain the native camera proxies and upstream UI behavior until actual candidate client checks are authorized. |
| Database and native history/configuration | Independent candidate SQLite state and the native LMDB archive have distinct ownership. No native credentials, tokens, history, webcam metadata or frontend settings are imported. A future importer needs an explicit supported read/export contract, a field whitelist, synthetic tests and proof that native state remains unchanged. |
| CFS mechanical interlock | The compiled native interface exposes connected and configuration state but the existing evidence supplies no verified operation idle signal. Keep the existing safety gate. Neither standby nor a connected unit establishes mechanical idle. |
| Native-authoritative alternative | A strictly read-only view over allowlisted native API methods could avoid a second Klippy connection and competing writes. That boundary cannot fulfill full frontend upload or controls. Any future write path must prove a single native dispatcher, correct readiness, and deterministic behavior on timeout and reconnect. |
| Feature transactions and recovery | The accepted core supplies reference, lock, registry, history and independent recovery primitives. There is no registered Option 02 feature handler or authorized service activation. Before enabling the feature, implement and validate exact package ownership, install/update/disable/remove, atomic journal and history events, and recovery without a working candidate process. |

Physical activation is gated on a complete ARMv7 dependency set, a verified
non-interfering design or native idle interlock, and an independently tested
rollback. For the later separately authorized acceptance, first record native
service identity, settings and stock hashes. Then verify Creality Print
discovery and connection, touchscreen, native camera and the full dashboard
macro list and read-only state. Verify upload metadata and native print
readiness before any separately authorized print or hardware operation.
The targeted hardware checks must include native CFS power-on and slot
recognition, native loading/unloading behavior and a single controlled print
handoff on original Klipper. Stop on duplicate processes, lost native
connectivity, unexpected mutation, unknown safety state or a stock-integrity
mismatch. Verify restored native services and stock hashes through the
candidate-specific recovery path before reporting recovery.
