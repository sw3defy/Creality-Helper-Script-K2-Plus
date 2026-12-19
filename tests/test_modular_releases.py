"""Focused checks for release trust, scoped publication and legacy fallback."""

import importlib.util
import io
import json
from pathlib import Path
import stat
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock
import zipfile

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("stock_first_modular_test", ROOT / "scripts/stock-first-modular.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class Core:
    APP_VERSION = "0.3.85-dev"
    SOURCE_COMPONENTS = {"scripts/stock-first-bootstrap.py": "bin/stock-first-bootstrap.py"}

    @staticmethod
    def load_json_unique(path):
        return json.loads(Path(path).read_text())

    @staticmethod
    def reject_symlink_components(path):
        if Path(path).is_symlink():
            raise RuntimeError("symlink")

    @staticmethod
    def secure_file(path, exact_mode=None):
        if not Path(path).is_file():
            raise RuntimeError("missing")

    @staticmethod
    def _registry_entry(root, relative):
        path = Path(root) / relative
        return {"path": relative, "sha256": mod.digest(path.read_bytes()), "mode": 0o600, "uid": 0, "gid": 0}


def archive(files):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as bundle:
        for name, data in files.items():
            bundle.writestr(name, data)
    return stream.getvalue()


class ModularReleaseTests(unittest.TestCase):
    def test_git_core_uses_frozen_source_for_canonical_paths(self):
        commit = "a" * 40
        source = "scripts/stock-first-companions.py"
        body = b"frozen compatibility code"
        manifest = {"files": {source: mod.digest(body)}}
        core = SimpleNamespace(SOURCE_COMPONENTS={source: "scripts/stock-first-companions.py"},
                               REGISTRY_NAME="registry.json", CORE_FEATURE_ID="core",
                               load_json_unique=lambda _path: {"features": {"core": {"owned_paths": []}}})
        calls = []
        def git(_git, _root, args):
            calls.append(args)
            if args[0] == "rev-parse":
                return commit.encode()
            if args[0] == "ls-tree":
                return ("core/legacy/" + source + "\n").encode()
            if args[0] == "show" and args[1].endswith(":manifests/releases/core.json"):
                return json.dumps(manifest).encode()
            if args == ["show", commit + ":core/legacy/" + source]:
                return body
            return b""
        with tempfile.TemporaryDirectory() as root, mock.patch.object(mod, "_git", side_effect=git):
            mod.git_core(root, root, core, {"commit": commit, "manifest": manifest}, "git")
            self.assertEqual((Path(root) / source).read_bytes(), body)

    def test_pinned_upstream_download_is_scoped_and_removed(self):
        with tempfile.TemporaryDirectory() as root:
            install = Path(root) / "install"
            install.mkdir()
            payload = b"verified upstream asset"
            with mod.official_payload(str(install), Core, "fluidd", "1.38.1", mod.digest(payload),
                                      get=lambda *_args: payload) as path:
                self.assertEqual(Path(path).read_bytes(), payload)
            self.assertFalse(Path(path).exists())
            with self.assertRaises(ValueError):
                with mod.official_payload(str(install), Core, "fluidd", "1.38.1", mod.digest(payload),
                                          get=lambda *_args: b"modified"):
                    self.fail("An unverified package was accepted")

    def test_core_archive_fallback_and_component_identity(self):
        files = {"scripts/stock-first-bootstrap.py": b"core", "development-install.sh": b"launcher"}
        data = archive(files)
        manifest = {"schema": 1, "component": "core", "version": Core.APP_VERSION,
                    "minimum_core": None, "requires": [],
                    "files": {path: mod.digest(body) for path, body in files.items()},
                    "archive": "core-0.3.85-dev.zip", "archive_sha256": mod.digest(data),
                    "archive_size": len(data)}
        with tempfile.TemporaryDirectory() as root:
            install = Path(root) / "install"
            install.mkdir()
            def failed_git(stage, *_args):
                (Path(stage) / "partial").write_bytes(b"incomplete")
                raise RuntimeError("Git unavailable")
            with mock.patch.object(mod, "git_core", side_effect=failed_git):
                with mod.prepare_core(str(install), Core, {"manifest": manifest, "tag": "test"},
                                      git="git", get=lambda *_args: data) as stage:
                    self.assertFalse((Path(stage) / "partial").exists())
                    self.assertEqual((Path(stage) / "scripts/stock-first-bootstrap.py").read_bytes(), b"core")
            expected = [["scripts/stock-first-bootstrap.py", mod.digest(b"core")]]
            self.assertEqual(mod.component_digest(manifest),
                             mod.digest(json.dumps(expected, separators=(",", ":")).encode()))

    def test_exact_inventory_rejects_traversal_and_changed_bytes(self):
        files = {"scripts/example.py": b"safe"}
        self.assertEqual(mod.unpack(archive(files), {k: mod.digest(v) for k, v in files.items()}), files)
        with self.assertRaises(ValueError):
            mod.unpack(archive({"../escape": b"bad"}), {"scripts/example.py": mod.digest(b"bad")})
        with self.assertRaises(ValueError):
            mod.unpack(archive(files), {"scripts/example.py": mod.digest(b"changed")})
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, "w") as bundle:
            entry = zipfile.ZipInfo("scripts/example.py")
            entry.external_attr = (stat.S_IFLNK | 0o777) << 16
            bundle.writestr(entry, b"target")
        with self.assertRaises(ValueError):
            mod.unpack(stream.getvalue(), {"scripts/example.py": mod.digest(b"target")})

    def test_manifest_binds_paths_version_and_dependencies(self):
        files = {p: mod.digest(b"x") for p in mod.MODULES["timelapse"]}
        manifest = mod.module_manifest("timelapse", "1.0.0", Core.APP_VERSION, files)
        self.assertEqual(manifest["requires"], ["camera"])
        with self.assertRaises(ValueError):
            mod.module_manifest("timelapse", "1.0.0", Core.APP_VERSION, dict(files, unexpected="0" * 64))
        self.assertLess(mod.version("0.3.85-dev"), mod.version("0.3.85"))
        self.assertFalse(mod.safe_path("scripts/../printer.cfg"))

    def test_release_resolves_tag_to_commit_and_reads_manifest_at_commit(self):
        files = {p: mod.digest(b"x") for p in mod.MODULES["camera"]}
        manifest = dict(mod.module_manifest("camera", "1.0.0", Core.APP_VERSION, files),
                        archive="camera-1.0.0.zip", archive_sha256="1" * 64, archive_size=100)
        commit = "a" * 40
        calls = []
        def get(url, _limit):
            calls.append(url)
            if "releases?" in url:
                return json.dumps([{"tag_name": "feature-camera-v1.0.0", "draft": False,
                                    "prerelease": False}]).encode()
            if "/commits/" in url:
                return json.dumps({"sha": commit}).encode()
            return json.dumps(manifest).encode()
        release = mod.discover("camera", Core, get=get)
        self.assertEqual(release["commit"], commit)
        self.assertIn("/" + commit + "/manifests/releases/camera.json", calls[-1])
        with self.assertRaises(ValueError):
            mod.archive_bytes(release, get=lambda *_args: b"tampered")

    def test_module_resolution_verifies_ownership_and_preserves_core_fallback(self):
        name = "fluidd"
        target = mod.MODULES[name][0]
        contents = {target: b"new bridge"}
        manifest = mod.module_manifest(name, "1.0.0", Core.APP_VERSION,
                                       {target: mod.digest(contents[target])})
        with tempfile.TemporaryDirectory() as root:
            base = "features/module-fluidd/"
            files = {base + "manifest.json": json.dumps(manifest).encode(),
                     base + "files/" + target: contents[target]}
            entries = []
            for path, data in files.items():
                dest = Path(root) / path
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
                entries.append(Core._registry_entry(root, path))
            registry = {"features": {"module-fluidd": {"version": "1.0.0", "transaction_state": "disabled",
                                                        "owned_paths": entries}}}
            self.assertIsNone(mod.resolve(root, Core, {"features": {}}, name, target))
            selected = mod.resolve(root, Core, registry, name, target)
            self.assertEqual(Path(selected).read_bytes(), b"new bridge")
            Path(selected).write_bytes(b"changed")
            with self.assertRaises(ValueError):
                mod.resolve(root, Core, registry, name, target)

    def test_install_writes_only_module_owned_code(self):
        target = mod.MODULES["mainsail"][0]
        files = {target: b"bridge"}
        data = archive(files)
        manifest = dict(mod.module_manifest("mainsail", "1.0.0", Core.APP_VERSION,
                                           {target: mod.digest(files[target])}),
                        archive="mainsail-1.0.0.zip", archive_sha256=mod.digest(data), archive_size=len(data))
        class Manager:
            def __init__(self, root):
                self.app_root, self.call = root, None
            def transact_static_feature(self, *args, **kwargs):
                self.call = (args, kwargs)
                return True
        with tempfile.TemporaryDirectory() as root:
            (Path(root) / "ownership-registry.json").write_text('{"features":{}}')
            Core.REGISTRY_NAME = "ownership-registry.json"
            manager = Manager(root)
            self.assertTrue(mod.install_module(manager, Core, "mainsail", {"manifest": manifest, "tag": "test"},
                                               get=lambda *_args: data))
            self.assertEqual(manager.call[0], ("install", "module-mainsail"))
            self.assertTrue(all(p.startswith("features/module-mainsail/") for p in manager.call[1]["files"]))


if __name__ == "__main__":
    unittest.main()
