#!/usr/bin/env python3
"""Private, pinned Git HTTPS runtime for systems without a suitable system Git.

The Entware packages are read as data. No package scripts run and /opt is
never installed or mounted. The runtime is owned by a separate feature.
"""
import hashlib
import io
import json
import os
import platform
import re
import subprocess
import tarfile

OWNER = "git-runtime"
FEED = "https://bin.entware.net/armv7sf-k3.2/"
EXTRA = {
    "git-http": ("git-http_2.50.1-2_armv7-3.2.ipk", 2603346, "543b3a3d612c50b665bab1e0aecbc9e4a92cb4070e99f8a5ec9094bb510bd810"),
    "libcurl": ("libcurl_8.23.0-1_armv7-3.2.ipk", 292499, "0dd06e49076e8f1c2d9f5277841abc22f04c7d69787fdf2b966207730e9e3e48"),
    "libnghttp2": ("libnghttp2_1.70.0-1_armv7-3.2.ipk", 64586, "83ca6457ee25c4b07c5c1356bdd35dfa89111f762083884113bcce75e8b387fb"),
    "ca-certificates": ("ca-certificates_20260816-2_all.ipk", 115905, "6feef505deb8967cef2621fadde5185b6dbd9fbc0a60e82e55feeba676ff4267"),
}
BASE = ("libgcc", "libc", "libssp", "libpthread", "librt", "zlib", "libopenssl", "git")
OLD_ZLIB_PACKAGE = "384d1850d83df086d6f5cc34952ebb4c8dcab55fc452db490d0e7a8064abc509"
ZLIB_URL = ("https://deb.debian.org/debian/pool/main/z/zlib/"
            "zlib1g_1.2.13.dfsg-1_armel.deb")
ZLIB_PACKAGE_SIZE = 73580
ZLIB_PACKAGE_SHA = "e048eb368e45058d2a62449e8a967a4cb336c7af05c9075a9bbd1107c38f627a"
ZLIB_SHA = "af340d9ad1063e7e008edfec063910b0bdbb5f0755ea2e5c7d04933e2fe6a0c1"
LIBS = ("ld-linux.so.3", "libc.so.6", "libpthread.so.0", "libgcc_s.so.1",
        "libz.so.1", "libssl.so.3", "libcrypto.so.3", "libcurl.so.4",
        "libnghttp2.so.14", "libnss_dns.so.2", "libnss_files.so.2",
        "libresolv.so.2", "libdl.so.2", "libm.so.6", "librt.so.1")
BINARIES = ("opt/lib/git-core/git", "opt/lib/git-core/git-remote-http")
WRAPPERS = {
    "bin/git": b'#!/bin/sh\nroot=${0%/bin/git}\nexec "$root/opt/lib/ld-linux.so.3" --library-path "$root/opt/lib" "$root/opt/lib/git-core/git" "$@"\n',
    "libexec/git": b'#!/bin/sh\nroot=${0%/libexec/git}\nexec "$root/opt/lib/ld-linux.so.3" --library-path "$root/opt/lib" "$root/opt/lib/git-core/git" "$@"\n',
    "libexec/git-remote-https": b'#!/bin/sh\nroot=${0%/libexec/git-remote-https}\nexec "$root/opt/lib/ld-linux.so.3" --library-path "$root/opt/lib" "$root/opt/lib/git-core/git-remote-http" "$@"\n',
}


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _arm_elf(data):
    return (len(data) >= 20 and data[:6] == b"\x7fELF\x01\x01"
            and int.from_bytes(data[18:20], "little") == 40)


def _extract_zlib(deb):
    """Read the one pinned library without installing or executing Debian code."""
    if len(deb) != ZLIB_PACKAGE_SIZE or _sha(deb) != ZLIB_PACKAGE_SHA or deb[:8] != b"!<arch>\n":
        raise ValueError("The pinned private zlib package differs.")
    offset, payload = 8, None
    while offset < len(deb):
        header = deb[offset:offset + 60]
        if len(header) != 60 or header[58:] != b"`\n":
            raise ValueError("Invalid private zlib package header.")
        size = int(header[48:58].strip())
        end = offset + 60 + size
        if size < 0 or end > len(deb):
            raise ValueError("Invalid private zlib package member.")
        if header[:16].strip().rstrip(b"/") == b"data.tar.xz":
            if payload is not None:
                raise ValueError("Duplicate private zlib data archive.")
            payload = deb[offset + 60:end]
        offset = end + size % 2
    if payload is None:
        raise ValueError("The private zlib data archive is missing.")
    with tarfile.open(fileobj=io.BytesIO(payload), mode="r:xz") as archive:
        members = [m for m in archive.getmembers()
                   if m.name == "./lib/arm-linux-gnueabi/libz.so.1.2.13"]
        if len(members) != 1 or not members[0].isfile() or members[0].size != 132752:
            raise ValueError("The pinned private zlib member is invalid.")
        data = archive.extractfile(members[0]).read(132753)
    if _sha(data) != ZLIB_SHA or not _arm_elf(data):
        raise ValueError("The pinned ARM private zlib differs.")
    return data


def _download_zlib(certificates):
    import ssl
    import urllib.request

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            raise ValueError("The pinned private zlib source redirected.")

    context = ssl.create_default_context(cadata=b"\n".join(certificates).decode("ascii"))
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect(),
                                        urllib.request.HTTPSHandler(context=context))
    with opener.open(ZLIB_URL, timeout=30) as response:
        return _extract_zlib(response.read(ZLIB_PACKAGE_SIZE + 1))


def payloads(entware, download):
    """Extract only the fixed Git runtime and CA bundle from pinned packages."""
    pins = dict(entware.PACKAGES, **EXTRA)
    wanted = set(BINARIES) | {"opt/lib/" + name for name in LIBS}
    found = {}
    certificates = []
    for package in BASE + tuple(EXTRA):
        if package == "zlib":
            continue
        filename, size, expected = pins[package]
        raw = download(filename, size)
        if len(raw) != size or _sha(raw) != expected:
            raise ValueError("The pinned Git runtime package differs: " + package)
        files, links = entware._members(raw)

        def resolve(name):
            seen = set()
            while name in links:
                if name in seen:
                    raise ValueError("Circular Git runtime package link.")
                seen.add(name)
                name = links[name]
            if name not in files:
                raise ValueError("Missing Git runtime package member.")
            return files[name]

        for name in wanted.intersection(set(files) | set(links)):
            data = resolve(name)
            if name in found or not _arm_elf(data):
                raise ValueError("Conflicting or non-ARM Git runtime member.")
            found[name] = data
        if package == "ca-certificates":
            certificates = [data for name, data in sorted(files.items())
                            if name.startswith("opt/etc/ssl/certs/") and name.endswith(".crt")]
    if "opt/lib/libz.so.1" in found or not certificates or any(
            b"-----BEGIN CERTIFICATE-----" not in data for data in certificates):
        raise ValueError("The pinned Git runtime is incomplete.")
    found["opt/lib/libz.so.1"] = _download_zlib(certificates)
    if set(found) != wanted:
        raise ValueError("The pinned Git runtime is incomplete.")
    content = dict(found)
    content.update(WRAPPERS)
    content["etc/ca-bundle.crt"] = b"\n".join(certificates) + b"\n"
    prefix = "features/" + OWNER + "/"
    result = {}
    for name, data in content.items():
        mode = 0o700 if name in WRAPPERS or name in BINARIES or name == "opt/lib/ld-linux.so.3" else 0o600
        result[prefix + name] = (data, _sha(data), mode)
    package_hashes = {name: pins[name][2] for name in BASE + tuple(EXTRA)}
    package_hashes["zlib"] = ZLIB_PACKAGE_SHA
    manifest = (json.dumps({"schema": 1, "packages": package_hashes,
                "files": {p[len(prefix):]: v[1] for p, v in result.items()}},
                sort_keys=True, separators=(",", ":")) + "\n").encode()
    result[prefix + "manifest.json"] = (manifest, _sha(manifest), 0o600)
    return result


def download(filename, size):
    from urllib.request import build_opener, ProxyHandler, HTTPRedirectHandler

    class NoRedirect(HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            raise ValueError("The pinned Git runtime source redirected.")

    opener = build_opener(ProxyHandler({}), NoRedirect())
    with opener.open(FEED + filename, timeout=30) as response:
        return response.read(size + 1)


def system_git():
    """Only use a root-owned system Git with a usable HTTPS helper."""
    for path in ("/usr/bin/git", "/bin/git"):
        if not os.path.isfile(path):
            continue
        try:
            real = os.path.realpath(path)
            for directory in (os.path.dirname(real), "/usr", "/bin", "/"):
                info = os.stat(directory)
                if info.st_uid != 0 or info.st_mode & 0o022:
                    raise ValueError("Unsafe system Git directory.")
            info = os.stat(real)
            if info.st_uid != 0 or info.st_mode & 0o022:
                continue
            env = {"PATH": "/usr/bin:/bin", "GIT_CONFIG_NOSYSTEM": "1",
                   "GIT_CONFIG_GLOBAL": "/dev/null"}
            version = subprocess.run([real, "--version"], env=env, stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE, timeout=5, check=True)
            match = re.match(rb"git version (\d+)\.(\d+)", version.stdout)
            # The pinned runtime supports partial clones and disabling lazy fetch.
            if not match or tuple(map(int, match.groups())) < (2, 50):
                continue
            result = subprocess.run([real, "--exec-path"], env=env, stdout=subprocess.PIPE,
                                    stderr=subprocess.PIPE, timeout=5, check=True)
            directory = result.stdout.decode().strip()
            helper = os.path.realpath(os.path.join(directory, "git-remote-https"))
            if not directory.startswith("/") or not os.path.isfile(helper):
                continue
            for candidate in (directory, os.path.dirname(helper), helper):
                item = os.stat(candidate)
                if item.st_uid != 0 or item.st_mode & 0o022:
                    raise ValueError("Unsafe system Git helper.")
            if os.access(helper, os.X_OK):
                return {"git": real, "exec_path": directory, "ca": None}
        except (OSError, ValueError, subprocess.SubprocessError):
            continue
    return None


def installed(core, root, registry):
    system = system_git()
    if system:
        return system
    record = registry["features"].get(OWNER)
    if not record:
        return None
    if record["transaction_state"] != "disabled" or record["version"] != "1.0.0":
        raise ValueError("The private Git runtime has an unexpected state.")
    entries = {item["path"]: item for item in record["owned_paths"]}
    prefix = "features/" + OWNER + "/"
    manifest_path = prefix + "manifest.json"
    if manifest_path not in entries or any(not p.startswith(prefix) for p in entries):
        raise ValueError("The private Git runtime ownership is invalid.")
    with core._OwnedTreeReader(root) as reader:
        _, raw = reader.read(manifest_path, 0o600, entries[manifest_path]["sha256"], capture=True)
        manifest = json.loads(raw, object_pairs_hook=core._unique_json_object)
        pins = dict(EXTRA)
        # Base pins are bound to the verified Entware definition below at install.
        if (set(manifest) != {"schema", "packages", "files"} or manifest["schema"] != 1
                or set(manifest["packages"]) != set(BASE) | set(EXTRA)
                or any(manifest["packages"].get(k) != v[2] for k, v in pins.items())
                or set(entries) != {manifest_path} | {prefix + p for p in manifest["files"]}
                or not set(BINARIES).union(WRAPPERS, ("etc/ca-bundle.crt",),
                    ("opt/lib/" + name for name in LIBS)).issubset(manifest["files"])):
            raise ValueError("The private Git runtime manifest is invalid.")
        zlib_pin = manifest["packages"].get("zlib")
        if (zlib_pin not in (OLD_ZLIB_PACKAGE, ZLIB_PACKAGE_SHA) or
                (zlib_pin == ZLIB_PACKAGE_SHA and
                 manifest["files"].get("opt/lib/libz.so.1") != ZLIB_SHA)):
            raise ValueError("The private Git runtime zlib identity is invalid.")
        for name, digest in manifest["files"].items():
            path = prefix + name
            entry = entries[path]
            if entry["sha256"] != digest or ".." in name.split("/") or name.startswith("/"):
                raise ValueError("The private Git runtime differs from its ownership.")
            reader.read(path, entry["mode"], digest)
    directory = os.path.join(root, "features", OWNER)
    return {"git": os.path.join(directory, "bin", "git"),
            "exec_path": os.path.join(directory, "libexec"),
            "ca": os.path.join(directory, "etc", "ca-bundle.crt")}


def install(manager, core, entware):
    if platform.machine().lower() not in ("armv7l", "armv7"):
        raise ValueError("The private Git runtime requires the verified ARMv7 platform.")
    return manager.transact_static_feature("install", OWNER, version="1.0.0",
        files=payloads(entware, download), confirm=lambda _message: True)
