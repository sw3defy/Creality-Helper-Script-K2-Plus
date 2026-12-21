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
    @unittest.skipUnless(__import__("os").name == "posix" and
                         __import__("os").geteuid() == 0 and __import__("shutil").which("git"),
                         "Git checkout ownership fixtures require root on Linux")
    def test_git_fetch_fast_forwards_only_selected_components(self):
        import os
        import subprocess
        import types
        def load(name, relative):
            spec = importlib.util.spec_from_file_location(name, ROOT / relative)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            return module
        bootstrap = load("stock_first_git_test_core", "scripts/stock-first-bootstrap.py")
        git = load("stock_first_git_test", "scripts/stock-first-git-updates.py")
        core = types.SimpleNamespace(**vars(bootstrap))
        core.SOURCE_COMPONENTS = {
            "scripts/stock-first-bootstrap.py": "bin/stock-first-bootstrap.py",
            "scripts/example.py": "scripts/example.py",
        }
        with tempfile.TemporaryDirectory() as root:
            source = Path(root) / "source"
            source.mkdir()
            def run(*args):
                return subprocess.check_output(["git", "-C", str(source), *args],
                    stderr=subprocess.DEVNULL).decode().strip()
            run("init", "-q")
            run("config", "user.email", "fixture@example.invalid")
            run("config", "user.name", "Fixture")
            run("config", "uploadpack.allowFilter", "true")
            run("config", "uploadpack.allowAnySHA1InWant", "true")
            (source / "scripts").mkdir()
            (source / "manifests/releases").mkdir(parents=True)
            (source / "scripts/stock-first-bootstrap.py").write_bytes(b"# bootstrap")
            (source / "scripts/example.py").write_bytes(b"first")
            (source / "unrelated.bin").write_bytes(b"not part of any component")
            def publish(version):
                files = {p: mod.digest((source / p).read_bytes())
                         for p in core.SOURCE_COMPONENTS}
                manifest = {"schema": 1, "component": "core", "version": version,
                    "minimum_core": None, "requires": [], "files": files,
                    "archive": "core-" + version + ".zip", "archive_sha256": "1" * 64,
                    "archive_size": 1}
                (source / "manifests/releases/core.json").write_text(json.dumps(manifest))
                run("add", ".")
                run("commit", "-qm", version)
                return {"commit": run("rev-parse", "HEAD"), "manifest": manifest}
            first = publish("1.0.0-dev")
            unrelated = run("rev-parse", "HEAD:unrelated.bin")
            runtime = {"git": __import__("shutil").which("git"),
                       "exec_path": subprocess.check_output(["git", "--exec-path"]).decode().strip(),
                       "ca": None}
            store = git.GitStore(core, str(Path(root) / "cache"), runtime,
                                 url=source.as_uri(), protocol="file")
            installed = Path(root) / "installed"
            installed.mkdir(mode=0o700)
            for src, dst in core.SOURCE_COMPONENTS.items():
                path = installed / dst
                path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                path.write_bytes((source / src).read_bytes())
                path.chmod(0o700)
            initial_registry = {"features": {core.CORE_FEATURE_ID: {
                "version": first["manifest"]["version"],
                "owned_paths": [{"path": dst, "mode": 0o700,
                                 "sha256": first["manifest"]["files"][src]}
                                for src, dst in core.SOURCE_COMPONENTS.items()]}}}
            with store.lock():
                repo, selection, _ = store.open("core", first, mod, core,
                    registry=initial_registry, install=str(installed))
                store.committed(repo, first["commit"])
                self.assertEqual(store.read(repo, selection, "scripts/example.py",
                                            mod.digest(b"first"))[1], b"first")
                example = Path(repo) / "scripts/example.py"
                example.write_bytes(b"tampered")
                with self.assertRaisesRegex(ValueError, "changed"):
                    store.read(repo, selection, "scripts/example.py", mod.digest(b"first"))
                example.write_bytes(b"first")
                self.assertIsNone(store._run(repo, "cat-file", "-e", unrelated, check=False))
                unchanged = os.stat(Path(repo) / "scripts/stock-first-bootstrap.py").st_ino
                (source / "scripts/example.py").write_bytes(b"second")
                second = publish("1.0.1-dev")
                registry = {"features": {core.CORE_FEATURE_ID: {
                    "version": first["manifest"]["version"],
                    "owned_paths": [{"path": dst, "sha256": first["manifest"]["files"][src]}
                                    for src, dst in core.SOURCE_COMPONENTS.items()]}}}
                migration = git.GitStore(core, str(Path(root) / "migration-cache"), runtime,
                                         url=source.as_uri(), protocol="file")
                with migration.lock(), mock.patch.object(mod, "_api", return_value={"sha": first["commit"]}):
                    migrated, selected, _ = migration.open("core", second, mod, core,
                        installed_version="1.0.0-dev", registry=initial_registry, install=str(installed))
                    self.assertEqual(migration._run(migrated, "rev-parse", git.INSTALLED_REF).decode().strip(),
                                     first["commit"])
                    self.assertEqual(migration.read(migrated, selected, "scripts/example.py",
                                                    mod.digest(b"second"))[1], b"second")
                    retried, _, _ = migration.open("core", second, mod, core,
                        installed_version="1.0.0-dev", registry=initial_registry, install=str(installed))
                    self.assertEqual(retried, migrated)
                repo, selection, _ = store.open("core", second, mod, core,
                    installed_version="1.0.0-dev", registry=registry)
                self.assertEqual(os.stat(Path(repo) / "scripts/stock-first-bootstrap.py").st_ino, unchanged)
                self.assertEqual(store.read(repo, selection, "scripts/example.py",
                                            mod.digest(b"second"))[1], b"second")
                store.committed(repo, second["commit"])
                (Path(repo) / "scripts/example.py").write_bytes(b"tampered")
                with self.assertRaisesRegex(ValueError, "unexpected changes"):
                    store.open("core", second, mod, core)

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
                                               read_source=lambda path, _digest: files[path]))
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
                {"manifest": manifest, "commit": "a" * 40}, read_source=lambda *_: b"new"))
            self.assertEqual(manager.call[0][0], "module-camera")
            self.assertEqual(set(manager.call[0][1]), {base + "manifest.json", base + "files/" + paths[0]})


if __name__ == "__main__":
    unittest.main()
