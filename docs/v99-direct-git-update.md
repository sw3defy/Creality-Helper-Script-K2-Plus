# Core 0.3.99-dev / Recovery v96 — physical acceptance

One guarded Option 27 update selected source
`f2580635f9aef7ecd635003eb34a015fd61cb251` with component digest
`333cb0418fdbdaa78e86f8ce8a3c5c0bb29fc532d3370547a65fd4c4a1eda4db`.
Recovery v96 is unchanged. The v98 updater performed the transaction and
returned to the menu. The selected identity matched and no transaction or
feature refresh remained pending.

| Measurement | Result |
|---|---:|
| External selection through ready menu, including prompts | 36.698 s |
| Updater operation through ready menu, confirmation waits excluded | 34.465 s |
| External confirmation through ready menu | 30.171 s |
| Standalone shell launch through usable prompt | 3.306 s |
| Standalone internal menu timer | 0.872 s |
| Update maximum | 30 s — FAIL |
| Startup maximum | 1 s — FAIL |

The standalone measurement includes the shell, interpreter and launcher. The
relaunch reported 1.145 s from menu initialization through prompt. The v98
updater recorded these transaction phases, which do not cover the complete
selection-to-ready interval.

| Phase | Seconds |
|---|---:|
| Update modules | 2.223 |
| Release resolution | 2.165 |
| Git runtime verification | 1.088 |
| Live native pre-check | 6.409 |
| Checkout precheck | 0.203 |
| Git fetch | 1.408 |
| Release verification | 8.781 |
| Git objects and checkout | 2.503 |
| Storage synchronization | 0.009 |
| Changed files and receipt | 0.132 |
| Live native post-check | 5.972 |
| Transaction overhead | 0.137 |

The native boundary passed during the update. A read-only post-check found
Klipper ready, print standby, idle timeout ready, no pause or manual probe,
and native Moonraker connected and ready. CFS mechanical activity was unknown
in the native interface. No CFS or motion test, feature cycle, service restart,
comprehensive audit, or full regression ran. Existing features and user data
were left outside the core update.

Functional installation **PASS**. Performance **FAIL**. Keep the healthy
0.3.99-dev installation. Its own updater has not performed a subsequent
genuine update, so its update time remains unmeasured. Public installation
remains disabled pending owner approval. No repeat update or speculative
candidate was prepared.
