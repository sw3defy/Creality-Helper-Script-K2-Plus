# Final release status — 21 December 2026

Core 0.3.96-dev / Recovery v96 is installed on the development printer.
The public installer stays disabled until owner approval.

The Git component digest is
`26d01c9c87a39e0e3a57837ec7030e8c75e3890311a222c69f6f86ff8bde7ee4`.

## What changed

The direct Git safety gate derives the approved firmware identity from the
same checksum-verified reference already used for the native boundary. It no
longer parses the approved baseline separately for that identity. Live native
checks, ownership checks, transaction durability and independent recovery
remain in place.

The installed Option 27 reports phase durations for release resolution, runtime
verification, native checks, Git fetch and checkout, synchronization and
changed-file publication. The existing ready-menu timer remains the complete
operation boundary. The v95 updater ran this installation, so the new phase
timings and duplicate-read correction have not been measured on the printer.

## Release decision

The [authorized update](v96-direct-git-update.md) took 35.107 s through the
ready menu excluding confirmation waits, exceeding the 30 s maximum.
Scoped native protection passed. The v95 updater did not capture inner phase
costs. A further candidate is not justified by the available timing alone.

The existing external-account pairing, live private GitHub backup, normal-print
Timelapse export and native HelixScreen integration remain separately gated.
Physical Complete Uninstall and native restore remain unverified or locked
under their existing safeguards. No hardware testing is proposed here.

Performance acceptance remains **FAIL**. Public release is not ready under the
mandatory limit. Use the installed instrumentation during the next genuine,
separately authorized update. No artificial update is proposed.
