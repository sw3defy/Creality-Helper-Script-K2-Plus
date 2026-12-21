#!/usr/bin/env python3
"""Package the verified v99 source for the staged v1.0.0 product release."""

import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tarfile

SOURCE = "f2580635f9aef7ecd635003eb34a015fd61cb251"
COMPONENT = "333cb0418fdbdaa78e86f8ce8a3c5c0bb29fc532d3370547a65fd4c4a1eda4db"
ROOT = "stock-first-v1.0.0"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=Path(__file__).resolve().parents[1])


def sha(data):
    return hashlib.sha256(data).hexdigest()


def build(output):
    def blob(path):
        return git("show", SOURCE + ":" + path)

    paths = set(git("ls-tree", "-r", "--name-only", SOURCE).decode().splitlines())
    raw = blob("manifests/releases/core.json")
    manifest = json.loads(raw)
    if manifest["version"] != "0.3.99-dev":
        raise ValueError("Unexpected core version")
    records = sorted((p, h) for p, h in manifest["files"].items()
                     if p != "development-install.sh")
    if sha(json.dumps(records, separators=(",", ":")).encode()) != COMPONENT:
        raise ValueError("Unexpected component digest")
    files = {}
    for name, expected in records:
        source = "core/legacy/" + name if "core/legacy/" + name in paths else name
        data = blob(source)
        if sha(data) != expected:
            raise ValueError("Source differs from manifest: " + name)
        files[name] = data
    files["manifests/releases/core.json"] = raw
    directories = {ROOT}
    for name in files:
        parts = (ROOT + "/" + name).split("/")
        directories.update("/".join(parts[:i]) for i in range(1, len(parts)))
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("wb") as stream, gzip.GzipFile(
            filename="", mode="wb", fileobj=stream, mtime=0, compresslevel=9) as gz:
        with tarfile.open(fileobj=gz, mode="w", format=tarfile.USTAR_FORMAT) as tar:
            for name in sorted(directories):
                entry = tarfile.TarInfo(name)
                entry.type, entry.mode, entry.mtime = tarfile.DIRTYPE, 0o700, 0
                tar.addfile(entry)
            for name, data in sorted(files.items()):
                entry = tarfile.TarInfo(ROOT + "/" + name)
                entry.size, entry.mode, entry.mtime = len(data), 0o700, 0
                tar.addfile(entry, io.BytesIO(data))
    print(sha(output.read_bytes()), output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    build(parser.parse_args().output)
