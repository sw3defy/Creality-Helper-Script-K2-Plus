# v87 critical-path corrections — offline

The installed Core 0.3.84-dev / recovery v87 remains unchanged. The
[guarded installation](v87-installation.md) passed functional checks and took
84.084 s through the ready menu, excluding transfer. The 30 s limit failed by
54.084 s. No new package, physical operation or benchmark was performed here.

## Changes

- Run the live pre-publication stock check alongside read-only core ownership
  and retained-recovery preparation. Both must succeed before confirmation or
  publication. Post-publication native verification remains mandatory.
- Reuse the verified previous core bytes for rollback snapshots only while
  their secure descriptor identity is unchanged. Check staged snapshot identity
  against the descriptor captured after the durable write; independent recovery
  still reads and hashes snapshots. Sync each affected directory once before
  publishing the registry. The durable journal and old snapshots precede every
  component rename.
- Reuse bootstrap syntax validation only for the exact SHA-256 compiled during
  recovery-package validation. Other changed code is still syntax checked.
- Skip repeated Fluidd tree traversal only for a previously verified view of
  the exact same immutable ROM directory on the same mount, with no nested
  mounts. Mutable, ambiguous or different views retain the full live check.
  Native nginx route and ownership checks remain in force.
- Refresh the interactive menu automatically when background display-only
  observations finish. Firmware reference classification, printer/CFS status,
  capacity and the latest historical integrity record remain distinct from a
  live audit. The approved recovery names remain visible at 01, 31 and 32.

## Evidence and limits

The v87 trace recorded 16.738 s for the pre-check, including 8.552 s for
routes/presentation, and 6.541 s for incoming recovery consistency. The
post-check subphases total 6.531 s and are included in publication timing.
The 20.755 s publication phase includes the post-check. Do not add overlapping
phases. Local preparation was 10.247 s. Even the preparation and both stock
checks alone exceed 30 s when run sequentially.

Focused Linux fixtures cover snapshot tampering, directory synchronization,
interrupted recovery, captured-byte invalidation, immutable-view eligibility,
and menu refresh. One fixture initially selected the journal instead of the
stage directory; the corrected case passed. No printer timing or mount layout
was observed. The immutable shortcut may not apply to the target overlay.
Savings are unmeasured and the 30 s target remains unaccepted. In particular,
controller preparation and the first live native scan remain open costs.

This is development source only. No replacement candidate was built. Before a
future deployment, assign a new core/recovery identity and verify the complete
package against the retained v87 bundle. Never deploy this modified source as
another v87 release.
