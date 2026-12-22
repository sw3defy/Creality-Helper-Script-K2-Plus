#!/usr/bin/env python3
"""Build deterministic owner-release assets and verify their tracked manifests.

Run with --write-manifests when intentionally changing a component release,
then --check --output <directory> from the same commit to produce assets.
Only mapped source files are included; tests, user data and prior packages are
never added. Feature release versions are independent of upstream versions.
"""

import argparse
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import runpy
import stat
import zipfile
import zlib

ROOT = Path(__file__).resolve().parents[1]


def load_module():
    spec = importlib.util.spec_from_file_location("stock_first_modular", ROOT / "scripts/stock-first-modular.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode("utf-8")


def source_bytes(relative):
    path = ROOT / relative
    if path.is_symlink() or not path.is_file():
        raise ValueError("Release source is not a regular file: " + relative)
    data = path.read_bytes()
    # Git stores these source formats with LF on every platform.
    return (data.replace(b"\r\n", b"\n")
            if path.suffix in (".py", ".sh", ".json", ".html", ".css", ".js", ".template") else data)


def archive(files):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as bundle:
        for name, data in sorted(files.items()):
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o700) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            bundle.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    return stream.getvalue()


def build():
    modular = load_module()
    core = runpy.run_path(str(ROOT / "scripts/stock-first-bootstrap.py"), run_name="stock_first_build")
    mapping = core["SOURCE_COMPONENTS"]
    # Core carries a frozen compatibility copy for migration. New feature
    # releases build from the independently maintained source beside it.
    legacy = {source: "core/legacy/" + source for source in mapping
              if (ROOT / "core/legacy" / source).is_file()}
    expected = set().union(*(set(paths) for paths in modular.MODULES.values()))
    inverse = {target: source for source, target in mapping.items() if target in expected}
    if set(inverse) != expected or len(set(mapping.values())) != len(mapping):
        raise ValueError("Feature source mapping differs from the compatibility inventory.")
    versions = json.loads(source_bytes("manifests/feature-versions.json"))
    if set(versions) != set(modular.MODULES):
        raise ValueError("Feature version catalog differs from the module definitions.")
    result = {}
    for component in ("core",) + tuple(sorted(modular.MODULES)):
        if component == "core":
            files = {source: source_bytes(legacy.get(source, source)) for source in mapping}
            files["development-install.sh"] = source_bytes("development-install.sh")
            release_version = core["APP_VERSION"]
            minimum = None
            requires = []
        else:
            files = {target: source_bytes(inverse[target]) for target in modular.MODULES[component]}
            release_version = versions[component]
            minimum = ("0.3.103-dev" if component in ("advanced-macros", "input-shapers", "config-restore")
                       else "0.3.85-dev")
            requires = list(modular.REQUIRES.get(component, ()))
        data = archive(files)
        manifest = {"schema": 1, "component": component, "version": release_version,
                    "minimum_core": minimum, "requires": requires,
                    "files": {name: hashlib.sha256(body).hexdigest() for name, body in sorted(files.items())},
                    "archive": "{}-{}.zip".format(component, release_version),
                    "archive_sha256": hashlib.sha256(data).hexdigest(), "archive_size": len(data)}
        class Core:
            APP_VERSION = core["APP_VERSION"]
        modular.validate_manifest(manifest, component, Core)
        result[component] = (manifest, data)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--write-manifests", action="store_true")
    group.add_argument("--check", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    # zlib-ng and different zlib versions produce different valid deflate
    # bytes. Publish with the canonical stock zlib build, never a local variant.
    canonical_compressor = zlib.ZLIB_RUNTIME_VERSION == "1.3.1"
    if (args.write_manifests or args.output) and not canonical_compressor:
        raise SystemExit("Release artifacts require stock zlib 1.3.1 (use the Linux build environment).")
    releases = build()
    directory = ROOT / "manifests/releases"
    if args.write_manifests:
        directory.mkdir(parents=True, exist_ok=True)
    if args.output:
        args.output.mkdir(parents=True, exist_ok=True)
    for component, (manifest, data) in releases.items():
        path = directory / (component + ".json")
        raw = encoded(manifest)
        if args.write_manifests:
            path.write_bytes(raw)
        else:
            if not path.exists():
                raise SystemExit("Release manifest is missing: " + component)
            tracked = json.loads(path.read_bytes())
            if not canonical_compressor:
                # Check source inventory on other platforms. Archive bytes are
                # checked by the canonical release build and the uploaded asset.
                manifest = dict(manifest, archive_sha256=tracked.get("archive_sha256"),
                                archive_size=tracked.get("archive_size"))
            if tracked != manifest:
                raise SystemExit("Release manifest is out of date: " + component)
        if args.output:
            (args.output / manifest["archive"]).write_bytes(data)
    core = releases["core"][0]
    records = sorted((name, value) for name, value in core["files"].items()
                     if name != "development-install.sh")
    component_digest = hashlib.sha256(json.dumps(records, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    print(json.dumps({"core": core["version"], "archive": core["archive"], "size": core["archive_size"],
                      "sha256": core["archive_sha256"], "component_digest": component_digest,
                      "components": len(releases)}, sort_keys=True))


if __name__ == "__main__":
    import sys
    sys.dont_write_bytecode = True
    main()
