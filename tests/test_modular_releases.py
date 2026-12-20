"""Focused checks for release trust, scoped publication and legacy fallback."""

import importlib.util
import io
import json
from pathlib import Path
import stat
import tempfile
import unittest
from unittest import mock
import zipfile

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("stock_first_modular_test", ROOT / "scripts/stock-first-modular.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class Core:
    APP_VERSION = "0.3.85-dev"
    REGISTRY_NAME = "ownership-registry.json"
    CORE_FEATURE_ID = "stock-first-core"
    SOURCE_COMPONENTS = {"features/mainsail/server.py": "scripts/stock-first-feature-payload/mainsail-server.py"}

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
    def validate_registry_data(*_args, **_kwargs):
        pass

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
    def test_git_blob_checks_pinned_canonical_or_frozen_content(self):
        commit = "a" * 40
        source = "scripts/stock-first-companions.py"
        body = b"frozen compatibility code"
        calls = []
        def get(url, _limit):
            calls.append(url)
            return body if "/core/legacy/" in url else b"newer source"
        self.assertEqual(mod.git_blob(commit, source, mod.digest(body), get=get), body)
        self.assertEqual(len(calls), 2)
        self.assertTrue(all("/" + commit + "/" in url for url in calls))
        with self.assertRaises(ValueError):
            mod.git_blob(commit, source, mod.digest(body), get=lambda *_: b"tampered")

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

    def test_core_stages_changed_components_and_controls_only(self):
        bootstrap = "scripts/stock-first-bootstrap.py"
        unchanged = "scripts/unchanged.py"
        changed = "scripts/changed.py"
        control = "scripts/stock-first-reference.py"
        mapping = {bootstrap: "bin/stock-first-bootstrap.py", unchanged: unchanged,
                   changed: changed, control: control}
        body = ("APP_VERSION = '0.3.85-dev'\nSOURCE_COMPONENTS = " + repr(mapping) +
                "\nRECOVERY_STORE = 'approved-recovery-v88'\nRECOVERY_SUPPORT = ()\n").encode()
        bodies = {bootstrap: body, unchanged: b"unchanged", changed: b"new", control: b"control"}
        class FixtureCore(Core):
            SOURCE_COMPONENTS = mapping
            @staticmethod
            def _package_literals(tree, names):
                import ast
                return {node.targets[0].id: ast.literal_eval(node.value) for node in tree.body
                        if isinstance(node, ast.Assign) and node.targets[0].id in names}
        files = {path: mod.digest(data) for path, data in bodies.items()}
        files["development-install.sh"] = mod.digest(b"launcher")
        manifest = {"schema": 1, "component": "core", "version": Core.APP_VERSION,
                    "minimum_core": None, "requires": [], "files": files,
                    "archive": "core-0.3.85-dev.zip", "archive_sha256": "1" * 64, "archive_size": 1}
        with tempfile.TemporaryDirectory() as root:
            install = Path(root) / "install"
            install.mkdir()
            (install / Core.REGISTRY_NAME).write_text(json.dumps({"features": {Core.CORE_FEATURE_ID: {
                "owned_paths": [{"path": p, "sha256": files[p]} for p in (unchanged, control)]}}}))
            by_source = {bootstrap: body, changed: b"new"}
            def get(url, _limit):
                return by_source[url.split("/" + "a" * 40 + "/", 1)[1]]
            with mod.prepare_core(str(install), FixtureCore,
                                  {"commit": "a" * 40, "manifest": manifest}, get=get) as (stage, validation):
                self.assertEqual((Path(stage) / bootstrap).read_bytes(), body)
                self.assertEqual((Path(stage) / changed).read_bytes(), b"new")
                self.assertFalse((Path(stage) / unchanged).exists())
                self.assertFalse((Path(stage) / control).exists())
                self.assertEqual(validation[0], mod.digest(body))
                self.assertEqual(validation[2]["SOURCE_COMPONENTS"], mapping)
                with mock.patch.object(mod, "owned_bytes", return_value=body):
                    incoming = mod.load_incoming(stage, FixtureCore, manifest, validation=validation)
                    self.assertEqual(incoming._BOOTSTRAP_VALIDATION, (mod.digest(body), validation[2]))
                    with self.assertRaisesRegex(ValueError, "compiled bootstrap identity"):
                        mod.load_incoming(stage, FixtureCore, manifest,
                                          validation=("0" * 64, validation[1], validation[2]))
            expected = sorted((p, d) for p, d in files.items() if p != "development-install.sh")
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
            manager = Manager(root)
            self.assertTrue(mod.install_module(manager, Core, "mainsail",
                                               {"manifest": manifest, "commit": "a" * 40},
                                               get=lambda *_args: files[target]))
            self.assertEqual(manager.call[0], ("install", "module-mainsail"))
            self.assertTrue(all(p.startswith("features/module-mainsail/") for p in manager.call[1]["files"]))

    def test_existing_module_updates_only_changed_components(self):
        name = "camera"
        paths = mod.MODULES[name]
        class FixtureCore(Core):
            SOURCE_COMPONENTS = {p: p for p in paths}
        old_files = {p: mod.digest(b"old") for p in paths}
        new_files = dict(old_files)
        new_files[paths[0]] = mod.digest(b"new")
        manifest = dict(mod.module_manifest(name, "1.0.1", Core.APP_VERSION, new_files),
                        archive="camera-1.0.1.zip", archive_sha256="1" * 64, archive_size=1)
        base = "features/module-camera/"
        entries = [{"path": base + "manifest.json", "sha256": "0" * 64}]
        entries += [{"path": base + "files/" + p, "sha256": old_files[p]} for p in paths]
        class Manager:
            def __init__(self, root):
                self.app_root, self.call = root, None
            def transact_feature_components(self, *args, **kwargs):
                self.call = (args, kwargs)
                return True
        with tempfile.TemporaryDirectory() as root:
            (Path(root) / Core.REGISTRY_NAME).write_text(json.dumps({"features": {
                "module-camera": {"version": "1.0.0", "transaction_state": "disabled",
                                  "owned_paths": entries}}}))
            manager = Manager(root)
            self.assertTrue(mod.install_module(manager, FixtureCore, name,
                {"manifest": manifest, "commit": "a" * 40}, get=lambda *_: b"new"))
            self.assertEqual(manager.call[0][0], "module-camera")
            self.assertEqual(set(manager.call[0][1]), {base + "manifest.json", base + "files/" + paths[0]})


if __name__ == "__main__":
    unittest.main()
