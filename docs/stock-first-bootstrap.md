# Stock First development bootstrap

The public `helper.sh` remains a withdrawal stub. Physical development testing
uses the separate repository entry point `development-install.sh`. It requires
root and targets `/mnt/UDISK/stock-first-helper`; it does not install services,
edit Creality files, or change configuration outside that directory.
After the first install, the persistent entry point is
`/mnt/UDISK/stock-first-helper/bin/stock-first-start.sh`; it repeats registry
and integrity validation before opening the menu.

## First installation

The bootstrap copies the checker, baseline generator, menu and bootstrap into a
private staging directory on UDISK. It identifies firmware and creates a
mode-0700 candidate directory with mode-0600 files. The console review shows
only firmware identity summary, file counts, calibration field names and
approval digests. Candidate and any native backup contents must be reviewed
locally at the printed private path; the bootstrap does not print file contents
or hardware-address values. Approval requires the exact candidate, identity,
configuration and backup digests. The generated reference bundle must pass the
V3.1 checker and fresh state comparison before the complete installation tree
is published atomically without replacing an existing destination.

## Later startup and registry

Subsequent runs validate the approved ownership registry, verify each exact
owned file path, hash, owner and permission mode, then run one V3.1 integrity
check against the existing approved baseline. The baseline is not regenerated
or overwritten. Registry updates require an exact canonical registry digest,
validate every entry against the live file independently, and replace the
registry atomically. Registry paths are relative, normalized paths inside the
dedicated install tree; files outside that tree cannot be registered.

The initial `stock-first-core` registry entry covers the bootstrap, menu,
checker, generator, private candidate records and approved reference files.
Only files are entries because their ownership hashes identify exact contents;
all application directories are separately enforced as root-owned mode 0700.

All numbered mutating features remain disabled. The menu preserves legacy
options 1–29 and exposes read-only log, registry, configuration-audit and
firmware-summary diagnostics only. Common pre-operation and post-operation
integrity guards are implemented for future validated mutations. A guard
failure blocks the operation and never attempts stock restoration.

## Validation and platform limits

Synthetic fixture tests cover first installation, approved-baseline reuse,
failed approval, checker rejection, registry tampering and authorization,
path escapes, interrupted installation and registry transactions, integrity
guard failures, and menu/public-installer boundaries. The full offline suite
includes the previous baseline regression tests. No physical-printer test has
been performed. Publication depends on Linux `renameat2(RENAME_NOREPLACE)`;
bootstrap fails closed if the target platform lacks it. Execution time is
reported separately for bootstrap and the integrity checker.
