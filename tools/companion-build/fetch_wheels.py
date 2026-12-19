#!/usr/bin/env python3
"""Recreate a reviewed companion wheel directory without resolving new versions."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import urllib.parse
import urllib.request

HERE = Path(__file__).resolve().parent
NAME = re.compile(r"[A-Za-z0-9_.+-]+\.whl\Z")
SHA = re.compile(r"[0-9a-f]{64}\Z")
MAX_WHEEL = 32 * 1024 * 1024


def bounded_read(response, limit):
    data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Download exceeds the review limit.")
    return data


def wheel_bytes(name, digest):
    if not NAME.fullmatch(name) or not SHA.fullmatch(digest):
        raise ValueError("Invalid wheel identity.")
    local = HERE / "native-wheels" / name
    if local.is_symlink():
        raise ValueError("Native wheel must not be a symlink.")
    if local.is_file():
        with local.open("rb") as stream:
            data = bounded_read(stream, MAX_WHEEL)
    else:
        parts = name.split("-")
        if len(parts) not in (5, 6):
            raise ValueError("Invalid wheel filename.")
        project, version = (urllib.parse.quote(part, safe="") for part in parts[:2])
        with urllib.request.urlopen(
                "https://pypi.org/pypi/{}/{}/json".format(project, version), timeout=30) as response:
            metadata = json.loads(bounded_read(response, 4 * 1024 * 1024))
        matches = [item for item in metadata["urls"] if item["filename"] == name
                   and item["digests"]["sha256"] == digest]
        if len(matches) != 1:
            raise ValueError("The exact reviewed wheel is not available on PyPI.")
        url = urllib.parse.urlsplit(matches[0]["url"])
        if url.scheme != "https" or url.netloc != "files.pythonhosted.org":
            raise ValueError("Unexpected wheel download host.")
        with urllib.request.urlopen(url.geturl(), timeout=60) as response:
            data = bounded_read(response, MAX_WHEEL)
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("Wheel differs from the reviewed lock: " + name)
    return data


def fetch(lock_path, output):
    output = Path(output).absolute()
    if output.exists() or output.is_symlink() or output.parent.resolve() != output.parent:
        raise ValueError("Choose a new directory under a real parent.")
    lock = json.loads(Path(lock_path).read_text(encoding="utf-8"))
    if not isinstance(lock, dict) or not 1 <= len(lock) <= 300:
        raise ValueError("Invalid wheel lock.")
    with tempfile.TemporaryDirectory(prefix=".companion-wheels-", dir=output.parent) as tmp:
        stage = Path(tmp) / "wheels"
        stage.mkdir(mode=0o700)
        for name, digest in sorted(lock.items()):
            if not isinstance(name, str) or not isinstance(digest, str):
                raise ValueError("Invalid wheel identity.")
            (stage / name).write_bytes(wheel_bytes(name, digest))
        if os.path.lexists(output):
            raise ValueError("The destination already exists.")
        os.rename(stage, output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lock")
    parser.add_argument("new_directory")
    args = parser.parse_args()
    fetch(args.lock, args.new_directory)
