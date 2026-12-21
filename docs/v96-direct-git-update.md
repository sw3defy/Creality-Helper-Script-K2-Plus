# Core 0.3.96-dev direct Git update

One authorized Option 27 update on 21 December 2026 selected
`2364de267ac7d565ff0fa7a6d4bec02aaa6e7418`. The installed component digest
matched `26d01c9c87a39e0e3a57837ec7030e8c75e3890311a222c69f6f86ff8bde7ee4`.
Recovery v96 was unchanged. No pending transaction or feature refresh remained.

| Measurement | Result |
|---|---:|
| Menu operation through ready, confirmation waits excluded | **35.107 s** |
| External selection through ready, including prompts | 37.630 s |
| External final confirmation through ready | 31.687 s |
| Mandatory core limit | 30 s — **FAIL** |
| Menu startup through prompt after relaunch | 1.609 s |

The v95 updater executed this transaction. It did not emit the new v96 phase
timings, so the overrun cannot be attributed to a specific inner phase.
The installed v96 source removes a duplicate approved-reference parse and
adds phase timings for future genuine updates. Its performance remains unmeasured.
The first menu selection was canceled before activation confirmation; no
transaction ran on that selection.

The guarded native boundary passed. Read-only post-checks observed a safe
Klipper state and Moonraker ready. This is scoped protection evidence, not a
comprehensive stock audit or physical CFS, camera or motion acceptance. No
hardware command, service restart or feature cycle was performed.
