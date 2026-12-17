# Verification efficiency — offline v68 candidate

## Result

The shared descriptor walker now calculates each open-file identity once per
observation, uses direct stat fields where available, and sizes hash reads to
the file size within 4 KiB–1 MiB. It still reads through EOF and checks the
descriptor again afterward. Missing stat fields retain the previous fallback
behavior. Live directory, mount, ownership, configuration and reference checks
remain in place. Structured timing fields are unchanged.

The existing Python checker remains authoritative. Its hashing and filesystem
operations already use native implementations. A compiled Linux inventory
prototype was evaluated as a benchmark fixture only. It did not consistently
beat the optimized Python path, and an ARMv7 toolchain and target crypto
library compatibility were unavailable. No native binary or new dependency is
included in the candidate.

## Offline measurements

Ubuntu WSL, x86-64, Python 3.14.4, warm temporary filesystem. Seven runs per
implementation, alternating order. Each fixture includes directories, 20
symlinks, code and configuration files. The first pass hashes live files and
the second uses the existing transaction-bound evidence. The table shows
median seconds for first / second pass. These are fixture measurements.

| Fixture | v67 Python | Current Python | Native prototype + v67 second pass |
|---|---:|---:|---:|
| 865 mixed files | 0.037625 / 0.009752 | 0.031824 / 0.007059 | 0.032670 / 0.009362 |
| 1,800 mixed files | 0.081069 / 0.017449 | 0.064400 / 0.012947 | 0.065036 / 0.018320 |
| 320 larger files | 0.075591 / 0.005228 | 0.074005 / 0.003928 | 0.074448 / 0.005240 |

The sums of the phase medians improved by 17.9%, 21.5% and 3.6% respectively.
The benchmark checks identical inventory entries, eligible identity evidence
and reuse counts. The prototype returns the same fixture evidence before the
existing Python second pass. Its subprocess, output transfer and parsing are
included. It has not been validated for every production filesystem case.

For the 1,800-file fixture, separate forked Linux processes reported peak
Python RSS of 22,568 KiB for v67 and 22,548 KiB for the current checker.
The prototype route reported 23,892 KiB for Python and a 19,724 KiB child
high-water mark, including subprocess launch. These peaks are not additive
and do not establish target memory use. The prototype also links OpenSSL 3
and uses a 1 MiB buffer. Its ARM ABI, library availability, packaging and
independent recovery remain unverified.

Reproduce on Linux with
`python3 -B tests/bench_stock_verification.py --native-prototype --runs 7`.
The optional prototype needs `cc` and the OpenSSL 3 runtime library. Omit
`--native-prototype` for the Python-only comparison. The script creates its
own temporary fixtures and takes no printer paths.

## Scope and limits

The v67 physical update took 96.199 s through the ready menu, with 37.893 s
in the two scoped stock checks and 1.310 s standalone startup. The old logs
did not retain the stock subphase split. The improvement in the synthetic
walker cannot be applied to those target totals as a measured result.
Filesystem latency, hashing and other checker phases remain unattributed.

Core 0.3.65-dev / recovery v68 is an offline candidate. Its recovery version
advances because the checker is a retained recovery component. Synthetic
v67-to-v68 migration and rollback checks preserve the previous bundle.
No printer contact, physical scan, installation or feature cycle occurred.
The 30 s update and 1 s startup limits remain unverified for this candidate.
Option 06 remains on hold.

## Candidate identity

- Source: `860662e17a7a22d423fb5c2da501fd26405d3579`
- Archive: `core-0.3.65-dev-860662e17a7a22d423fb5c2da501fd26405d3579.zip`
- Size: 221,084 bytes
- SHA-256: `abd2e1782c3c34b05b76ed4e9aa300596161c1347f3e058faaaa76e2cae56718`
- Component digest: `2245c574ad0258709f3ddefbce9fbe69ea49b1d4c0812714dbf186bc40d513ca`

The archive contains the 26 mapped components. Its unchanged components retain
the verified v67 archive bytes, including historical line endings where Git
normalizes them. Only the bootstrap and checker changed. Offline archive
integrity, source syntax and v67/v68 recovery metadata passed. No package was
transferred to the printer.
