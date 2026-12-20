# Private Git runtime repair for v93

The v93 runtime's Git 2.50.1 failed in `index-pack` on the first fetch. The
same failure occurred in an isolated ARMv7 environment with and without
shallow fetching, filtering, and multiple index threads. Replacing only the
private zlib-ng library with Debian's ARM soft-float zlib 1.2.13 allowed the
exact pinned v93 and v94 fetches, ancestry check, and manifest blob retrieval
to pass with Git object checking enabled. The precise fault in the original
library or its interaction with Git has not been established on the printer.

`tools/repair-git-runtime-zlib.py` prepares a one-time update of the existing
`git-runtime` ownership record using the installed recovery transaction. It
requires the exact v93 core, validates the old private runtime, verifies the
Debian package and library hashes, and changes only the private zlib and its
manifest content. The runtime interface remains 1.0.0 for the existing v93 and
v94 validators. No native libraries, core release, features or user data are
changed by this source correction.

The pinned package is `zlib1g_1.2.13.dfsg-1_armel.deb` from Debian bookworm.
Its SHA-256 is `e048eb368e45058d2a62449e8a967a4cb336c7af05c9075a9bbd1107c38f627a`.
The package was obtained through Debian's signed package index. The library
SHA-256 is `af340d9ad1063e7e008edfec063910b0bdbb5f0755ea2e5c7d04933e2fe6a0c1`.

No printer repair or update is authorized by this document. After separate
authorization, verify the tool from its published commit before transferring
it. Running it without arguments makes no changes. The separately approved
repair uses `python3 -B repair-git-runtime-zlib.py --apply` and the existing
confirmation and recovery guards. Stop if any guard fails. A subsequent v94
installation requires its own authorization. Physical fetch success remains
unverified. Fresh v93 runtime installations still require this repair; the
library pin should be incorporated into a future genuine core revision.
