# v85 guarded installation

One authorized v84-to-v85 update completed on 19 December 2026. Core
0.3.82-dev / recovery v85 and the installed component digest matched the
approved candidate. The native readiness gate passed before and after the
update. Registered feature versions and states were unchanged, v84 and v85
recovery directories were retained, and no transaction journal remained.
The updater returned to the menu. This does not constitute a new physical
acceptance of individual features or hardware behavior.

Source `43041b9d27a2757dbb75ab54ddf91d331ef5d038`; archive 358,326 bytes,
SHA-256 `a84acb753083e28ec3120e137f0c9b9cf4d62830637efa6289786c859ec9b993`.
Installed component digest
`d81aa6409e24b91794f36addfb1ff54a7012b7c6358fa4431e82f4a63980e870`.

| Measurement | v84 | v85 |
|---|---:|---:|
| Local preparation | 16.406 s | 20.181 s |
| Transfer, separate | 0.751 s | 0.771 s |
| Update through ready menu | 202.083 s | 75.811 s |
| Preparation through ready menu, excluding transfer | 218.489 s | 95.992 s |

Functional installation **PASS**. Performance **FAIL**, exceeding the 30 s
maximum. Update-to-ready improved by 126.272 s. No repeat installation or
feature lifecycle test was performed.

The existing trace measured incoming hashes at 0.157 s, recovery-package
consistency at 6.250 s, automatic preflight at 1.164 s, scoped stock verification
before publication at 18.172 s, independent recovery publication at 1.479 s,
and scoped core publication and verification at 24.340 s. Concurrent native
identity work took 6.065 s and overlaps other work. The publication phase
includes the post-check, so its duration must not be added to that check.

Registered native routes and presentation took 10.234 s before publication
and 2.477 s afterward. The respective full stock subphase totals were about
17.606 s and 8.147 s. The trace does not separate every publication operation.
The source revalidates core files and transaction snapshots multiple times;
the next offline candidate scopes reuse to unchanged secure file and mount
identities during the locked transaction. The native route verification remains
a substantial measured cost. The cause of the pre/post difference within that
subphase has not been measured independently.
