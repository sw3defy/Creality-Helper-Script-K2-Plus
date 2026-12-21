"""Install and manage the official HelixScreen desktop bundle without printer changes."""

import argparse
import ipaddress
import ctypes.util
import hashlib
import json
import os
import platform
import shutil
import stat
import subprocess
import tempfile
import uuid
import zipfile
import re
import shlex
import sys
import urllib.parse
import urllib.request


def moonraker_endpoint(host):
    """Accept only a bare host; keep credentials and arbitrary URLs out of plans."""
    if not isinstance(host, str) or not host or host != host.strip():
        raise ValueError("Enter a bare printer hostname or IP address.")
    if any(c in host for c in "/@%?#\\"):
        raise ValueError("URLs, credentials, paths and scoped addresses are not accepted.")
    address = host[1:-1] if host.startswith("[") and host.endswith("]") else host
    try:
        parsed = ipaddress.ip_address(address)
    except ValueError:
        labels = host.split(".")
        if (len(host) > 253 or all(label.isdigit() for label in labels)
                or not all(re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?", label)
                           for label in labels)):
            raise ValueError("Enter a valid bare hostname or IP address without a port.")
        authority = host.lower()
    else:
        if host.startswith("[") and parsed.version != 6:
            raise ValueError("Brackets are only valid for IPv6 addresses.")
        authority = "[{}]".format(parsed) if parsed.version == 6 else str(parsed)
    return "ws://{}:7125".format(authority)


# Official Linux desktop release, verified against the upstream GitHub asset digest.
DESKTOP_SHA256 = "09165fc663d268c9670bcf4968ef1151d81a372e32494d88d9835e87cc015ae1"
DESKTOP_VERSION = "1.1.4"
DESKTOP_SIZE = 83160390
DESKTOP_URL = ("https://github.com/prestonbrown/helixscreen/releases/download/"
               "v1.1.4/helixscreen-x86-desktop.zip")
MARKER = ".stock-first-desktop.json"
DEFAULT_DIRECTORY = "~/.local/share/stock-first-helixscreen"


def desktop_requirements():
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        raise ValueError("The desktop bundle requires x86_64 Linux.")
    try:
        version = os.confstr("CS_GNU_LIBC_VERSION").split()[1]
        if tuple(map(int, version.split(".")[:2])) < (2, 31):
            raise ValueError()
    except (AttributeError, OSError, ValueError):
        raise ValueError("The desktop bundle requires glibc 2.31 or newer.") from None
    if not ctypes.util.find_library("usb-1.0"):
        raise ValueError("Install the desktop's libusb-1.0 package first.")


def file_digest(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download_archive(destination):
    """Download only the pinned desktop asset, using bounded reads."""
    class DesktopRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            url = urllib.parse.urlsplit(newurl)
            if (url.scheme != "https" or url.username or url.password or
                    url.port not in (None, 443) or url.hostname not in (
                        "github.com", "release-assets.githubusercontent.com",
                        "objects.githubusercontent.com", "github-releases.githubusercontent.com")):
                raise ValueError("The desktop download redirected to an unapproved host.")
            return super().redirect_request(req, fp, code, msg, headers, newurl)

    opener = urllib.request.build_opener(DesktopRedirect())
    digest = hashlib.sha256()
    size = 0
    with opener.open(DESKTOP_URL, timeout=30) as response, open(destination, "xb") as out:
        while True:
            block = response.read(min(65536, DESKTOP_SIZE + 1 - size))
            if not block:
                break
            size += len(block)
            if size > DESKTOP_SIZE:
                raise ValueError("The desktop download exceeds the pinned size.")
            digest.update(block)
            out.write(block)
    if size != DESKTOP_SIZE or digest.hexdigest() != DESKTOP_SHA256:
        raise ValueError("The desktop download does not match the pinned release.")


def install_archive(archive, destination, expected=DESKTOP_SHA256):
    """Extract a verified local release into a new directory. Never run its installer."""
    destination = os.path.abspath(os.path.expanduser(destination))
    parent = os.path.dirname(destination)
    if os.path.realpath(parent) != parent or os.path.lexists(destination):
        raise ValueError("Choose a new directory under a real, existing parent.")
    if not re.fullmatch(r"[0-9a-f]{64}", expected) or file_digest(archive) != expected:
        raise ValueError("The desktop archive does not match the pinned SHA-256.")
    with zipfile.ZipFile(archive) as source:
        entries = source.infolist()
        names = [entry.filename for entry in entries]
        if (len(entries) > 5000 or len(set(names)) != len(names)
                or sum(entry.file_size for entry in entries) > 256 * 1024 * 1024
                or "bin/helix-screen" not in names or MARKER in names):
            raise ValueError("The desktop archive layout is invalid.")
        for entry in entries:
            name = entry.filename.rstrip("/")
            parts = name.split("/")
            mode = entry.external_attr >> 16
            if (not name or "\\" in name or any(p in ("", ".", "..") for p in parts)
                    or name.startswith("/") or stat.S_ISLNK(mode)
                    or (stat.S_IFMT(mode) not in (0, stat.S_IFREG, stat.S_IFDIR))):
                raise ValueError("The desktop archive contains an unsafe path.")
        os.makedirs(parent, mode=0o700, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=".helix-stage-", dir=parent) as stage:
            tree = os.path.join(stage, "tree")
            os.mkdir(tree, 0o700)
            binary_sha = None
            for entry in entries:
                target = os.path.join(tree, *entry.filename.rstrip("/").split("/"))
                if entry.is_dir():
                    os.makedirs(target, mode=0o700, exist_ok=True)
                    continue
                os.makedirs(os.path.dirname(target), mode=0o700, exist_ok=True)
                with source.open(entry) as src, open(target, "xb") as out:
                    shutil.copyfileobj(src, out, 1024 * 1024)
                os.chmod(target, 0o700 if entry.external_attr >> 16 & 0o111 else 0o600)
                if entry.filename == "bin/helix-screen":
                    os.chmod(target, 0o700)
                    binary_sha = file_digest(target)
            marker = {"schema": 1, "version": DESKTOP_VERSION, "archive_sha256": expected,
                      "binary_sha256": binary_sha}
            with open(os.path.join(tree, MARKER), "x", encoding="utf-8") as out:
                json.dump(marker, out, sort_keys=True)
            os.chmod(os.path.join(tree, MARKER), 0o600)
            if os.path.lexists(destination):
                raise ValueError("The destination already exists.")
            os.rename(tree, destination)
    return destination


def installed(destination):
    root = os.path.abspath(os.path.expanduser(destination))
    if os.path.realpath(root) != root or not os.path.isdir(root):
        raise ValueError("The desktop installation is missing or uses a link.")
    marker = os.path.join(root, MARKER)
    binary = os.path.join(root, "bin", "helix-screen")
    if os.path.realpath(marker) != marker or os.path.realpath(binary) != binary:
        raise ValueError("The desktop installation contains an unexpected link.")
    with open(marker, encoding="utf-8") as stream:
        record = json.load(stream)
    if (not isinstance(record, dict) or set(record) != {"schema", "version", "archive_sha256", "binary_sha256"}
            or record["schema"] != 1 or record["version"] != DESKTOP_VERSION
            or record["archive_sha256"] != DESKTOP_SHA256
            or file_digest(binary) != record["binary_sha256"]):
        raise ValueError("The desktop installation identity could not be verified.")
    return root, binary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    arguments = list(sys.argv[1:] if argv is None else argv)
    if (len(arguments) == 1 and not arguments[0].startswith("-")
            and arguments[0] not in ("install", "check", "launch", "remove")):
        # Preserve the original, read-only command planner. Launch requires the
        # explicit subcommand and a verified local installation.
        try:
            print(shlex.join(["helix-screen", "--moonraker", moonraker_endpoint(arguments[0])]))
            return 0
        except ValueError as exc:
            parser.error(str(exc))
    sub = parser.add_subparsers(dest="action", required=True)
    install = sub.add_parser("install", help="Extract the pinned upstream desktop ZIP locally")
    install.add_argument("archive", nargs="?", help="Previously downloaded official ZIP")
    install.add_argument("--download", action="store_true", help="Download the pinned official ZIP")
    for action in (install, sub.add_parser("check"), sub.add_parser("launch"), sub.add_parser("remove")):
        action.add_argument("--directory", default=DEFAULT_DIRECTORY)
        if action.prog.endswith("launch"):
            action.add_argument("host", help="bare printer hostname or IP")
    args = parser.parse_args(arguments)
    try:
        if args.action == "install":
            desktop_requirements()
            if bool(args.archive) == bool(args.download):
                raise ValueError("Choose an existing archive or --download.")
            if args.download:
                with tempfile.TemporaryDirectory(prefix="stock-first-helix-") as directory:
                    archive = os.path.join(directory, "desktop.zip")
                    download_archive(archive)
                    print(install_archive(archive, args.directory))
            else:
                print(install_archive(args.archive, args.directory))
        elif args.action == "check":
            root, _binary = installed(args.directory)
            desktop_requirements()
            print("Verified desktop installation:", root)
        elif args.action == "launch":
            root, binary = installed(args.directory)
            desktop_requirements()
            endpoint = moonraker_endpoint(args.host)
            # Launch only on explicit request. No native service or screen is changed.
            return subprocess.call([binary, "--moonraker", endpoint], cwd=root)
        else:
            root, _binary = installed(args.directory)
            # Preserve settings and any files created by the application.
            saved = root + ".saved-" + uuid.uuid4().hex
            os.rename(root, saved)
            print("Installation and settings preserved at:", saved)
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
