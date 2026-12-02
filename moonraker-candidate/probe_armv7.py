#!/usr/bin/env python3
"""Verify and run the pinned ARMv7 interpreter without starting Moonraker."""

import argparse
import hashlib
import os
import pathlib
import posixpath
import shutil
import stat
import subprocess
import tarfile


RUNTIME_SHA256 = "e73a52cfa215fff9bd5ea03cbce445887288b901d7d0e15b8a9a176a4eb67cf9"
CANDIDATE_SHA256 = "6fc8123c5da4a0c47857b837d5a4efb6f06e2272f3f1198cce834f1635387dfd"
ROOT = "python"


def verify_digest(path, expected):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != expected:
        raise ValueError(f"Digest mismatch: {path.name}")


def extract_runtime(archive, destination, probe_only=False):
    """Write regular entries first and publish only internal file aliases."""
    with tarfile.open(archive, "r:gz") as source:
        members = {}
        for member in source.getmembers():
            path = pathlib.PurePosixPath(member.name)
            if (not path.parts or path.parts[0] != ROOT or ".." in path.parts or
                    str(path) != member.name or path in members):
                raise ValueError("Unsafe or duplicate runtime archive path")
            if not (member.isfile() or member.isdir() or member.issym()):
                raise ValueError("Unsupported runtime archive entry")
            members[path] = member

        for path, member in members.items():
            for parent in path.parents:
                if parent in members and not members[parent].isdir():
                    raise ValueError("Runtime entry has a non-directory parent")
            if member.issym():
                target = posixpath.normpath(posixpath.join(str(path.parent), member.linkname))
                if not target.startswith(ROOT + "/"):
                    raise ValueError("Runtime symlink escapes the package")

        if probe_only:
            members = {path: member for path, member in members.items()
                       if str(path) == "python/bin/python3.11" or
                       str(path).startswith("python/lib/libpython3.11.") or
                       (path.parts[:3] == ("python", "lib", "python3.11") and
                        path.parts[3:4] not in (("site-packages",), ("test",),
                                                ("ensurepip",), ("idlelib",)))}

        for path, member in members.items():
            output = destination.joinpath(*path.parts)
            if member.issym():
                continue
            if member.isdir():
                output.mkdir(mode=0o700, parents=True, exist_ok=True)
            else:
                output.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                with source.extractfile(member) as payload, output.open("xb") as stream:
                    shutil.copyfileobj(payload, stream)
                output.chmod(0o700 if member.mode & stat.S_IXUSR else 0o600)
        for path, member in members.items():
            if member.issym():
                output = destination.joinpath(*path.parts)
                output.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                output.symlink_to(member.linkname)


SELF_TEST = r"""
import os
import sys

def forbid_external_io(event, args):
    if (event.startswith("socket.") or event.startswith("subprocess.") or
            event in ("os.exec", "os.posix_spawn", "os.system")):
        raise RuntimeError("The diagnostic must not use sockets or launch processes")
    if event == "open" and isinstance(args[2], int):
        if args[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND):
            raise RuntimeError("The diagnostic must not write files")

sys.addaudithook(forbid_external_io)
import ctypes
import hashlib
import platform
import sqlite3
import ssl
import tarfile
import zlib

assert sys.version_info[:3] == (3, 11, 18)
assert platform.machine() == "armv7l"
with sqlite3.connect(":memory:") as db:
    db.execute("CREATE TABLE example (value TEXT)")
    db.execute("INSERT INTO example VALUES ('Stock First')")
    assert db.execute("SELECT value FROM example").fetchone() == ("Stock First",)
assert zlib.decompress(zlib.compress(b"isolated")) == b"isolated"
ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
assert ctypes.sizeof(ctypes.c_void_p) == 4
count = 0
with tarfile.open(sys.argv[1], "r:gz") as archive:
    for member in archive:
        if member.isfile() and member.name.endswith(".py"):
            compile(archive.extractfile(member).read(), member.name, "exec")
            count += 1
assert count > 0
print("ARMv7", platform.machine(), sys.version.split()[0], ssl.OPENSSL_VERSION,
      "SQLite", sqlite3.sqlite_version, "zlib", zlib.ZLIB_RUNTIME_VERSION,
      "candidate_python_files_parsed", count)
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runtime", type=pathlib.Path)
    parser.add_argument("candidate", type=pathlib.Path)
    parser.add_argument("output", type=pathlib.Path)
    args = parser.parse_args()
    verify_digest(args.runtime, RUNTIME_SHA256)
    verify_digest(args.candidate, CANDIDATE_SHA256)
    output = args.output.absolute()
    if output.parent.resolve(strict=True) != output.parent:
        raise ValueError("Probe output parent must be an existing path without symlinks")
    output.mkdir(mode=0o700)
    ok = False
    try:
        print("Preparing the isolated interpreter and standard library...", flush=True)
        extract_runtime(args.runtime, output, probe_only=True)
        executable = output / ROOT / "bin/python3.11"
        if not executable.is_file() or executable.is_symlink():
            raise ValueError("Runtime entry point is not a regular file")
        print("Running the ARMv7 interpreter checks without starting Moonraker...", flush=True)
        subprocess.run(
            [str(executable), "-I", "-S", "-B", "-c", SELF_TEST, str(args.candidate.resolve())],
            cwd=output, env={"HOME": str(output), "PATH": "/usr/bin:/bin", "LC_ALL": "C"},
            check=True, timeout=30,
        )
        ok = True
    finally:
        if not ok:
            shutil.rmtree(output)


if __name__ == "__main__":
    main()
