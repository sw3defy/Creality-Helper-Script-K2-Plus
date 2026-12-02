# Stock First Moonraker candidate

This is an offline development candidate based on upstream Moonraker v0.11.0,
commit `985c1d0bbeb90bc057d34a232c9dc3b05e0c6c8d` (GPL-3.0-only). The pristine
upstream source is retained in `moonraker-v0.11.0-upstream.tar.gz`; its SHA-256
is recorded beside the archive. `patches/` is the complete downstream patch
series. The builder verifies the source digest and applies patches into a new
output directory without changing the source archive or another installation.
With `--archive-output`, it also creates a deterministic, standalone candidate
source archive and a SHA-256 sidecar.

The initial patch restores the native Creality print-start readiness default.
It does not establish full Creality compatibility. In particular, Creality
Print discovery, Cloud/touchscreen/device-manager integration, exact native
file-watcher semantics, and Python 3.9 target compatibility remain unresolved.
Upstream v0.11.0 declares Python `>=3.10`; the recorded native runtime is
Python 3.9. TEST 01.03B ran an independent ARMv7 Python interpreter on the
printer and parsed the pinned candidate sources without starting the service.
See the [target readiness report](../docs/moonraker-target-readiness-0103b.md)
for the diagnostic and the remaining deployment gates.

This package is an independent Moonraker program, not Helper Script code. It
contains no Creality source, firmware, configuration, macros, credentials, or
printer identifiers. Consult `docs/moonraker-candidate.md` for the modification
register, operations/dependency manifest, test results, risk review, and future
acceptance plan.

## Rebuild

On Linux with Python 3.10 or later, Git, and GNU tar available:

```sh
python3 build_candidate.py \
  --output /absolute/path/to/new-candidate \
  --archive-output /absolute/path/to/new-candidate.tar.gz
```

The destination must not already exist. The script only creates the requested
candidate output directory and copies `config/offline-synthetic.conf` into it.
That profile binds only to loopback, uses a nonexistent synthetic Klippy socket,
keeps machine provider `none`, omits update-manager configuration, and places
state under `/tmp/stock-first-moonraker-candidate/`. Host-mutating endpoints
are gated by a separate default-off candidate option, and config-root writes
are disabled. It does not install dependencies, configure a service, start
Moonraker, access a printer, or alter any other path.

Use the upstream `LICENSE` and `SECURITY.md` included in the candidate source.
Keep the GPL notice and this downstream patch when redistributing the modified
candidate. This project has not obtained rights to redistribute proprietary
Creality source; none is included.
