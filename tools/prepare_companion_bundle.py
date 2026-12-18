#!/usr/bin/env python3
"""Prepare an offline review bundle from pinned upstream inputs and a wheel lock.

Requires the development machine's packaging module. Never executes input code.
"""

import argparse
import email
import hashlib
import importlib.util
import io
import json
import os
import re
import tarfile
import zipfile

spec = importlib.util.spec_from_file_location("companions", os.path.join(
    os.path.dirname(__file__), "..", "scripts", "stock-first-companions.py"))
companions = importlib.util.module_from_spec(spec)
spec.loader.exec_module(companions)


def target_elf(data):
    if not data.startswith(b"\x7fELF"):
        return
    if len(data) < 20 or data[4:6] != b"\x01\x01" or int.from_bytes(data[18:20], "little") != 40:
        raise ValueError("A native binary is not little-endian 32-bit ARM.")
    versions = [tuple(map(int, x.split(b"."))) for x in re.findall(rb"GLIBC_(\d+\.\d+)", data)]
    if b"GLIBC_PRIVATE" in data or any(v > (2, 29) for v in versions):
        raise ValueError("A native binary requires a newer or private glibc interface.")


def archive_members(path):
    with tarfile.open(path, "r:gz") as archive:
        members = archive.getmembers()
        if len(members) > 50000 or sum(m.size for m in members) > 512 * 1024 * 1024:
            raise ValueError("Archive exceeds the review limit.")
        for member in members:
            name = member.name.removeprefix("./") if hasattr(str, "removeprefix") else (
                member.name[2:] if member.name.startswith("./") else member.name)
            if name in ("", "."):
                continue
            if name.startswith("/") or "\\" in name or ".." in name.split("/"):
                raise ValueError("Archive has an unsafe path.")
            if not (member.isfile() or member.isdir() or member.issym() or member.islnk()):
                raise ValueError("Archive has an unsupported entry.")
            if member.issym() or member.islnk():
                import posixpath
                target = posixpath.normpath(posixpath.join(posixpath.dirname(name), member.linkname)
                    if member.issym() else member.linkname)
                if target.startswith(("/", "../")) or target == "..":
                    raise ValueError("Archive has an escaping link.")
        return len(members)


def review_wheels(directory, lock, requirements):
    from packaging.markers import default_environment
    from packaging.requirements import Requirement
    from packaging.tags import compatible_tags, cpython_tags
    from packaging.utils import canonicalize_name, parse_wheel_filename
    from packaging.version import Version

    platforms = ["manylinux_2_{}_armv7l".format(n) for n in range(29, 16, -1)]
    platforms += ["manylinux2014_armv7l", "linux_armv7l"]
    tags = set(cpython_tags((3, 11), abis=["cp311", "abi3", "none"], platforms=platforms))
    tags.update(compatible_tags((3, 11), interpreter="cp311", platforms=platforms))
    environment = default_environment()
    environment.update({"python_version": "3.11", "python_full_version": "3.11.18",
        "implementation_name": "cpython", "platform_python_implementation": "CPython",
        "sys_platform": "linux", "os_name": "posix", "platform_system": "Linux",
        "platform_machine": "armv7l", "extra": ""})
    found = {}
    if not isinstance(lock, dict) or not lock or len(lock) > 300:
        raise ValueError("A complete wheel filename-to-SHA-256 lock is required.")
    for filename, digest in sorted(lock.items()):
        if os.path.basename(filename) != filename or not filename.endswith(".whl"):
            raise ValueError("Invalid wheel filename.")
        name, version, _build, wheel_tags = parse_wheel_filename(filename)
        if not tags.intersection(wheel_tags) or name in found:
            raise ValueError("Wheel is incompatible or duplicated: " + filename)
        path = os.path.join(directory, filename)
        companions.verify_input(path, digest)
        with zipfile.ZipFile(path) as wheel:
            members = wheel.infolist()
            if sum(m.file_size for m in members) > 256 * 1024 * 1024:
                raise ValueError("Wheel exceeds the review limit.")
            metadata = [m for m in members if m.filename.endswith(".dist-info/METADATA")]
            if len(metadata) != 1:
                raise ValueError("Wheel metadata is missing or ambiguous.")
            for member in members:
                if member.filename.startswith("/") or ".." in member.filename.split("/"):
                    raise ValueError("Wheel has an unsafe path.")
                if member.filename.endswith(".so"):
                    target_elf(wheel.read(member))
            parsed = email.message_from_bytes(wheel.read(metadata[0]))
            if canonicalize_name(parsed["Name"]) != name or Version(parsed["Version"]) != version:
                raise ValueError("Wheel metadata differs from its filename.")
            found[name] = (version, parsed.get_all("Requires-Dist", []))
    pending = [Requirement(r) for r in requirements if r and not r.startswith("#")]
    visited = set()
    while pending:
        req = pending.pop()
        if req.marker and not req.marker.evaluate(environment):
            continue
        name = canonicalize_name(req.name)
        if req.url or name not in found or found[name][0] not in req.specifier:
            raise ValueError("Missing or incompatible dependency: " + name)
        key = (name, tuple(sorted(req.extras)))
        if key in visited:
            continue
        visited.add(key)
        for dependency in found[name][1]:
            child = Requirement(dependency)
            if child.marker:
                contexts = [""] + list(req.extras)
                if not any(child.marker.evaluate(dict(environment, extra=extra)) for extra in contexts):
                    continue
                child.marker = None
            pending.append(child)
    return len(found)


def prepare(feature, runtime, source, wheel_dir, lock_path, output):
    if feature not in companions.SPECS:
        raise ValueError("Unknown companion.")
    definition = companions.SPECS[feature]
    companions.verify_input(runtime, companions.RUNTIME_SHA256)
    companions.verify_input(source, definition["source_sha256"])
    archive_members(runtime)
    archive_members(source)
    with tarfile.open(source, "r:gz") as archive:
        suffix = ("/scripts/mobileraker-requirements.txt" if feature == "mobileraker"
                  else "/requirements.txt")
        candidates = [m for m in archive if m.isfile() and m.name.endswith(suffix)
                      and m.name.count("/") == suffix.count("/")]
        if len(candidates) != 1:
            raise ValueError("Upstream dependency list is ambiguous.")
        requirements = [line.strip() for line in archive.extractfile(candidates[0]).read().decode().splitlines()]
    with open(lock_path, encoding="utf-8") as stream:
        lock = json.load(stream)
    count = review_wheels(wheel_dir, lock, requirements)
    manifest = {"schema": 1, "feature": feature, "source": definition["revision"],
                "source_sha256": definition["source_sha256"],
                "runtime_sha256": companions.RUNTIME_SHA256, "wheels": lock,
                "reviewed_wheel_count": count, "target_execution": "pending"}
    with open(output, "xb") as file, zipfile.ZipFile(file, "w", zipfile.ZIP_STORED) as archive:
        def add(name, data):
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.external_attr = 0o600 << 16
            archive.writestr(info, data)
        add("manifest.json", json.dumps(manifest, sort_keys=True).encode())
        for name, path in (("runtime.tar.gz", runtime), ("source.tar.gz", source)):
            with open(path, "rb") as stream:
                add(name, stream.read())
        for name in sorted(lock):
            with open(os.path.join(wheel_dir, name), "rb") as stream:
                add("wheels/" + name, stream.read())
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("feature", choices=sorted(companions.SPECS))
    for name in ("runtime", "source", "wheel_dir", "lock_path", "output"):
        parser.add_argument(name)
    args = parser.parse_args()
    prepare(args.feature, args.runtime, args.source, args.wheel_dir, args.lock_path, args.output)
