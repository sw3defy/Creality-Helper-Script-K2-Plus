# v67 performance evidence and remaining bottlenecks

## Evidence boundary

The [v67 physical acceptance](v67-physical-acceptance.md) is the only target
measurement used here. No printer connection, installation or physical scan
was performed for this review. The installed baseline remains Core
0.3.64-dev / recovery v67. The logging change is source-only and no deployment
package was prepared. A future package containing changed recovery support
must use a new recovery version and the existing retained-version guards.

| Target measurement | v66 | v67 | Interpretation |
|---|---:|---:|---|
| Complete update through ready menu, excluding transfer | 123.907 s | 96.199 s | 27.708 s faster, still over 30 s |
| Internal update | 97.103 s | 72.107 s | 24.996 s faster |
| Scoped stock before publication | 20.649 s | 19.946 s | 0.703 s faster |
| Scoped stock after publication | 28.852 s | 17.947 s | 10.905 s faster |
| Recovery consistency | 4.543 s | 6.258 s | 1.715 s slower |
| Syntax validation | 4.507 s | 4.251 s | 0.256 s faster |
| Concurrent firmware identity | 4.988 s | 5.661 s | Overlaps other preparation |
| Standalone target launch through prompt | 1.101 s | 1.310 s | 0.209 s slower, both over 1 s |

The v67 stock passes total 37.893 s. The post-publication stock and service
branch took 17.951 s together. The former 8.754 s duplicate service check is
absent. Nested and concurrent timings are not additive. The 0.711 s external
transfer is reported separately.

## Stock verification

The two retained checker-output records were truncated at 1,000 characters
before their timing lines. Their individual traversal, hashing and parsing
costs cannot be reconstructed. No scan was repeated. Source review confirms
that the first scoped pass starts without transaction evidence and still
inventories live native roots, checks the Fluidd presentation and configuration
scope, reads the ROM reference and verifies the approved inventory. The second
pass can reuse hashes only for eligible files with unchanged verified open-file
and mount identities. Mutable configuration and other protected resources
remain live-checked. These mechanisms reduce repeated work but do not prove
which subphase dominates on the target.

The source change records the eight fixed phase names and bounded numeric
seconds as structured private diagnostic fields. Partial checks are marked
incomplete; stdout remains subject to its existing redaction and truncation.
The field records phase coverage, and the separate return code records success
or failure. A synthetic logger test verifies that timings survive truncation.
No integrity decision uses the diagnostic fields.

## Recovery and startup

The v66 and v67 recovery validators have the same function AST and each
checks 17 support paths. The v67 bootstrap is 2,487 bytes and 244 AST nodes
larger. In nine alternating warm Linux fixture runs, median validation was
0.052220 s for v66 and 0.051060 s for v67. These include parsing, compilation,
literal inspection and fixture file checks. This is not a printer timing.
The v67 firmware-identity worker starts before recovery and syntax validation;
v66 started it after recovery validation. Contention could contribute to the
physical regression, but the trace does not establish that cause.

The v67 internal menu timer reported 0.647 s, leaving 0.663 s outside that
timer within the 1.310 s standalone measurement. This remainder includes
shell and interpreter launch, work before the timer, scheduling and controller
prompt detection. It cannot all be attributed to Python startup. The v67
launcher already uses `-S -B`, renders the prompt before background observations,
and defers the transaction engine. Synthetic Linux shell-to-prompt medians were
0.025853 s for v66 and 0.020843 s for v67. They do not explain the target
regression or establish the one-second target limit.

## Preflight and update path

The acceptance controller independently checked the installed component digest,
reference manifest/history and retained recovery before invoking the updater.
The updater then validates the incoming package, verifies installed ownership,
checks retained recovery compatibility and performs live stock checks around
publication. The controller's read-only activity gate and the updater's live
preflight are separate safety boundaries. The recorded read-only preflight was
13.835 s. The updater does not repeat a comprehensive stock scan in automatic
preflight. Its repeated component metadata checks bind content verification to
the incoming tree, and post-publication identity checks protect the published
tree. They must not be removed on the assumption that an earlier result is
still current.

The incoming recovery check parses and compiles the bootstrap, inspects package
metadata and checks support paths; remaining source syntax is checked separately.
Component hashes are already passed into recovery validation rather than
recomputed there. Reference parsing and file hashes can be reused only under
the existing transaction identity checks. Staging and the atomic exchange
were small in the retained trace. No additional overlap or guard removal is
justified by the available evidence.

## Next decision

Keep v67 installed. The confirmed work here corrects loss of diagnostic
evidence. The next separately authorized necessary update can capture complete
phase data; do not perform an update merely to profile. Use that evidence to
choose a targeted improvement to the dominant live stock phase. Target startup
launch overhead and recovery contention remain unverified. No v68 candidate,
new timeout or physical performance pass is claimed. Option 06 remains on hold.
