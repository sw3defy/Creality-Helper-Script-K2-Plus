#!/usr/bin/env python3
"""Materialize a reviewed companion bundle offline. No input code is executed.

This development tool creates an isolated tree for inspection and target testing.
It never installs services, changes native files or connects to a printer.
"""

import argparse
import hashlib
import importlib.util
import io
import json
import os
import pathlib
import posixpath
import shutil
import stat
import tarfile
import tempfile
import zipfile

HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("prepare", HERE / "prepare_companion_bundle.py")
prepare = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prepare)
companions = prepare.companions


def clean_name(name):
    if (not name or name.startswith("/") or "\\" in name or "\x00" in name
            or any(part in ("", ".", "..") for part in name.split("/"))):
        raise ValueError("Unsafe bundle path.")
    return name


def unpack_tar(raw, destination, prefix, allow_links=False):
    """Write regular files first; create only verified in-tree relative links last."""
    destination = pathlib.Path(destination)
    links = []
    seen = set()
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as archive:
        members = archive.getmembers()
        if len(members) > 50000 or sum(m.size for m in members) > 512 * 1024 * 1024:
            raise ValueError("Archive exceeds the materialization limit.")
        for member in members:
            name = member.name[2:] if member.name.startswith("./") else member.name
            name = name.rstrip("/")
            if name == prefix:
                continue
            if not name.startswith(prefix + "/"):
                raise ValueError("Unexpected archive root.")
            name = clean_name(name[len(prefix) + 1:])
            if name in seen:
                raise ValueError("Duplicate archive entry.")
            seen.add(name)
            target = destination.joinpath(*name.split("/"))
            if member.isdir():
                target.mkdir(mode=0o700, parents=True, exist_ok=True)
            elif member.isfile():
                target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                with archive.extractfile(member) as src, open(target, "xb") as out:
                    shutil.copyfileobj(src, out, 1024 * 1024)
                target.chmod(0o700 if member.mode & 0o111 else 0o600)
            elif allow_links and member.issym():
                relative = member.linkname
                resolved = posixpath.normpath(posixpath.join(posixpath.dirname(name), relative))
                if (relative.startswith("/") or "\\" in relative or
                        resolved == ".." or resolved.startswith("../")):
                    raise ValueError("Escaping archive link.")
                links.append((target, relative))
            else:
                raise ValueError("Unsupported archive member.")
    link_names = {target.relative_to(destination).as_posix() for target, _ in links}
    if any(any(name.startswith(link + "/") for link in link_names) for name in seen):
        raise ValueError("An archive link is used as a parent directory.")
    for target, relative in links:
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        if os.path.lexists(target):
            raise ValueError("Conflicting archive link.")
        target.symlink_to(relative)
    root = destination.resolve()
    for target, _relative in links:
        try:
            resolved = target.resolve(strict=True)
        except (OSError, RuntimeError):
            raise ValueError("Broken archive link.") from None
        if root not in resolved.parents and resolved != root:
            raise ValueError("Escaping archive link.")


def unpack_wheel(raw, destination):
    destination = pathlib.Path(destination)
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        entries = archive.infolist()
        if len(entries) > 10000 or sum(x.file_size for x in entries) > 256 * 1024 * 1024:
            raise ValueError("Wheel exceeds the materialization limit.")
        for entry in entries:
            name = clean_name(entry.filename.rstrip("/"))
            mode = entry.external_attr >> 16
            if stat.S_ISLNK(mode) or entry.flag_bits & 1:
                raise ValueError("Unsupported wheel member.")
            if entry.is_dir():
                continue
            parts = name.split("/")
            if parts[0].endswith(".data"):
                if len(parts) < 3 or parts[1] not in ("purelib", "platlib", "scripts"):
                    raise ValueError("Unsupported wheel installation scheme.")
                if parts[1] == "scripts":
                    continue
                parts = parts[2:]
            target = destination.joinpath(*parts)
            target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            with open(target, "xb") as out:
                out.write(archive.read(entry))
            target.chmod(0o600)


def materialize(bundle, lock_path, output):
    output = pathlib.Path(output).absolute()
    if output.exists() or output.is_symlink() or output.parent.resolve() != output.parent:
        raise ValueError("Choose a new directory under a real parent.")
    with open(lock_path, encoding="utf-8") as stream:
        lock = json.load(stream)
    with zipfile.ZipFile(bundle) as archive:
        infos = archive.infolist()
        names = {i.filename for i in infos}
        if (len(names) != len(infos) or len(infos) > 303 or
                sum(i.file_size for i in infos) > 768 * 1024 * 1024 or
                any(i.compress_type != zipfile.ZIP_STORED for i in infos)):
            raise ValueError("Unsupported companion bundle.")
        manifest = json.loads(archive.read("manifest.json"))
        feature = manifest.get("feature")
        if feature not in companions.SPECS:
            raise ValueError("Unknown companion bundle.")
        spec = companions.SPECS[feature]
        if (manifest.get("schema") != 1 or manifest.get("source") != spec["revision"]
                or manifest.get("source_sha256") != spec["source_sha256"]
                or manifest.get("runtime_sha256") != companions.RUNTIME_SHA256
                or manifest.get("wheels") != lock or not isinstance(lock, dict)
                or names != {"manifest.json", "runtime.tar.gz", "source.tar.gz"} |
                            {"wheels/" + n for n in lock}):
            raise ValueError("Bundle differs from the reviewed inputs.")
        runtime, source = archive.read("runtime.tar.gz"), archive.read("source.tar.gz")
        if (hashlib.sha256(runtime).hexdigest() != companions.RUNTIME_SHA256 or
                hashlib.sha256(source).hexdigest() != spec["source_sha256"]):
            raise ValueError("Companion source or runtime differs from its pin.")
        with tempfile.TemporaryDirectory(prefix=".companion-stage-", dir=output.parent) as tmp:
            stage = pathlib.Path(tmp) / "tree"
            stage.mkdir(mode=0o700)
            wheel_dir = pathlib.Path(tmp) / "wheels"
            wheel_dir.mkdir(mode=0o700)
            for name, digest in lock.items():
                if pathlib.Path(name).name != name or not name.endswith(".whl"):
                    raise ValueError("Invalid wheel name.")
                data = archive.read("wheels/" + name)
                if hashlib.sha256(data).hexdigest() != digest:
                    raise ValueError("A wheel differs from the reviewed lock.")
                (wheel_dir / name).write_bytes(data)
            # Reuse the same target tag, dependency and ELF checks as bundle preparation.
            with tarfile.open(fileobj=io.BytesIO(source), mode="r:gz") as tar:
                suffix = ("/scripts/mobileraker-requirements.txt" if feature == "mobileraker"
                          else "/requirements.txt")
                reqs = [m for m in tar if m.isfile() and m.name.endswith(suffix)
                        and m.name.count("/") == suffix.count("/")]
                if len(reqs) != 1:
                    raise ValueError("Upstream dependency list is ambiguous.")
                requirements = tar.extractfile(reqs[0]).read().decode().splitlines()
            prepare.review_wheels(wheel_dir, lock, [line.strip() for line in requirements])
            unpack_tar(runtime, stage / "runtime", "python", allow_links=True)
            unpack_tar(source, stage / "app", spec["repository"].split("/")[-1] + "-" + spec["revision"])
            site = stage / "runtime/lib/python3.11/site-packages"
            site.mkdir(mode=0o700, parents=True, exist_ok=True)
            for name in sorted(lock):
                unpack_wheel((wheel_dir / name).read_bytes(), site)
            # Configuration belongs to a separate mutable state directory.
            (stage / "bundle-manifest.json").write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n")
            if output.exists() or output.is_symlink():
                raise ValueError("The destination already exists.")
            os.rename(stage, output)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle")
    parser.add_argument("reviewed_lock")
    parser.add_argument("new_directory")
    args = parser.parse_args()
    print(materialize(args.bundle, args.reviewed_lock, args.new_directory))


if __name__ == "__main__":
    main()

