# Core 0.3.69-dev / Recovery v72

## Candidate identity

| Item | Value |
|---|---|
| Source | `9415a94e21a7e3125e861bcfd366a30d8e3f4ff8` |
| Archive | `candidate-packages/core-0.3.69-dev-9415a94e21a7e3125e861bcfd366a30d8e3f4ff8.zip` |
| Size | 271,085 bytes |
| SHA-256 | `ceb8de0e49b1afc430ac89160886638e40909a653d87997c2d238e12047fbf57` |
| Component digest | `e510a586e160469c5533d723854f4d9af4a7bc4f9f22156986c52cc488d9a5ff` |
| CI | [Run 50268041048](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/50268041048) passed 624 tests on Python 3.9.25 and 3.15.2 in 44.095 s and 45.149 s respectively. |

The archive contains 32 mapped components and the development and disabled
public entry points. Mapped bytes matched the source commit. The existing
package validator, Python syntax checks, shell syntax checks and LF checks
passed in Linux. The focused recovery fixture covers the installed v70 to v72
transition. A retained v71 must still pass the existing bridge validation.
No retained recovery or device reference is overwritten.

## Scope and limits

Option 12 uses the [standalone service](option12-standalone.md) and existing
camera source. The Fluidd and Mainsail owned bridges expose their existing
timelapse panels and handle the supported settings, events, previews and
exports. They preserve native responses for other operations. The bridge
handles either order of the initial server information and configuration
responses. The prior v71 native-loader design remains blocked and unchanged
as historical evidence.

The core update alone does not replace the installed frontend bridges. A
separately authorized acceptance must update Options 03 and 04 through their
normal menus, then install and enable Option 12 with Camera Support active.
The [procedure](option12-standalone.md#separately-authorized-physical-acceptance)
describes the gates, risks and rollback. No native configuration changes or
native service restarts are required by the standalone design.

Offline tests exercise the bridge with a simulated frontend and the service
with private synthetic files. They do not establish live panel operation,
native authorization compatibility, target FFmpeg/H.264 support, actual
capture, resource consumption or physical performance. The 15 s feature, 30 s
core and 1 s menu limits remain unmeasured on this candidate.
No printer was contacted or deployed to. The installed v70 baseline remains
unchanged. HFR remains 0/3.

Option 13 remains locked because the documented on-printer HelixScreen path
conflicts with native screen and AI behavior. The remaining locked options
retain the specific safety, dependency or privacy gaps in the
[value review](remaining-options-value-review.md). No additional option was
retired.
