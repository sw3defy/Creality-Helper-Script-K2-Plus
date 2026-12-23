"""Focused Linux check of the direct checkout and its interrupted fast-forward."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import types
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


@unittest.skipUnless(os.name == "posix" and hasattr(os, "geteuid") and os.geteuid() == 0,
                     "direct checkout ownership checks require Linux root")
class DirectCheckoutTest(unittest.TestCase):
    def test_menu_initializes_site_before_using_existing_bootstrap(self):
        menu = module("direct_menu_site_test", "scripts/stock-first-menu.py")
        bootstrap = object()
        with mock.patch.object(menu, "sys", types.SimpleNamespace(
                flags=types.SimpleNamespace(no_site=1))), mock.patch("site.main") as initialize:
            self.assertIs(menu._load_operation_engine("/fixture", bootstrap), bootstrap)
            self.assertIs(menu._load_operation_engine("/fixture", bootstrap), bootstrap)
        initialize.assert_called_once_with()

    def test_core_discovery_defers_and_verifies_pinned_manifest(self):
        library = module("direct_discovery_test", "scripts/stock-first-modular.py")
        direct = module("direct_deferred_test", "scripts/stock-first-direct.py")
        git = module("direct_manifest_test", "scripts/stock-first-git-updates.py")
        commit = "a" * 40
        urls = []

        def get(url, _limit):
            urls.append(url)
            value = ([{"tag_name": "core-v0.3.97-dev", "draft": False, "prerelease": True}]
                     if "/releases?" in url else {"sha": commit})
            return json.dumps(value).encode()

        release = library.discover("core", types.SimpleNamespace(), get=get,
                                   allow_development=True, git_core=True)
        self.assertEqual(len(urls), 2)
        self.assertFalse(any("raw.githubusercontent.com" in url for url in urls))
        self.assertIsNone(release["manifest"])
        store = direct.DirectStore.__new__(direct.DirectStore)
        store.core = None
        store.transport = types.SimpleNamespace(core_headers=lambda *_: {},
            manifest=lambda *a, **k: {"version": "0.3.98-dev"})
        with self.assertRaisesRegex(ValueError, "pinned Git manifest"):
            store._record("core", release, library, "/fixture")

        transport = git.GitStore.__new__(git.GitStore)
        transport._run = mock.Mock(side_effect=[b"3\n", b"bad"])
        oid = hashlib.sha1(b"blob 3\0abc").hexdigest()
        with self.assertRaisesRegex(ValueError, "manifest changed"):
            transport.manifest("/fixture", commit, "core", library, None,
                               headers={"manifests/releases/core.json": oid})

    def test_selected_menu_module_is_read_once(self):
        menu = module("direct_menu_test", "scripts/stock-first-menu.py")
        source = "/state/core/scripts/example.py"
        direct = types.SimpleNamespace(APP="/app", STATE="/state",
            selection=lambda: {"components": {"core": {"files": {
                "scripts/example.py": {"path": "scripts/example.py"}}}}},
            read_selected=mock.Mock(return_value=(source, b"value = 42\n")))
        with mock.patch.dict(menu.sys.modules, {"stock_first_direct_loader": direct}):
            loaded = menu._load_direct("/app/scripts/example.py", "selected_example")
        direct.read_selected.assert_called_once_with(source)
        self.assertEqual(loaded.value, 42)
        self.assertEqual(loaded.__file__, "/app/scripts/example.py")

    def test_native_boundary_rejects_changed_code(self):
        direct = module("direct_boundary_test", "scripts/stock-first-direct.py")
        entry = {"path": "scripts/integrity/stock-integrity-check.py"}
        registry = {"features": {"core": {"owned_paths": [entry]}}}
        checker = types.SimpleNamespace(metadata=lambda _path: {"sha256": "changed"})
        core = types.SimpleNamespace(REGISTRY_NAME="registry", CORE_FEATURE_ID="core",
            load_json_unique=lambda _path: registry, validate_registry_data=lambda *a, **k: None,
            _registry_entry=lambda *_args: entry, _import_module=lambda *_args: checker)
        with self.assertRaisesRegex(ValueError, "protected native execution file"):
            direct.native_boundary(core, "/fixture", {"/native/file": {"sha256": "expected"}})

    def test_native_evidence_is_limited_to_live_file_and_mount(self):
        direct = module("direct_evidence_test", "scripts/stock-first-direct.py")
        checker = types.SimpleNamespace(check_parents=lambda _path: None)
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "native.py"
            path.write_bytes(b"first")
            evidence = {}
            with mock.patch.object(direct, "_native_mount", return_value=(1, 2, 3)) as mount, \
                    mock.patch.object(direct, "_native_digest", wraps=direct._native_digest) as digest:
                first, proof = direct._native_file_metadata(str(path), checker, evidence)
                evidence[str(path)] = proof
                self.assertEqual(direct._native_file_metadata(str(path), checker, evidence)[0], first)
                self.assertEqual(digest.call_count, 1)
                mount.return_value = (1, 2, 4)
                direct._native_file_metadata(str(path), checker, evidence)
                self.assertEqual(digest.call_count, 2)
                mount.return_value = None
                direct._native_file_metadata(str(path), checker, evidence)
                self.assertEqual(digest.call_count, 3)
                mount.return_value = (1, 2, 3)
                replacement = path.with_suffix(".new")
                replacement.write_bytes(b"other")
                os.replace(replacement, path)
                changed, _ = direct._native_file_metadata(str(path), checker, evidence)
                self.assertNotEqual(changed["sha256"], first["sha256"])
                self.assertEqual(digest.call_count, 4)
            path.unlink()
            path.symlink_to("missing")
            with self.assertRaises(OSError):
                direct._native_file_metadata(str(path), checker, evidence)

    def test_direct_import_reads_selected_source_once(self):
        core = module("direct_import_test", "scripts/stock-first-bootstrap.py")
        source = "/state/core/scripts/example.py"
        direct = types.SimpleNamespace(APP="/app", STATE="/state",
            selection=lambda: {"components": {"core": {"files": {
                "scripts/example.py": {"path": "scripts/example.py"}}}}},
            read_selected=mock.Mock(return_value=(source, b"value = 42\n")))
        with mock.patch.dict(core.sys.modules, {"stock_first_direct_loader": direct}):
            loaded = core._import_module("/app/scripts/example.py", "selected_example")
        direct.read_selected.assert_called_once_with(source)
        self.assertEqual((loaded.value, loaded.__file__), (42, "/app/scripts/example.py"))

    def test_incoming_bootstrap_rejects_wrong_digest_before_parsing(self):
        library = module("direct_bootstrap_digest_test", "scripts/stock-first-modular.py")
        with self.assertRaisesRegex(ValueError, "incoming bootstrap differs"):
            library._incoming_bootstrap(b"not valid Python (", {}, None, "fixture.py",
                                        direct=True, expected_digest="0" * 64)

    def test_native_identity_uses_verified_reference(self):
        direct = module("direct_reference_test", "scripts/stock-first-direct.py")
        entry = {"path": "scripts/integrity/stock-integrity-check.py"}
        registry = {"features": {"core": {"owned_paths": [entry]}}}
        files = {path: {"type": "file"} for path in direct.NATIVE_BOUNDARY}
        baseline = {"firmware": files}
        approved = {"build_fingerprint": "fixture"}
        checker = types.SimpleNamespace(
            approved_baseline=mock.Mock(return_value=baseline), metadata=files.__getitem__)
        core = types.SimpleNamespace(
            REGISTRY_NAME="registry", CORE_FEATURE_ID="core", APPROVED_DIR="references",
            REFERENCE_FILES=("baseline.json", "baseline.sha256"),
            load_json_unique=lambda _path: registry, validate_registry_data=lambda *a, **k: None,
            _registry_entry=lambda *_args: entry, _import_module=lambda *_args: checker,
            secure_file=lambda _path: None,
            _approved_identity_from_data=mock.Mock(return_value=approved))
        boundary, identity = direct.native_boundary(core, "/fixture", with_identity=True)
        self.assertEqual(boundary, files)
        self.assertEqual(identity, approved)
        checker.approved_baseline.assert_called_once()
        core._approved_identity_from_data.assert_called_once_with(baseline)
        with self.assertRaisesRegex(ValueError, "approved reference"):
            direct.native_boundary(core, "/fixture", files, with_identity=True)

    def test_fast_forward_rollback_and_interrupted_recovery(self):
        core = module("direct_test_core", "scripts/stock-first-bootstrap.py")
        git_updates = module("direct_test_git", "scripts/stock-first-git-updates.py")
        library = module("direct_test_library", "scripts/stock-first-modular.py")
        direct = module("direct_test_engine", "scripts/stock-first-direct.py")
        mapping = {"scripts/stock-first-bootstrap.py": "bin/stock-first-bootstrap.py",
                   "scripts/example.py": "scripts/example.py",
                   "scripts/stock-first-shaper-analysis.py": "scripts/stock-first-shaper-analysis.py"}
        core.SOURCE_COMPONENTS = mapping
        core.APP_VERSION = "0.3.93-dev"
        core.RECOVERY_STORE = "approved-recovery-v96"
        core.RECOVERY_SUPPORT = ()
        core.DIRECT_RECOVERY_PROTOCOL = 1
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            remote = root / "remote"
            remote.mkdir()

            def git(*args):
                return subprocess.check_output(["git", "-C", str(remote), *args],
                                               stderr=subprocess.DEVNULL).decode().strip()

            git("init", "-q")
            git("config", "user.name", "Fixture")
            git("config", "user.email", "fixture@example.invalid")
            git("config", "uploadpack.allowFilter", "true")
            git("config", "uploadpack.allowAnySHA1InWant", "true")

            def release(version, content):
                scripts = remote / "scripts"
                scripts.mkdir(exist_ok=True)
                (scripts / "stock-first-bootstrap.py").write_text(
                    "APP_VERSION = {!r}\nSOURCE_COMPONENTS = {!r}\n"
                    "RECOVERY_STORE = 'approved-recovery-v96'\nRECOVERY_SUPPORT = ()\n"
                    "DIRECT_RECOVERY_PROTOCOL = 1\n".format(version, mapping))
                (scripts / "example.py").write_text(content)
                (scripts / "stock-first-shaper-analysis.py").write_text(content)
                files = {path: hashlib.sha256((remote / path).read_bytes()).hexdigest()
                         for path in mapping}
                manifest = {"schema": 1, "component": "core", "version": version,
                            "minimum_core": None, "requires": [], "files": files,
                            "archive": "core-" + version + ".zip",
                            "archive_sha256": "a" * 64, "archive_size": 1}
                dest = remote / "manifests" / "releases"
                dest.mkdir(parents=True, exist_ok=True)
                (dest / "core.json").write_text(json.dumps(manifest))
                feature = {"schema": 1, "component": "input-shapers", "version":
                           "1.0.0" if content == "first\n" else "1.0.1",
                           "minimum_core": "0.3.85-dev", "requires": [],
                           "files": {"scripts/stock-first-shaper-analysis.py":
                                     hashlib.sha256(content.encode()).hexdigest()},
                           "archive": "input-shapers-" + ("1.0.0" if content == "first\n" else "1.0.1") + ".zip",
                           "archive_sha256": "a" * 64, "archive_size": 1}
                (dest / "input-shapers.json").write_text(json.dumps(feature))
                git("add", ".")
                git("commit", "-qm", version)
                return {"commit": git("rev-parse", "HEAD"), "manifest": manifest, "feature": feature}

            first = release("0.3.93-dev", "first\n")
            runtime = {"git": "/usr/bin/git", "exec_path": git("--exec-path")}
            state = root / "state"
            store = direct.DirectStore(core, git_updates, str(state), runtime)
            store.transport.url = remote.as_uri()
            store.transport.protocol = "file"
            with store.lock(initialize=True):
                self.assertTrue(store.activate("core", first, library, migrate=True))
                second = release("0.3.94-dev", "second\n")
                with mock.patch.object(store.transport, "_ensure_blobs",
                                       wraps=store.transport._ensure_blobs) as ensure:
                    deferred = {"commit": second["commit"], "tag": "core-v0.3.94-dev",
                                "manifest": None}
                    self.assertTrue(store.activate("core", deferred, library))
                self.assertEqual(ensure.call_count, 2)
                headers, remaining = (set(call.args[1]) for call in ensure.call_args_list)
                self.assertEqual(len(headers), 2)
                self.assertTrue(headers.isdisjoint(remaining))
                self.assertEqual((state / "core/scripts/example.py").read_text(), "second\n")
                self.assertTrue(store.rollback("core"))
                self.assertEqual((state / "core/scripts/example.py").read_text(), "first\n")
                before = store.receipt()["components"]["core"]
                after, selection = store._record("core", second, library, store.repo("core"))
                direct._json(core, str(state / "transaction.json"),
                             {"schema": 1, "component": "core", "before": before, "after": after})
                store.transport.checkout(store.repo("core"), second["commit"], selection, "core")
                # A power loss can leave Git's index lock after the controller exits.
                lock = state / "core/.git/index.lock"
                lock.write_bytes(b"interrupted")
                lock.chmod(0o600)
                store.resume(library)
                self.assertEqual((state / "core/scripts/example.py").read_text(), "first\n")
                self.assertFalse(lock.exists())
                self.assertFalse((state / "transaction.json").exists())
                install = root / "install"
                install.mkdir(mode=0o700)
                registry = install / core.REGISTRY_NAME
                registry.write_text('{"features":{}}')
                registry.chmod(0o600)
                with mock.patch.object(core, "validate_registry_data"):
                    self.assertTrue(store.initialize_feature("input-shapers", library, str(install)))
                self.assertTrue(store.activate("input-shapers", {
                    "commit": second["commit"], "manifest": second["feature"]}, library))
                self.assertTrue(store.rollback("input-shapers"))
                self.assertEqual((state / "input-shapers/scripts/stock-first-shaper-analysis.py").read_text(),
                                 "first\n")


class FallbackBaselineTest(unittest.TestCase):
    def test_restore_uses_pinned_legacy_identity(self):
        menu = module("direct_fallback_menu_test", "scripts/stock-first-menu.py")
        core_record = {"commit": "a" * 40, "files": {"restore": {"sha256": "b" * 64}}}
        store = mock.MagicMock()
        store.receipt.return_value = {"components": {"core": core_record}}
        store._prepare_repo.return_value = ("/fixture/restore", True)
        direct = types.SimpleNamespace(DirectStore=mock.Mock(return_value=store),
                                       safety_gate=mock.Mock())
        bootstrap = types.SimpleNamespace(operation_lock=mock.MagicMock())
        with mock.patch.object(menu, "_read_managed_registry", return_value={"features": {}}):
            menu._initialize_restore_baseline(bootstrap, direct, None, None, None, "/fixture/app", None)
        direct.safety_gate.assert_called_once()
        baseline = store._initialize_feature.call_args.args[3]
        self.assertEqual(baseline["commit"], "e55be56f0dc8a3030a21ba8820c9e24d065b0fdc")
        self.assertEqual(baseline["files"], core_record["files"])
        self.assertEqual(core_record["commit"], "a" * 40)
        store._initialize_feature.side_effect = ValueError("unverified")
        with mock.patch.object(menu, "_read_managed_registry", return_value={"features": {}}):
            with self.assertRaisesRegex(ValueError, "unverified"):
                menu._initialize_restore_baseline(bootstrap, direct, None, None, None, "/fixture/app", None)
        store._discard_new_empty_repo.assert_called_once_with("config-restore", "/fixture/restore")
