#!/usr/bin/env python3
"""One-time, separately authorized repair of the v93 private Git runtime.

Run with --apply only after reviewing the pinned tool and authorizing the
private-runtime update. The installed recovery engine owns the transaction.
"""
import sys

sys.dont_write_bytecode = True

import argparse
import hashlib
import io
import json
import os
import ssl
import stat
import tarfile
import types
import urllib.request

os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

ROOT = "/mnt/UDISK/stock-first-helper"
OWNER = "git-runtime"
PREFIX = "features/git-runtime/"
ZLIB_PATH = PREFIX + "opt/lib/libz.so.1"
MANIFEST_PATH = PREFIX + "manifest.json"
OLD_ZLIB_PACKAGE = "384d1850d83df086d6f5cc34952ebb4c8dcab55fc452db490d0e7a8064abc509"
DEB_URL = ("https://deb.debian.org/debian/pool/main/z/zlib/"
           "zlib1g_1.2.13.dfsg-1_armel.deb")
DEB_SIZE = 73580
DEB_SHA = "e048eb368e45058d2a62449e8a967a4cb336c7af05c9075a9bbd1107c38f627a"
ZLIB_SHA = "af340d9ad1063e7e008edfec063910b0bdbb5f0755ea2e5c7d04933e2fe6a0c1"
DEB_MEMBER = "./lib/arm-linux-gnueabi/libz.so.1.2.13"

# These are the published v93 core's source hashes. Restrict execution to
# those exact installed components before using the existing recovery engine.
CORE_PINS = {
    "bin/stock-first-bootstrap.py": "a545ef55b99eb5491a4c7a5c74f62c047ebf8b9f399ef279231856b8ebf39048",
    "scripts/stock-first-git-runtime.py": "52e3046d92664fa400626ad78797ab18a00f4e3df5abc6ec90b095ffb0c3232b",
    "scripts/stock-first-recovery.py": "2569315e92d263942f315d1a8c9a94c79141ab719716a92b9ebb41832e964b88",
    "scripts/stock-first-ui.py": "390030a35a68f6082dc11adeb7d7d872a40d3affb99548097100e165da36906c",
    "scripts/stock-first-reference.py": "7022c7f325b92618b961aa66b1ed884741b178f6c36a779bf9a80e5f5caf3e59",
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def private_read(root, relative, modes, limit):
    path = os.path.join(root, *relative.split("/"))
    if os.path.realpath(path) != path:
        raise ValueError("An installed path contains a symbolic link.")
    parent = os.path.dirname(path)
    while True:
        info = os.lstat(parent)
        if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_gid != 0
                or stat.S_IMODE(info.st_mode) & 0o022):
            raise ValueError("An installed directory is unsafe.")
        if parent == root:
            break
        parent = os.path.dirname(parent)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | getattr(os, "O_NONBLOCK", 0))
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != 0
                or info.st_gid != 0 or stat.S_IMODE(info.st_mode) not in modes
                or info.st_size > limit):
            raise ValueError("An installed file has unsafe metadata.")
        data = stream.read(limit + 1)
        if len(data) != info.st_size:
            raise ValueError("An installed file changed while reading.")
        return data


def load_core(root, relative, registry):
    entries = [e for e in registry["features"]["stock-first-core"]["owned_paths"]
               if e["path"] == relative]
    if len(entries) != 1:
        raise ValueError("The installed core ownership is incomplete.")
    entry = entries[0]
    if entry["mode"] not in (0o600, 0o700):
        raise ValueError("The installed core permissions are unexpected.")
    data = private_read(root, relative, (entry["mode"],), 8 * 1024 * 1024)
    if entry["sha256"] != CORE_PINS[relative] or sha(data) != CORE_PINS[relative]:
        raise ValueError("This repair requires the exact published v93 core.")
    module = types.ModuleType("stock_first_zlib_repair_" + relative.split("/")[-1])
    module.__file__ = os.path.join(root, relative)
    sys.modules[module.__name__] = module
    try:
        exec(compile(data, module.__file__, "exec", dont_inherit=True), module.__dict__)
    except BaseException:
        sys.modules.pop(module.__name__, None)
        raise
    return module


def extract_zlib(deb):
    if len(deb) != DEB_SIZE or sha(deb) != DEB_SHA or deb[:8] != b"!<arch>\n":
        raise ValueError("The pinned Debian package differs.")
    offset, payload = 8, None
    while offset < len(deb):
        header = deb[offset:offset + 60]
        if len(header) != 60 or header[58:] != b"`\n":
            raise ValueError("Invalid Debian package header.")
        size = int(header[48:58].strip())
        end = offset + 60 + size
        if size < 0 or end > len(deb):
            raise ValueError("Invalid Debian package member.")
        if header[:16].strip().rstrip(b"/") == b"data.tar.xz":
            if payload is not None:
                raise ValueError("Duplicate Debian data archive.")
            payload = deb[offset + 60:end]
        offset = end + (size % 2)
    if payload is None:
        raise ValueError("The Debian data archive is missing.")
    with tarfile.open(fileobj=io.BytesIO(payload), mode="r:xz") as archive:
        members = [m for m in archive.getmembers() if m.name == DEB_MEMBER]
        if len(members) != 1 or not members[0].isfile() or members[0].size != 132752:
            raise ValueError("The pinned zlib member is missing or invalid.")
        data = archive.extractfile(members[0]).read(132753)
    if (sha(data) != ZLIB_SHA or data[:6] != b"\x7fELF\x01\x01"
            or int.from_bytes(data[18:20], "little") != 40):
        raise ValueError("The pinned ARM zlib differs.")
    return data


def download_zlib(ca):
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            raise ValueError("The pinned package redirected.")

    context = ssl.create_default_context(cafile=ca)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect(),
                                        urllib.request.HTTPSHandler(context=context))
    with opener.open(DEB_URL, timeout=30) as response:
        return extract_zlib(response.read(DEB_SIZE + 1))


def replacement(core, root, record, zlib):
    entries = {item["path"]: item for item in record["owned_paths"]}
    if (record["version"] != "1.0.0" or record["transaction_state"] != "disabled"
            or len(entries) != len(record["owned_paths"]) or ZLIB_PATH not in entries
            or MANIFEST_PATH not in entries or any(not p.startswith(PREFIX) for p in entries)):
        raise ValueError("The private Git runtime ownership is unexpected.")
    files = {}
    with core._OwnedTreeReader(root) as reader:
        for path, entry in entries.items():
            _, data = reader.read(path, entry["mode"], entry["sha256"], capture=True)
            files[path] = (data, entry["sha256"], entry["mode"])
    manifest = json.loads(files[MANIFEST_PATH][0], object_pairs_hook=core._unique_json_object)
    if (set(manifest) != {"schema", "packages", "files"} or manifest["schema"] != 1
            or manifest["packages"].get("zlib") != OLD_ZLIB_PACKAGE
            or set(manifest["files"]) != {p[len(PREFIX):] for p in entries if p != MANIFEST_PATH}
            or any(manifest["files"].get(p[len(PREFIX):]) != e["sha256"]
                   for p, e in entries.items() if p != MANIFEST_PATH)):
        raise ValueError("The original private runtime manifest differs.")
    if sha(zlib) != ZLIB_SHA:
        raise ValueError("The replacement zlib differs.")
    files[ZLIB_PATH] = (zlib, ZLIB_SHA, entries[ZLIB_PATH]["mode"])
    manifest["packages"]["zlib"] = DEB_SHA
    manifest["files"][ZLIB_PATH[len(PREFIX):]] = ZLIB_SHA
    data = (json.dumps(manifest, sort_keys=True, separators=(",", ":")) + "\n").encode()
    files[MANIFEST_PATH] = (data, sha(data), entries[MANIFEST_PATH]["mode"])
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="request the guarded private-runtime update")
    args = parser.parse_args()
    if not args.apply:
        print("No changes made. --apply requests a guarded private Git runtime update.")
        return 0
    if not hasattr(os, "geteuid") or os.geteuid() != 0:
        raise ValueError("The guarded repair requires root access on the printer.")
    registry = json.loads(private_read(ROOT, "ownership-registry.json", (0o600,), 16 * 1024 * 1024))
    core = load_core(ROOT, "bin/stock-first-bootstrap.py", registry)
    if core.APP_VERSION != "0.3.90-dev":
        raise ValueError("This repair is limited to the installed v93 core.")
    core.validate_registry_data(registry, ROOT, verify_files=False)
    load_core(ROOT, "scripts/stock-first-reference.py", registry)
    runtime = load_core(ROOT, "scripts/stock-first-git-runtime.py", registry)
    recovery = load_core(ROOT, "scripts/stock-first-recovery.py", registry)
    ui = load_core(ROOT, "scripts/stock-first-ui.py", registry).TerminalUI()
    selected = runtime.installed(core, ROOT, registry)
    if not selected or selected["git"] != os.path.join(ROOT, "features/git-runtime/bin/git"):
        raise ValueError("The expected private Git runtime is not selected.")
    record = registry["features"][OWNER]
    ca = selected["ca"]
    zlib = download_zlib(ca)
    files = replacement(core, ROOT, record, zlib)
    ui.line("Replace only the private Git runtime's zlib and its ownership manifest.")
    manager = recovery.RecoveryManager(ROOT, ui, bootstrap_module=core)

    def confirm_unchanged(message):
        # The recovery engine calls this under its transaction lock.
        path = os.path.join(ROOT, core.REGISTRY_NAME)
        core.secure_file(path)
        current = core.load_json_unique(path)
        for feature in (OWNER, core.CORE_FEATURE_ID):
            if current["features"].get(feature) != registry["features"].get(feature):
                raise ValueError("The installed core or Git runtime changed during preparation.")
        return ui.confirm(message)

    if not manager.transact_static_feature("update", OWNER, version="1.0.0", files=files,
                                           confirm=confirm_unchanged):
        return 1
    ui.status("OK", "Private Git runtime updated through the guarded transaction.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, RuntimeError, tarfile.TarError) as error:
        print("Private Git runtime repair stopped: " + str(error), file=sys.stderr)
        sys.exit(1)
