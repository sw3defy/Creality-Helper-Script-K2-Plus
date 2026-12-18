# Core 0.3.74-dev / recovery v77 — selective restore review

This is an offline candidate. Core 0.3.73-dev / recovery v76 remains installed.
No deployment or native configuration change is authorized by this record.

Option 20 prepares a private review from an existing Option 19 backup. Select
up to 16 existing files. The review contains the verified requested bytes,
the current bytes, metadata and hashes. The original backup and live files
remain unchanged. The review is published without overwriting an existing
file, with root-only permissions. Unsafe paths, links, altered archives,
unsupported members, changed current files and oversized selections fail closed.
An interrupted write can leave a private partial file for review.

This is preparation only. There is no native apply command or automatic restore.
A future application needs a specific safe target, reviewed diff, verified
transaction and rollback, and explicit owner approval. Protected motion,
calibration, CFS and safety configuration must remain untouched. Revert to
Stock and Complete Uninstall preserve user backup and review archives.

## Validation

Six focused Linux tests passed in 0.010 s. Three affected recovery migration
and rollback tests plus one Timelapse boundary test passed on a secure Linux
fixture. The first attempt from a Windows mount failed the expected source
permission guard; the isolated Linux fixture passed. The archive was checked
for component identity, recovery metadata, source LF and shell/Python syntax.

[CI 50311042389](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/actions/runs/50311042389)
passed 649 tests on both supported Python versions. No physical Option 20
operation or additional printer update was performed.

## Exact candidate

| Item | Value |
|---|---|
| Source | 54d1e7f0751a2fd1c1b3fbcd93691c28a03deb48 |
| Archive | candidate-packages/core-0.3.74-dev-54d1e7f0751a2fd1c1b3fbcd93691c28a03deb48.zip |
| Size | 284425 bytes |
| SHA-256 | eb60137183bc1a7179a88ec43a9b554770c72662cd80729702aa307ba4503561 |
| Component digest | 17e25ea9c52e2f405653bafc42bdb1cf2fca42b17aa0109a0e52ae1c09d866a0 |

The v76-to-v77 migration passed in the existing synthetic recovery tests.
Target timing and physical acceptance remain unmeasured.
