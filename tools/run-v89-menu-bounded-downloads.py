#!/usr/bin/env python3
"""Run the verified v89 menu with bounded HTTP reads during a migration.

This temporary launcher changes no installed files or updater checks. It is
for a separately authorized v89 migration after the usual live safety gates.
Run with Python 3 -B on the printer, then select Option 27 normally.
"""

import hashlib
import http.client
import os
import runpy
import stat
import sys


ROOT = "/mnt/UDISK/stock-first-helper"
PINS = {
    "bin/stock-first-bootstrap.py": "12def164ef3f6116bdfa10f3e3edeb1d1a39248ba67c965d48311440dd684d7f",
    "scripts/stock-first-menu.py": "5c61b00126439f35e18c5261cce829305f898a611762089e73b8ffa823b721e3",
    "scripts/stock-first-modular.py": "ad42f395817e599e04a378df811c8b19a5d12f2349f85927db3401e2965fd57a",
    "scripts/stock-first-ui.py": "390030a35a68f6082dc11adeb7d7d872a40d3affb99548097100e165da36906c",
}
CHUNK = 64 * 1024
_original_read = http.client.HTTPResponse.read


def bounded_read(response, amt=None):
    """Preserve the caller's limit without allocating it for a small response."""
    if amt is None or amt <= CHUNK:
        return _original_read(response, amt)
    result = bytearray()
    while len(result) < amt:
        block = _original_read(response, min(CHUNK, amt - len(result)))
        if not block:
            break
        result.extend(block)
    return bytes(result)


def verify_menu():
    for relative, expected in PINS.items():
        path = os.path.join(ROOT, relative)
        if os.path.realpath(path) != path:
            raise RuntimeError("Unexpected link in the v89 menu path.")
        directory = os.path.dirname(path)
        while directory != "/mnt/UDISK":
            info = os.lstat(directory)
            if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or
                    info.st_gid != 0 or info.st_mode & 0o022):
                raise RuntimeError("Unsafe v89 menu directory.")
            directory = os.path.dirname(directory)
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
        try:
            before = os.fstat(fd)
            if (not stat.S_ISREG(before.st_mode) or before.st_uid != 0 or
                    before.st_gid != 0 or before.st_nlink != 1 or
                    stat.S_IMODE(before.st_mode) != 0o700 or before.st_size > 4194304):
                raise RuntimeError("Unsafe v89 menu component.")
            digest = hashlib.sha256()
            while True:
                block = os.read(fd, CHUNK)
                if not block:
                    break
                digest.update(block)
            after = os.fstat(fd)
            current = os.lstat(path)
            identity = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
            if (identity(before) != identity(after) or identity(before) != identity(current)
                    or digest.hexdigest() != expected):
                raise RuntimeError("The installed menu differs from the verified v89 release.")
        finally:
            os.close(fd)


def main():
    if os.geteuid() != 0:
        raise RuntimeError("Run the guarded menu as root.")
    verify_menu()
    # All URL, digest, ownership, native and transaction checks remain in the
    # installed updater. Only large HTTP read requests are split into chunks.
    http.client.HTTPResponse.read = bounded_read
    path = os.path.join(ROOT, "bin", "stock-first-bootstrap.py")
    sys.argv = [path, "--menu"]
    sys.dont_write_bytecode = True
    runpy.run_path(path, run_name="__main__")


if __name__ == "__main__":
    main()
