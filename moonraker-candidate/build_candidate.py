#!/usr/bin/env python3
"""Rebuild the pinned, offline Moonraker candidate without side effects."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import pathlib
import shutil
import stat
import subprocess
import tarfile


ROOT = pathlib.Path(__file__).resolve().parent
SOURCE = ROOT / "moonraker-v0.11.0-upstream.tar.gz"
EXPECTED_SHA256 = "5b3dc7b2957fde037334bd50e04220219b35808b5d63e8d7e978364e46ac0593"
UPSTREAM_COMMIT = "985c1d0bbeb90bc057d34a232c9dc3b05e0c6c8d"


def sha256(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def safe_extract(archive: pathlib.Path, destination: pathlib.Path) -> None:
    root = destination.resolve()
    with tarfile.open(archive, "r:gz") as source:
        for member in source.getmembers():
            target = (destination / member.name).resolve()
            if target != root and root not in target.parents:
                raise ValueError(f"unsafe archive member: {member.name}")
            if member.issym() or member.islnk() or member.isdev():
                raise ValueError(f"unsupported archive member type: {member.name}")
        source.extractall(destination)


def write_candidate_archive(source: pathlib.Path, destination: pathlib.Path) -> None:
    root_name = "moonraker-v0.11.0-stock-first-candidate"
    with destination.open("wb") as raw_archive:
        with gzip.GzipFile(
            filename="", mode="wb", fileobj=raw_archive, mtime=0
        ) as compressed:
            with tarfile.open(fileobj=compressed, mode="w") as archive:
                for path in sorted(source.rglob("*")):
                    relative = path.relative_to(source).as_posix()
                    info = archive.gettarinfo(
                        str(path), arcname=f"{root_name}/{relative}"
                    )
                    info.uid = 0
                    info.gid = 0
                    info.uname = ""
                    info.gname = ""
                    info.mtime = 0
                    info.mode = stat.S_IMODE(path.stat().st_mode)
                    if path.is_file():
                        with path.open("rb") as content:
                            archive.addfile(info, content)
                    else:
                        archive.addfile(info)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=pathlib.Path, required=True)
    parser.add_argument("--archive-output", type=pathlib.Path)
    args = parser.parse_args()
    output = args.output.expanduser().absolute()
    archive_output = (
        args.archive_output.expanduser().absolute()
        if args.archive_output is not None
        else None
    )
    if output.exists():
        parser.error("output path already exists; choose a new empty path")
    if not output.parent.is_dir():
        parser.error("output parent must already exist")
    if archive_output is not None:
        if archive_output.exists() or pathlib.Path(str(archive_output) + ".sha256").exists():
            parser.error("archive or checksum path already exists")
        if not archive_output.parent.is_dir():
            parser.error("archive parent must already exist")
        if archive_output == output or output in archive_output.parents:
            parser.error("archive output must be outside the candidate directory")
    if sha256(SOURCE) != EXPECTED_SHA256:
        parser.error("pinned upstream archive digest does not match")
    if shutil.which("git") is None:
        parser.error("Git is required to apply the verified patch series")

    output.mkdir(mode=0o700)
    try:
        safe_extract(SOURCE, output)
        subprocess.run(["git", "init", "--quiet", str(output)], check=True)
        patches = sorted((ROOT / "patches").glob("*.patch"))
        for patch in patches:
            subprocess.run(
                ["git", "-C", str(output), "apply", "--check", str(patch)],
                check=True,
            )
            subprocess.run(
                ["git", "-C", str(output), "apply", str(patch)], check=True
            )
        shutil.rmtree(output / ".git")
        shutil.copy2(
            ROOT / "config" / "offline-synthetic.conf",
            output / "stock-first-offline.conf",
        )
        metadata = {
            "upstream": "Moonraker",
            "tag": "v0.11.0",
            "commit": UPSTREAM_COMMIT,
            "archive_sha256": EXPECTED_SHA256,
            "patches": [patch.name for patch in patches],
            "printer_connection_performed": False,
        }
        (output / "STOCK_FIRST_CANDIDATE.json").write_text(
            json.dumps(metadata, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        if archive_output is not None:
            write_candidate_archive(output, archive_output)
            archive_digest = sha256(archive_output)
            pathlib.Path(str(archive_output) + ".sha256").write_text(
                f"{archive_digest}  {archive_output.name}\n",
                encoding="ascii",
                newline="\n",
            )
            print(f"Candidate archive prepared: {archive_output}")
            print(f"Candidate archive SHA-256: {archive_digest}")
        print(f"Candidate source prepared: {output}")
        print(f"Upstream: v0.11.0 {UPSTREAM_COMMIT}")
        print(f"Applied patches: {len(patches)}")
        return 0
    except Exception:
        shutil.rmtree(output)
        if archive_output is not None:
            archive_output.unlink(missing_ok=True)
            pathlib.Path(str(archive_output) + ".sha256").unlink(missing_ok=True)
        raise


if __name__ == "__main__":
    raise SystemExit(main())
