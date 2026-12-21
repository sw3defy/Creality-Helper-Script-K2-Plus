# Final release status - 21 December 2026

Core 0.3.99-dev / Recovery v96 is the offline Git-only candidate. It reuses
native file hashes only within the locked transaction while live file and mount
identities match, and removes repeated selected-module reads and bootstrap
hashing. [Correction](protection-by-design.md). The installed baseline remains
0.3.98-dev / v96. Physical performance and candidate activation are unmeasured.
Public installation remains disabled pending owner approval and acceptance.

Core 0.3.98-dev / Recovery v96 is installed. The approved pinned revision and
component digest matched, the guarded native boundary passed, native services
were ready and no transaction remained. [Update record](v98-direct-git-update.md).

The v96 updater took 36.205 s through the ready menu excluding confirmation
waits, exceeding the 30 s maximum. Menu relaunch took 1.412 s, exceeding 1 s.
The v98 updater has not performed a subsequent update. No artificial update
is proposed to measure it. Functional installation passed and performance
acceptance remains failed.

Public installation remains disabled pending owner approval. External account
pairing, live private GitHub backup, normal-print Timelapse export, native
HelixScreen integration and physical uninstall or native restore remain
separately gated.
