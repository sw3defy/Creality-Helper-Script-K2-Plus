# Core 0.3.70-dev / Recovery v73

## Candidate identity

| Item | Value |
|---|---|
| Source | `90997d0eb379f5c4edd1908c48e619b9d12b67fa` |
| Archive | `candidate-packages/core-0.3.70-dev-90997d0eb379f5c4edd1908c48e619b9d12b67fa.zip` |
| Size | 271,789 bytes |
| SHA-256 | `a33138cb9c9e44d483b87e8bd8238adc96b866d6a95347d3bee27633972ce194` |
| Component digest | `5d3960bd15ccaad866b91e4e44c08e5c5bede14e42d41ab375bab4f4ce61b0a1` |
| CI | [Run 50273640864](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/50273640864) passed 628 tests on both supported Python versions. |

The archive was checked against the source commit. Linux package validation,
source syntax checks and the component digest passed. The focused migration
test covers a v70 baseline with absent or retained v71/v72 bridges.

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
