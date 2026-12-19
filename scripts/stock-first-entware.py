#!/usr/bin/env python3
"""Pinned, private Entware runtime. Never installs into the system /opt."""

import hashlib
import io
import json
import os
import platform
import posixpath
import stat
import tarfile
import urllib.request

FEED = "https://bin.entware.net/armv7sf-k3.2/"
# Exact upstream feed artifacts; changing any one requires source review.
PACKAGES = {
    "libgcc": ("libgcc_8.4.0-12_armv7-3.2.ipk", 21600, "503a3269d8b6fccfca1b91826e4dd9d0ad57d2298a785393706bf16e957d9f59"),
    "libc": ("libc_2.27-12_armv7-3.2.ipk", 1238514, "fed67de7772bca072c0debdb977385db0dc1ba7db62d3fd9c41fc78510a12657"),
    "libssp": ("libssp_8.4.0-12_armv7-3.2.ipk", 3725, "6d55786fdda315aaaddd13d11db816342fa6ab2bd094ae9b1521f8fceab1a1f3"),
    "libpthread": ("libpthread_2.27-12_armv7-3.2.ipk", 40379, "c42aaf875142606e875b1826d3a368fc2b3f37266353beb389e8b9e0a10c3dca"),
    "librt": ("librt_2.27-12_armv7-3.2.ipk", 12301, "9fd87a9cae978ffa16d2bcce4a51692baa849c88f4c692f59dbdd8c53478b2ac"),
    "libstdcpp": ("libstdcpp_8.4.0-12_armv7-3.2.ipk", 336347, "92dc26f412b2224d338eea1c09f4cf842d589328f662c7b7868eaa2d74d9613e"),
    "opkg": ("opkg_2025.11.05~80503d94-1_armv7-3.2.ipk", 375097, "af61f7cd3e6695551476984a282f6f83bef2c53265fc9751e359f5138b34ccf6"),
    "zlib": ("zlib_2.3.3-2_armv7-3.2.ipk", 62995, "384d1850d83df086d6f5cc34952ebb4c8dcab55fc452db490d0e7a8064abc509"),
    "libopenssl": ("libopenssl_3.5.9-3_armv7-3.2.ipk", 2081952, "08b1f7d6a328f995467c34f5f057869fde714e4eeff03bd5443e38a86c2b41e1"),
    "git": ("git_2.50.1-2_armv7-3.2.ipk", 5844739, "61e9f70259279fa0cde97cac1483d58eb75b6552166bb9b72184b44afa1aca66"),
}
BASE = ("libgcc", "libc", "libssp", "libpthread", "librt", "libstdcpp", "opkg")
GIT = BASE + ("zlib", "libopenssl", "git")
GIT_AGE = GIT + ("age",)
AGE_URL = "https://github.com/FiloSottile/age/releases/download/v1.4.0/age-v1.4.0-linux-arm.tar.gz"
AGE_SHA256 = "691d0d9800eaea8842a3e532c1d35e1cebe1f63c604255887dc8d54c06dafbd5"
AGE_BINARY_SHA256 = "e20b9b31da79f638ab43aee5b33ba179b275cb5a3bf0e257fb29c9cc6374d9c7"
AGE_SIZE = 19061921
MAX_EXPANDED = 64 * 1024 * 1024
MANIFEST = "features/entware/manifest.json"


def compatible(machine=None):
    return (machine or platform.machine()).lower() in ("armv7l", "armv7")


def _download(name):
    filename, size, digest = PACKAGES[name]
    with urllib.request.urlopen(FEED + filename, timeout=30) as response:
        if response.geturl() != FEED + filename:
            raise ValueError("The package source redirected unexpectedly.")
        data = response.read(size + 1)
    if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("The pinned Entware package failed verification: " + name)
    return data


def _name(value):
    value = value.removeprefix("./") if hasattr(str, "removeprefix") else (
        value[2:] if value.startswith("./") else value)
    if (not value.startswith("opt/") or "\\" in value or
            any(part in ("", ".", "..") for part in value.split("/"))):
        raise ValueError("An Entware member is outside the private prefix.")
    return value


def _members(data):
    """Read package data without extracting paths or executing maintainer scripts."""
    files, links = {}, {}
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as outer:
        members = [m for m in outer.getmembers() if m.name == "./data.tar.gz"]
        if len(members) != 1 or members[0].size > MAX_EXPANDED:
            raise ValueError("Invalid Entware package container.")
        payload = outer.extractfile(members[0]).read(MAX_EXPANDED + 1)
    with tarfile.open(fileobj=io.BytesIO(payload), mode="r:gz") as archive:
        total = 0
        for member in archive:
            if member.isdir():
                continue
            name = _name(member.name)
            if name in files or name in links:
                raise ValueError("Duplicate Entware package member.")
            if member.issym():
                target = member.linkname
                if target.startswith("/") or "\\" in target:
                    raise ValueError("Invalid Entware link.")
                target = posixpath.normpath(posixpath.join(posixpath.dirname(name), target))
                links[name] = _name(target)
            elif member.isfile():
                total += member.size
                if member.size < 0 or total > MAX_EXPANDED:
                    raise ValueError("Entware package exceeds its expanded size limit.")
                files[name] = archive.extractfile(member).read()
            else:
                raise ValueError("Unsupported Entware package member.")
    return files, links


def age_payload(raw):
    """Extract only the pinned upstream age executable and its license."""
    if len(raw) != AGE_SIZE or hashlib.sha256(raw).hexdigest() != AGE_SHA256:
        raise ValueError("The age release differs from its pin.")
    result = {}
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as archive:
        for source, target in (("age/age", "opt/bin/age"), ("age/LICENSE", "opt/etc/age-LICENSE")):
            members = [m for m in archive.getmembers() if m.name == source and m.isfile()]
            if len(members) != 1 or members[0].size > 16 * 1024 * 1024:
                raise ValueError("The age release has an unexpected layout.")
            data = archive.extractfile(members[0]).read()
            if source == "age/age" and (hashlib.sha256(data).hexdigest() != AGE_BINARY_SHA256
                    or data[:6] != b"\x7fELF\x01\x01" or int.from_bytes(data[18:20], "little") != 40):
                raise ValueError("The age executable is not the pinned ARM binary.")
            result["features/entware/" + target] = (
                data, hashlib.sha256(data).hexdigest(), 0o700 if source == "age/age" else 0o600)
    return result


def _download_age():
    with urllib.request.urlopen(AGE_URL, timeout=60) as response:
        if not response.geturl().startswith("https://"):
            raise ValueError("The age download redirected to an insecure address.")
        return response.read(AGE_SIZE + 1)


def build_payloads(with_git=False, fetch=_download, with_age=False, fetch_age=_download_age):
    """Return exact regular-file payloads for a scoped feature transaction."""
    if with_age and not with_git:
        raise ValueError("The encryption option requires the Git package set.")
    selected = GIT_AGE if with_age else GIT if with_git else BASE
    files, links = {}, {}
    for package in (GIT if with_git else BASE):
        raw = fetch(package)
        _filename, size, digest = PACKAGES[package]
        if len(raw) != size or hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError("An Entware package differs from its pin.")
        new_files, new_links = _members(raw)
        for name, value in new_files.items():
            if name in files or name in links:
                raise ValueError("Conflicting Entware package members.")
            files[name] = value
        for name, value in new_links.items():
            if name in files or name in links:
                raise ValueError("Conflicting Entware package links.")
            links[name] = value

    def resolve(name):
        seen = set()
        while name in links:
            if name in seen:
                raise ValueError("Circular Entware link.")
            seen.add(name)
            name = links[name]
        if name not in files:
            raise ValueError("Missing Entware link target.")
        return files[name]

    chosen = {name for name in set(files) | set(links)
              if name.startswith("opt/lib/") and "/" not in name[len("opt/lib/"):]
              and ".so" in name}
    chosen.update(("opt/bin/opkg", "opt/etc/nsswitch.conf"))
    if with_git:
        chosen.add("opt/bin/git")
    result = {}
    for name in sorted(chosen):
        data = resolve(name)
        executable = name.startswith("opt/bin/") or "/ld-" in name or "/ld-linux" in name
        if name.startswith("opt/bin/") and (len(data) < 20 or data[:5] != b"\x7fELF\x01"
                or int.from_bytes(data[18:20], "little") != 40):
            raise ValueError("Entware executable is not 32-bit ARM ELF.")
        path = "features/entware/" + name
        result[path] = (data, hashlib.sha256(data).hexdigest(), 0o700 if executable else 0o600)
    manifest = json.dumps({"schema": 1, "packages": list(selected)}, sort_keys=True).encode()
    result[MANIFEST] = (manifest, hashlib.sha256(manifest).hexdigest(), 0o600)
    if with_age:
        result.update(age_payload(fetch_age()))
    return result


def has_git(packages):
    return packages in (list(GIT), list(GIT_AGE))


def age_executable(root, registry):
    feature = registry["features"].get("entware", {})
    entries = feature.get("owned_paths", [])
    manifest = next((e for e in entries if e["path"] == MANIFEST), None)
    binary = next((e for e in entries if e["path"] == "features/entware/opt/bin/age"), None)
    if (not manifest or not binary or json.loads(_owned_bytes(root, manifest)).get("packages")
            != list(GIT_AGE) or binary["sha256"] != AGE_BINARY_SHA256 or binary["mode"] != 0o700):
        raise ValueError("Install the optional verified age encryption package in Option 14.")
    _owned_bytes(root, binary)
    return os.path.join(root, *binary["path"].split("/"))


def _owned_bytes(root, entry):
    path = os.path.join(root, *entry["path"].split("/"))
    if os.path.realpath(path) != path:
        raise ValueError("Entware ownership contains a link.")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or
                (info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)) !=
                (0, 0, entry["mode"]) or info.st_size > MAX_EXPANDED):
            raise ValueError("Entware ownership metadata differs.")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            data = stream.read(MAX_EXPANDED + 1)
        if hashlib.sha256(data).hexdigest() != entry["sha256"]:
            raise ValueError("Entware content differs from ownership.")
        return data
    finally:
        os.close(fd)


def _enter_git_sandbox(stage, libc):
    """Bind only the kernel random device in a child-only mount namespace."""
    def checked(result):
        if result:
            import ctypes
            raise OSError(ctypes.get_errno(), "Private Git namespace setup failed.")

    checked(libc.unshare(0x00020000))  # CLONE_NEWNS
    # Prevent any mount propagation back to the printer's namespace.
    checked(libc.mount(None, b"/", None, 0x4000 | 0x40000, None))  # MS_REC | MS_PRIVATE
    target = os.fsencode(os.path.join(stage, "dev", "urandom"))
    checked(libc.mount(b"/dev/urandom", target, None, 0x1000, None))  # MS_BIND
    checked(libc.mount(None, target, None, 0x1000 | 0x20 | 1, None))  # bind, remount, readonly
    device = os.lstat(os.fsdecode(target))
    if (not stat.S_ISCHR(device.st_mode) or device.st_rdev != os.makedev(1, 9) or
            not os.statvfs(os.fsdecode(target)).f_flag & os.ST_RDONLY):
        raise ValueError("The private Git random device is not read-only.")
    os.chroot(stage)
    os.chdir("/")


def git_sandbox(root, registry, stage):
    """Copy the verified runtime into a disposable, isolated Git chroot."""
    feature = registry["features"].get("entware")
    if not feature or not compatible() or not hasattr(os, "chroot"):
        raise ValueError("The private ARMv7 Entware runtime is unavailable.")
    entries = feature["owned_paths"]
    manifest_entry = next((e for e in entries if e["path"] == MANIFEST), None)
    if not manifest_entry:
        raise ValueError("Entware manifest is missing.")
    manifest = json.loads(_owned_bytes(root, manifest_entry))
    if (not isinstance(manifest, dict) or manifest.get("schema") != 1
            or not has_git(manifest.get("packages"))):
        raise ValueError("Install the optional verified Entware Git package first.")
    prefix = "features/entware/"
    for entry in entries:
        name = entry["path"]
        if name == MANIFEST:
            continue
        if not name.startswith(prefix) or _name(name[len(prefix):]) != name[len(prefix):]:
            raise ValueError("Invalid Entware ownership path.")
        target = os.path.join(stage, *name[len(prefix):].split("/"))
        os.makedirs(os.path.dirname(target), mode=0o700, exist_ok=True)
        data = _owned_bytes(root, entry)
        with open(target, "xb") as stream:
            os.fchmod(stream.fileno(), entry["mode"])
            stream.write(data)
    for name in ("tmp", "dev", "work"):
        os.mkdir(os.path.join(stage, name), 0o700)
    for name in ("dev/null", "opt/etc/stock-first-empty.gitconfig"):
        with open(os.path.join(stage, name), "xb") as stream:
            os.fchmod(stream.fileno(), 0o600)
    if not os.path.isfile(os.path.join(stage, "opt", "bin", "git")):
        raise ValueError("The private Git executable is missing.")

    device = os.lstat("/dev/urandom")
    if not stat.S_ISCHR(device.st_mode) or device.st_rdev != os.makedev(1, 9):
        raise ValueError("The native random device is unavailable.")
    with open(os.path.join(stage, "dev", "urandom"), "xb") as stream:
        os.fchmod(stream.fileno(), 0o400)
    # Configure the syscall bindings before fork. No mount survives the child.
    import ctypes
    libc = ctypes.CDLL(None, use_errno=True)
    libc.unshare.argtypes = [ctypes.c_int]
    libc.mount.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p,
                           ctypes.c_ulong, ctypes.c_void_p]

    def enter():
        _enter_git_sandbox(stage, libc)

    return enter
