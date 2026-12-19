#!/usr/bin/env python3
"""Pinned companion payload staging and private configuration for Options 15/16."""

import configparser
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import stat
import tarfile
import urllib.parse
import urllib.request
import zipfile

RUNTIME_URL = ("https://github.com/astral-sh/python-build-standalone/releases/download/"
               "20261201/cpython-3.11.18%2B20261201-armv7-unknown-linux-gnueabihf-"
               "install_only_stripped.tar.gz")
NAME = re.compile(r"[A-Za-z0-9_.+-]+\.whl\Z")
SHA = re.compile(r"[0-9a-f]{64}\Z")


def compatible():
    try:
        libc, version = os.confstr("CS_GNU_LIBC_VERSION").split()
        return (os.uname().machine in ("armv7l", "armv7") and libc == "glibc"
                and tuple(map(int, version.split(".")[:2])) >= (2, 29))
    except (AttributeError, OSError, TypeError, ValueError):
        return False


def clean_name(name):
    if (not name or name.startswith("/") or "\\" in name or "\x00" in name
            or any(part in ("", ".", "..") for part in name.split("/"))):
        raise ValueError("Unsafe companion archive path.")
    return name


def download(url, destination, digest, limit):
    """Fetch a pinned artifact into a new private file, without executing it."""
    if not SHA.fullmatch(digest) or urllib.parse.urlsplit(url).scheme != "https":
        raise ValueError("Invalid companion download identity.")
    h, size = hashlib.sha256(), 0
    with urllib.request.urlopen(url, timeout=60) as response, open(destination, "xb") as out:
        if urllib.parse.urlsplit(response.geturl()).scheme != "https":
            raise ValueError("Companion download requires HTTPS.")
        for chunk in iter(lambda: response.read(1024 * 1024), b""):
            size += len(chunk)
            if size > limit:
                raise ValueError("Companion download exceeds its size limit.")
            h.update(chunk)
            out.write(chunk)
    if h.hexdigest() != digest:
        raise ValueError("Companion download differs from its pinned digest.")
    return destination


def wheel_url(name, digest):
    if not NAME.fullmatch(name) or not SHA.fullmatch(digest):
        raise ValueError("Invalid companion wheel identity.")
    parts = name.split("-")
    if len(parts) not in (5, 6):
        raise ValueError("Invalid companion wheel filename.")
    project, version = (urllib.parse.quote(p, safe="") for p in parts[:2])
    with urllib.request.urlopen(
            "https://pypi.org/pypi/{}/{}/json".format(project, version), timeout=30) as response:
        raw = response.read(4 * 1024 * 1024 + 1)
    if len(raw) > 4 * 1024 * 1024:
        raise ValueError("Companion wheel metadata exceeds its size limit.")
    matches = [item["url"] for item in json.loads(raw)["urls"]
               if item["filename"] == name and item["digests"]["sha256"] == digest]
    if len(matches) != 1 or urllib.parse.urlsplit(matches[0]).netloc != "files.pythonhosted.org":
        raise ValueError("The pinned companion wheel is unavailable.")
    return matches[0]


def _copy_member(stream, destination, mode, size):
    if size < 0 or size > 64 * 1024 * 1024:
        raise ValueError("Companion file exceeds its size limit.")
    destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    h, count = hashlib.sha256(), 0
    with open(destination, "xb") as out:
        os.chmod(destination, mode)
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            count += len(chunk)
            if count > size:
                raise ValueError("Companion archive member exceeds its declared size.")
            h.update(chunk)
            out.write(chunk)
    if count != size:
        raise ValueError("Incomplete companion archive member.")
    return destination, h.hexdigest(), mode


def unpack_tar(archive_path, destination, prefix, runtime=False):
    """Materialize regular runtime/application files only, never archive links."""
    result, count, size = {}, 0, 0
    with tarfile.open(archive_path, "r|gz") as archive:
        for member in archive:
            name = member.name.removeprefix("./").rstrip("/")
            if name == prefix:
                continue
            if not name.startswith(prefix + "/"):
                raise ValueError("Unexpected companion archive root.")
            name = clean_name(name[len(prefix) + 1:])
            if member.isdir():
                continue
            if (runtime and name == "lib/libpython3.11.so" and member.issym()
                    and member.linkname == "libpython3.11.so.1.0"):
                # The versioned regular library is included. The linker-only
                # name is unnecessary for the prebuilt interpreter.
                continue
            if runtime:
                parts = name.split("/")
                selected = (name == "bin/python3.11" or
                            (len(parts) == 2 and parts[0] == "lib" and
                             (parts[1].endswith(".so") or ".so." in parts[1])) or
                            name.startswith("lib/python3.11/"))
                if (not selected or any(p in ("__pycache__", "test", "tests", "site-packages")
                                        or p.startswith("config-3.11") for p in parts)
                        or name.endswith((".pyc", ".pyo", ".a"))):
                    continue
            else:
                if (name.split("/")[0] not in
                        ("octoeverywhere", "moonraker_octoeverywhere", "linux_host",
                         "mobileraker", "mobileraker.py", "pyproject.toml")
                        or "__pycache__" in name.split("/") or name.endswith((".pyc", ".pyo"))):
                    continue
            if not member.isfile() or name in result:
                raise ValueError("Unsupported or duplicate companion archive member.")
            count += 1
            size += member.size
            if count > 12000 or size > 512 * 1024 * 1024:
                raise ValueError("Companion archive exceeds its size limit.")
            mode = 0o700 if runtime and name == "bin/python3.11" else 0o600
            with archive.extractfile(member) as stream:
                result[name] = _copy_member(stream, destination / name, mode, member.size)
    return result


def unpack_wheel(archive_path, destination):
    result, total = {}, 0
    with zipfile.ZipFile(archive_path) as archive:
        entries = archive.infolist()
        if len(entries) > 10000:
            raise ValueError("Companion wheel has too many files.")
        for entry in entries:
            name = clean_name(entry.filename.rstrip("/"))
            if stat.S_ISLNK(entry.external_attr >> 16) or entry.flag_bits & 1:
                raise ValueError("Unsupported companion wheel member.")
            if entry.is_dir():
                continue
            parts = name.split("/")
            if parts[0].endswith(".data"):
                if len(parts) < 3 or parts[1] not in ("purelib", "platlib", "scripts"):
                    raise ValueError("Unsupported companion wheel installation scheme.")
                if parts[1] == "scripts":
                    continue
                name = "/".join(parts[2:])
            total += entry.file_size
            if name in result or total > 256 * 1024 * 1024:
                raise ValueError("Duplicate or oversized companion wheel.")
            with archive.open(entry) as stream:
                result[name] = _copy_member(stream, destination / name, 0o600, entry.file_size)
    return result


def native_request(path, headers, timeout):
    connection = http.client.HTTPConnection("127.0.0.1", 7125, timeout=timeout)
    try:
        connection.request("GET", path, headers=headers)
        response = connection.getresponse()
        return response.status, response.read(65537)
    finally:
        connection.close()


def private_state(root, feature, companions):
    """Read an existing helper-owned configuration, never adopt an unknown directory."""
    root = Path(root)
    parent_marker = root.parent / ".stock-first-owner"
    if (root.parent.is_symlink() or not root.parent.is_dir() or
            root.parent.stat().st_uid != 0 or root.parent.stat().st_gid != 0 or
            stat.S_IMODE(root.parent.stat().st_mode) != 0o700 or
            parent_marker.is_symlink() or not parent_marker.is_file() or
            parent_marker.stat().st_uid != 0 or parent_marker.stat().st_gid != 0 or
            stat.S_IMODE(parent_marker.stat().st_mode) != 0o600 or
            parent_marker.stat().st_nlink != 1 or
            parent_marker.read_text(encoding="utf-8") != "stock-first-companions\n"):
        raise ValueError("Companion private state parent is unsafe.")
    marker = root / ".stock-first-owner"
    if (root.is_symlink() or not root.is_dir() or root.stat().st_uid != 0
            or root.stat().st_gid != 0
            or stat.S_IMODE(root.stat().st_mode) != 0o700):
        raise ValueError("Companion private state is unavailable or unsafe.")
    for path in (marker, root / ("config/octoeverywhere.conf" if feature == "octoeverywhere"
                                 else "Mobileraker.conf")):
        if (path.is_symlink() or not path.is_file() or path.stat().st_uid != 0
                or path.stat().st_gid != 0
                or stat.S_IMODE(path.stat().st_mode) != 0o600 or path.stat().st_nlink != 1):
            raise ValueError("Companion private state is unavailable or unsafe.")
    if marker.read_text(encoding="utf-8") != feature + "\n":
        raise ValueError("Companion private state has a different owner.")
    path = root / ("config/octoeverywhere.conf" if feature == "octoeverywhere" else "Mobileraker.conf")
    if path.parent.is_symlink():
        raise ValueError("Companion private state contains a symlink.")
    parser = configparser.ConfigParser(interpolation=None)
    parser.read_string(path.read_text(encoding="utf-8"))
    section = "moonraker" if feature == "octoeverywhere" else "printer K2 Plus"
    key = parser.get(section, "moonraker_api_key", fallback=None)
    return key or None


def create_private_state(root, feature, companions, key):
    """Create state only in a new directory. Existing state is never overwritten."""
    root = Path(root)
    if root.exists() or root.is_symlink():
        existing = private_state(root, feature, companions)
        if key != existing:
            raise ValueError("Existing companion credentials were preserved.")
        return
    if not os.path.lexists(root.parent):
        root.parent.mkdir(mode=0o700)
        fd = os.open(root.parent / ".stock-first-owner",
                     os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write("stock-first-companions\n")
            stream.flush()
            os.fsync(stream.fileno())
    marker = root.parent / ".stock-first-owner"
    if (root.parent.is_symlink() or not root.parent.is_dir() or
            root.parent.stat().st_uid != 0 or root.parent.stat().st_gid != 0 or
            stat.S_IMODE(root.parent.stat().st_mode) != 0o700 or
            marker.is_symlink() or not marker.is_file() or marker.stat().st_uid != 0 or
            marker.stat().st_gid != 0 or marker.stat().st_nlink != 1 or
            stat.S_IMODE(marker.stat().st_mode) != 0o600 or
            marker.read_text(encoding="utf-8") != "stock-first-companions\n"):
        raise ValueError("Unsafe companion state parent.")
    root.mkdir(mode=0o700)
    plan = companions.launch_plan(feature, "/unused/features/" + feature, str(root))
    files = companions.credential_state(feature, plan["state_files"], key)
    files[".stock-first-owner"] = feature + "\n"
    for name in ("data", "logs", "config"):
        (root / name).mkdir(mode=0o700, exist_ok=True)
    for name, value in files.items():
        path = root / name
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(value)
            stream.flush()
            os.fsync(stream.fileno())


def _file_stamp(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,
            info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _reuse_runtime(feature, app_root, tree, registry, companions, core, core_source):
    """Reuse only the identical pinned base runtime, never another feature's packages."""
    candidates = [feature] + [name for name in companions.SPECS if name != feature]
    registry_path = app_root / core.REGISTRY_NAME

    def check_registry():
        core.reject_symlink_components(str(registry_path))
        core.secure_file(str(registry_path), exact_mode=0o600)
        if core.load_json_unique(str(registry_path)) != registry:
            raise ValueError("Companion ownership changed during runtime reuse.")

    for donor in candidates:
        record = registry["features"].get(donor)
        if not record:
            continue
        check_registry()
        lock = json.loads(Path(core_source("scripts/companion-" + donor + "-lock.json")).read_text(
            encoding="utf-8"))
        manifest, identity = companions.package_identity(donor, lock)
        if identity != companions.PACKAGE_SHA256[donor]:
            raise ValueError("The installed companion has an incompatible runtime identity.")
        manifest.update(version="1.0.0", package_sha256=identity)
        entries = {item["path"]: item for item in record["owned_paths"]}
        prefix = "features/" + donor + "/"
        manifest_entry = entries.get(prefix + "manifest.json")
        if not manifest_entry:
            raise ValueError("The installed companion manifest is not registered.")

        def open_owned(relative, entry):
            path = app_root.joinpath(*relative.split("/"))
            if os.path.realpath(path) != str(path.absolute()):
                raise ValueError("The installed companion runtime contains a link.")
            fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
            info = os.fstat(fd)
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_gid != 0 or
                    info.st_nlink != 1 or stat.S_IMODE(info.st_mode) != entry["mode"] or
                    entry["mode"] not in (0o600, 0o700) or info.st_size > 64 * 1024 * 1024):
                os.close(fd)
                raise ValueError("The installed companion runtime has unsafe metadata.")
            return fd, info, path

        fd, info, path = open_owned(prefix + "manifest.json", manifest_entry)
        try:
            with os.fdopen(fd, "rb", closefd=False) as stream:
                raw = stream.read(1024 * 1024 + 1)
            if (len(raw) > 1024 * 1024 or hashlib.sha256(raw).hexdigest() != manifest_entry["sha256"]
                    or json.loads(raw) != manifest or _file_stamp(os.fstat(fd)) != _file_stamp(info)
                    or _file_stamp(os.lstat(path)) != _file_stamp(info)):
                raise ValueError("The installed companion manifest differs from its verified identity.")
        finally:
            os.close(fd)
        result = {}
        runtime_prefix = prefix + "runtime/"
        for relative, entry in sorted(entries.items()):
            if not relative.startswith(runtime_prefix):
                continue
            name = clean_name(relative[len(runtime_prefix):])
            if "site-packages" in name.split("/"):
                continue
            fd, info, path = open_owned(relative, entry)
            try:
                with os.fdopen(fd, "rb", closefd=False) as stream:
                    copied = _copy_member(stream, tree / "runtime" / name, entry["mode"], info.st_size)
                if (copied[1] != entry["sha256"] or _file_stamp(os.fstat(fd)) != _file_stamp(info)
                        or _file_stamp(os.lstat(path)) != _file_stamp(info)):
                    raise ValueError("The installed companion runtime changed during reuse.")
                result[name] = copied
            finally:
                os.close(fd)
        if "bin/python3.11" not in result or "lib/python3.11/os.py" not in result:
            raise ValueError("The installed companion runtime is incomplete.")
        check_registry()
        return result
    return None


def installed_package_matches(feature, registry, companions, core_source):
    """Compare pinned input identities; the caller must verify the installed tree."""
    record = registry["features"].get(feature)
    if not record or record["version"] != "1.0.0":
        return False
    lock = json.loads(Path(core_source("scripts/companion-" + feature + "-lock.json")).read_text(
        encoding="utf-8"))
    manifest, identity = companions.package_identity(feature, lock)
    if identity != companions.PACKAGE_SHA256[feature]:
        raise ValueError("Companion package identity differs from the reviewed inputs.")
    manifest.update(version="1.0.0", package_sha256=identity)
    manifest_bytes = json.dumps(manifest, sort_keys=True).encode() + b"\n"
    runner = Path(core_source("scripts/stock-first-companion-runner.py")).read_bytes()
    entries = {item["path"]: item["sha256"] for item in record["owned_paths"]}
    prefix = "features/" + feature + "/"
    return (entries.get(prefix + "manifest.json") == hashlib.sha256(manifest_bytes).hexdigest()
            and entries.get(prefix + "server.py") == hashlib.sha256(runner).hexdigest())


def prepare(feature, app_root, stage, companions, core_source, *, registry=None, core=None):
    """Return file-backed transaction payloads. Stage must be a new private directory."""
    if not compatible() or feature not in companions.SPECS:
        raise ValueError("Companions require the verified ARMv7 glibc runtime.")
    stage, app_root = Path(stage), Path(app_root)
    spec = companions.SPECS[feature]
    lock = json.loads(Path(core_source("scripts/companion-" + feature + "-lock.json")).read_text(
        encoding="utf-8"))
    if not isinstance(lock, dict) or not 1 <= len(lock) <= 300:
        raise ValueError("Invalid reviewed companion wheel lock.")
    manifest, identity = companions.package_identity(feature, lock)
    if identity != companions.PACKAGE_SHA256[feature]:
        raise ValueError("Companion package identity differs from the reviewed inputs.")
    downloads, tree = stage / "downloads", stage / "tree"
    downloads.mkdir(mode=0o700)
    tree.mkdir(mode=0o700)
    source_url = "https://codeload.github.com/{}/tar.gz/{}".format(
        spec["repository"], spec["revision"])
    source = download(source_url, downloads / "source.tar.gz", spec["source_sha256"],
                      32 * 1024 * 1024)
    files = {}
    def add(prefix, entries):
        for name, entry in entries.items():
            path = prefix + "/" + name
            if path in files:
                raise ValueError("Duplicate companion payload.")
            files[path] = entry
    runtime_entries = (_reuse_runtime(feature, app_root, tree, registry, companions, core, core_source)
                       if registry is not None and core is not None else None)
    if runtime_entries is None:
        runtime = download(RUNTIME_URL, downloads / "runtime.tar.gz", companions.RUNTIME_SHA256,
                           128 * 1024 * 1024)
        runtime_entries = unpack_tar(runtime, tree / "runtime", "python", runtime=True)
    add("runtime", runtime_entries)
    add("app", unpack_tar(source, tree / "app", spec["repository"].split("/")[-1] + "-" + spec["revision"]))
    site = tree / "runtime/lib/python3.11/site-packages"
    for name, digest in sorted(lock.items()):
        if not isinstance(name, str) or not NAME.fullmatch(name) or not isinstance(digest, str) or not SHA.fullmatch(digest):
            raise ValueError("Invalid reviewed companion wheel.")
        native_names = ("pillow-11.3.0-cp311-cp311-linux_armv7l.whl",
                        "websockets-10.1-cp311-cp311-linux_armv7l.whl")
        if name in native_names:
            # Original reviewed wheels remain in this immutable source revision.
            # They are optional feature downloads, not core installation payloads.
            url = ("https://raw.githubusercontent.com/sw3defy/Creality-Helper-Script-K2-Plus/"
                   "ddcd00b9f977d73636c2ae47e4fe3e4228fbdc42/"
                   "tools/companion-build/native-wheels/" + name)
            wheel = download(url, downloads / name, digest, 32 * 1024 * 1024)
        else:
            wheel = download(wheel_url(name, digest), downloads / name, digest, 32 * 1024 * 1024)
        entries = unpack_wheel(wheel, site)
        add("runtime/lib/python3.11/site-packages", entries)
    runner = Path(core_source("scripts/stock-first-companion-runner.py")).read_bytes()
    import io
    files["server.py"] = _copy_member(io.BytesIO(runner), tree / "server.py", 0o600, len(runner))
    manifest.update(version="1.0.0", package_sha256=identity)
    manifest_bytes = json.dumps(manifest, sort_keys=True).encode() + b"\n"
    files["manifest.json"] = _copy_member(io.BytesIO(manifest_bytes), tree / "manifest.json",
                                          0o600, len(manifest_bytes))
    if "runtime/bin/python3.11" not in files:
        raise ValueError("The pinned companion runtime has no interpreter.")
    return {"features/{}/{}".format(feature, name): entry for name, entry in files.items()}
