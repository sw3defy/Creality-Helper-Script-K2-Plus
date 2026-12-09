# Option 05 Camera Support — proposed physical acceptance procedure

**Status (9 December 2026):** the last confirmed installed core is 0.3.22-dev
with independent recovery v24. The exact pending camera-webcam transaction
remains. A 0.3.23-dev/v25 update passed incoming stock checks but stopped
before publication because the installed v24 updater selected its own
versioned recovery store for incoming support; rollback was verified and the
approved reference and installed state were preserved. Source now uses the
verified incoming bootstrap to publish a separate recovery-v26 bundle. Core
0.3.24-dev/recovery-v26 package identity is being prepared. The camera remains
disabled; no go2rtc service or nginx route is active. Option 05 is not accepted
and Option 06 remains out of scope.

## Installed baseline and next package correction

| Item | Proposed identity |
|---|---|
| Installed source commit | `f054324230073cd8666dfdcb9578e1c3a48c8b12` |
| Installed core | `0.3.22-dev` |
| Retained independent recovery support | v24; older bundles and the device-specific approved reference remain retained |
| Camera relay | Official go2rtc `v1.9.15`, `go2rtc_linux_arm`; previously verified SHA-256 `cbffe4075a004e2015fd9d7e324800ab7968b52f49e9ce803361879d5e246028`; ELF32 little-endian ARM, `e_machine=40` |
| Installed source archive | SHA-256 `34288d590552b7732e04e2057bf13733089da62df4b082177895d35932c6d25f` |
| Installed deployment bundle | SHA-256 `2ba6034c5b06f502a7b5238fa0daaf682cb7b0c8f5c252bc23a173ec1c89a961` |
| Frontend ports | Full Fluidd 4408; Full Mainsail 4409; native Moonraker 7125 |
| Moonraker | Original Creality source, configuration, authorization, database, and service remain unchanged |

The installed bundle passed local identity, source archive, and pinned binary
digest checks. Its incoming integrity checker and post-update stock check
passed. The focused webcam correction is retained in the current source, and
the incoming-recovery-version correction has a 1/1 offline focused migration
test. The owner's continuing installation authorization covers the narrow
package correction without another digest approval. Preserve all previous
package and update staging directories. Add the final verified package
identity below after it is built from committed source.

## Exact proposed native nginx change

The sole planned native-file change is `/etc/nginx/nginx.conf`. The transaction
first requires the installed stock checker to pass and captures exact original
bytes, mode, owner/group, timestamps, and extended attributes in the Option 05
ownership receipt. It refuses to proceed unless the live file is the approved
stock state, is a regular singly linked file, parses with `nginx -t`, contains
exactly one direct HTTP server listening on 4408, and has the verified
`location /webcam/` anchor. The route is inserted immediately before that
server's closing brace. It does not replace existing locations or routes.

The route block's leading indentation is copied from the verified native
`location /webcam/` anchor; relative indentation and bytes are otherwise fixed
by the source transformer. The exact block content is:

```nginx
# BEGIN STOCK-FIRST CAMERA ROUTES v1
    location ^~ /go2rtc/ {
        proxy_pass http://127.0.0.1:4410;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $http_host;
        proxy_set_header Origin $http_origin;
        proxy_set_header Cookie $http_cookie;
        proxy_set_header X-StockFirst-Client-IP $remote_addr;
        proxy_buffering off;
        proxy_read_timeout 3600s;
        proxy_send_timeout 3600s;
    }
    location = /__stock_first__/camera-session {
        proxy_pass http://127.0.0.1:4410/__stock_first__/camera-session;
        proxy_http_version 1.1;
        proxy_set_header Connection "";
        proxy_set_header Upgrade "";
        proxy_set_header Host $http_host;
        proxy_set_header Origin $http_origin;
        proxy_set_header Cookie $http_cookie;
        proxy_set_header X-StockFirst-Client-IP $remote_addr;
        proxy_read_timeout 15s;
        proxy_send_timeout 15s;
    }
# END STOCK-FIRST CAMERA ROUTES v1
```

The block exposes only the owned gateway on loopback port 4410; the gateway
restricts requests to the fixed `k2plus` signaling and snapshot operations.
go2rtc's management listener remains loopback-only. The route does not expose
go2rtc's general management API. The read-only physical preflight generated
this exact transform from the observed native configuration and validated
both the unchanged and proposed configuration with the target nginx parser.
The approved original and proposed file SHA-256 values were respectively
`0d7d3396d874f883f94a560cc0f045b01ae7225ebde5c95216f68c00cd5d1f54` and
`a4760d34042469fcb1d6946eba4a0a3583a6ddb199461dcdbb6b5ea7a96a09e6`. Before
any later attempt, re-read and re-hash the live file and recompute the
transform; proceed only if both exact hashes and the generated diff still
match, then rerun current and proposed `nginx -t`. Any drift or extra route
change blocks installation. This procedure does not authorize a Moonraker
user, trust-policy, configuration, source, or service change.

## Preconditions and protection

Before another mutation, perform the remaining serialized installation steps.
The exact nginx diff was separately approved earlier, and the owner has
authorized focused camera corrections and replacement packages. Before
mutation:

1. Obtain fresh owner confirmation that the printer is idle. Check read-only
   print/Klipper/CFS state; unknown, active, or contradictory status blocks.
   No CFS actuation is used as a test.
2. Verify K2 Plus identity, firmware, ARMv7 runtime, exact installed core and
   recovery versions, ownership registry, approved schema-3 reference and
   digest, private history chain, stock integrity, and independent recovery
   bundle. Preserve every retained recovery bundle and reference.
3. Confirm no Helper Script transaction journal is pending and that recovery
   v24 is available outside removable feature files. Confirm Fluidd 4408,
   Mainsail 4409, native Moonraker 7125, Klipper, and the original camera path
   are healthy without issuing machine commands.
4. Verify native webcam list and reserved-name non-collision through the
   documented Moonraker API. Verify the trusted-client/authentication path
   without changing Moonraker or requiring a user account.
5. Check disk space and ports 4410, 1984, and 8555; verify the exact final
   source archive and go2rtc digests. Read `/etc/nginx/nginx.conf` through the
   approved checker, then show its exact proposed diff and metadata receipt.
6. Require the exact approved native route preconditions above and a passing
   `nginx -t`. Stop before mutation on any failed or unknown predicate.

## Install and recovery sequence

1. If installed core/recovery differ from the committed camera-correction
   package and recovery v24, run the prepared
   transactional update. Preserve Fluidd, Mainsail, active feature records,
   native state and approved baseline. Verify recovery and stock integrity
   before continuing; stop on rollback or verification failure.
2. Use production menu Option 05 to install pinned go2rtc and its owned camera
   service, gateway/viewer files, exact Moonraker webcam record, and nginx
   route receipt. Reuse an existing record only after exact owner/field
   verification. Do not write Moonraker's database directly.
3. The feature transaction captures the nginx original-state receipt only
   after stock integrity passes. It publishes independently owned files and
   the disabled feature record first, registers the webcam using Moonraker's
   API, starts and verifies only the owned procd service, then journals and
   atomically inserts the exact route. The route helper runs `nginx -t` before
   reload and verifies postconditions. A failure restores exact original nginx
   bytes/metadata and rolls back only registered feature files and its exact
   webcam row. It does not restart Moonraker or Klipper.
4. Inspect the final route diff and exact owned process/service identity. The
   native nginx reload is the only native service action in this proposal.
   No printer reboot is included.

## Practical camera acceptance

1. In official Full Fluidd `http://<printer>:4408` and Full Mainsail
   `http://<printer>:4409`, verify authenticated live frames advance. Test
   snapshots in both interfaces and confirm each snapshot is a valid, fresh
   JPEG. A loaded camera card or static iframe is not a pass.
2. View simultaneously in Fluidd, Mainsail and Creality Print. Verify the
   original native camera path remains available. The touchscreen has no
   separately observable camera preview on this printer.
3. Refresh each frontend, interrupt only the browser's camera connection, and
   verify automatic reconnect without page reload. Then terminate only the
   exact owned go2rtc process once and verify procd restart and stream recovery.
   Do not stop or restart native services.
4. Record CPU, RSS, owned process count, latency and stream stability at start,
   midpoint and end of a bounded simultaneous-viewing period. Stop immediately
   if native clients or services degrade. Do not invent a numeric performance
   budget absent an approved baseline.
5. Verify Fluidd webcam settings persist using supported frontend/Moonraker
   behavior. The previous observed UI save did not persist; this remains a
   specific acceptance check and is not presumed fixed by the nginx route.
   Verify authorized reconnect and snapshot behavior. Do not test uploads here;
   the owner-reported OrcaSlicer/Mainsail upload HTTP 404 is reserved for its
   separate corrective assignment.

No movement, homing, heating, calibration, printing, CFS actuation, or reboot
is included. If an unexpected movement/safety error occurs, stop physical
acceptance and retain the existing motion hold.

## Rollback

1. Disable Camera Support through its production lifecycle. It stops only the
   exact owned camera service, removes only the exact owned webcam row through
   Moonraker's API, and removes only the exact marked nginx block.
2. Before route removal, validate the entire current nginx file against the
   stored receipt. Remove only the byte-identical managed block, preserving
   unrelated routes and edits. Restore the original mode, owner/group, xattrs,
   and original timestamps when the resulting bytes match the captured
   original. Run `nginx -t`, reload nginx, verify stock integrity, then restore
   the original access/modify times after read-only verification.
3. If interrupted, the root-only route journal and v24 independent recovery
   bundle resume the exact recorded intent: `enable` leaves the exact route
   active, while `disable` restores the original route state. Recovery refuses
   changed bytes, unsafe metadata, unknown routes, unverified stock, or
   non-idle/unknown printer state. The journal remains if recovery checks fail.
   The camera procd launcher waits for the pending route journal to clear before
   supervising the registered active/disabled feature.
4. If any camera check fails, rollback Option 05 and verify native nginx,
   native camera/Creality Print, Fluidd/Mainsail, Moonraker, Klipper, approved
   reference digest and private history. Do not remove any unrelated native
   route or feature.

## Current acceptance status

**Physical deployment is incomplete and Option 05 is not accepted.** Direct
target checks after the failed repair showed the single reserved webcam record
still present with the known 4409 URLs, the camera ownership state disabled,
and no go2rtc process. Full Fluidd and Mainsail report healthy; native nginx
still has its original approved SHA and `nginx -t` passes. The previously
approved route diff has not been applied. The next steps are the committed
4409 legacy-row correction, core update, camera activation, route validation,
and practical live video/snapshot/reconnect/coexistence tests. No camera
functionality is currently accepted.
