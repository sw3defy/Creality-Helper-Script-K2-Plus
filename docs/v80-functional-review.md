# Core 0.3.77-dev / recovery v80 — offline functional review

## Candidate identity

- Source `a6a96e035dd4c975fe3544fac4f5eb4874d2f08b`
- Archive `core-0.3.77-dev-a6a96e035dd4c975fe3544fac4f5eb4874d2f08b.zip`
- Size 329,538 bytes
- SHA-256 `b4f83cf3a0a0134c060bee9c6b7cbb795d0db552cabf0dd06eebac6ec78e34de`
- Component digest `d3767592e96cf121bf4a3f19bbaade5ec9a0accebf722ef4953d9cb8964f330c`
- ZIP, source syntax and 29 recovery-support entries passed offline validation.
  The existing [CI run](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/50349185199)
  passed 677 tests on both Python versions, with the optional age interoperability
  test skipped in CI. It passed separately with the official age executable on
  isolated Linux.

The installed Core 0.3.73-dev / recovery v76 remains unchanged. This work was
offline. No printer connection, account creation, credential provisioning,
printer configuration upload, service restart or hardware operation occurred.
Public installation remains disabled.

## GitHub Configuration Backup

Option 17 builds on the private local Git history. It offers two independently
selected modes and can run both. Readable mode stores selected UTF-8 files as
individual GitHub files with a verified manifest, so GitHub shows changes.
Encrypted mode creates a verified Option 19-compatible ZIP and encrypts it
locally with the official age v1.4.0 implementation. It also retains encrypted
local versions for offline continuity. GitHub receives only the ciphertext for
that mode. The modes have separate selections and remote paths.

1. Create your own private GitHub repository initialized with a README. Create
   a fine-grained token limited to that repository with Contents read/write.
   Install Option 14 with Git, or with Git and age for encrypted recovery.
2. In Option 17 choose Setup, enter the HTTPS repository URL and enter the
   token at the private prompt. Setup checks the owner, visibility and write
   access without uploading. This implementation uses a token for the GitHub
   API visibility check; SSH deploy keys are not supported.
3. Configure backup and encryption settings. Review the displayed file names and
   exclusions locally, then select files separately for each mode. Screening
   is conservative and cannot identify every secret. Review content before
   approving readable uploads. Encrypted recovery accepts supported UTF-8 text
   up to 8 MiB per file and 32 MiB total, including password settings. It excludes
   suspected keys, tokens and GitHub credentials. Binary files, links and
   unsupported names are not exported. Use independent Option 19 for the full
   private local archive.
4. For encrypted recovery, create an age X25519 identity on a trusted computer
   with `age-keygen -pq=false -o identity.txt`. Obtain the public recipient with
   `age-keygen -y identity.txt`. Enter only the public recipient in Option 17.
   Keep independent, protected copies of the private identity off the printer
   and outside GitHub. Losing it can make encrypted backups unrecoverable.
5. Confirm Create and Upload Backup. Automatic backups require a separate
   confirmation and offer an interval and optional change detection. Local
   versions survive connectivity failures. Unchanged content is not committed;
   conflicting remote changes fail closed. No force push is used. Disconnect
   preserves local and remote history.
6. Browse a local or remote version and import it for Option 20 review. For
   encrypted recovery, retrieve `archive.age` and decrypt independently with
   `age -d -i identity.txt -o recovery.zip archive.age` on a trusted computer.
   The ZIP contains `manifest.json` and `config/` files with SHA-256 identities.
   Option 20 verifies and compares selected files. Native application remains
   subject to exact-target approval and live safety checks; no automatic restore
   occurs. The on-printer decrypt prompt requires a root-only identity outside
   backup storage. Prefer off-printer recovery when possible.

The selection is explicit. Newly created files require reviewing and updating
the selection. Readable mode limits each file to 1 MiB and 128 files. Encrypted
local history stops at 100 versions for review; existing versions are not deleted.
The existing v1 history remains readable. Repository privacy is checked before
each write, but GitHub visibility can be changed independently by its owner.
No live GitHub account or printer configuration was used in testing.

## Retained features and limits

The menu retains its existing numbering.

| Number | Entry and current scope |
|---|---|
| 01 | Stock Reference & Recovery Library |
| 02 | Install / Restore Stock Moonraker assessment |
| 03, 04, 05 | Full Fluidd, Full Mainsail, Camera Support |
| 06, 07, 08, 09, 10 | Retired with prior owner authorization |
| 11, 12, 13 | Input Shaper Analysis, Standalone Timelapse, HelixScreen desktop |
| 14, 15, 16, 17 | Entware, OctoEverywhere preparation, Mobileraker preparation, GitHub Configuration Backup |
| 18 | Retired |
| 19, 20 | Configuration Backup, selective restore review |
| 21, 22, 23 | Retired |
| 24, 25, 26 | Klipper log, Moonraker log, installed features |
| 27, 28, 29 | Add-on update check, Moonraker configuration audit, firmware inspector |
| 30 | Retired |
| 31, 32 | Revert to Stock Creality, Complete Uninstall |

| Options | State |
|---|---|
| 01–05 | Existing reference, native assessment, Fluidd 4408, Mainsail 4409 and camera implementations retained. Native Moonraker remains 7125. Prior scoped physical evidence applies to v76 only. |
| 06–10 | Retired with prior owner authorization. No additional retirement. |
| 11 | Existing PSD comparison and modeled ZV/ZVD reports retained. Comparison now includes power-weighted frequency shift. Results are estimates, not Klipper recommendations. |
| 12 | Existing Timelapse panels and defaults retained. Recording and rendering await a normal authorized print. |
| 13 | Independent Linux x86_64 HelixScreen desktop installer, checker, launcher and reversible detachment. Native touchscreen and AI remain unchanged. On-printer integration stays locked. |
| 14 | Optional private Entware provides Git and the pinned official age binary when selected. No system libraries or system package manager are replaced. ARM target execution remains unverified. |
| 15–16 | Pinned upstream source, isolated configuration and offline bundle materialization prepared. No service is enabled. A complete target-compatible wheel set, target execution, native authentication and lifecycle acceptance remain required. |
| 17 | Private GitHub readable history and encrypted recovery, opt-in scheduling and selective review as described above. Live acceptance pending. |
| 18, 21–23, 30 | Previously retired. |
| 19–20 | Independent private full archive and guarded selective review retained. Missing current files can be reviewed without creating native files. |
| 24–29 | Existing bounded read-only diagnostics and update audit retained. |
| 31–32 | Guarded Revert to Stock and separately confirmed Complete Uninstall retained. |

### Independent HelixScreen desktop

On a separate supported Linux x86_64 computer with glibc 2.31 or newer and
libusb-1.0, download the official HelixScreen v1.1.4 Linux desktop ZIP and copy
`tools/helixscreen_remote_plan.py` from this project. The tool verifies the
pinned archive before extracting to a new directory. It does not execute the
upstream installer or modify the printer.

```text
python3 helixscreen_remote_plan.py install helixscreen-x86-desktop.zip
python3 helixscreen_remote_plan.py check
python3 helixscreen_remote_plan.py launch PRINTER_HOST
python3 helixscreen_remote_plan.py remove
```

Replace `PRINTER_HOST` with the printer's bare hostname or IP. Launch connects
the separate desktop to native Moonraker. Removal renames the installation and
preserves its settings. Desktop authentication and native behavioral parity
require separate acceptance. No native screen replacement is installed.

### Companion dependency preparation

The development tools `tools/prepare_companion_bundle.py` and
`tools/materialize_companion_bundle.py` review pinned sources, a standalone
ARMv7 Python runtime and a complete wheel lock. The materializer creates a new
isolated tree without executing the inputs. It does not install or activate
services. The build host needs Python's `packaging` module.

The reviewed upstream requirements still lack an established complete
CPython 3.11 ARMv7 wheel set compatible with the target glibc ceiling.
In particular, the examined Pillow releases lack matching official ARMv7
wheels, and Mobileraker pins websockets 10.1 without a matching CPython 3.11
ARMv7 wheel. Target-compatible builds and transitive dependency review are
needed. OctoEverywhere uses companion mode and an isolated configuration, with
native configuration writes disabled. No account or notification is created.
The prepared launch plans are not a working installed service.

## Acceptance boundary

Offline tests cover content selection, authenticated encryption interoperability
with age, simulated GitHub conflicts and visibility, restoration review,
recovery migration, desktop extraction and safe archive handling. Pinned
HelixScreen and companion inputs were extracted in an isolated Linux fixture.
The pinned ARM age executable also encrypted and decrypted synthetic data under
QEMU 10.2.1, with successful cross-decryption by the AMD64 release. This is
emulation evidence, not execution on the printer.
No live GitHub backup, desktop connection, ARMv7 target service or new printer
feature has been physically accepted. A separate owner-authorized consolidated
acceptance is required. Performance optimization remains deferred.

## Proposed consolidated acceptance

After separate authorization, verify the package identity and existing native
idle, ownership, reference and recovery gates. Use the normal guarded updater
once and check the ready menu, native health, existing frontends and camera
snapshots. Verify recovery preservation and no pending transaction. Do not
repeat previous physical acceptance without a changed dependency.

For Option 17, obtain separate consent for a user-controlled private repository
and test only explicitly selected, reviewed data. Verify readable history,
encrypted independent decryption, unchanged-data behavior, offline continuity
and conflict refusal. Review an imported version in Option 20 without applying
native changes. Verify Option 14 target execution and preserve shared
dependencies. Check the independent HelixScreen desktop on a supported host
without changing the native screen. Options 15 and 16 need a complete reviewed
target wheel lock and target authentication, lifecycle and recovery checks
before activation can be accepted. Timelapse recording and export wait for a
normal authorized print. No dedicated print, motion, CFS actuation or native
configuration changes are part of this proposal.

Record measured operation times through the ready menu against the existing
limits. No physical performance pass is claimed for v80.
