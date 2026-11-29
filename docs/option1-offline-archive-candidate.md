# Option 1 offline archive candidate

Archive source SHA `8d3d3df31ecdef92466aa79e26acf9215d19a1a8`. This identifies a package reviewed offline. The existing deployment pin remains `14f17ef1d10986a0eff828577826e396cdf56993` and is unchanged.

The four previously failing shell files have LF in the Git blobs at both commits. The earlier CRLF failure was observed in the Windows-generated archive, so the earlier report's description of the underlying blobs was incorrect. Explicit LF attributes now govern shell and Python checkout and archive conversion. Targeted normalization produced no changes to the four staged shell blobs. Camera files were outside that normalization.

The exact tar emitted by `git archive --format=tar -o pinned.tar 8d3d3df -- <paths below>` had SHA-256 `590cc3fed1afc737a6ea67874193a87ec4b22e94cea1070a0fee93979f07c548`. In restricted Docker, Linux extracted that tar unchanged and found no CR in the shell and Python inputs. The four shell inputs passed `sh -n`. The command `sh install-maintenance.sh --check-option1 /tmp/pin` passed. Removing `moonraker_lifecycle.py` from a disposable copy caused the expected import failure. One setup attempt failed due to PowerShell's inline quoting. The verifier was moved to a disposable shell file and passed against unmodified archive bytes.

| Path | SHA-256 |
| --- | --- |
| `helper.sh` | `cefb31f5c325c0409be37aa2a01a1004bfd4b89122ecaf421eb702001af93f24` |
| `install-maintenance.sh` | `100d1da98103afe63fc33d13c930db42c843272b0ce19fc531965365539d20ed` |
| `scripts/moonraker.sh` | `4932d7d91032279d9ef749dfc761407ba638d9f6d3672f6b0fe10a0c1a6c8a59` |
| `scripts/moonraker_activation.py` | `411aac98f34175f9c35e5ca49e6ad0de2ebb411ebb3cb01c37e8f31ac120214c` |
| `scripts/moonraker_candidates.py` | `f2374f6f38430c1c22dd14f613c70d1f901101f30a139829889174f4475aa922` |
| `scripts/moonraker_install.py` | `50d22653f966221a5b2445e5bed3d0bc5d925aa4e0fe4b9abf42a71df442d74f` |
| `scripts/moonraker_journal.py` | `01bbda187db5476d1a48c03bc60b3e3b728083346623842ab57c7dd57bdf227c` |
| `scripts/moonraker_lifecycle.py` | `59d5aaeb582fc01ea410cc030abaea76ac0ec7ca0191d4c01d3894f314a45c35` |
| `scripts/moonraker_ownership.py` | `59afb7e16361d0b8dd136f13ecfc2d9dc3030365abb589d97eb30aa435155f45` |
| `scripts/moonraker_recovery.py` | `eaad60d072bad799ee84e7063cdd57c94a94660c4a5c2531fa69b748789deeae` |
| `scripts/moonraker_removal.py` | `8eebef02ca943295973ee547657dd66ab72923d19360dfb799bbb5ea0600d2f1` |
| `scripts/moonraker_remove_entry.py` | `cba0b3da89e3e1eab8024d6d5dfb0e0af025be6ea4df989df2b180be42791c4f` |
| `scripts/moonraker_service_guard.py` | `646c6eecb9a18dfba707418eae30ca39911f01d3ed8697e54b8f5bca72179a0a` |
| `scripts/moonraker_service_recovery.py` | `9e2d588b3dde5d30181bd4873c554fe0ed0dfc915f7c1ab8c7b7b8cb4e42eb82` |
| `scripts/moonraker_transaction.py` | `e76563273ed62c6bf75503641dc5115730e4b758ddd6865c8e932aaa3c909505` |
| `scripts/system.sh` | `9e8a7a085f71259ed9f4672260aa9e7c8e27d744caba13a5f83cc784a8e01549` |

Each archived Git entry has mode `100644`. `install-maintenance.sh` and `scripts/system.sh` were validation inputs. The mixed-installation proposal should also exclude `helper.sh` from any first deployment. The shared menu would route to existing modules outside the Option 1 import closure, which may come from different commits. Seek independent review of a narrowly scoped payload and separate owner approval before any deployment. Use the prior recovery plan and verified pre-change device metadata if a later test is authorized.
