# Option 05 Camera Support — bounded physical acceptance procedure

**Status:** owner-approved and partially executed on 8 December 2026; Option 05
camera acceptance is incomplete. No camera transaction or native webcam-row
change has occurred during the resumed camera check. This record does not
authorize Option 06.

## Prepared package identity

| Item | Identity |
|---|---|
| Source commit | `33bc84f3f8ec297266e68797c70981f999bad4a2` |
| Core source version | `0.3.21-dev` |
| Recovery support | v23 migration/generation logic in this source; the approved, device-specific retained recovery bundle is verified on the printer and is not replaced by a generic bundle |
| Camera relay | Official go2rtc `v1.9.15`, `go2rtc_linux_arm`; SHA-256 `cbffe4075a004e2015fd9d7e324800ab7968b52f49e9ce803361879d5e246028`; 5,092,480 bytes; ELF32 little-endian ARM (`e_machine=40`) |
| Git source archive | `source.tar.gz`; SHA-256 `3a4909df5eabf9c1848e0cff8bacbab2a60d61b5ddc14f890bae24e87d721be2`; generated from the exact source commit above |
| Combined transfer package | `option05-physical-installation-package.zip`; SHA-256 `92765a20e3d4bd175c3711dd0a4e99721fa5079cf7c2ef40c306b7e3933bf441`; contains the source archive and the separately pinned ARM relay |

The ZIP is a transfer convenience, not a publisher signature. Before transfer,
verify its SHA-256 and the embedded relay SHA-256 against this table. The source
archive hash identifies source bytes from the stated Git commit. The relay
digest identifies the pinned upstream asset. The core updater must verify its
incoming source package and use the exact bundled recovery-v23 logic. Never
replace or regenerate the existing device-specific approved stock reference.
No package or binary is stored in Git.

## One bounded installation and acceptance sequence

No printer connection is permitted before the owner explicitly approves this
procedure. After approval, execute the following as one serialized operation;
stop on the first failed or ambiguous predicate.

### A. Non-motion safety and recovery preflight

1. Reconfirm with the owner that the printer is physically idle: no print,
   pause, manual operation, calibration, CFS activity, or other hardware
   operation. Check read-only native print/Klipper/CFS status. Unknown,
   contradictory, or active status blocks mutation. Do not operate the CFS to
   test it.
2. Verify K2 Plus model identity, installed firmware identity, ARMv7 platform,
   and native runtime prerequisites from authoritative read-only sources. The
   static ARM ELF check is not proof the relay executes on the target.
3. Verify current core/recovery versions, ownership registry, approved
   schema-3 reference and manifest digest, private history chain, stock
   integrity, and independent recovery entry point. Confirm there is no
   pending install/update/webcam transaction and that recovery v23 is
   independently available outside the removable add-on paths.
4. Verify native Moonraker on 7125, native Creality Fluidd and Full Fluidd on
   4408, Full Mainsail on 4409, their authenticated operation, Klipper
   readiness, native camera source availability, and the existing Creality
   Print camera path. Read the current Moonraker webcam list and confirm the
   Helper Script-owned camera name does not collide with any user record.
5. Read-only check storage and TCP/UDP availability for camera ports 4410,
   1984, and 8555. Verify the transferred package and relay hashes. Check
   supported native Moonraker authorization through its documented API. Do
   not change trusted clients, authentication, native configuration, or
   services to pass preflight.
6. If any identity, authorization, safety, package, recovery, storage, port,
   integrity, or dependency check fails, make no changes and report the exact
   blocker.

### B. Core and recovery-v23 update

1. If installed core is already exactly `0.3.21-dev` and retained recovery is
   verified at v23, verify their installed hashes and proceed without an
   unnecessary update. Otherwise use the prepared package's production core
   updater for one transactional update to `0.3.21-dev` and recovery v23.
2. Preserve installed Fluidd/Mainsail state, all user data, original Creality
   files/services, and the approved reference byte-for-byte. The transaction
   must verify its own postconditions and independent recovery before
   continuing. Do not restart native Moonraker, nginx, Klipper, or Creality
   services.
3. If update or recovery verification fails, allow the journaled transaction
   to restore the complete previous add-on state. Verify previous frontend
   health and stock integrity, then stop; do not install Camera Support.

### C. Install and automatically activate Option 05

1. Stage only `go2rtc_linux_arm` at the production menu's required path
   `/mnt/UDISK/.stock-first-staging/camera-v1.9.15/go2rtc_linux_arm`, with
   root-only permissions, and verify its pinned digest and ARM ELF identity
   again before execution.
2. Use menu option 05 and its normal confirmation flow to install and activate
   the camera feature transactionally. It must start its independently owned
   procd service automatically after installation, wait for the already
   healthy native dependencies, and register only the exact owned files,
   service/boot resources, and single webcam row through Moonraker's supported
   API. Never edit Moonraker's database directly. Preserve every pre-existing
   webcam row and do not modify native nginx, camera services, startup files,
   frontend distributions, firmware, or motion configuration.
3. Verify the exact ownership record, webcam row, process identity, binary and
   configuration hashes, service health, and that there is exactly one owned
   relay instance. If the feature fails to start or ownership is ambiguous,
   stop and use the journaled rollback below.

### D. Practical camera checks

1. Open the installed official Full Fluidd at `http://<printer>:4408` and Full
   Mainsail at `http://<printer>:4409`. Verify each authenticated application
   displays advancing live camera frames. Confirm ordinary printer state and
   native services remain healthy; issue no machine command.
2. In each frontend, request a JPEG snapshot using its normal camera control.
   Verify a valid JPEG is returned and that subsequent snapshots represent
   advancing frames. If either frontend cannot display a snapshot, record that
   feature as failed; do not treat a live video iframe as snapshot success.
3. View the camera simultaneously in Fluidd, Mainsail, and Creality Print.
   Verify native Creality camera availability and Creality Print preview
   continue to work. This printer has no separately observable touchscreen
   camera preview, so none is claimed or required.
4. Verify automatic recovery without a printer reboot: first refresh each
   frontend and verify playback returns; then briefly interrupt only the
   camera viewer's network connection and verify it reconnects without a
   manual page refresh. Finally, under this procedure's approval, terminate
   only the positively identified Helper Script-owned camera relay process
   once; verify procd restarts that owned process and both frontend streams
   recover. Never stop or restart native services. If the exact process cannot
   be distinguished safely, skip that fault injection and report it blocked.
5. Capture a five-minute idle baseline and a bounded fifteen-minute period with
   simultaneous Fluidd, Mainsail, and Creality Print viewing. Record CPU, RSS,
   process count, stream latency/stability, and any native-client impact at
   start, midpoint, and end. No previously accepted target budget exists, so
   do not invent an absolute threshold: pass only if measurements are stable,
   the relay remains bounded to its single owned instance, and native services
   and clients show no degradation. Any sustained growth, stalled video,
   service degradation, or native camera interruption fails acceptance and
   triggers rollback.

### E. Verify or roll back

1. On success, verify final stock integrity, approved reference digest,
   ownership/resource hashes, history chain, absence of transaction journals,
   healthy native Moonraker/Klipper, both frontends, native camera, Creality
   Print, and read-only CFS connectivity. Report each physical observation
   separately from source/offline evidence. Leave Camera Support installed and
   enabled only if every required check passes.
2. On any failure, stop viewing and use the normal Option 05 disable/remove
   transaction. It may stop only the registered Helper Script camera service,
   remove only its exact Moonraker webcam row through the API, and remove only
   positively registered feature-owned paths/resources. Verify native camera,
   Creality Print, Fluidd/Mainsail, native services, stock integrity and the
   previous frontend/core state.
3. If normal rollback fails or a journal remains, use the retained independent
   recovery-v23 entry point to resume that exact transaction. Do not delete the
   journal, unknown files, user webcam entries, reference data, or recovery
   bundles. Preserve evidence and stop if recovery cannot be verified.

No movement, homing, heating, calibration, printing, CFS actuation, native
service restart, or reboot is included. The existing Home-Z safety hold remains
in force. Option 06 is not part of this acceptance.

## Current acceptance status

**Procedure approved; physical camera acceptance is in progress, not complete.**
The authorized core 0.3.21-dev/recovery-v23 update and post-update stock checks
passed. The 5 December camera update attempt correctly stopped before mutation
when Klipper and Moonraker reported an active print; the owner confirmed it was
printing. On 8 December, a fresh read-only Moonraker query returned Klipper
ready, print state standby, idle timeout Ready, and webhooks ready. Fluidd and
Mainsail displayed live native status. Mainsail's embedded camera preview
remained at “Waiting for native authorization…” with snapshots disabled, and
Fluidd did not retain the single enabled/16:9 profile edit. Read-only
`/access/user` reported the trusted-system identity, and the users-list summary
contained zero non-trusted users. The browser identify payload was not captured,
so the exact credential-handoff defect remains unresolved. No camera-feature
install/update or native webcam-row transaction was performed during this
check; the UI profile save did not persist. Resume only after a supported
native-authenticated browser session is available, then address profile
persistence and retest video/snapshots before reconnect, coexistence, and
resource checks. Do not mark accepted until each required check passes.
