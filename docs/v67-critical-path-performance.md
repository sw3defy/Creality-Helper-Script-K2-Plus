# v67 critical-path performance correction

## Subsequent physical result — 17 December 2026

Core 0.3.64-dev / recovery v67 is now installed. Functional checks passed,
but the 96.199 s complete update and 1.310 s standalone startup failed their
limits. See [the physical acceptance report](v67-physical-acceptance.md).
The offline measurements and planning allocations below remain historical.

## Scope and evidence

Core 0.3.64-dev / recovery v67 is an offline candidate. The installed v66 baseline
is unchanged. No printer connection, transfer, installation, service operation or
hardware command was performed. Physical timing and compatibility remain
unverified for v67.

The retained v66 trace measured 20.649 s before publication and 28.852 s after
publication for scoped live stock checks. The 8.754 s registered-service check
ran twice, once in parallel with the post-check and again afterward. The internal
update took 97.103 s, SSH launch through the ready menu took 101.875 s, and the
complete local preparation and preflight envelope took 123.907 s excluding
0.706 s transfer. Standalone startup took 1.101 s. The trace did not split the
stock checks into filesystem, parsing and hashing phases. No exact attribution
of those 49.501 s is available.

## Implementation

- An unchanged service is verified once alongside the post-check. The registry
  and mount are checked again before accepting that result. Changed services
  retain their stop/start and readiness paths.
- The scoped checker walks live directories and verifies open file identities.
  Directory type hints avoid redundant regular-file stats. ROM-identical native
  code and static web assets may reuse hashes only inside the same update with
  unchanged descriptor and mount identities. Mutable configuration, databases,
  nginx and startup files are still hashed live. Changed files are rehashed.
- Read-only ROM nginx reference data is reused only while its verified mount
  identity remains unchanged. The live active tree is still scanned. Fluidd
  presentation trees retain complete membership, metadata and digest checks,
  with unchanged open-file hashes reusable only after a matched first pass.
- Approved baseline and inventory bytes are read and hashed once per check.
  The reference manifest is read and hashed each time, while canonical JSON
  validation is reused only for the same verified file identity and bytes in
  this transaction. Comprehensive audits and recovery retain their full checks.
- Feature relocation compares the complete live file metadata identity before
  and after the same-filesystem rename, following ownership hashing. A full
  content rehash remains the fallback and is used in recovery. The journal and
  atomic exchange are unchanged.
- Incoming syntax and recovery validation overlap the independent live firmware
  identity check. Preflight sizes only mapped components. The presentation
  launcher defers Python site initialization until an operation is selected and
  avoids importing the file-copy module for terminal width. Full menu content
  and operation guards remain available.

## Critical-path budget

The mandatory 30 s boundary includes local preparation, validation, staging,
publication, service checks, cleanup and return to the ready menu. Transfer is
reported separately. The following is a planning allocation, not measured v67
performance. Concurrent work is charged to its longest path.

| Stage | v66 evidence | v67 planning allocation |
|---|---:|---:|
| Incoming identity, recovery and syntax, native preflight | recovery 4.543 s, syntax 4.507 s, concurrent identity 4.988 s, automatic preflight 0.994 s | 7 s |
| Ownership, reference and transaction preparation | ownership 4.220 s, standalone reference identity 4.788 s | 3 s |
| Live stock checks before and after publication | 20.649 s + 28.852 s | 10 s |
| Staging, relocation, publication and durability | relocation 2.978 s, relocated validation 1.103 s, exchange 0.006 s | 4 s |
| Service verification | 8.754 s duplicate after an overlapping check | 2 s additional |
| History, cleanup, launch and ready menu | history 1.130 s, cleanup 0.328 s | 4 s |
| Total | 123.907 s complete, excluding transfer | 30 s |

The allocations state what would have to be achieved. They are not predictions.
The existing trace cannot establish a 10 s stock budget or 3 s preparation
budget. The duplicate 8.754 s branch is removed for unchanged services. The
standalone reference validation can reuse the pre-check result when Fluidd is
present. The additional preparation overlap can save at most about 0.481 s on
the recorded v66 timings, since syntax already overlapped firmware detection.
Actual storage, CPU and runtime effects remain unknown. The new private timing
trace records the stock subphases for any separately authorized deployment.

A versioned immutable core deployment could reduce staging and rollback work,
which was already small beside the live scans. It would leave the two required
live stock checks and add a new boot/recovery migration, so it is not justified
by the current evidence. If the stock allocation remains unattainable, use the
new per-phase trace to determine whether filesystem latency or validation CPU
dominates before considering a narrowly scoped native verifier. Do not remove
live checks or treat historical results as proof of current integrity.

## Offline measurements

An isolated Linux fixture with 1,024 small files measured the v66 descriptor
inventory at 0.0153 s and 0.0089 s for its first and second passes, and v67 at
0.0140 s and 0.0073 s. Both reused 1,024 unchanged files on the second pass.
A separate 1.60 MB synthetic manifest took 0.0139 s for repeated validation
without reuse and 0.0012 s with live-byte-checked reuse. The synthetic feature
tree digest took 0.0182 s and its metadata identity took 0.0064 s. Interpreter
and UI import medians were 0.0247 s for v66 and 0.0120 s for v67 over 15 launches.
These are workstation measurements with synthetic data. They do not establish
K2 Plus timing or the mandatory 1 s startup limit.

## Candidate and CI

Source commit `959cff35b1ec9a13d5ac5f617a1979add96cc6fa` contains Core
0.3.64-dev / recovery v67. The private archive contains 26 verified components,
is 220562 bytes, and has SHA-256
`c78762be3005fb804aefe72c7c1f62d8ca7bd1c74cf862ee8515e37a010d27d0`.
The component digest is
`0840101280f625e248dc4ab899db036a3c6e1b46d4f79c33436096fb7325bddf`.
Archive contents, syntax and recovery metadata were verified in isolated Linux.
[CI 50033741016](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/50033741016)
passed 555 tests on each supported Python version. Physical acceptance is
pending separate authorization.
