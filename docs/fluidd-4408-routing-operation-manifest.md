# Full Fluidd 4408 routing operation manifest

Status: **offline implementation complete; not physically installed or accepted.** No printer access or native-file change occurred in this work.

## Permanent port allocation

- Full Fluidd v1.38.1: **4408**, presented through the existing native nginx
  listener.
- Full Mainsail v2.19.0: **4409**.
- Native Creality Moonraker: **7125**.
- Native Fluidd has no separate port; it must reappear on 4408 whenever Full
  Fluidd is disabled or removed.

Historical direct allocations 8088/8090 and native Fluidd 8090 are obsolete;
they are preserved only in dated history.

## Independently owned route

The current implementation uses an exact read-only bind mount of a derived
Full Fluidd public tree over `/usr/share/fluidd`, preserving the approved
native tree at `/mnt/UDISK/.stock-first-fluidd-native-view`. The derived tree
inserts the independently owned Moonraker authentication bridge into a copy of
the official entry page. Official release assets remain unchanged.

The feature record binds the native and public tree digests, pinned official
package digest, approved reference identity and reference-manifest digest.
Install and update calculate the record from the latest validated private
reference and compare both the active native tree and `/rom` tree against its
captured ROM content. The checker verifies the currently visible route or its
preserved native view. A disabled feature with a Full Fluidd mount is rejected.

The procd supervisor waits for native Moonraker, native nginx and the verified
feature package, creates the exact route, checks for one owned supervisor, and
recovers an absent route. Service stop, disable, update, removal, core-update
stop, and registered recovery invoke native-route restoration; restoration
verifies both mountpoints are clear, native content matches its approved tree,
and the owned public staging tree is gone before unregistering the service.
Unknown mounts and modified unowned content fail closed.

## Initial offline verification checkpoint (historical)

- **54/54 targeted** route, service, Fluidd/Mainsail lifecycle and recovery
  tests passed on Linux Python 3.15.2. The tests performed real bind mounts in
  a private Ubuntu WSL mount namespace using disposable synthetic files.
- **288/288 full regression tests** passed on Linux Python 3.9.25 and 3.15.2;
  each run skipped two Node-dependent cases. The six-test authentication-bridge
  suite passed on Windows Python 3.15.2 with Node.js 26.13.1.
- The tests verify read-only mounts, correct canonical tree digests, native-tree
  preservation, idempotent activation, partial-mount recovery, wrong/foreign
  mount preservation, Full Fluidd tamper cleanup, exact service identity,
  profile port assignment, and disabled-feature route rejection.
- A separate disposable Docker nginx test previously served a synthetic file
  from a bind-mounted web root. It did not use this WSL mount namespace and did
  not validate native K2 nginx, its worker identity, or target overlay mounts.

## Not yet verified

- The actual K2 Plus `/usr/share/fluidd` filesystem, mount namespace, `/rom`
  comparison at install time, native nginx read access to `/tmp` staging, and
  procd lifecycle are unverified on target.
- The reference-bound metadata builder passes offline regressions, but complete physical
  install/update/disable/remove/core-update/recovery acceptance remains pending.
- Full Fluidd/Mainsail physical behavioral parity is not established by unit
  tests. Native motion acceptance remains suspended after the unresolved
  Home-Z incident.
- No optional menu is unlocked and no production package has been activated by
  this route implementation.

## Final regression rerun — 3 December 2026

- **Focused route/lifecycle selection: 154/154 passed** on Ubuntu WSL Python 3.15.2. The selection covered Mainsail lifecycle profiles, bootstrap/update and recovery, feature service, mount management, and stock recovery.
- **Complete suite at this historical checkpoint: 289 tests, 287 passed, 2 skipped** on Ubuntu WSL Python 3.9.25 and 3.15.2; Node-dependent fixtures were skipped because Node was absent in WSL. Later runs expanded the suite to 291 tests.
- Tests ran in a disposable root-owned Linux scratch copy. The working checkout was not normalized or otherwise altered for POSIX permissions.
- **Target/physical status remains pending or blocked:** this does not verify ARMv7, BusyBox, OpenWrt, K2 nginx, procd, native behavior, reboot persistence, or physical frontend parity. No printer was contacted.
- Current GitHub Actions run 47179438644 passed all **291/291 tests with no skips** on Python 3.9.25 and 3.15.2 with Node.js 26.13.1. The preceding local WSL runs had two Node-dependent skips. Option 04 coexistence regressions: **2/2 passed** on Linux WSL Python 3.15.2. It bound synthetic Fluidd on 4408, Mainsail on 4409 and native Moonraker on 7125 simultaneously and exercised parallel HTTP asset/API requests. It uses synthetic distributions and does not establish full official frontend UI behavior or physical compatibility.

- The Fluidd static-server helper now requires an explicit port and no longer silently selects the superseded 8088 listener; production Fluidd remains served through native nginx on 4408.
