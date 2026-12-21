# Final release proposal — 21 December 2026

The proposed development candidate is Core 0.3.96-dev with Recovery v96.
The installed printer remains Core 0.3.95-dev / Recovery v96. The public
installer stays disabled until owner approval.

The Git component digest is
`26d01c9c87a39e0e3a57837ec7030e8c75e3890311a222c69f6f86ff8bde7ee4`.

## What changed

The direct Git safety gate derives the approved firmware identity from the
same checksum-verified reference already used for the native boundary. It no
longer parses the approved baseline separately for that identity. Live native
checks, ownership checks, transaction durability and independent recovery
remain in place.

Option 27 now reports phase durations for release resolution, runtime
verification, native checks, Git fetch and checkout, synchronization and
changed-file publication. The existing ready-menu timer remains the complete
operation boundary. Phase timings do not establish printer performance until
a necessary, separately authorized update runs the new updater. An update from
v95 still uses the v95 updater and needs external timing through the ready menu.

## Release decision

The last observed update took 51.075 s against the 30 s maximum. It ran the
previous updater, and its 42.377 s confirmation-to-ready interval was not
broken down. The cost of the duplicate reference read and the candidate's
physical performance are unmeasured. Do not mark performance accepted.

The existing external-account pairing, live private GitHub backup, normal-print
Timelapse export and native HelixScreen integration remain separately gated.
Physical Complete Uninstall and native restore remain unverified or locked
under their existing safeguards. No hardware testing is proposed here.

Next action is owner review of the Git-only candidate. A future genuine update
requires separate authorization and the existing live safety gates. If it
exceeds 30 s, use the measured phases before proposing further work.
