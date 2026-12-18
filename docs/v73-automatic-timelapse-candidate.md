# Core 0.3.70-dev / Recovery v73

## Correction

The approved v72 source defaults capture and automatic rendering to off and
requires FFmpeg at service startup. That conflicts with the requested automatic
workflow. Its archive is preserved unchanged and was not deployed.

The v73 candidate enables automatic capture and rendering on new installations,
retains saved settings, and checks the installed libx264 encoder without blocking
capture when unavailable. Frames remain private and preserved if rendering cannot
run. The standalone service and both owned frontend bridges use version 2.1.0.
The migration preserves any verified retained v71/v72 bundles while advancing
from the reported v70 baseline.

## Acceptance boundary

Focused offline tests cover the changed behavior and recovery transition.
Live panels, native authorization, target encoder availability, timings and
resource consumption remain unverified. Actual recording, rendering, playback
and download require the next owner-authorized normal print.

No printer contact or deployment occurred. The v72 approval does not cover
this candidate. Review the exact published package and obtain separate owner
authorization before deployment. Follow the [Option 12 procedure](option12-standalone.md)
with the corrected package. Preserve existing recovery bundles and user data.
