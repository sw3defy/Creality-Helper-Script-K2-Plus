# Core 0.3.76-dev / recovery v79 — offline functional review

The installed Core 0.3.73-dev / recovery v76 remains unchanged. This work was
offline only. No printer connection, account creation, credential provisioning,
hardware action or deployment took place. Public installation stays disabled.

## Offline package identity

- Source `8a1db81a72df0919499aaff868f480f491ab5e43`
- Archive `core-0.3.76-dev-8a1db81a72df0919499aaff868f480f491ab5e43.zip`
- Size 316,142 bytes
- SHA-256 `ed004f2cdd5a0e51c3bba665c2e9b8943c1081719ef5f128ccf63c9b2b9df9bc`
- Component digest `fd661c4257410500b0c46948474eaa44fafa16325aa7ecea51248b6f995f9df9`
- ZIP CRC, LF source, shell and Python syntax, component identity and the 28
  recovery-support entries passed an offline package check. This is a review
  artifact, without physical installation approval.

## Menu and acceptance boundaries

| Options | Current development state |
|---|---|
| 01–05 | Existing reference, native assessment, Fluidd, Mainsail and camera paths preserved. The v76 scoped physical results remain the latest evidence. |
| 06–10 | 06–08 and 10 were previously retired. The owner approved retiring 09 in this assignment. Native pause, meshing, purge and CFS functions remain unchanged. |
| 11 | Offline analysis of existing native single-dataset PSD CSV exports. Compare two spectra, including separately exported belt measurements, and compare modeled ZV/ZVD residual power, duration and time spread. Save private SVG/HTML reports. No sensor commands or settings changes. Multi-dataset exports and physical measurement remain unverified. Model estimates are not Klipper recommendations. |
| 12 | Existing standalone Timelapse retained. Recording, rendering, playback and export await a normal authorized print. |
| 13 | Separate desktop HelixScreen launch planning is available. On-printer integration remains blocked because the documented upstream path changes native screen and AI behavior. No native screen changes are made. |
| 14 | Optional private Entware package environment for ARMv7 Linux. Pinned upstream packages provide a base and optional Git. It does not own system `/opt` or replace native libraries. Target execution and boot compatibility remain unverified. |
| 15–16 | Pinned upstream source, isolated launch plans and an offline wheel-bundle review tool are prepared. Service installation remains blocked. A verified ARMv7 Python dependency set and target authentication/runtime evidence are missing. No accounts or external connections were created. |
| 17 | Private GitHub backup integration implemented offline. Requires Option 14 with Git. Explicit setup verifies a user-owned private repository and repository-scoped fine-grained token. Local and remote history contain only reconstructed allowlisted numeric settings. Automatic backups are opt-in. Local history remains available when GitHub is unreachable. Remote or local snapshots can be imported for selective Option 20 review. No live token or remote upload was tested. |
| 18 | Previously retired. |
| 19 | Independent private full-configuration archive, without GitHub or Entware. Existing user backups are preserved. |
| 20 | Existing selective review and exact-policy recovery retained. Native application remains blocked without a separately approved exact target and verified safety state. |
| 21–23 | Previously retired. |
| 24–29 | Existing read-only diagnostics, feature metadata, update checks, configuration audit and firmware inspector retained. |
| 30–32 | 30 previously retired. Guarded Revert to Stock and separately confirmed Complete Uninstall remain available. |

## Option 17 setup and scope

1. Install Option 14 with its Git package. Create a private GitHub repository
   initialized with a README in the owner's GitHub account.
2. Create a fine-grained token restricted to that repository with Contents
   read/write access. In Option 17 choose Setup, enter the HTTPS repository URL
   and enter the token at the private terminal prompt. Setup verifies access
   without uploading configuration.
3. Choose Backup to confirm an initial upload. Automatic backups require a
   separate confirmation and support a configurable interval and optional change
   detection. Disabling or disconnecting does not remove local or remote history.
4. Choose History or Recover to select local or GitHub history. Recover imports a
   sanitized private archive for review in Option 20 and never writes native files.

The new history contains only numeric fields explicitly allowed in `printer.cfg`,
`printer_params.cfg` and `input_shaper.cfg`. Includes, macros, credentials,
comments, unknown fields and other files are excluded. This is intentionally a
limited snapshot, not a complete printer recovery image. Use Option 19 for an
independent full private archive. Legacy local Git history is left untouched.
Credentials are stored outside backup directories in a root-only owned feature
file. The API checks private visibility and write access before each write,
preserves the current remote tree and parent, and never force-pushes. Changing
repository visibility concurrently with a write cannot be made atomic by the
GitHub API; keep the repository private. No automatic external account creation
or raw configuration upload is performed.

## Remaining acceptance

Verify target ARMv7 Entware Git execution, independent service startup/recovery,
private repository permissions, synchronization and offline retry under a
separately approved physical procedure. The limited Option 11 analysis does not
establish belt analysis or hardware compatibility. Options 13, 15 and 16 need
separate implementation or compatibility evidence before activation. Native
Moonraker, Klipper, screen, CFS, calibration and motion configuration remain
unchanged. No physical performance result is claimed.
