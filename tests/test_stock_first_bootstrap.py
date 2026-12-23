import importlib.util
import urllib.request
import fcntl
import io
import hashlib
import json
import os
import pathlib
import py_compile
import subprocess
import tarfile
import shutil
import stat
import sys
import tempfile
import types
import unittest
from unittest import mock

TESTS = pathlib.Path(__file__).parent
sys.path.insert(0, str(TESTS))
import test_stock_baseline

BOOTSTRAP_SCRIPT = TESTS.parent / "scripts/stock-first-bootstrap.py"
RECORDED_PHYSICAL_K2_PLUS = {
    "device_tree_models": ("sun8iw20", "sun8iw20", "sun8iw20"),
    "openwrt_version": "21.02-SNAPSHOT",
    "model": "Creality K2 Plus",
    "model_code": "F008",
    "firmware": "1.1.8.0",
    "architecture": "armv7l",
    "platform": "sun8iw20",
    "rom_template": "F008_CR0CN240319C13",
    "build_fingerprint": (
        "394cf7409cbacbd84c15bd148d28c4bcf4946c6f82551070637c659f539a6407"),
    "state": "STANDBY",
}
spec = importlib.util.spec_from_file_location("stock_first_bootstrap", BOOTSTRAP_SCRIPT)
bootstrap = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bootstrap)


class StockFirstBootstrapTests(unittest.TestCase):
    def setUp(self):
        self.fx = test_stock_baseline.Fixture()
        self.udisk = self.fx.root / "udisk"
        self.udisk.mkdir(mode=0o700)
        os.chmod(self.udisk, 0o700)
        self.install = self.udisk / bootstrap.APP_NAME

    def tearDown(self):
        self.fx.close()

    def test_reinstall_selects_retained_reference_without_overwriting(self):
        library = self.udisk / "stock-reference"
        library.mkdir(mode=0o700)
        key = "a" * 64
        older = library / "approved-recovery-v96" / key
        older.mkdir(parents=True, mode=0o700)
        self.assertEqual(bootstrap._retained_reinstall_source(str(library), key), str(older))
        target = library / bootstrap.RECOVERY_STORE / key
        target.mkdir(parents=True, mode=0o700)
        self.assertEqual(bootstrap._retained_reinstall_source(str(library), key), str(target))
        target.rmdir()
        newer = library / "approved-recovery-v100" / key
        newer.mkdir(parents=True, mode=0o700)
        with self.assertRaisesRegex(RuntimeError, "newer or ambiguous"):
            bootstrap._retained_reinstall_source(str(library), key)
        self.assertTrue(older.is_dir())

    def test_pinned_update_rejects_mismatched_component_before_preflight(self):
        ui = mock.Mock()
        with mock.patch.object(bootstrap, "_source_component_identity", return_value=("tree", 1)), \
                mock.patch.object(bootstrap, "_source_package_digest",
                                  return_value=("a" * 64, {})), \
                mock.patch.object(bootstrap, "automatic_preflight") as preflight:
            with self.assertRaisesRegex(RuntimeError, "authorized candidate"):
                bootstrap.update_installation("source", "udisk", "install", "/", ui,
                                              expected_component_digest="b" * 64)
            preflight.assert_not_called()

    def test_update_rechecks_package_identity_after_preflight(self):
        with mock.patch.object(bootstrap, "_source_component_identity",
                               side_effect=[("before", 1), "before", "after"]), \
                mock.patch.object(bootstrap, "_source_package_digest",
                                  return_value=("a" * 64, {})), \
                mock.patch.object(bootstrap, "_validate_recovery_package"):
            with self.assertRaisesRegex(RuntimeError, "changed during preflight"):
                bootstrap.update_installation("source", "udisk", "install", "/", mock.Mock(),
                                              preflight=lambda *_: None)

    def test_bootstrap_loads_ui_module_once_for_terminal_and_logger(self):
        logger = mock.Mock()
        ui_module = types.SimpleNamespace(
            TerminalUI=mock.Mock(return_value=mock.Mock()),
            DiagnosticLogger=mock.Mock(return_value=logger))
        with mock.patch.object(bootstrap.os, "geteuid", return_value=0), \
                mock.patch.object(bootstrap, "reject_symlink_components"), \
                mock.patch.object(bootstrap, "secure_directory"), \
                mock.patch.object(bootstrap, "_diagnostic_root",
                                  return_value="/fixture/diagnostics"), \
                mock.patch.object(bootstrap, "_load_ui",
                                  return_value=ui_module) as load_ui, \
                mock.patch.object(bootstrap, "operation_lock",
                                  return_value=test_stock_baseline.contextlib.nullcontext()), \
                mock.patch.object(bootstrap, "_bootstrap_locked",
                                  return_value="fixture-install"):
            result = bootstrap.bootstrap("/fixture/source", "/fixture/udisk")
        self.assertEqual(result, "fixture-install")
        load_ui.assert_called_once_with("/fixture/source")
        ui_module.TerminalUI.assert_called_once_with()
        ui_module.DiagnosticLogger.assert_called_once()
        logger.close.assert_called_once_with()

    def test_update_checker_accepts_previous_core_layout_before_migration(self):
        self.install_first()
        registry_path = self.install / bootstrap.REGISTRY_NAME
        registry = bootstrap.validate_registry(str(registry_path), str(self.install))
        payload_dir = self.install / "scripts/stock-first-feature-payload"
        old_payloads = {"scripts/stock-first-feature-payload/fluidd-server.py",
                        "scripts/stock-first-feature-payload/mainsail-server.py",
                        "scripts/stock-first-feature-payload/fluidd-mounts.py",
                        "scripts/stock-first-feature-payload/camera-server.py",
                        "scripts/stock-first-feature-payload/camera-gateway.py",
                        "scripts/stock-first-feature-payload/camera-viewer.html",
                        "scripts/stock-first-feature-payload/camera-viewer.css",
                        "scripts/stock-first-feature-payload/camera-viewer.js",
                        "scripts/stock-first-feature-payload/camera-webcam-registry.py",
                        "scripts/stock-first-feature-payload/camera-nginx-routes.py",
                        "scripts/stock-first-feature-payload/camera-go2rtc.yaml.template"} | set(
                            (bootstrap.TIMELAPSE_RECOVERY_SUPPORT | bootstrap.STANDALONE_RECOVERY_SUPPORT))
        for old_payload in old_payloads:
            payload_path = self.install / pathlib.Path(old_payload)
            if payload_path.exists():
                payload_path.unlink()
        if payload_dir.exists():
            payload_dir.rmdir()
        core_feature = registry["features"][bootstrap.CORE_FEATURE_ID]
        core_feature["version"] = "0.3.2-dev"
        core_feature["owned_paths"] = [
            item for item in core_feature["owned_paths"]
            if item["path"] not in old_payloads
        ]
        registry_path.write_text(json.dumps(registry, sort_keys=True, indent=2) + "\n")
        os.chmod(registry_path, 0o600)

        accepted = bootstrap.validate_registry(str(registry_path), str(self.install))
        bootstrap.validate_install_layout(str(self.install), accepted)
        self.assertEqual("0.3.2-dev",
                         accepted["features"][bootstrap.CORE_FEATURE_ID]["version"])
        self.assertNotIn("scripts/stock-first-feature-payload",
                         set(os.path.relpath(path, self.install).replace(os.sep, "/")
                             for path in self.install.rglob("*") if path.is_dir()))

    def test_feature_tree_digest_reuses_just_verified_file_hashes(self):
        tree = self.install / "features" / "fixture"
        tree.mkdir(parents=True, mode=0o700)
        tree.chmod(0o700)
        payload = tree / "config.json"
        payload.write_bytes(b"fixture bytes")
        payload.chmod(0o600)
        digest = hashlib.sha256(payload.read_bytes()).hexdigest()
        expected = bootstrap._feature_tree_digest(str(tree))
        with mock.patch.object(bootstrap, "sha256_file",
                               side_effect=AssertionError("file was hashed twice")):
            actual = bootstrap._feature_tree_digest(
                str(tree), verified_file_digests={"config.json": digest})
        self.assertEqual(actual, expected)
        with self.assertRaisesRegex(RuntimeError, "unregistered file appeared"):
            bootstrap._feature_tree_digest(str(tree), verified_file_digests={})

    def test_feature_relocation_reuses_only_unchanged_verified_metadata(self):
        tree = self.install / "features" / "mainsail"
        tree.mkdir(parents=True, mode=0o700)
        tree.parent.chmod(0o700)
        payload = tree / "settings.json"
        payload.write_bytes(b"verified")
        payload.chmod(0o600)
        stage = self.udisk / "stage"
        stage.mkdir(mode=0o700)
        registry = {"features": {"mainsail": {"owned_paths": [
            {"path": "features/mainsail/settings.json"}]}}}
        digest = bootstrap._feature_tree_digest(str(tree.parent))
        identity = bootstrap._update_tree_metadata_identity(str(tree.parent))
        with mock.patch.object(bootstrap, "_feature_tree_digest",
                               side_effect=AssertionError("payload rehashed")):
            _features, moved = bootstrap._relocate_installed_features(
                str(self.install), str(stage), registry, digest, identity)
        self.assertEqual(moved, digest)
        self.assertEqual((stage / "features/mainsail/settings.json").read_bytes(), b"verified")

        os.rename(stage / "features", self.install / "features")
        identity = bootstrap._update_tree_metadata_identity(str(self.install / "features"))
        rename = os.rename

        def changed_after_rename(source, target):
            rename(source, target)
            (pathlib.Path(target) / "mainsail/settings.json").write_bytes(b"changed")

        with mock.patch.object(bootstrap.os, "rename", side_effect=changed_after_rename):
            with self.assertRaisesRegex(RuntimeError, "changed during core staging"):
                bootstrap._relocate_installed_features(
                    str(self.install), str(stage), registry, digest, identity)

    def test_install_tree_compares_expected_registry_in_the_ownership_pass(self):
        expected = {"schema": 1, "transaction_state": "committed", "features": {}}
        checker = mock.Mock(return_value=0)
        with mock.patch.object(bootstrap, "_verify_install_ownership",
                               return_value=expected) as verify:
            self.assertTrue(bootstrap._verify_install_tree(
                "/fixture/install", checker, expected_registry=expected))
        verify.assert_called_once_with("/fixture/install")
        checker.assert_called_once_with("/fixture/install")

        checker.reset_mock()
        with mock.patch.object(bootstrap, "_verify_install_ownership",
                               return_value={"schema": 1}) as verify:
            self.assertFalse(bootstrap._verify_install_tree(
                "/fixture/install", checker, expected_registry=expected))
        verify.assert_called_once_with("/fixture/install")
        checker.assert_not_called()

    def test_journal_less_update_scan_does_not_audit_without_stages(self):
        self.install_first()
        with mock.patch.object(bootstrap, "_tree_valid_safely",
                               side_effect=AssertionError("no stage means no tree audit")):
            self.assertIsNone(bootstrap._recover_interrupted_updates(
                str(self.udisk), str(self.install)))

    def test_journal_less_update_preserves_old_stages_without_full_audit_when_current_is_owned(self):
        self.install_first()
        old_stage = self.udisk / ".stock-first-update-retained-review"
        old_stage.mkdir(mode=0o700)
        (old_stage / "review.txt").write_text("preserve for review\n")
        with mock.patch.object(bootstrap, "_tree_valid_safely",
                               side_effect=AssertionError(
                                   "healthy current install must not audit retained stages")):
            self.assertIsNone(bootstrap._recover_interrupted_updates(
                str(self.udisk), str(self.install)))
        self.assertTrue(old_stage.is_dir())
        self.assertEqual("preserve for review\n",
                         (old_stage / "review.txt").read_text())

    def test_feature_tree_digest_rejects_missing_registered_paths(self):
        tree = self.install / "features" / "fixture"
        tree.mkdir(parents=True, mode=0o700)
        tree.chmod(0o700)
        payload = tree / "present"
        payload.write_bytes(b"present")
        payload.chmod(0o600)
        with self.assertRaisesRegex(RuntimeError, "missing from its tree"):
            bootstrap._feature_tree_digest(
                str(tree), verified_file_digests={
                    "present": hashlib.sha256(b"present").hexdigest(),
                    "missing": hashlib.sha256(b"missing").hexdigest(),
                })

    @staticmethod
    def approve(review):
        if "Private identifiers and digests are not shown." not in review:
            raise AssertionError("Expected a concise private candidate summary")
        return True

    def install_first(self, staged_checker=None, facts=None):
        with test_stock_baseline.contextlib.redirect_stdout(
                test_stock_baseline.io.StringIO()):
            return bootstrap.bootstrap(
                str(TESTS.parent), str(self.udisk), consent_provider=self.approve,
                system_root=str(self.fx.root),
                reference_confirmation=lambda _message: True,
                preflight=lambda *_args: facts or {"fixture": True},
                staged_checker=staged_checker or (lambda _stage: 0),
                post_install_checker=lambda _path: 0,
            )

    def retained_bundle(self):
        library = self.udisk / "stock-reference"
        return next((library / bootstrap.RECOVERY_STORE).glob("[0-9a-f]*"))

    def copy_old_recovery(self, source, destination):
        """Model the exact pre-v78 support set in a synthetic retained bundle."""
        shutil.copytree(source, destination)
        manifest_path = destination / "manifest.json"
        manifest = json.loads(manifest_path.read_bytes())
        for relative in (bootstrap.V78_RESTORE_RECOVERY_SUPPORT | bootstrap.V79_RECOVERY_SUPPORT | bootstrap.V80_RECOVERY_SUPPORT | bootstrap.V82_RECOVERY_SUPPORT | (frozenset(bootstrap.RECOVERY_SUPPORT) - bootstrap.V84_RETAINED_SUPPORT)):
            (destination / relative).unlink()
            manifest["files"].pop(relative)
        manifest_path.write_bytes(bootstrap.canonical(manifest))

    def copy_legacy_bundle(self, source, destination):
        """Model the exact pre-v71 retained file set, without altering the source."""
        self.copy_old_recovery(source, destination)
        manifest_path = destination / "manifest.json"
        manifest = json.loads(manifest_path.read_bytes())
        for relative in (bootstrap.TIMELAPSE_RECOVERY_SUPPORT | bootstrap.STANDALONE_RECOVERY_SUPPORT):
            (destination / relative).unlink()
            manifest["files"].pop(relative)
        manifest_path.write_bytes(bootstrap.canonical(manifest))

    def recovery_source_package(self):
        temporary = tempfile.TemporaryDirectory(prefix="recovery-package-")
        self.addCleanup(temporary.cleanup)
        root = pathlib.Path(temporary.name) / "source"
        root.mkdir(mode=0o700)
        for source_rel in bootstrap.SOURCE_COMPONENTS:
            source = TESTS.parent / source_rel
            target = root / source_rel
            target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            target.parent.chmod(0o700)
            shutil.copyfile(source, target)
            target.chmod(0o700)
        return root

    def make_prior_recovery_v61(self):
        self.install_first()
        current = self.retained_bundle()
        key = current.name
        library = current.parent.parent
        build = bootstrap.load_approved_identity(str(self.install))["build_fingerprint"]
        old_parent = library / "approved-recovery-v61"
        old_parent.mkdir(mode=0o700)
        old = old_parent / key
        self.copy_legacy_bundle(current, old)
        changes = {
            "bin/stock-first-bootstrap.py": (
                (self.install / "bin/stock-first-bootstrap.py").read_bytes()
                .replace(b'APP_VERSION = "0.3.92-dev"',
                         b'APP_VERSION = "0.3.58-dev"')
                .replace(b'approved-recovery-v95', b'approved-recovery-v61')),
        }
        for relative in ("scripts/stock-first-ui.py",
                         "scripts/stock-first-feature-service.py"):
            changes[relative] = (self.install / relative).read_bytes() + \
                b"\n# synthetic prior recovery-v61 implementation\n"
        for relative, content in changes.items():
            (old / relative).write_bytes(content)
            (self.install / relative).write_bytes(content)
            os.chmod(old / relative, 0o700)
            os.chmod(self.install / relative, 0o700)
        manifest_path = old / "manifest.json"
        manifest = json.loads(manifest_path.read_bytes())
        manifest["schema"] = 1
        manifest.pop("recovery_store")
        manifest.pop("core_version")
        for relative, content in changes.items():
            manifest["files"][relative] = hashlib.sha256(content).hexdigest()
        manifest_path.write_bytes(bootstrap.canonical(manifest))
        registry_path = self.install / bootstrap.REGISTRY_NAME
        registry = json.loads(registry_path.read_bytes())
        core = registry["features"][bootstrap.CORE_FEATURE_ID]
        core["version"] = "0.3.58-dev"
        for relative in changes:
            owned = next(item for item in core["owned_paths"]
                         if item["path"] == relative)
            owned.update(bootstrap._registry_entry(str(self.install), relative))
        registry_path.write_bytes(bootstrap.canonical(registry))
        os.chmod(registry_path, 0o600)
        current_store = bootstrap.RECOVERY_STORE
        shutil.rmtree(current)
        return library, key, build, old, current_store

    def retain_recovery_v62_bridge(self, library, key, build, prior_v61):
        bridge = library / "approved-recovery-v62" / key
        bridge.parent.mkdir(mode=0o700)
        shutil.copytree(prior_v61, bridge)
        bootstrap_path = bridge / "bin/stock-first-bootstrap.py"
        source = bootstrap_path.read_bytes()
        source = source.replace(b'APP_VERSION = "0.3.58-dev"',
                                b'APP_VERSION = "0.3.59-dev"')
        source = source.replace(b'approved-recovery-v61',
                                b'approved-recovery-v62')
        bootstrap_path.write_bytes(source)
        bootstrap_path.chmod(0o700)
        manifest_path = bridge / "manifest.json"
        manifest = json.loads(manifest_path.read_bytes())
        manifest.update({"schema": 2,
                         "recovery_store": "approved-recovery-v62",
                         "core_version": "0.3.59-dev"})
        manifest["files"]["bin/stock-first-bootstrap.py"] = hashlib.sha256(
            source).hexdigest()
        manifest_path.write_bytes(bootstrap.canonical(manifest))
        verified = bootstrap.verify_retained_recovery(str(bridge), key, build)
        self.assertEqual(verified["schema"], 2)
        return bridge

    def retained_v62_and_v63(self):
        library, key, build, old, _ = self.make_prior_recovery_v61()
        prior = self.retain_recovery_v62_bridge(library, key, build, old)
        bridge = library / "approved-recovery-v63" / key
        bridge.parent.mkdir(mode=0o700)
        shutil.copytree(prior, bridge)
        path = bridge / "bin/stock-first-bootstrap.py"
        source = path.read_bytes().replace(b'APP_VERSION = "0.3.59-dev"',
                                           b'APP_VERSION = "0.3.60-dev"')
        source = source.replace(b"approved-recovery-v62", b"approved-recovery-v63")
        path.write_bytes(source)
        manifest_path = bridge / "manifest.json"
        manifest = json.loads(manifest_path.read_bytes())
        manifest.update(recovery_store="approved-recovery-v63", core_version="0.3.60-dev")
        manifest["files"]["bin/stock-first-bootstrap.py"] = hashlib.sha256(source).hexdigest()
        manifest_path.write_bytes(bootstrap.canonical(manifest))
        bootstrap.verify_retained_recovery(str(bridge), key, build)
        return library, key, build, prior, bridge

    def retained_v63_and_v64(self):
        library, key, build, _old, prior = self.retained_v62_and_v63()
        bridge = library / "approved-recovery-v64" / key
        bridge.parent.mkdir(mode=0o700)
        shutil.copytree(prior, bridge)
        path = bridge / "bin/stock-first-bootstrap.py"
        source = path.read_bytes().replace(b'APP_VERSION = "0.3.60-dev"',
                                           b'APP_VERSION = "0.3.61-dev"')
        source = source.replace(b"approved-recovery-v63", b"approved-recovery-v64")
        path.write_bytes(source)
        manifest_path = bridge / "manifest.json"
        manifest = json.loads(manifest_path.read_bytes())
        manifest.update(recovery_store="approved-recovery-v64", core_version="0.3.61-dev")
        manifest["files"]["bin/stock-first-bootstrap.py"] = hashlib.sha256(source).hexdigest()
        manifest_path.write_bytes(bootstrap.canonical(manifest))
        bootstrap.verify_retained_recovery(str(bridge), key, build)
        return library, key, build, prior, bridge

    def make_installed_recovery_v63_with_v64(self):
        library, key, build, prior, bridge = self.retained_v63_and_v64()
        path = self.install / "bin/stock-first-bootstrap.py"
        path.write_bytes((prior / "bin/stock-first-bootstrap.py").read_bytes())
        registry_path = self.install / bootstrap.REGISTRY_NAME
        registry = json.loads(registry_path.read_bytes())
        core = registry["features"][bootstrap.CORE_FEATURE_ID]
        core["version"] = "0.3.60-dev"
        owned = next(item for item in core["owned_paths"]
                     if item["path"] == "bin/stock-first-bootstrap.py")
        owned.update(bootstrap._registry_entry(str(self.install), owned["path"]))
        registry_path.write_bytes(bootstrap.canonical(registry))
        return library, key, build, prior, bridge

    def make_installed_recovery_v62_with_v63(self):
        library, key, build, prior, bridge = self.retained_v62_and_v63()
        path = self.install / "bin/stock-first-bootstrap.py"
        path.write_bytes((prior / "bin/stock-first-bootstrap.py").read_bytes())
        registry_path = self.install / bootstrap.REGISTRY_NAME
        registry = json.loads(registry_path.read_bytes())
        core = registry["features"][bootstrap.CORE_FEATURE_ID]
        core["version"] = "0.3.59-dev"
        owned = next(item for item in core["owned_paths"]
                     if item["path"] == "bin/stock-first-bootstrap.py")
        owned.update(bootstrap._registry_entry(str(self.install), owned["path"]))
        registry_path.write_bytes(bootstrap.canonical(registry))
        return library, key, build, prior, bridge

    def make_installed_recovery_v68(self):
        self.install_first()
        current = self.retained_bundle()
        library, key = current.parent.parent, current.name
        build = bootstrap.load_approved_identity(str(self.install))["build_fingerprint"]
        old_bundle = library / "approved-recovery-v68" / key
        old_bundle.parent.mkdir(mode=0o700)
        self.copy_legacy_bundle(current, old_bundle)
        old_bootstrap = old_bundle / "bin/stock-first-bootstrap.py"
        data = old_bootstrap.read_bytes().replace(b'APP_VERSION = "0.3.92-dev"',
                                                  b'APP_VERSION = "0.3.65-dev"')
        data = data.replace(b"approved-recovery-v95", b"approved-recovery-v68")
        old_bootstrap.write_bytes(data)
        manifest_path = old_bundle / "manifest.json"
        manifest = json.loads(manifest_path.read_bytes())
        manifest.update(recovery_store="approved-recovery-v68", core_version="0.3.65-dev")
        manifest["files"]["bin/stock-first-bootstrap.py"] = hashlib.sha256(data).hexdigest()
        manifest_path.write_bytes(bootstrap.canonical(manifest))
        # A v68-to-v70 fixture retains the verified v69 bridge.
        bridge = library / "approved-recovery-v69" / key
        bridge.parent.mkdir(mode=0o700)
        self.copy_legacy_bundle(current, bridge)
        bridge_bootstrap = bridge / "bin/stock-first-bootstrap.py"
        bridge_data = bridge_bootstrap.read_bytes().replace(
            b'APP_VERSION = "0.3.92-dev"', b'APP_VERSION = "0.3.66-dev"')
        bridge_data = bridge_data.replace(b"approved-recovery-v95", b"approved-recovery-v69")
        bridge_bootstrap.write_bytes(bridge_data)
        bridge_manifest_path = bridge / "manifest.json"
        bridge_manifest = json.loads(bridge_manifest_path.read_bytes())
        bridge_manifest.update(recovery_store="approved-recovery-v69", core_version="0.3.66-dev")
        bridge_manifest["files"]["bin/stock-first-bootstrap.py"] = hashlib.sha256(bridge_data).hexdigest()
        bridge_manifest_path.write_bytes(bootstrap.canonical(bridge_manifest))
        shutil.rmtree(current)  # Only the synthetic fixture's incoming bundle.
        (self.install / "bin/stock-first-bootstrap.py").write_bytes(data)
        registry_path = self.install / bootstrap.REGISTRY_NAME
        registry = json.loads(registry_path.read_bytes())
        core = registry["features"][bootstrap.CORE_FEATURE_ID]
        core["version"] = "0.3.65-dev"
        entry = next(item for item in core["owned_paths"]
                     if item["path"] == "bin/stock-first-bootstrap.py")
        entry.update(bootstrap._registry_entry(str(self.install), entry["path"]))
        registry_path.write_bytes(bootstrap.canonical(registry))
        return library, key, build, old_bundle

    def make_installed_recovery_v73(self):
        """Model the immediately preceding installed release for a v75 update."""
        self.install_first()
        current = self.retained_bundle()
        library, key = current.parent.parent, current.name
        build = bootstrap.load_approved_identity(str(self.install))["build_fingerprint"]
        prior = library / "approved-recovery-v73" / key
        prior.parent.mkdir(mode=0o700)
        self.copy_old_recovery(current, prior)
        prior_bootstrap = prior / "bin/stock-first-bootstrap.py"
        data = prior_bootstrap.read_bytes().replace(b'APP_VERSION = "0.3.92-dev"',
                                                     b'APP_VERSION = "0.3.70-dev"')
        data = data.replace(b"approved-recovery-v95", b"approved-recovery-v73")
        prior_bootstrap.write_bytes(data)
        manifest_path = prior / "manifest.json"
        manifest = json.loads(manifest_path.read_bytes())
        manifest.update(recovery_store="approved-recovery-v73", core_version="0.3.70-dev")
        manifest["files"]["bin/stock-first-bootstrap.py"] = hashlib.sha256(data).hexdigest()
        manifest_path.write_bytes(bootstrap.canonical(manifest))
        shutil.rmtree(current)  # Only the synthetic fixture's incoming bundle.
        new_component = "scripts/stock-first-git-backup.py"
        (self.install / new_component).unlink()
        (self.install / "bin/stock-first-bootstrap.py").write_bytes(data)
        registry_path = self.install / bootstrap.REGISTRY_NAME
        registry = json.loads(registry_path.read_bytes())
        core = registry["features"][bootstrap.CORE_FEATURE_ID]
        core["version"] = "0.3.70-dev"
        core["owned_paths"] = [entry for entry in core["owned_paths"]
                               if entry["path"] != new_component]
        entry = next(item for item in core["owned_paths"]
                     if item["path"] == "bin/stock-first-bootstrap.py")
        entry.update(bootstrap._registry_entry(str(self.install), entry["path"]))
        registry_path.write_bytes(bootstrap.canonical(registry))
        bootstrap.verify_retained_recovery(str(prior), key, build)
        return library, key, build, prior

    def test_recovery_package_rejects_changed_files_under_v61(self):
        library, key, build, old, _current_store = self.make_prior_recovery_v61()
        source = self.recovery_source_package()
        package_bootstrap = source / "scripts/stock-first-bootstrap.py"
        package_bootstrap.write_bytes(package_bootstrap.read_bytes().replace(
            b"approved-recovery-v95", b"approved-recovery-v61"))
        for relative in ("scripts/stock-first-ui.py",
                         "scripts/stock-first-feature-service.py"):
            with (source / relative).open("ab") as stream:
                stream.write(b"\n# focused recovery mismatch fixture\n")
        with mock.patch.object(bootstrap, "RECOVERY_STORE",
                               "approved-recovery-v61"):
            package = bootstrap._validate_recovery_package(str(source))
        prior_manifest = bootstrap.verify_retained_recovery(
            str(old), key, build)
        source_by_target = {target: source_rel for source_rel, target
                            in bootstrap.SOURCE_COMPONENTS.items()}
        mismatches = {
            target for target in bootstrap.RECOVERY_SUPPORT
            if hashlib.sha256((source / source_by_target[target]).read_bytes()).hexdigest()
            != prior_manifest["files"].get(target)
        }
        self.assertEqual(mismatches, {
            "bin/stock-first-bootstrap.py", "scripts/stock-first-ui.py",
            "scripts/stock-first-feature-service.py"} | set((
                bootstrap.TIMELAPSE_RECOVERY_SUPPORT | bootstrap.STANDALONE_RECOVERY_SUPPORT |
                bootstrap.V78_RESTORE_RECOVERY_SUPPORT | bootstrap.V79_RECOVERY_SUPPORT | bootstrap.V80_RECOVERY_SUPPORT | bootstrap.V82_RECOVERY_SUPPORT | (frozenset(bootstrap.RECOVERY_SUPPORT) - bootstrap.V84_RETAINED_SUPPORT))))
        with self.assertRaisesRegex(RuntimeError, "changes under the retained version"):
            bootstrap._validate_recovery_package_against_retained(
                package, "approved-recovery-v61", str(library), key, build)

    def historical_v65_package(self):
        # Exercise the historical migration independently of the current build.
        package = bootstrap._validate_recovery_package(str(self.recovery_source_package()))
        return dict(package, core_version="0.3.62-dev",
                    recovery_store="approved-recovery-v65", recovery_number=65)

    def test_historical_v70_package_advances_from_retained_v68(self):
        library, key, build, prior = self.make_installed_recovery_v68()
        manifest_path = prior / "manifest.json"
        before = manifest_path.read_bytes()
        package = bootstrap._validate_recovery_package(str(self.recovery_source_package()))
        package.update(core_version="0.3.67-dev", recovery_store="approved-recovery-v70", recovery_number=70)
        bootstrap._validate_recovery_package_against_retained(
            package, "approved-recovery-v68", str(library), key, build)
        self.assertEqual(manifest_path.read_bytes(), before)
        self.assertFalse((library / bootstrap.RECOVERY_STORE / key).exists())

    def make_installed_recovery_v77(self):
        """Model the immediately preceding installed release for a v78 update."""
        self.install_first()
        current = self.retained_bundle()
        library, key = current.parent.parent, current.name
        build = bootstrap.load_approved_identity(str(self.install))["build_fingerprint"]
        prior = library / "approved-recovery-v77" / key
        prior.parent.mkdir(mode=0o700)
        self.copy_old_recovery(current, prior)
        path = prior / "bin/stock-first-bootstrap.py"
        data = path.read_bytes().replace(b'APP_VERSION = "0.3.92-dev"',
                                         b'APP_VERSION = "0.3.74-dev"')
        data = data.replace(b"approved-recovery-v95", b"approved-recovery-v77")
        path.write_bytes(data)
        manifest_path = prior / "manifest.json"
        manifest = json.loads(manifest_path.read_bytes())
        manifest.update(recovery_store="approved-recovery-v77", core_version="0.3.74-dev")
        manifest["files"]["bin/stock-first-bootstrap.py"] = hashlib.sha256(data).hexdigest()
        manifest_path.write_bytes(bootstrap.canonical(manifest))
        shutil.rmtree(current)  # Only the synthetic fixture's incoming bundle.
        (self.install / "bin/stock-first-bootstrap.py").write_bytes(data)
        registry_path = self.install / bootstrap.REGISTRY_NAME
        registry = json.loads(registry_path.read_bytes())
        core = registry["features"][bootstrap.CORE_FEATURE_ID]
        core["version"] = "0.3.74-dev"
        entry = next(item for item in core["owned_paths"]
                     if item["path"] == "bin/stock-first-bootstrap.py")
        entry.update(bootstrap._registry_entry(str(self.install), entry["path"]))
        registry_path.write_bytes(bootstrap.canonical(registry))
        bootstrap.verify_retained_recovery(str(prior), key, build)
        return library, key, build, prior

    def test_current_recovery_advances_from_retained_v77(self):
        library, key, build, prior = self.make_installed_recovery_v77()
        manifest_path = prior / "manifest.json"
        before = manifest_path.read_bytes()
        package = bootstrap._validate_recovery_package(str(self.recovery_source_package()))
        package.update(core_version="0.3.78-dev", recovery_store="approved-recovery-v81",
                       recovery_number=81)
        bootstrap._validate_recovery_package_against_retained(
            package, "approved-recovery-v77", str(library), key, build)
        self.assertEqual(manifest_path.read_bytes(), before)

    def make_installed_recovery_v81(self):
        """Model the previous release for current-version update tests."""
        self.install_first()
        current = self.retained_bundle()
        library, key = current.parent.parent, current.name
        build = bootstrap.load_approved_identity(str(self.install))["build_fingerprint"]
        prior = library / "approved-recovery-v81" / key
        prior.parent.mkdir(mode=0o700)
        shutil.copytree(current, prior)
        manifest_path = prior / "manifest.json"
        manifest = json.loads(manifest_path.read_bytes())
        for relative in set(bootstrap.RECOVERY_SUPPORT) - set(bootstrap.V81_RETAINED_SUPPORT):
            (prior / relative).unlink()
            manifest["files"].pop(relative)
        path = prior / "bin/stock-first-bootstrap.py"
        data = path.read_bytes().replace(b'APP_VERSION = "0.3.92-dev"',
                                         b'APP_VERSION = "0.3.78-dev"')
        data = data.replace(b"approved-recovery-v95", b"approved-recovery-v81")
        path.write_bytes(data)
        manifest.update(recovery_store="approved-recovery-v81", core_version="0.3.78-dev")
        manifest["files"]["bin/stock-first-bootstrap.py"] = hashlib.sha256(data).hexdigest()
        manifest_path.write_bytes(bootstrap.canonical(manifest))
        shutil.rmtree(current)  # Only the synthetic fixture's incoming bundle.
        (self.install / "bin/stock-first-bootstrap.py").write_bytes(data)
        registry_path = self.install / bootstrap.REGISTRY_NAME
        registry = json.loads(registry_path.read_bytes())
        core = registry["features"][bootstrap.CORE_FEATURE_ID]
        core["version"] = "0.3.78-dev"
        entry = next(item for item in core["owned_paths"]
                     if item["path"] == "bin/stock-first-bootstrap.py")
        entry.update(bootstrap._registry_entry(str(self.install), entry["path"]))
        registry_path.write_bytes(bootstrap.canonical(registry))
        bootstrap.verify_retained_recovery(str(prior), key, build)
        return library, key, build, prior

    def make_installed_recovery(self, number, version):
        self.install_first()
        current = self.retained_bundle()
        library, key = current.parent.parent, current.name
        build = bootstrap.load_approved_identity(str(self.install))["build_fingerprint"]
        old = library / ("approved-recovery-v" + str(number)) / key
        old.parent.mkdir(mode=0o700)
        shutil.copytree(current, old)
        path = old / "bin/stock-first-bootstrap.py"
        data = path.read_bytes().replace(b'APP_VERSION = "0.3.92-dev"',
                                         ('APP_VERSION = "' + version + '"').encode())
        data = data.replace(b"approved-recovery-v95", ("approved-recovery-v" + str(number)).encode())
        path.write_bytes(data)
        manifest_path = old / "manifest.json"
        manifest = json.loads(manifest_path.read_bytes())
        retained_support = (bootstrap.RECOVERY_SUPPORT if number >= 85
                            else bootstrap.V84_RETAINED_SUPPORT)
        for relative in set(bootstrap.RECOVERY_SUPPORT) - set(retained_support):
            (old / relative).unlink()
            manifest["files"].pop(relative)
        manifest.update(recovery_store="approved-recovery-v" + str(number), core_version=version)
        manifest["files"]["bin/stock-first-bootstrap.py"] = hashlib.sha256(data).hexdigest()
        manifest_path.write_bytes(bootstrap.canonical(manifest))
        shutil.rmtree(current)  # Only the synthetic fixture's incoming bundle.
        (self.install / "bin/stock-first-bootstrap.py").write_bytes(data)
        registry_path = self.install / bootstrap.REGISTRY_NAME
        registry = json.loads(registry_path.read_bytes())
        core = registry["features"][bootstrap.CORE_FEATURE_ID]
        core["version"] = version
        for relative in set(bootstrap.RECOVERY_SUPPORT) - set(retained_support):
            (self.install / relative).unlink()
            core["owned_paths"] = [entry for entry in core["owned_paths"]
                                   if entry["path"] != relative]
        entry = next(item for item in core["owned_paths"]
                     if item["path"] == "bin/stock-first-bootstrap.py")
        entry.update(bootstrap._registry_entry(str(self.install), entry["path"]))
        registry_path.write_bytes(bootstrap.canonical(registry))
        bootstrap.verify_retained_recovery(str(old), key, build)
        return library, key, build, old

    def test_v94_rejects_v91_without_verified_bridge(self):
        library, key, build, old = self.make_installed_recovery(91, "0.3.88-dev")
        before = (old / "manifest.json").read_bytes()
        retained = sorted(path.name for path in library.iterdir())
        package = bootstrap._validate_recovery_package(str(self.recovery_source_package()))
        with self.assertRaisesRegex(RuntimeError, "sequential recovery version"):
            bootstrap._validate_recovery_package_against_retained(
                package, "approved-recovery-v91", str(library), key, build)
        self.assertEqual((old / "manifest.json").read_bytes(), before)
        self.assertEqual(sorted(path.name for path in library.iterdir()), retained)

    def test_v95_migrates_v94_without_replacing_retained_recovery(self):
        library, key, build, old = self.make_installed_recovery(94, "0.3.91-dev")
        before = (old / "manifest.json").read_bytes()
        retained = sorted(path.name for path in library.iterdir())
        package = bootstrap._validate_recovery_package(str(self.recovery_source_package()))
        bootstrap._validate_recovery_package_against_retained(
            package, "approved-recovery-v94", str(library), key, build)
        self.assertEqual((old / "manifest.json").read_bytes(), before)
        self.assertEqual(sorted(path.name for path in library.iterdir()), retained)

    def test_v83_preserves_installed_v82_recovery(self):
        library, key, build, old = self.make_installed_recovery(82, "0.3.79-dev")
        manifest_path = old / "manifest.json"
        before = manifest_path.read_bytes()
        package = bootstrap._validate_recovery_package(str(self.recovery_source_package()))
        package.update(core_version="0.3.81-dev", recovery_store="approved-recovery-v84",
                       recovery_number=84)
        bootstrap._validate_recovery_package_against_retained(
            package, "approved-recovery-v82", str(library), key, build)
        self.assertEqual(manifest_path.read_bytes(), before)

    def test_v82_advances_from_verified_v80_without_unpublished_v81(self):
        library, key, build, prior = self.make_installed_recovery_v81()
        old = library / "approved-recovery-v80" / key
        old.parent.mkdir(mode=0o700)
        prior.rename(old)
        path = old / "bin/stock-first-bootstrap.py"
        data = path.read_bytes().replace(b'APP_VERSION = "0.3.78-dev"',
                                         b'APP_VERSION = "0.3.77-dev"')
        data = data.replace(b"approved-recovery-v81", b"approved-recovery-v80")
        path.write_bytes(data)
        manifest_path = old / "manifest.json"
        manifest = json.loads(manifest_path.read_bytes())
        manifest.update(recovery_store="approved-recovery-v80", core_version="0.3.77-dev")
        manifest["files"]["bin/stock-first-bootstrap.py"] = hashlib.sha256(data).hexdigest()
        manifest_path.write_bytes(bootstrap.canonical(manifest))
        before = manifest_path.read_bytes()
        package = bootstrap._validate_recovery_package(str(self.recovery_source_package()))
        package.update(core_version="0.3.79-dev", recovery_store="approved-recovery-v82",
                       recovery_number=82)
        bootstrap._validate_recovery_package_against_retained(
            package, "approved-recovery-v80", str(library), key, build)
        self.assertEqual(manifest_path.read_bytes(), before)
        self.assertFalse(prior.exists())

    def test_v81_preserves_retained_v80_bridge(self):
        library, key, build, prior = self.make_installed_recovery_v77()
        bridge = library / "approved-recovery-v80" / key
        bridge.parent.mkdir(mode=0o700)
        shutil.copytree(prior, bridge)
        source = bridge / "bin/stock-first-bootstrap.py"
        data = source.read_bytes().replace(b'APP_VERSION = "0.3.92-dev"',
                                           b'APP_VERSION = "0.3.77-dev"')
        data = data.replace(b"approved-recovery-v95", b"approved-recovery-v80")
        source.write_bytes(data)
        manifest_path = bridge / "manifest.json"
        manifest = json.loads(manifest_path.read_bytes())
        manifest.update(recovery_store="approved-recovery-v80", core_version="0.3.77-dev")
        source_by_target = {target: source for source, target in bootstrap.SOURCE_COMPONENTS.items()}
        for relative in (bootstrap.V78_RESTORE_RECOVERY_SUPPORT |
                         bootstrap.V79_RECOVERY_SUPPORT | bootstrap.V80_RECOVERY_SUPPORT):
            target = bridge / relative
            target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            shutil.copyfile(TESTS.parent / source_by_target[relative], target)
            target.chmod(0o700)
            manifest["files"][relative] = hashlib.sha256(target.read_bytes()).hexdigest()
        manifest["files"]["bin/stock-first-bootstrap.py"] = hashlib.sha256(data).hexdigest()
        manifest_path.write_bytes(bootstrap.canonical(manifest))
        before = manifest_path.read_bytes()
        package = bootstrap._validate_recovery_package(str(self.recovery_source_package()))
        package.update(core_version="0.3.78-dev", recovery_store="approved-recovery-v81",
                       recovery_number=81)
        bootstrap._validate_recovery_package_against_retained(
            package, "approved-recovery-v77", str(library), key, build)
        self.assertEqual(manifest_path.read_bytes(), before)
        manifest_path.write_bytes(b"{}")
        with self.assertRaises(RuntimeError):
            bootstrap._validate_recovery_package_against_retained(
                package, "approved-recovery-v77", str(library), key, build)

    def test_v80_advances_from_installed_v76_without_overwriting_optional_bridges(self):
        library, key, build, prior = self.make_installed_recovery_v77()
        old_store = library / "approved-recovery-v76"
        prior.parent.rename(old_store)
        prior = old_store / key
        def bind(folder, number, version):
            path = folder / "bin/stock-first-bootstrap.py"
            data = path.read_bytes().replace(b'APP_VERSION = "0.3.74-dev"',
                ('APP_VERSION = "' + version + '"').encode())
            data = data.replace(b"approved-recovery-v77", ("approved-recovery-v" + str(number)).encode())
            path.write_bytes(data)
            manifest_path = folder / "manifest.json"
            manifest = json.loads(manifest_path.read_bytes())
            manifest.update(recovery_store="approved-recovery-v" + str(number), core_version=version)
            manifest["files"]["bin/stock-first-bootstrap.py"] = hashlib.sha256(data).hexdigest()
            manifest_path.write_bytes(bootstrap.canonical(manifest))
        bind(prior, 76, "0.3.73-dev")
        package = bootstrap._validate_recovery_package(str(self.recovery_source_package()))
        package.update(core_version="0.3.77-dev", recovery_store="approved-recovery-v80",
                       recovery_number=80)
        bootstrap._validate_recovery_package_against_retained(
            package, "approved-recovery-v76", str(library), key, build)
        bridge = library / "approved-recovery-v77" / key
        bridge.parent.mkdir(mode=0o700)
        shutil.copytree(prior, bridge)
        # A retained bridge with the wrong identity must not be accepted.
        with self.assertRaises(RuntimeError):
            bootstrap._validate_recovery_package_against_retained(
                package, "approved-recovery-v76", str(library), key, build)

    def test_historical_v75_recovery_advances_from_retained_v73(self):
        self.install_first()
        current = self.retained_bundle()
        library, key = current.parent.parent, current.name
        build = bootstrap.load_approved_identity(str(self.install))["build_fingerprint"]
        prior = library / "approved-recovery-v73" / key
        prior.parent.mkdir(mode=0o700)
        self.copy_old_recovery(current, prior)
        path = prior / "bin/stock-first-bootstrap.py"
        data = path.read_bytes().replace(b'APP_VERSION = "0.3.92-dev"',
                                         b'APP_VERSION = "0.3.70-dev"')
        data = data.replace(b"approved-recovery-v95", b"approved-recovery-v73")
        path.write_bytes(data)
        manifest_path = prior / "manifest.json"
        manifest = json.loads(manifest_path.read_bytes())
        manifest.update(recovery_store="approved-recovery-v73", core_version="0.3.70-dev")
        manifest["files"]["bin/stock-first-bootstrap.py"] = hashlib.sha256(data).hexdigest()
        manifest_path.write_bytes(bootstrap.canonical(manifest))
        before = manifest_path.read_bytes()
        package = bootstrap._validate_recovery_package(str(self.recovery_source_package()))
        package.update(core_version="0.3.72-dev", recovery_store="approved-recovery-v75", recovery_number=75)
        bootstrap._validate_recovery_package_against_retained(
            package, "approved-recovery-v73", str(library), key, build)
        self.assertEqual(manifest_path.read_bytes(), before)

        # If v74 was retained, it must be verified and preserved as the bridge.
        bridge = library / "approved-recovery-v74" / key
        bridge.parent.mkdir(mode=0o700)
        shutil.copytree(prior, bridge)
        bridge_source = bridge / "bin/stock-first-bootstrap.py"
        data = bridge_source.read_bytes().replace(
            b'APP_VERSION = "0.3.70-dev"', b'APP_VERSION = "0.3.71-dev"')
        data = data.replace(b"approved-recovery-v73", b"approved-recovery-v74")
        bridge_source.write_bytes(data)
        bridge_manifest_path = bridge / "manifest.json"
        bridge_manifest = json.loads(bridge_manifest_path.read_bytes())
        bridge_manifest.update(recovery_store="approved-recovery-v74", core_version="0.3.71-dev")
        bridge_manifest["files"]["bin/stock-first-bootstrap.py"] = hashlib.sha256(data).hexdigest()
        bridge_manifest_path.write_bytes(bootstrap.canonical(bridge_manifest))
        bridge_before = bridge_manifest_path.read_bytes()
        bootstrap._validate_recovery_package_against_retained(
            package, "approved-recovery-v73", str(library), key, build)
        self.assertEqual(bridge_manifest_path.read_bytes(), bridge_before)
        bridge_manifest_path.write_bytes(b"{}")
        with self.assertRaises(RuntimeError):
            bootstrap._validate_recovery_package_against_retained(
                package, "approved-recovery-v73", str(library), key, build)

    def test_historical_v73_recovery_advances_from_retained_v70(self):
        self.install_first()
        current = self.retained_bundle()
        library, key = current.parent.parent, current.name
        build = bootstrap.load_approved_identity(str(self.install))["build_fingerprint"]
        prior = library / "approved-recovery-v70" / key
        prior.parent.mkdir(mode=0o700)
        self.copy_legacy_bundle(current, prior)
        path = prior / "bin/stock-first-bootstrap.py"
        data = path.read_bytes().replace(b'APP_VERSION = "0.3.92-dev"',
                                         b'APP_VERSION = "0.3.67-dev"')
        data = data.replace(b"approved-recovery-v95", b"approved-recovery-v70")
        path.write_bytes(data)
        manifest_path = prior / "manifest.json"
        manifest = json.loads(manifest_path.read_bytes())
        manifest.update(recovery_store="approved-recovery-v70", core_version="0.3.67-dev")
        manifest["files"]["bin/stock-first-bootstrap.py"] = hashlib.sha256(data).hexdigest()
        manifest_path.write_bytes(bootstrap.canonical(manifest))
        before = manifest_path.read_bytes()
        package = bootstrap._validate_recovery_package(str(self.recovery_source_package()))
        package.update(core_version="0.3.70-dev", recovery_store="approved-recovery-v73", recovery_number=73)
        bootstrap._validate_recovery_package_against_retained(
            package, "approved-recovery-v70", str(library), key, build)
        self.assertEqual(manifest_path.read_bytes(), before)
        bridges = []
        for number, version in ((71, "0.3.68-dev"), (72, "0.3.69-dev")):
            bridge = library / ("approved-recovery-v" + str(number)) / key
            bridge.parent.mkdir(mode=0o700)
            self.copy_old_recovery(current, bridge)
            if number == 71:
                for relative in bootstrap.STANDALONE_RECOVERY_SUPPORT:
                    (bridge / relative).unlink()
            bridge_manifest_path = bridge / "manifest.json"
            bridge_manifest = json.loads(bridge_manifest_path.read_bytes())
            if number == 71:
                for relative in bootstrap.STANDALONE_RECOVERY_SUPPORT:
                    bridge_manifest["files"].pop(relative)
            bridge_bootstrap = bridge / "bin/stock-first-bootstrap.py"
            bridge_data = bridge_bootstrap.read_bytes().replace(
                b'APP_VERSION = "0.3.92-dev"', ('APP_VERSION = "' + version + '"').encode())
            bridge_data = bridge_data.replace(b"approved-recovery-v95",
                                              ("approved-recovery-v" + str(number)).encode())
            bridge_bootstrap.write_bytes(bridge_data)
            bridge_manifest.update(recovery_store="approved-recovery-v" + str(number),
                                   core_version=version)
            bridge_manifest["files"]["bin/stock-first-bootstrap.py"] = hashlib.sha256(
                bridge_data).hexdigest()
            bridge_manifest_path.write_bytes(bootstrap.canonical(bridge_manifest))
            bridges.append(bridge_manifest_path)
        saved = [p.read_bytes() for p in bridges]
        bootstrap._validate_recovery_package_against_retained(
            package, "approved-recovery-v70", str(library), key, build)
        self.assertEqual([p.read_bytes() for p in bridges], saved)
        bridges[-1].write_bytes(b"{}")
        with self.assertRaises(RuntimeError):
            bootstrap._validate_recovery_package_against_retained(
                package, "approved-recovery-v70", str(library), key, build)

    def test_historical_v68_package_advances_from_retained_v67(self):
        self.install_first()
        current = self.retained_bundle()
        library, key = current.parent.parent, current.name
        build = bootstrap.load_approved_identity(str(self.install))["build_fingerprint"]
        prior = library / "approved-recovery-v67" / key
        prior.parent.mkdir(mode=0o700)
        self.copy_legacy_bundle(current, prior)
        path = prior / "bin/stock-first-bootstrap.py"
        data = path.read_bytes().replace(b'APP_VERSION = "0.3.92-dev"',
                                         b'APP_VERSION = "0.3.64-dev"')
        data = data.replace(b"approved-recovery-v95", b"approved-recovery-v67")
        path.write_bytes(data)
        manifest_path = prior / "manifest.json"
        manifest = json.loads(manifest_path.read_bytes())
        manifest.update(recovery_store="approved-recovery-v67", core_version="0.3.64-dev")
        manifest["files"]["bin/stock-first-bootstrap.py"] = hashlib.sha256(data).hexdigest()
        manifest_path.write_bytes(bootstrap.canonical(manifest))
        shutil.rmtree(current)  # Only the temporary fixture's candidate bundle.
        package = bootstrap._validate_recovery_package(str(self.recovery_source_package()))
        package.update(core_version="0.3.65-dev", recovery_store="approved-recovery-v68",
                       recovery_number=68)
        bootstrap._validate_recovery_package_against_retained(
            package, "approved-recovery-v67", str(library), key, build)
        self.assertEqual(manifest_path.read_bytes(), bootstrap.canonical(manifest))
        self.assertFalse((library / "approved-recovery-v68" / key).exists())

    def test_recovery_package_v65_preserves_verified_v63_and_v64(self):
        library, key, build, prior, bridge = self.retained_v63_and_v64()
        package = self.historical_v65_package()
        before = [(path / "manifest.json").read_bytes() for path in (prior, bridge)]
        result = bootstrap._validate_recovery_package_against_retained(
            package, "approved-recovery-v63", str(library), key, build)
        self.assertEqual(package["core_version"], "0.3.62-dev")
        self.assertEqual(package["recovery_store"], "approved-recovery-v65")
        self.assertEqual(len(package["support_digests"]), len(bootstrap.RECOVERY_SUPPORT))
        self.assertEqual(result["schema"], 2)
        self.assertEqual([(path / "manifest.json").read_bytes()
                          for path in (prior, bridge)], before)
        self.assertFalse((library / "approved-recovery-v65" / key).exists())

    def test_recovery_package_v65_rejects_unapproved_version_gap(self):
        library, key, build, _old, prior = self.retained_v62_and_v63()
        package = self.historical_v65_package()
        with self.assertRaisesRegex(RuntimeError, "next sequential recovery"):
            bootstrap._validate_recovery_package_against_retained(
                package, "approved-recovery-v62", str(library), key, build)

    def test_recovery_package_advances_from_retained_v63_to_v65(self):
        library, key, build, prior, bridge = self.retained_v63_and_v64()
        before = (bridge / "manifest.json").read_bytes()
        package = self.historical_v65_package()
        bootstrap._validate_recovery_package_against_retained(
            package, "approved-recovery-v63", str(library), key, build)
        self.assertEqual((bridge / "manifest.json").read_bytes(), before)
        self.assertFalse((library / "approved-recovery-v65" / key).exists())

    def test_v65_advances_from_verified_v63_without_uninstalled_v64(self):
        library, key, build, old, current = self.retained_v62_and_v63()
        before = (current / "manifest.json").read_bytes()
        package = self.historical_v65_package()
        bootstrap._validate_recovery_package_against_retained(
            package, "approved-recovery-v63", str(library), key, build)
        self.assertEqual((current / "manifest.json").read_bytes(), before)
        self.assertFalse((library / "approved-recovery-v64" / key).exists())

    def test_installed_recovery_store_is_read_from_installed_bootstrap(self):
        root = pathlib.Path(tempfile.mkdtemp(prefix="installed-recovery-meta-"))
        self.addCleanup(shutil.rmtree, root)
        bootstrap_path = root / "bin/stock-first-bootstrap.py"
        bootstrap_path.parent.mkdir(mode=0o700)
        source = (TESTS.parent / "scripts/stock-first-bootstrap.py").read_bytes()
        source = source.replace(b'APP_VERSION = "0.3.92-dev"',
                                b'APP_VERSION = "0.3.58-dev"')
        source = source.replace(b'approved-recovery-v95', b'approved-recovery-v61')
        bootstrap_path.write_bytes(source)
        bootstrap_path.chmod(0o700)
        self.assertEqual(bootstrap._installed_recovery_store(str(root)),
                         "approved-recovery-v61")

    def test_existing_v65_manifest_must_match_incoming_core_version(self):
        library, key, build, old, bridge = self.retained_v63_and_v64()
        source = self.recovery_source_package()
        package = self.historical_v65_package()
        candidate = library / "approved-recovery-v65" / key
        candidate.parent.mkdir(mode=0o700, exist_ok=True)
        shutil.copytree(old, candidate)
        source_by_target = {target: source_rel for source_rel, target
                            in bootstrap.SOURCE_COMPONENTS.items()}
        manifest_path = candidate / "manifest.json"
        manifest = json.loads(manifest_path.read_bytes())
        manifest.update({"schema": 2,
                         "recovery_store": "approved-recovery-v65",
                         "core_version": "0.3.59-dev"})
        for target in bootstrap.LEGACY_RECOVERY_SUPPORT:
            source_rel = source_by_target[target]
            destination = candidate / target
            destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            shutil.copyfile(source / source_rel, destination)
            destination.chmod(0o700)
            manifest["files"][target] = hashlib.sha256(
                destination.read_bytes()).hexdigest()
        manifest_path.write_bytes(bootstrap.canonical(manifest))
        with self.assertRaisesRegex(RuntimeError, "core metadata differs"):
            bootstrap._validate_recovery_package_against_retained(
                package, "approved-recovery-v63", str(library), key, build)

    def test_recovery_package_metadata_rejects_duplicate_assignment(self):
        source = self.recovery_source_package()
        with (source / "scripts/stock-first-bootstrap.py").open("ab") as stream:
            stream.write(b'\nAPP_VERSION = "0.3.59-dev"\n')
        with self.assertRaisesRegex(RuntimeError, "duplicate or executable assignments"):
            bootstrap._validate_recovery_package(str(source))

    def test_compiled_bootstrap_validation_is_bound_to_source(self):
        import ast
        source = self.recovery_source_package()
        data = (source / "scripts/stock-first-bootstrap.py").read_bytes()
        metadata = bootstrap._package_literals(ast.parse(data), (
            "APP_VERSION", "RECOVERY_STORE", "RECOVERY_SUPPORT", "SOURCE_COMPONENTS"))
        digest = hashlib.sha256(data).hexdigest()
        with mock.patch.object(bootstrap, "_BOOTSTRAP_VALIDATION", (digest, metadata), create=True):
            with mock.patch("ast.parse", side_effect=AssertionError("reparsed bootstrap")):
                result = bootstrap._validate_recovery_package(str(source), check_syntax=True)
            self.assertEqual(result["compiled_bootstrap_sha256"], digest)
        with mock.patch.object(bootstrap, "_BOOTSTRAP_VALIDATION", ("0" * 64, metadata), create=True):
            with self.assertRaisesRegex(RuntimeError, "compiled bootstrap identity changed"):
                bootstrap._validate_recovery_package(str(source), check_syntax=True)

    def test_recovery_package_core_metadata_must_match_candidate_build(self):
        source = self.recovery_source_package()
        path = source / "scripts/stock-first-bootstrap.py"
        path.write_bytes(path.read_bytes().replace(
            b'APP_VERSION = "0.3.92-dev"',
            b'APP_VERSION = "0.3.99-dev"', 1))
        with self.assertRaisesRegex(RuntimeError, "package and recovery metadata are inconsistent"):
            bootstrap._validate_recovery_package(str(source))

    def test_recovery_manifest_binds_store_metadata_and_component_digests(self):
        self.install_first()
        retained = self.retained_bundle()
        key = retained.name
        build = bootstrap.load_approved_identity(str(self.install))["build_fingerprint"]
        manifest_path = retained / "manifest.json"
        original = manifest_path.read_bytes()
        manifest = json.loads(original)
        self.assertEqual(manifest["schema"], 2)
        self.assertEqual(manifest["recovery_store"], bootstrap.RECOVERY_STORE)
        self.assertEqual(manifest["core_version"], bootstrap.APP_VERSION)

        manifest["recovery_store"] = "approved-recovery-v57"
        manifest_path.write_bytes(bootstrap.canonical(manifest))
        with self.assertRaisesRegex(RuntimeError, "metadata does not match"):
            bootstrap.verify_retained_recovery(str(retained), key, build)

        manifest = json.loads(original)
        manifest["files"][bootstrap.RECOVERY_SUPPORT[0]] = "0" * 64
        manifest_path.write_bytes(bootstrap.canonical(manifest))
        with self.assertRaisesRegex(RuntimeError, "failed digest verification"):
            bootstrap.verify_retained_recovery(str(retained), key, build)

    def test_recovery_package_consistency_precedes_update_preflight(self):
        source = self.recovery_source_package()
        events = []
        validate_package = bootstrap._validate_recovery_package
        digest_package = bootstrap._source_package_digest

        def preflight(*_args):
            events.append("preflight")
            raise RuntimeError("stop at synthetic preflight")

        ui = mock.Mock()
        ui.progress = mock.Mock()
        with mock.patch.object(bootstrap, "_source_package_digest",
                               side_effect=lambda *args, **kwargs: events.append("digest") or
                               digest_package(*args, **kwargs)), \
                mock.patch.object(bootstrap, "_validate_recovery_package",
                                  side_effect=lambda root, **kwargs: events.append("recovery") or
                                  validate_package(root, **kwargs)):
            with self.assertRaisesRegex(RuntimeError, "synthetic preflight"):
                bootstrap.update_installation(
                    str(source), str(self.udisk), str(self.install), str(self.fx.root),
                    ui, preflight=preflight)
        self.assertEqual(events, ["digest", "recovery", "preflight"])

    def test_reference_context_reuses_only_validated_transaction_identity(self):
        identity = {"architecture": "arm", "kernel": "fixture", "build_files": {},
                    "rom_template": "F008_fixture"}
        bundle = {"identity": identity,
                  "build_fingerprint": hashlib.sha256(bootstrap.canonical(identity)).hexdigest()}
        with mock.patch.object(bootstrap, "_live_firmware_identity",
                               side_effect=AssertionError("duplicate identity scan")):
            _, _, _, reference = bootstrap._reference_context(
                str(TESTS.parent), str(self.udisk), str(self.fx.root), {},
                verified_identity=bundle)
            self.assertEqual(reference["build_fingerprint"], bundle["build_fingerprint"])
            with self.assertRaisesRegex(RuntimeError, "identity could not be verified"):
                bootstrap._reference_context(
                    str(TESTS.parent), str(self.udisk), str(self.fx.root), {},
                    verified_identity={"identity": identity, "build_fingerprint": "0" * 64})

    def test_retained_bundle_missing_corrupt_or_wrong_identity_blocks_reinstall(self):
        self.install_first()
        retained = self.retained_bundle()
        moved = retained.with_name("displaced")
        shutil.rmtree(self.install)
        retained.rename(moved)
        with self.assertRaisesRegex(RuntimeError, "original approved integrity bundle is missing"):
            self.install_first()
        moved.rename(retained)
        manifest_path = retained / "manifest.json"
        original = manifest_path.read_bytes()
        manifest = json.loads(original)
        manifest["identity"] = "0" * 64
        manifest_path.write_text(json.dumps(manifest))
        with self.assertRaisesRegex(RuntimeError, "differs from the verified firmware identity"):
            self.install_first()
        manifest_path.write_bytes(original)
        with (retained / bootstrap.APPROVED_DIR / bootstrap.REFERENCE_FILES[0]).open("ab") as stream:
            stream.write(b"changed")
        with self.assertRaisesRegex(RuntimeError, "failed digest verification"):
            self.install_first()
        self.assertFalse(self.install.exists())

    def test_interrupted_retained_publication_retries_with_original_bytes(self):
        self.install_first()
        retained = self.retained_bundle()
        key = retained.name
        build = bootstrap.load_approved_identity(str(self.install))["build_fingerprint"]
        original = {name: (retained / name).read_bytes() for name in bootstrap._retained_paths()}
        shutil.rmtree(retained)
        def interrupt(_stage, _dest):
            raise KeyboardInterrupt
        args = (str(self.install), str(retained.parent.parent), key, build)
        with self.assertRaises(KeyboardInterrupt):
            bootstrap._publish_retained_recovery(*args, interrupt)
        self.assertFalse(retained.exists())
        self.assertFalse(list(retained.parent.glob(".unpublished-*")))
        rename = bootstrap._import_baseline(str(self.install))._rename_noreplace
        def interrupt_after_copy(stage, dest):
            rename(stage, dest)
            raise KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            bootstrap._publish_retained_recovery(*args, interrupt_after_copy)
        bootstrap._publish_retained_recovery(*args, rename)
        self.assertEqual(original, {name: (retained / name).read_bytes() for name in original})

    def test_recovery_version_migration_preserves_prior_bundles_and_approved_bytes(self):
        self.install_first()
        current = self.retained_bundle()
        key = current.name
        library = current.parent.parent
        build = bootstrap.load_approved_identity(str(self.install))["build_fingerprint"]

        def clone_legacy_bundle(version):
            parent = library / "approved-recovery-v{}".format(version)
            parent.mkdir(mode=0o700)
            prior = parent / key
            self.copy_legacy_bundle(current, prior)
            manifest_path = prior / "manifest.json"
            manifest = json.loads(manifest_path.read_bytes())
            manifest["schema"] = 1
            manifest.pop("recovery_store", None)
            manifest.pop("core_version", None)
            manifest_path.write_bytes(bootstrap.canonical(manifest))
            return prior

        old = clone_legacy_bundle(1)
        prior_v2 = clone_legacy_bundle(2)
        prior_v3 = clone_legacy_bundle(3)
        prior_v14 = clone_legacy_bundle(14)
        prior_v15 = clone_legacy_bundle(15)
        prior_v16 = clone_legacy_bundle(16)
        prior_v17 = clone_legacy_bundle(17)
        prior_v18 = clone_legacy_bundle(18)
        prior_v19_to_v22 = []
        for version in (19, 20, 21, 22):
            prior = clone_legacy_bundle(version)
            prior_v19_to_v22.append(prior)
        # Give the synthetic v14-v18 bundles distinct recovery support while
        # keeping each digest manifest valid. The v23 migration must
        # preserve all previously accepted bundles byte-for-byte.
        old_support = prior_v14 / "scripts/stock-first-recovery.py"
        with old_support.open("ab") as stream:
            stream.write(b"\n# synthetic recovery-v14 support\n")
        old_manifest_path = prior_v14 / "manifest.json"
        old_manifest = json.loads(old_manifest_path.read_text())
        old_manifest["files"]["scripts/stock-first-recovery.py"] = \
            bootstrap.sha256_file(str(old_support))
        old_manifest_path.write_bytes(bootstrap.canonical(old_manifest))
        bootstrap.verify_retained_recovery(str(prior_v14), key, build)
        prior_v15_support = prior_v15 / "scripts/stock-first-recovery.py"
        with prior_v15_support.open("ab") as stream:
            stream.write(b"\n# synthetic recovery-v15 support\n")
        prior_v15_manifest_path = prior_v15 / "manifest.json"
        prior_v15_manifest = json.loads(prior_v15_manifest_path.read_text())
        prior_v15_manifest["files"]["scripts/stock-first-recovery.py"] = \
            bootstrap.sha256_file(str(prior_v15_support))
        prior_v15_manifest_path.write_bytes(bootstrap.canonical(prior_v15_manifest))
        bootstrap.verify_retained_recovery(str(prior_v15), key, build)
        prior_v16_support = prior_v16 / "scripts/stock-first-recovery.py"
        with prior_v16_support.open("ab") as stream:
            stream.write(b"\n# synthetic recovery-v16 support\n")
        prior_v16_manifest_path = prior_v16 / "manifest.json"
        prior_v16_manifest = json.loads(prior_v16_manifest_path.read_text())
        prior_v16_manifest["files"]["scripts/stock-first-recovery.py"] = \
            bootstrap.sha256_file(str(prior_v16_support))
        prior_v16_manifest_path.write_bytes(bootstrap.canonical(prior_v16_manifest))
        bootstrap.verify_retained_recovery(str(prior_v16), key, build)
        prior_v17_support = prior_v17 / "scripts/stock-first-recovery.py"
        with prior_v17_support.open("ab") as stream:
            stream.write(b"\n# synthetic recovery-v17 support\n")
        prior_v17_manifest_path = prior_v17 / "manifest.json"
        prior_v17_manifest = json.loads(prior_v17_manifest_path.read_text())
        prior_v17_manifest["files"]["scripts/stock-first-recovery.py"] = \
            bootstrap.sha256_file(str(prior_v17_support))
        prior_v17_manifest_path.write_bytes(bootstrap.canonical(prior_v17_manifest))
        bootstrap.verify_retained_recovery(str(prior_v17), key, build)
        prior_v18_support = prior_v18 / "scripts/stock-first-recovery.py"
        with prior_v18_support.open("ab") as stream:
            stream.write(b"\n# synthetic recovery-v18 support\n")
        prior_v18_manifest_path = prior_v18 / "manifest.json"
        prior_v18_manifest = json.loads(prior_v18_manifest_path.read_text())
        prior_v18_manifest["files"]["scripts/stock-first-recovery.py"] = \
            bootstrap.sha256_file(str(prior_v18_support))
        prior_v18_manifest_path.write_bytes(bootstrap.canonical(prior_v18_manifest))
        bootstrap.verify_retained_recovery(str(prior_v18), key, build)
        old_bytes = {path.relative_to(old).as_posix(): path.read_bytes()
                     for path in old.rglob("*") if path.is_file()}
        prior_v2_bytes = {path.relative_to(prior_v2).as_posix(): path.read_bytes()
                          for path in prior_v2.rglob("*") if path.is_file()}
        prior_v3_bytes = {path.relative_to(prior_v3).as_posix(): path.read_bytes()
                          for path in prior_v3.rglob("*") if path.is_file()}
        prior_v14_bytes = {path.relative_to(prior_v14).as_posix(): path.read_bytes()
                           for path in prior_v14.rglob("*") if path.is_file()}
        prior_v15_bytes = {path.relative_to(prior_v15).as_posix(): path.read_bytes()
                           for path in prior_v15.rglob("*") if path.is_file()}
        prior_v16_bytes = {path.relative_to(prior_v16).as_posix(): path.read_bytes()
                           for path in prior_v16.rglob("*") if path.is_file()}
        prior_v17_bytes = {path.relative_to(prior_v17).as_posix(): path.read_bytes()
                           for path in prior_v17.rglob("*") if path.is_file()}
        prior_v18_bytes = {path.relative_to(prior_v18).as_posix(): path.read_bytes()
                           for path in prior_v18.rglob("*") if path.is_file()}
        prior_v19_to_v22_bytes = [
            {path.relative_to(prior).as_posix(): path.read_bytes()
             for path in prior.rglob("*") if path.is_file()}
            for prior in prior_v19_to_v22]
        approved_before = {name: (old / name).read_bytes()
                           for name in bootstrap._retained_paths()}
        reference_manifest = (library / key / "manifest.json").read_bytes()

        # Model the camera cross-store recovery update: the active source has
        # new recovery support, while accepted v14-v17 bundles stay intact.
        support = self.install / "scripts/stock-first-recovery.py"
        with support.open("ab") as stream:
            stream.write(b"\n# synthetic recovery-v17 migration fixture\n")
        shutil.rmtree(current)

        def interrupted_before(_stage, _destination):
            raise KeyboardInterrupt("before recovery-version publication")

        args = (str(self.install), str(library), key, build)
        with self.assertRaises(KeyboardInterrupt):
            bootstrap._publish_retained_recovery(
                *args, interrupted_before)
        self.assertEqual(old_bytes, {
            path.relative_to(old).as_posix(): path.read_bytes()
            for path in old.rglob("*") if path.is_file()})
        self.assertFalse((library / bootstrap.RECOVERY_STORE / key).exists())

        rename = bootstrap._import_baseline(str(self.install))._rename_noreplace

        def interrupted_after(stage, destination):
            rename(stage, destination)
            raise KeyboardInterrupt("after recovery-version publication")

        with self.assertRaises(KeyboardInterrupt):
            bootstrap._publish_retained_recovery(*args, interrupted_after)
        migrated = bootstrap.retained_recovery_path(str(library), key)
        manifest = bootstrap.verify_retained_recovery(migrated, key, build)
        self.assertEqual(approved_before, {
            name: (pathlib.Path(migrated) / name).read_bytes()
            for name in approved_before})
        for relative in bootstrap.RECOVERY_SUPPORT:
            self.assertEqual(manifest["files"][relative],
                             bootstrap.sha256_file(
                                 self.install / relative))
        self.assertEqual(reference_manifest, (library / key / "manifest.json").read_bytes())
        self.assertEqual(old_bytes, {
            path.relative_to(old).as_posix(): path.read_bytes()
            for path in old.rglob("*") if path.is_file()})
        self.assertEqual(prior_v2_bytes, {
            path.relative_to(prior_v2).as_posix(): path.read_bytes()
            for path in prior_v2.rglob("*") if path.is_file()})
        self.assertEqual(prior_v3_bytes, {
            path.relative_to(prior_v3).as_posix(): path.read_bytes()
            for path in prior_v3.rglob("*") if path.is_file()})
        self.assertEqual(prior_v14_bytes, {
            path.relative_to(prior_v14).as_posix(): path.read_bytes()
            for path in prior_v14.rglob("*") if path.is_file()})
        self.assertEqual(prior_v15_bytes, {
            path.relative_to(prior_v15).as_posix(): path.read_bytes()
            for path in prior_v15.rglob("*") if path.is_file()})
        self.assertEqual(prior_v16_bytes, {
            path.relative_to(prior_v16).as_posix(): path.read_bytes()
            for path in prior_v16.rglob("*") if path.is_file()})
        self.assertEqual(prior_v17_bytes, {
            path.relative_to(prior_v17).as_posix(): path.read_bytes()
            for path in prior_v17.rglob("*") if path.is_file()})
        self.assertEqual(prior_v18_bytes, {
            path.relative_to(prior_v18).as_posix(): path.read_bytes()
            for path in prior_v18.rglob("*") if path.is_file()})
        for prior, expected in zip(prior_v19_to_v22, prior_v19_to_v22_bytes):
            self.assertEqual(expected, {
                path.relative_to(prior).as_posix(): path.read_bytes()
                for path in prior.rglob("*") if path.is_file()})
        self.assertEqual(bootstrap._publish_retained_recovery(*args, rename), migrated)

    def test_existing_recovery_bundle_rejects_changed_recovery_support(self):
        self.install_first()
        retained = self.retained_bundle()
        key = retained.name
        build = bootstrap.load_approved_identity(str(self.install))["build_fingerprint"]
        support = self.install / "scripts/stock-first-feature-service.py"
        with support.open("ab") as stream:
            stream.write(b"# changed recovery support\\n")
        args = (str(self.install), str(retained.parent.parent), key, build)
        rename = bootstrap._import_baseline(str(self.install))._rename_noreplace
        with self.assertRaisesRegex(RuntimeError, "advance the recovery version"):
            bootstrap._publish_retained_recovery(*args, rename)

    def test_independent_entry_resumes_uninstall_and_reinstall_reuses_approved_bundle(self):
        self.install_first()
        retained = self.retained_bundle()
        app = str(self.install)
        library = retained.parent.parent
        capture_manifest = library / retained.name / "manifest.json"
        snapshot_before = capture_manifest.read_bytes()
        before = {name: (retained / name).read_bytes() for name in bootstrap._retained_paths()}
        engine = bootstrap._import_module(
            str(retained / "scripts/stock-first-recovery.py"), "independent_fixture")
        manager_type = engine.RecoveryManager
        status = {"klipper_state": "ready", "print_state": "standby",
                  "idle_timeout_state": "ready", "is_paused": False,
                  "manual_probe_active": False, "cfs_activity": "unknown"}
        interrupted = {"path": "bin/stock-first-recovery.sh"}
        def unlink(path):
            os.unlink(path)
            if os.path.relpath(path, app) == interrupted["path"]:
                raise InterruptedError("fixture interrupted after unlink")
        def checker(root):
            return self.run_real_integrity_checker(
                os.path.join(root, "scripts/integrity/stock-integrity-check.py"),
                os.path.join(root, bootstrap.APPROVED_DIR))
        def manager(app_root, _ui, bootstrap_module=None):
            ui = bootstrap._load_ui(str(retained)).TerminalUI(
                output=io.StringIO(), input_fn=lambda: "y")
            return manager_type(app_root, ui, bootstrap_module=bootstrap_module,
                                state_probe=lambda: status,
                                native_check=lambda: (True, "fixture ready"),
                                stock_check=checker, unlink=unlink)
        first = manager(app, None, bootstrap)
        with mock.patch.object(manager_type, "_run_checker_bundle", side_effect=checker), self.assertRaises(InterruptedError):
            first.complete_uninstall(confirm=lambda _message: True)
        self.assertFalse((self.install / interrupted["path"]).exists())
        unknown = self.install / "unknown-file"
        unknown.write_text("owner data")
        with mock.patch.object(engine, "RecoveryManager", side_effect=manager), mock.patch.object(
                manager_type, "_run_checker_bundle", side_effect=checker):
            self.assertEqual(2, engine.main(["--app-root", app, "--resume"]))
            self.assertEqual("owner data", unknown.read_text())
            unknown.unlink()
            interrupted["path"] = "scripts/stock-first-recovery.py"
            self.assertEqual(2, engine.main(["--app-root", app, "--resume"]))
            self.assertFalse((self.install / "bin/stock-first-bootstrap.py").exists())
            # Interrupt final verification after all owned files and directories are removed.
            def stop_after_tree_removal(root):
                if not self.install.exists():
                    raise InterruptedError("fixture interrupted at finalization")
                return checker(root)
            with mock.patch.object(manager_type, "_run_checker_bundle",
                                   side_effect=stop_after_tree_removal):
                self.assertEqual(2, engine.main(["--app-root", app, "--resume"]))
            self.assertFalse(self.install.exists())
            self.assertEqual(0, engine.main(["--app-root", app, "--resume"]))
            self.assertEqual(0, engine.main(["--app-root", app, "--verify"]))
        self.assertFalse((self.udisk / engine.JOURNAL_NAME).exists())
        self.assertEqual(snapshot_before, capture_manifest.read_bytes())
        self.install_first()
        self.assertEqual(before, {name: (self.install / name).read_bytes() for name in before})
        ref = bootstrap._import_module(str(retained / "scripts/stock-first-reference.py"),
                                       "fixture_reference_history")
        events = [entry["event"] for entry in ref.validate_history(str(library))]
        self.assertEqual(1, events.count("stock_capture"))
        self.assertIn("complete_uninstall", events)
        self.assertIn("reference_reuse", events)

    def add_legacy_bytecode(self):
        caches = []
        for relative in bootstrap.LEGACY_BYTECODE_PATHS:
            path = self.install / relative
            path.write_bytes(b"legacy native Python bytecode fixture")
            os.chmod(path, 0o644)
            caches.append(path)
        return caches

    def test_managed_python_launchers_and_dynamic_imports_suppress_bytecode(self):
        launchers = ("stock-first-start.sh", "stock-first-menu.sh",
                     "stock-first-recovery.sh")
        for name in launchers:
            text = (TESTS.parent / "scripts" / name).read_text(encoding="utf-8")
            with self.subTest(launcher=name):
                self.assertIn("PYTHONDONTWRITEBYTECODE=1", text)
                self.assertIn("python3 -B", text)

        dynamic_importers = [path for path in
                             (TESTS.parent / "scripts").rglob("*.py")
                             if ".exec_module(" in path.read_text(encoding="utf-8")]
        self.assertTrue(dynamic_importers)
        for path in dynamic_importers:
            text = path.read_text(encoding="utf-8")
            flag = text.find("sys.dont_write_bytecode = True")
            first_import = text.find(".exec_module(")
            with self.subTest(importer=str(path.relative_to(TESTS.parent))):
                self.assertGreaterEqual(flag, 0)
                self.assertLess(flag, first_import)

        service_source = (TESTS.parent / "scripts/stock-first-feature-service.py").read_text(
            encoding="utf-8")
        self.assertIn("exec /usr/bin/python3 -B", service_source)
        self.assertIn('executable, "-B", server,', service_source)
        self.assertIn('"PYTHONDONTWRITEBYTECODE": "1"', service_source)

    def install_rejecting_legacy_checker(self):
        relative = "scripts/integrity/stock-integrity-check.py"
        checker_path = self.install / relative
        checker_path.write_text(
            "import sys\n"
            "print('legacy checker: calibration differs')\n"
            "sys.exit(2)\n")
        registry_path = self.install / bootstrap.REGISTRY_NAME
        registry = json.loads(registry_path.read_text())
        for feature in registry["features"].values():
            for entry in feature["owned_paths"]:
                if entry["path"] == relative:
                    entry["sha256"] = bootstrap.sha256_file(str(checker_path))
        registry_path.write_text(json.dumps(registry, sort_keys=True, indent=2) + "\n")
        return checker_path

    def incoming_checker_callback(self, checker_path, reference):
        return self.run_real_integrity_checker(checker_path, reference)

    def make_source_copy(self, destination):
        destination = pathlib.Path(destination)
        destination.mkdir(mode=0o755)
        for source_rel in bootstrap.SOURCE_COMPONENTS:
            source = TESTS.parent / pathlib.Path(source_rel)
            target = destination / pathlib.Path(source_rel)
            target.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
            shutil.copyfile(source, target)
            os.chmod(target, 0o755 if source_rel.endswith(".sh") else 0o644)
        return destination

    def prepare_recorded_physical_environment(self):
        template_root = self.fx.root / "rom/usr/share/klipper/config"
        old_template = template_root / self.fx.template
        new_template = template_root / RECORDED_PHYSICAL_K2_PLUS["rom_template"]
        old_template.rename(new_template)
        live_template = (self.fx.root / "usr/share/klipper/config" /
                         self.fx.template)
        live_template.rename(live_template.with_name(
            RECORDED_PHYSICAL_K2_PLUS["rom_template"]))
        self.fx.template = RECORDED_PHYSICAL_K2_PLUS["rom_template"]
        for logical, value in zip(bootstrap.DEVICE_TREE_MODEL_PATHS,
                                  RECORDED_PHYSICAL_K2_PLUS["device_tree_models"]):
            path = self.fx.root / logical.lstrip("/")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(value.encode("ascii") + b"\x00")
        openwrt = self.fx.root / "rom/etc/openwrt_version"
        openwrt.write_text(RECORDED_PHYSICAL_K2_PLUS["openwrt_version"] + "\n")
        (self.fx.root / "rom/etc/openwrt_release").write_text(
            "DISTRIB_ID='OpenWrt'\nDISTRIB_RELEASE='21.02-SNAPSHOT'\n")

    @staticmethod
    def recorded_uname():
        return test_stock_baseline.types.SimpleNamespace(
            machine=RECORDED_PHYSICAL_K2_PLUS["architecture"],
            release="recorded-test-kernel")

    @staticmethod
    def native_firmware_version(version="1.1.8.0"):
        return mock.patch.object(bootstrap, "_read_native_firmware_version",
                                 return_value=version)

    def install_under_recorded_runtime(self):
        with mock.patch.object(bootstrap.os, "uname", self.recorded_uname):
            self.install_first()

    def run_real_staged_checker(self, stage):
        app_root = os.path.dirname(os.path.dirname(stage))
        checker_path = os.path.join(app_root, "scripts", "integrity",
                                    "stock-integrity-check.py")
        return self.run_real_integrity_checker(checker_path, stage)

    def run_real_integrity_checker(self, checker_path, reference):
        checker = bootstrap._import_module(
            checker_path, "test_integrity_checker_" + str(id(self)))
        original_os = checker.os
        original_metadata = checker.metadata
        original_digest = checker.digest
        original_open = getattr(checker, "open", None)
        original_argv = sys.argv

        def mapped(path):
            if path == "/rom" or path.startswith("/rom/"):
                return str(self.fx.root / path.lstrip("/"))
            if any(path == root or path.startswith(root + "/") or
                   root.startswith(path.rstrip("/") + "/")
                   for root in checker.ROOTS + (checker.CONFIG_ROOT,)):
                return str(self.fx.root / path.lstrip("/"))
            return path

        class PathProxy:
            def __getattr__(self, name):
                member = getattr(os.path, name)
                if name == "lexists":
                    return lambda path: member(mapped(path))
                if name == "realpath":
                    return lambda path: member(mapped(path))
                return member

        class OSProxy:
            path = PathProxy()
            # The proxy maps absolute printer paths into a fixture tree and
            # cannot emulate openat-style descriptor traversal. The real
            # descriptor walker has dedicated POSIX tests; use the compatible
            # path fallback for these mapped native-state integrations.
            supports_dir_fd = set()
            supports_fd = set()

            def __getattr__(self, name):
                member = getattr(os, name)
                if name == "statvfs":
                    return lambda _path: test_stock_baseline.types.SimpleNamespace(
                        f_flag=os.ST_RDONLY)
                if name in ("lstat", "stat", "listdir", "readlink"):
                    return lambda path, *args, **kwargs: member(
                        mapped(path), *args, **kwargs)
                return member

        try:
            checker.os = OSProxy()
            checker.metadata = lambda path: original_metadata(mapped(path))
            checker.digest = lambda path: original_digest(mapped(path))
            checker.open = lambda path, *args, **kwargs: open(
                mapped(path), *args, **kwargs)
            sys.argv = ["checker"] + [
                str(pathlib.Path(reference) / name)
                for name in bootstrap.REFERENCE_FILES
            ]
            try:
                with test_stock_baseline.contextlib.redirect_stdout(
                        test_stock_baseline.io.StringIO()):
                    return checker.main()
            except Exception:
                return 1
        finally:
            checker.os = original_os
            checker.metadata = original_metadata
            checker.digest = original_digest
            sys.argv = original_argv
            if original_open is None:
                del checker.open
            else:
                checker.open = original_open

    def test_initial_install_is_private_registered_and_atomic(self):
        checked = []
        install = self.install_first(
            lambda stage: (checked.append(stage), self.run_real_staged_checker(stage))[0]
        )
        self.assertEqual(install, str(self.install))
        self.assertEqual(len(checked), 1)
        self.assertEqual(os.stat(install).st_mode & 0o777, 0o700)
        registry = bootstrap.validate_registry(
            str(self.install / bootstrap.REGISTRY_NAME), str(self.install)
        )
        core = registry["features"]["stock-first-core"]
        self.assertEqual(core["transaction_state"], "committed")
        owned = {entry["path"] for entry in core["owned_paths"]}
        self.assertIn("scripts/integrity/stock-integrity-check.py", owned)
        self.assertTrue(all(not path.startswith(("usr/", "etc/")) for path in owned))
        self.assertFalse(list(self.udisk.glob(".stock-first-install-*")))

    def test_repeated_startup_reuses_approved_baseline(self):
        self.install_first()
        baseline = (self.install / bootstrap.APPROVED_DIR /
                    bootstrap.REFERENCE_FILES[0]).read_bytes()
        calls = []
        result = bootstrap.bootstrap(
            str(TESTS.parent), str(self.udisk), system_root=str(self.fx.root),
            startup_checker=lambda _path: calls.append("checker") or 0,
        )
        self.assertEqual(result, str(self.install))
        self.assertEqual(calls, ["checker"])
        self.assertEqual((self.install / bootstrap.APPROVED_DIR /
                          bootstrap.REFERENCE_FILES[0]).read_bytes(), baseline)

    def test_recorded_device_tree_and_openwrt_are_facts_separate_from_firmware_testing(self):
        self.prepare_recorded_physical_environment()
        self.assertEqual(bootstrap._read_device_tree_models(str(self.fx.root)),
                         list(RECORDED_PHYSICAL_K2_PLUS["device_tree_models"]))
        self.assertEqual(bootstrap._read_openwrt_version(str(self.fx.root)),
                         RECORDED_PHYSICAL_K2_PLUS["openwrt_version"])
        self.assertEqual(next(iter(bootstrap.VERIFIED_FIRMWARE_BUILDS)),
                         RECORDED_PHYSICAL_K2_PLUS["build_fingerprint"])
        recorded_mapping = bootstrap.VERIFIED_FIRMWARE_BUILDS[
            RECORDED_PHYSICAL_K2_PLUS["build_fingerprint"]]
        self.assertEqual(recorded_mapping["firmware"], "1.1.8.0")
        self.assertEqual(recorded_mapping["validation"], "PHYSICALLY VERIFIED")
        with mock.patch.object(bootstrap.os, "uname", self.recorded_uname):
            verified = bootstrap._live_firmware_identity(
                str(TESTS.parent), str(self.fx.root))
        with self.native_firmware_version(), \
                mock.patch.object(bootstrap.os, "uname", self.recorded_uname):
            resolved = bootstrap._resolve_supported_identity(verified, str(self.fx.root))
        for field in ("model", "firmware", "architecture", "platform", "openwrt_version"):
            self.assertEqual(resolved[field], RECORDED_PHYSICAL_K2_PLUS[field])
        self.assertEqual(resolved["firmware_validation"], "UNTESTED")

    def test_shared_sun8iw20_without_supported_build_and_contradictions_fail_closed(self):
        self.prepare_recorded_physical_environment()
        unknown = {"identity": {"architecture": "armv7l", "kernel": "unknown",
                                "build_files": {}, "rom_template": "unknown"},
                   "build_fingerprint": "0" * 64}
        with self.assertRaisesRegex(RuntimeError, "ROM identity"):
            bootstrap._resolve_supported_identity(unknown, str(self.fx.root))
        with mock.patch.object(bootstrap.os, "uname", self.recorded_uname):
            verified = bootstrap._live_firmware_identity(
                str(TESTS.parent), str(self.fx.root))
        with self.native_firmware_version(), \
                mock.patch.object(bootstrap.os, "uname", self.recorded_uname):
            wrong_version = self.fx.root / "rom/etc/openwrt_version"
            wrong_version.write_text("22.03-SNAPSHOT\n")
            resolved = bootstrap._resolve_supported_identity(verified, str(self.fx.root))
            self.assertEqual(resolved["openwrt_version"], "22.03-SNAPSHOT")
            wrong_version.write_text(RECORDED_PHYSICAL_K2_PLUS["openwrt_version"] + "\n")
            contradictory = self.fx.root / "tmp/sysinfo/model"
            contradictory.write_bytes(b"unsupported-board\x00")
            with self.assertRaisesRegex(RuntimeError, "contradictory"):
                bootstrap._resolve_supported_identity(verified, str(self.fx.root))
        self.assertEqual(bootstrap.detect_printer_model(), "UNKNOWN")
        self.assertEqual(bootstrap.detect_firmware_version(), "UNKNOWN")

    def test_device_fact_detection_is_separate_from_compatibility_registry(self):
        self.prepare_recorded_physical_environment()
        with mock.patch.object(bootstrap.os, "uname", self.recorded_uname):
            verified = bootstrap._live_firmware_identity(
                str(TESTS.parent), str(self.fx.root))
        with self.native_firmware_version():
            observed = bootstrap.detect_device_identity(verified, str(self.fx.root),
                                                        self.recorded_uname())
        self.assertEqual(observed["model"], "Creality K2 Plus")
        self.assertEqual(observed["model_code"], "F008")
        self.assertEqual(observed["architecture"], "armv7l")
        self.assertEqual(observed["platform"], "sun8iw20")
        self.assertEqual(observed["os"], "OpenWrt")
        self.assertEqual(observed["openwrt_version"], "21.02-SNAPSHOT")
        self.assertEqual(observed["firmware"], "1.1.8.0")

    def test_preflight_detects_network_state_and_compatibility_independently(self):
        self.prepare_recorded_physical_environment()
        with mock.patch.object(bootstrap.os, "uname", self.recorded_uname):
            verified = bootstrap._live_firmware_identity(
                str(TESTS.parent), str(self.fx.root))
        with self.native_firmware_version(), \
                mock.patch.object(bootstrap.os, "uname", self.recorded_uname), \
                mock.patch.object(bootstrap, "detect_printer_state",
                                  return_value="STANDBY"), \
                mock.patch.object(bootstrap, "detect_ip_address",
                                  return_value="198.51.100.41"), \
                mock.patch.object(bootstrap, "detect_cfs_hardware",
                                  return_value={"status": "UNKNOWN", "units": "UNKNOWN",
                                                "filament_slots": "UNKNOWN",
                                                "api": "UNAVAILABLE"}):
            result = bootstrap.automatic_preflight(
                str(self.udisk), str(TESTS.parent), str(self.fx.root), verified)
        self.assertEqual(result["model"], "Creality K2 Plus")
        self.assertEqual(result["firmware"], "1.1.8.0")
        self.assertEqual(result["ip"], "198.51.100.41")
        self.assertEqual(result["state"], "STANDBY")
        self.assertEqual(result["firmware_validation"], "UNTESTED")
        self.assertEqual(result["core_compatibility"], "TECHNICALLY COMPATIBLE")
        self.assertEqual(result["cfs"]["status"], "UNKNOWN")

    def test_native_current_firmware_version_is_read_without_shell_or_network(self):
        tool = self.fx.root / "usr/sbin/fw_printenv"
        tool.parent.mkdir(parents=True)
        tool.write_text("native fixture")
        os.chmod(tool, 0o755)
        completed = test_stock_baseline.types.SimpleNamespace(
            returncode=0, stdout="version=1.2.3.4\n", stderr="")
        original_stat = os.stat

        def root_owned_tool(path, *args, **kwargs):
            if str(path) == str(tool):
                return test_stock_baseline.types.SimpleNamespace(
                    st_mode=stat.S_IFREG | 0o755, st_uid=0)
            return original_stat(path, *args, **kwargs)

        with mock.patch.object(bootstrap.os, "stat", side_effect=root_owned_tool), \
                mock.patch.object(bootstrap.os, "access", return_value=True), \
                mock.patch.object(bootstrap.subprocess, "run",
                                  return_value=completed) as run:
            self.assertEqual(bootstrap._read_native_firmware_version(str(self.fx.root)),
                             "1.2.3.4")
        self.assertEqual(run.call_args.args[0], [str(tool), "version"])
        self.assertEqual(run.call_args.kwargs["timeout"], 2)

    def test_native_firmware_query_rejects_unsafe_tool_permissions(self):
        tool = self.fx.root / "usr/sbin/fw_printenv"
        tool.parent.mkdir(parents=True)
        tool.write_text("native fixture")
        os.chmod(tool, 0o777)
        original_stat = os.stat

        def root_owned_tool(path, *args, **kwargs):
            if str(path) == str(tool):
                return test_stock_baseline.types.SimpleNamespace(
                    st_mode=stat.S_IFREG | 0o777, st_uid=0)
            return original_stat(path, *args, **kwargs)

        with mock.patch.object(bootstrap.os, "stat", side_effect=root_owned_tool), \
                mock.patch.object(bootstrap.subprocess, "run") as run:
            self.assertEqual(bootstrap._read_native_firmware_version(str(self.fx.root)),
                             "UNKNOWN")
        run.assert_not_called()

    def test_native_firmware_version_rejects_bad_or_ambiguous_environment_output(self):
        tool = self.fx.root / "usr/sbin/fw_printenv"
        tool.parent.mkdir(parents=True)
        tool.write_text("native fixture")
        os.chmod(tool, 0o755)
        cases = ((1, "version=1.2.3.4\n"),
                 (0, "version=1.2.3.4\nversion=1.2.3.5\n"),
                 (0, "version=1.2.3.4-pending\n"))
        for returncode, output in cases:
            completed = test_stock_baseline.types.SimpleNamespace(
                returncode=returncode, stdout=output, stderr="")
            with mock.patch.object(bootstrap.subprocess, "run", return_value=completed):
                self.assertEqual(bootstrap._read_native_firmware_version(
                    str(self.fx.root)), "UNKNOWN")

    def test_system_version_json_reads_verified_installed_firmware_field(self):
        path = self.fx.root / bootstrap.SYSTEM_FIRMWARE_VERSION_PATH.lstrip("/")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({
            "sys_version": "1.1.8.0", "fw_version": "",
            "app_version": 1, "hw_version": "board-family",
            "hw1_version": "", "st_version": "0",
            "website": "www.creality.com"}))
        self.assertEqual(bootstrap._read_system_firmware_version(str(self.fx.root)),
                         ("1.1.8.0", "AVAILABLE"))

    def test_system_version_json_accepts_future_installed_firmware_versions(self):
        path = self.fx.root / bootstrap.SYSTEM_FIRMWARE_VERSION_PATH.lstrip("/")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('{"sys_version":"1.8.12.3"}')
        self.assertEqual(bootstrap._read_system_firmware_version(str(self.fx.root)),
                         ("1.8.12.3", "AVAILABLE"))

    def test_system_version_json_rejects_pending_firmware_label(self):
        path = self.fx.root / bootstrap.SYSTEM_FIRMWARE_VERSION_PATH.lstrip("/")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('{"sys_version":"1.2.3.4-pending"}')
        self.assertEqual(bootstrap._read_system_firmware_version(str(self.fx.root)),
                         ("UNKNOWN", "MALFORMED"))

    def test_system_version_json_missing_malformed_duplicate_and_wrong_field_are_safe(self):
        self.assertEqual(bootstrap._read_system_firmware_version(str(self.fx.root)),
                         ("UNKNOWN", "UNAVAILABLE"))
        path = self.fx.root / bootstrap.SYSTEM_FIRMWARE_VERSION_PATH.lstrip("/")
        path.parent.mkdir(parents=True, exist_ok=True)
        for content in ("not json", '{"sys_version":1.1}',
                        '{"sys_version":"bad"}',
                        '{"sys_version":"1.1.8.0","sys_version":"1.1.8.1"}',
                        '{"firmware_version":"1.1.8.0"}'):
            path.write_text(content)
            self.assertEqual(bootstrap._read_system_firmware_version(
                str(self.fx.root)), ("UNKNOWN", "MALFORMED"))

    def test_firmware_sources_cross_check_and_native_value_wins_with_warning(self):
        self.prepare_recorded_physical_environment()
        path = self.fx.root / bootstrap.SYSTEM_FIRMWARE_VERSION_PATH.lstrip("/")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('{"sys_version":"1.1.8.0"}')
        with mock.patch.object(bootstrap.os, "uname", self.recorded_uname):
            verified = bootstrap._live_firmware_identity(
                str(TESTS.parent), str(self.fx.root))
        with self.native_firmware_version("1.1.8.0"):
            observed = bootstrap.detect_device_identity(
                verified, str(self.fx.root), self.recorded_uname())
        self.assertEqual(observed["firmware"], "1.1.8.0")
        self.assertEqual(observed["firmware_detection_status"], "CROSS_CHECKED")
        path.write_text('{"sys_version":"1.2.0.0"}')
        with self.native_firmware_version("1.1.8.0"):
            conflict = bootstrap.detect_device_identity(
                verified, str(self.fx.root), self.recorded_uname())
        self.assertEqual(conflict["firmware"], "1.1.8.0")
        self.assertEqual(conflict["firmware_detection_status"], "SECONDARY_CONFLICT")
        self.assertIn("system_version.json reports 1.2.0.0",
                      conflict["firmware_warning"])
        self.assertIn("Displaying the native version",
                      conflict["firmware_warning"])

    def test_system_version_secondary_source_works_when_native_query_unavailable(self):
        self.prepare_recorded_physical_environment()
        path = self.fx.root / bootstrap.SYSTEM_FIRMWARE_VERSION_PATH.lstrip("/")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('{"sys_version":"1.2.0.0"}')
        with mock.patch.object(bootstrap.os, "uname", self.recorded_uname):
            verified = bootstrap._live_firmware_identity(
                str(TESTS.parent), str(self.fx.root))
        verified["identity"]["build_files"]["/rom/etc/build"] = "f" * 64
        verified["build_fingerprint"] = bootstrap.hashlib.sha256(
            bootstrap.canonical(verified["identity"])).hexdigest()
        with mock.patch.object(bootstrap, "_read_native_firmware_version",
                               return_value="UNKNOWN"):
            observed = bootstrap.detect_device_identity(
                verified, str(self.fx.root), self.recorded_uname())
        self.assertEqual(observed["firmware"], "1.2.0.0")
        self.assertEqual(observed["firmware_detection_status"], "SECONDARY_ONLY")
        self.assertIn("unavailable", observed["firmware_warning"])

    def test_native_version_overrides_build_table_for_an_unregistered_firmware(self):
        self.prepare_recorded_physical_environment()
        with mock.patch.object(bootstrap.os, "uname", self.recorded_uname):
            verified = bootstrap._live_firmware_identity(
                str(TESTS.parent), str(self.fx.root))
        verified["identity"]["build_files"]["/rom/etc/build"] = "e" * 64
        verified["build_fingerprint"] = bootstrap.hashlib.sha256(
            bootstrap.canonical(verified["identity"])).hexdigest()
        with self.native_firmware_version("1.2.3.4"):
            observed = bootstrap.detect_device_identity(
                verified, str(self.fx.root), self.recorded_uname())
        self.assertEqual(observed["firmware"], "1.2.3.4")
        self.assertEqual(observed["firmware_source"],
                         "Creality fw_printenv version")
        self.assertEqual(observed["firmware_build_validation"], "UNTESTED")
        self.assertTrue(observed["firmware_consistent"])
        self.assertEqual(bootstrap._read_openwrt_version(str(self.fx.root)),
                         "21.02-SNAPSHOT")

    def test_native_version_difference_from_verified_build_is_displayed_and_untested(self):
        self.prepare_recorded_physical_environment()
        with mock.patch.object(bootstrap.os, "uname", self.recorded_uname):
            verified = bootstrap._live_firmware_identity(
                str(TESTS.parent), str(self.fx.root))
        with self.native_firmware_version("1.1.9.0"):
            with mock.patch.dict(bootstrap.VERIFIED_FIRMWARE_BUILDS,
                                 {verified["build_fingerprint"]: {
                                     "firmware": "1.1.8.0",
                                     "validation": "PHYSICALLY VERIFIED"}}):
                detected = bootstrap.detect_device_identity(
                    verified, str(self.fx.root), self.recorded_uname())
            self.assertEqual(detected["firmware"], "1.1.9.0")
            self.assertFalse(detected["firmware_consistent"])
            self.assertEqual(detected["firmware_build_validation"], "UNTESTED")
            with mock.patch.object(bootstrap.os, "uname", self.recorded_uname), \
                    mock.patch.dict(bootstrap.VERIFIED_FIRMWARE_BUILDS,
                                 {verified["build_fingerprint"]: {
                                     "firmware": "1.1.8.0",
                                     "validation": "PHYSICALLY VERIFIED"}}):
                result = bootstrap._resolve_supported_identity(verified, str(self.fx.root))
            self.assertEqual(result["firmware"], "1.1.9.0")
            self.assertEqual(result["firmware_validation"], "UNTESTED")

    def test_core_install_allows_untested_f008_build_and_alternate_cpu_architecture(self):
        self.prepare_recorded_physical_environment()
        with mock.patch.object(bootstrap.os, "uname", return_value=
                               test_stock_baseline.types.SimpleNamespace(
                                   machine="aarch64", release="alternate-kernel")):
            verified = bootstrap._live_firmware_identity(
                str(TESTS.parent), str(self.fx.root))
            verified["identity"]["build_files"]["/rom/etc/build"] = "c" * 64
            verified["build_fingerprint"] = bootstrap.hashlib.sha256(
                bootstrap.canonical(verified["identity"])).hexdigest()
            result = bootstrap._resolve_supported_identity(
                verified, str(self.fx.root))
        self.assertEqual(result["model"], "Creality K2 Plus")
        self.assertEqual(result["firmware"], "UNKNOWN")
        self.assertEqual(result["firmware_validation"], "UNTESTED")
        self.assertEqual(result["core_compatibility"], "TECHNICALLY COMPATIBLE")

    def test_unknown_os_family_and_missing_transaction_capability_fail_closed(self):
        self.prepare_recorded_physical_environment()
        with mock.patch.object(bootstrap.os, "uname", self.recorded_uname):
            verified = bootstrap._live_firmware_identity(
                str(TESTS.parent), str(self.fx.root))
        with mock.patch.object(bootstrap, "_read_operating_system", return_value="UNKNOWN"), \
                mock.patch.object(bootstrap.os, "uname", self.recorded_uname):
            with self.assertRaisesRegex(RuntimeError, "OpenWrt operating system"):
                bootstrap._resolve_supported_identity(verified, str(self.fx.root))
        with mock.patch.object(bootstrap, "_read_operating_system",
                               return_value="OpenWrt"), \
                mock.patch.object(bootstrap.os, "uname", self.recorded_uname), \
                mock.patch("ctypes.CDLL", return_value=test_stock_baseline.types.SimpleNamespace()):
            with self.assertRaisesRegex(RuntimeError, "atomic directory publication"):
                bootstrap._resolve_supported_identity(verified, str(self.fx.root))

    @staticmethod
    def cfs_unused_unit():
        return {"state": "None", "filament": "None",
                "filament_detected": "None", "version": "-1",
                "type": "None", "mode": "-1", "temperature": "None",
                "material_type": ["-1"] * 4, "color_value": ["-1"] * 4}

    @staticmethod
    def cfs_connected_unit():
        return {"state": "connect", "filament": "None",
                "filament_detected": "None", "version": "1.5.3",
                "type": "CFS", "mode": "0", "temperature": "20",
                "material_type": ["101001"] * 4,
                "color_value": ["0FFFFFF", "0000000", "0C12E1F", "00A2989"]}

    def cfs_response(self, box):
        return io.BytesIO(json.dumps({"result": {"status": {"box": box}}}).encode())

    def test_menu_runtime_queries_live_printer_and_cfs_in_one_bounded_request(self):
        box = {"enable": 1, "state": "connect", "T1": self.cfs_connected_unit()}
        payload = {"result": {"status": {
            "print_stats": {"state": "printing"}, "box": box}}}
        response = io.BytesIO(json.dumps(payload).encode())
        with mock.patch.object(urllib.request, "urlopen",
                               return_value=response) as urlopen:
            result = bootstrap.detect_menu_runtime(timeout=0.8)
        request = urlopen.call_args.args[0]
        self.assertEqual(request.full_url,
                         "http://127.0.0.1:7125/printer/objects/query?print_stats=state&box")
        self.assertEqual(urlopen.call_args.kwargs["timeout"], 0.8)
        self.assertEqual(result["source"], "LIVE_MOONRAKER")
        self.assertEqual(result["state"], "PRINTING")
        self.assertEqual(result["cfs"]["status"], "CONNECTED")
        self.assertEqual(result["cfs"]["filament_slots"], 4)

    def test_menu_runtime_fails_closed_when_native_query_is_unavailable(self):
        with mock.patch.object(urllib.request, "urlopen",
                               side_effect=OSError("offline")) as urlopen:
            result = bootstrap.detect_menu_runtime(timeout=0.8)
        self.assertEqual(urlopen.call_count, 1)
        self.assertEqual(result["source"], "UNAVAILABLE")
        self.assertEqual(result["state"], "UNKNOWN")
        self.assertEqual(result["cfs"]["status"], "UNKNOWN")
        self.assertEqual(result["cfs"]["filament_slots"], "UNKNOWN")

    def test_cfs_detection_matches_recorded_physical_box_response(self):
        box = {"enable": 1, "state": "connect", "filament": 1,
               "auto_refill": 1, "filament_useup": 1,
               "T1": self.cfs_connected_unit(),
               "T2": self.cfs_unused_unit(),
               "T3": self.cfs_unused_unit(),
               "T4": self.cfs_unused_unit(),
               "dry_and_humidity": "private-value",
               "measuring_wheel": "private-value", "vender": "private-value",
               "remain_len": "private-value", "change_color_num": 2,
               "same_material": 1, "map": "private-value",
               "serial_number": "PRIVATE_SERIAL", "uuid": "PRIVATE_UUID",
               "rfid": "PRIVATE_RFID"}
        with mock.patch.object(urllib.request, "urlopen",
                               return_value=self.cfs_response(box)) as urlopen:
            result = bootstrap.detect_cfs_hardware()
        self.assertEqual(urlopen.call_args.args[0].full_url,
                         "http://127.0.0.1:7125/printer/objects/query?box")
        self.assertEqual(result["status"], "CONNECTED")
        self.assertEqual(result["units"], 1)
        self.assertEqual(result["filament_slots"], 4)
        self.assertEqual(result["unused_entries"], 3)
        self.assertNotIn("loaded_filaments", result)
        self.assertNotIn("PRIVATE_SERIAL", repr(result))
        self.assertNotIn("PRIVATE_UUID", repr(result))
        self.assertNotIn("PRIVATE_RFID", repr(result))

    def test_cfs_detection_counts_multiple_nonsequential_units(self):
        box = {"enable": 1, "state": "connect",
               "T1": self.cfs_unused_unit(),
               "T2": self.cfs_connected_unit(),
               "T3": self.cfs_unused_unit(),
               "T4": self.cfs_connected_unit()}
        with mock.patch.object(urllib.request, "urlopen",
                               return_value=self.cfs_response(box)):
            result = bootstrap.detect_cfs_hardware()
        self.assertEqual(result["status"], "CONNECTED")
        self.assertEqual(result["units"], 2)
        self.assertEqual(result["filament_slots"], 8)

    def test_cfs_all_unused_entries_do_not_count_as_hardware(self):
        box = {"enable": 1, "state": "disconnect"}
        box.update({"T{0}".format(index): self.cfs_unused_unit()
                    for index in range(1, 5)})
        with mock.patch.object(urllib.request, "urlopen",
                               return_value=self.cfs_response(box)):
            result = bootstrap.detect_cfs_hardware()
        self.assertEqual(result["status"], "NO_CFS_CONNECTED")
        self.assertEqual(result["units"], 0)
        self.assertEqual(result["filament_slots"], 0)

    def test_cfs_disabled_disconnected_and_contradictory_states(self):
        unused = {"enable": 0, "state": "disconnect",
                  "T1": self.cfs_unused_unit()}
        disconnected_unit = self.cfs_connected_unit()
        disconnected_unit["state"] = "disconnect"
        disconnected = {"enable": 1, "state": "disconnect",
                        "T1": disconnected_unit}
        contradictory = {"enable": 1, "state": "connect",
                         "T1": self.cfs_unused_unit()}
        results = []
        for box in (unused, disconnected, contradictory):
            with mock.patch.object(urllib.request, "urlopen",
                                   return_value=self.cfs_response(box)):
                results.append(bootstrap.detect_cfs_hardware())
        self.assertEqual([item["status"] for item in results],
                         ["DISABLED", "DISCONNECTED", "CONTRADICTORY"])

    def test_cfs_unknown_future_and_contradictory_unit_states_fail_closed(self):
        future = self.cfs_connected_unit()
        future["state"] = "initializing-v2"
        invalid_connect = self.cfs_connected_unit()
        invalid_connect["version"] = "-1"
        results = []
        for box in ({"enable": 1, "state": "connect", "T1": future},
                    {"enable": 1, "state": "connect", "T1": invalid_connect}):
            with mock.patch.object(urllib.request, "urlopen",
                                   return_value=self.cfs_response(box)):
                results.append(bootstrap.detect_cfs_hardware())
        self.assertEqual(results[0]["status"], "UNKNOWN")
        self.assertEqual(results[0]["units"], "UNKNOWN")
        self.assertEqual(results[1]["status"], "CONTRADICTORY")

    def test_cfs_api_failure_and_missing_box_object_report_unknown(self):
        with mock.patch.object(urllib.request, "urlopen",
                               side_effect=OSError("Moonraker unavailable")):
            offline = bootstrap.detect_cfs_hardware()
        self.assertEqual(offline["status"], "UNKNOWN")
        self.assertEqual(offline["units"], "UNKNOWN")
        self.assertEqual(offline["api"], "UNAVAILABLE")
        with mock.patch.object(urllib.request, "urlopen",
                               return_value=io.BytesIO(
                                   b'{"result":{"status":{}}}')):
            absent = bootstrap.detect_cfs_hardware()
        self.assertEqual(absent["status"], "UNKNOWN")
        self.assertEqual(absent["api"], "AVAILABLE")

    def test_cfs_does_not_infer_loaded_filament_from_material_metadata(self):
        box = {"enable": 1, "state": "connect", "filament": 1,
               "T1": self.cfs_connected_unit()}
        with mock.patch.object(urllib.request, "urlopen",
                               return_value=self.cfs_response(box)):
            result = bootstrap.detect_cfs_hardware()
        self.assertEqual(result["filament_slots"], 4)
        self.assertNotIn("loaded", " ".join(result.keys()).lower())

    def test_other_native_model_family_and_architecture_are_reported_truthfully(self):
        self.prepare_recorded_physical_environment()
        identity = {"architecture": "aarch64", "kernel": "test-kernel",
                    "build_files": {"/rom/etc/build": "a" * 64},
                    "rom_template": "F012_CR0CN200400C10"}
        bundle = {"identity": identity,
                  "build_fingerprint": bootstrap.hashlib.sha256(
                      bootstrap.canonical(identity)).hexdigest()}
        runtime = test_stock_baseline.types.SimpleNamespace(
            machine="aarch64", release="test-kernel")
        observed = bootstrap.detect_device_identity(bundle, str(self.fx.root), runtime)
        self.assertEqual(observed["model_code"], "F012")
        self.assertEqual(observed["model"], "Creality K2 series (F012)")
        self.assertEqual(observed["architecture"], "aarch64")
        self.assertEqual(observed["firmware"], "UNKNOWN")
        with self.assertRaisesRegex(RuntimeError, "unsupported"):
            bootstrap._resolve_supported_identity(bundle, str(self.fx.root))

    def test_unregistered_build_reports_unknown_firmware_and_unverified_history(self):
        self.prepare_recorded_physical_environment()
        with mock.patch.object(bootstrap.os, "uname", self.recorded_uname):
            verified = bootstrap._live_firmware_identity(
                str(TESTS.parent), str(self.fx.root))
        verified["identity"]["build_files"]["/rom/etc/build"] = "d" * 64
        verified["build_fingerprint"] = bootstrap.hashlib.sha256(
            bootstrap.canonical(verified["identity"])).hexdigest()
        observed = bootstrap.detect_device_identity(
            verified, str(self.fx.root), self.recorded_uname())
        self.assertEqual(observed["firmware"], "UNKNOWN")
        self.assertEqual(observed["firmware_source"], "UNKNOWN")
        self.assertEqual(observed["firmware_build_validation"], "UNTESTED")
        self.assertEqual(observed["os"], "OpenWrt")
        self.assertEqual(observed["openwrt_version"], "21.02-SNAPSHOT")

    def test_unknown_model_code_is_not_inferred_from_shared_platform(self):
        self.prepare_recorded_physical_environment()
        identity = {"architecture": "armv7l", "kernel": "test-kernel",
                    "build_files": {"/rom/etc/build": "b" * 64},
                    "rom_template": "F999_CUSTOM_BOARD"}
        bundle = {"identity": identity,
                  "build_fingerprint": bootstrap.hashlib.sha256(
                      bootstrap.canonical(identity)).hexdigest()}
        runtime = test_stock_baseline.types.SimpleNamespace(
            machine="armv7l", release="test-kernel")
        observed = bootstrap.detect_device_identity(bundle, str(self.fx.root), runtime)
        self.assertEqual(observed["platform"], "sun8iw20")
        self.assertEqual(observed["model"], "UNKNOWN")
        self.assertEqual(observed["model_code"], "F999")
        self.assertEqual(observed["firmware"], "UNKNOWN")

    def test_initial_install_uses_recorded_identity_and_reaches_consent(self):
        self.prepare_recorded_physical_environment()
        with mock.patch.object(bootstrap.os, "uname", self.recorded_uname):
            verified = bootstrap._live_firmware_identity(
                str(TESTS.parent), str(self.fx.root))
            reviews = []
            with self.native_firmware_version(), \
                    mock.patch.object(bootstrap.os, "uname", self.recorded_uname), \
                    mock.patch.object(bootstrap, "detect_printer_state",
                                      return_value=RECORDED_PHYSICAL_K2_PLUS["state"]), \
                    mock.patch.object(bootstrap, "detect_cfs_hardware",
                                      return_value={"status": "UNKNOWN", "units": "UNKNOWN",
                                                    "filament_slots": "UNKNOWN",
                                                    "api": "UNAVAILABLE"}):
                result = bootstrap.bootstrap(
                    str(TESTS.parent), str(self.udisk), system_root=str(self.fx.root),
                    consent_provider=lambda review: reviews.append(review) or False,
                    staged_checker=lambda _path: 0,
                    reference_confirmation=lambda _message: True,
                )
        self.assertIsNone(result)
        self.assertEqual(len(reviews), 1)
        self.assertIn("Printer model: Creality K2 Plus", reviews[0])
        self.assertIn("Firmware version: 1.1.8.0", reviews[0])
        self.assertIn("Firmware build validation: UNTESTED", reviews[0])

    def test_recorded_identity_update_decline_preserves_legacy_installation(self):
        self.prepare_recorded_physical_environment()
        with mock.patch.object(bootstrap.os, "uname", self.recorded_uname):
            self.install_first(facts={key: RECORDED_PHYSICAL_K2_PLUS[key]
                                      for key in ("model", "firmware", "platform")})
            baseline = json.loads((self.install / bootstrap.APPROVED_DIR /
                                   bootstrap.REFERENCE_FILES[0]).read_text())
            verified = {"identity": baseline["identity"],
                        "build_fingerprint": baseline["build_fingerprint"]}
            caches = self.add_legacy_bytecode()
            references = [os.path.join(bootstrap.APPROVED_DIR, name)
                          for name in bootstrap.REFERENCE_FILES]
            before = {path.relative_to(self.install).as_posix():
                      (path.read_bytes(), path.stat().st_mode & 0o777)
                      for path in self.install.rglob("*") if path.is_file()}
            ui_module = bootstrap._load_ui(str(TESTS.parent))
            output = io.StringIO()
            ui = ui_module.TerminalUI(output, io.StringIO("n\n"))
            with self.native_firmware_version(), \
                    mock.patch.object(bootstrap.os, "uname", self.recorded_uname), \
                    mock.patch.object(bootstrap, "detect_printer_state",
                                      return_value=RECORDED_PHYSICAL_K2_PLUS["state"]), \
                    mock.patch.object(bootstrap, "detect_cfs_hardware",
                                      return_value={"status": "UNKNOWN", "units": "UNKNOWN",
                                                    "filament_slots": "UNKNOWN",
                                                    "api": "UNAVAILABLE"}):
                bootstrap.bootstrap(
                    str(TESTS.parent), str(self.udisk), system_root=str(self.fx.root),
                    startup_checker=lambda _path: 0, update=True, ui=ui,
                    staged_checker=lambda _path: 0,
                )
        after = {path.relative_to(self.install).as_posix():
                 (path.read_bytes(), path.stat().st_mode & 0o777)
                 for path in self.install.rglob("*") if path.is_file()}
        self.assertEqual(before, after)
        self.assertTrue(all(path.exists() for path in caches))
        self.assertTrue(all(relative in before for relative in references))
        self.assertIn("This will update the Creality K2 Plus Helper Script.\n"
                      "Your existing approved stock reference will be preserved.\n"
                      "Do you want to proceed: yes (y) / no (n)?", output.getvalue())

    def test_recorded_identity_yes_update_migrates_bytecode_and_preserves_approval(self):
        self.prepare_recorded_physical_environment()
        with mock.patch.object(bootstrap.os, "uname", self.recorded_uname):
            self.install_first(facts={key: RECORDED_PHYSICAL_K2_PLUS[key]
                                      for key in ("model", "firmware", "platform")})
            baseline = json.loads((self.install / bootstrap.APPROVED_DIR /
                                   bootstrap.REFERENCE_FILES[0]).read_text())
            verified = {"identity": baseline["identity"],
                        "build_fingerprint": baseline["build_fingerprint"]}
            caches = self.add_legacy_bytecode()
            reference_paths = [os.path.join(bootstrap.APPROVED_DIR, name)
                              for name in bootstrap.REFERENCE_FILES]
            reference_paths += [os.path.join(bootstrap.CANDIDATE_DIR, name)
                                for name in bootstrap.CANDIDATE_FILES]
            references = {path: (self.install / path).read_bytes()
                          for path in reference_paths}
            ui_module = bootstrap._load_ui(str(TESTS.parent))
            output = io.StringIO()
            ui = ui_module.TerminalUI(output, io.StringIO("yes\n"))
            with self.native_firmware_version(), \
                    mock.patch.object(bootstrap.os, "uname", self.recorded_uname), \
                    mock.patch.object(bootstrap, "detect_printer_state",
                                      return_value=RECORDED_PHYSICAL_K2_PLUS["state"]), \
                    mock.patch.object(bootstrap, "detect_cfs_hardware",
                                      return_value={"status": "UNKNOWN", "units": "UNKNOWN",
                                                    "filament_slots": "UNKNOWN",
                                                    "api": "UNAVAILABLE"}):
                result = bootstrap.bootstrap(
                    str(TESTS.parent), str(self.udisk), system_root=str(self.fx.root),
                    startup_checker=lambda _path: 0, update=True, ui=ui,
                    staged_checker=lambda _path: 0,
                )
        self.assertEqual(result, str(self.install))
        self.assertTrue(all(not path.exists() for path in caches))
        self.assertEqual({path: (self.install / path).read_bytes()
                          for path in references}, references)
        self.assertIn("UPDATE SUCCESSFUL", output.getvalue())

    def test_native_network_detection_falls_back_to_busybox_ifconfig(self):
        ip_output = ("1: lo: <LOOPBACK,UP> mtu 65536\n"
                     "    inet 127.0.0.1/8 scope host lo\n"
                     "2: eth0: <BROADCAST,UP> mtu 1500\n"
                     "    inet6 fe80::1/64 scope link\n")
        ifconfig_output = ("lo      Link encap:Local Loopback\n"
                           "          inet addr:127.0.0.1 Mask:255.0.0.0\n"
                           "eth0    Link encap:Ethernet HWaddr 00:00:00:00:00:01\n"
                           "          inet addr:192.0.2.44 Bcast:192.0.2.255\n")
        with mock.patch.object(bootstrap.socket, "socket", side_effect=OSError("no ioctl")), \
                mock.patch.object(bootstrap, "_network_tool_outputs",
                                  return_value=[(ip_output, True),
                                                (ifconfig_output, False)]):
            self.assertEqual(bootstrap.detect_ip_address(), "192.0.2.44")

    def test_native_network_detection_tries_each_nonloopback_interface(self):
        probe = test_stock_baseline.types.SimpleNamespace(fileno=lambda: 7, close=lambda: None)
        response = b"\x00" * 20 + bootstrap.socket.inet_aton("198.51.100.8")

        def ioctl(_fd, _operation, request):
            interface = request[:16].split(b"\x00", 1)[0].decode("ascii")
            if interface == "eth0":
                raise OSError("interface has no IPv4")
            return response

        with mock.patch.object(bootstrap.socket, "socket", return_value=probe), \
                mock.patch.object(bootstrap.socket, "if_nameindex",
                                  return_value=[(1, "lo"), (2, "eth0"), (3, "wlan0")]), \
                mock.patch.object(fcntl, "ioctl", side_effect=ioctl), \
                mock.patch.object(bootstrap, "_network_tool_outputs", return_value=[]):
            self.assertEqual(bootstrap.detect_ip_address(), "198.51.100.8")

    def test_network_detection_handles_multiple_interfaces_and_skips_loopback(self):
        output = ("1: lo: <LOOPBACK,UP> mtu 65536\n"
                  "    inet 127.0.0.1/8 scope host lo\n"
                  "2: eth0@if12: <BROADCAST,UP> mtu 1500\n"
                  "    inet 192.0.2.10/24 brd 192.0.2.255 scope global eth0\n"
                  "3: wlan0: <BROADCAST,UP> mtu 1500\n"
                  "    inet 198.51.100.22/24 scope global wlan0\n")
        self.assertEqual(bootstrap._parse_network_tool_output(output, True),
                         "192.0.2.10")

    def test_network_detection_returns_unknown_offline_or_without_nonloopback_ipv4(self):
        output = ("1: lo: <LOOPBACK,UP> mtu 65536\n"
                  "    inet 127.0.0.1/8 scope host lo\n"
                  "2: wlan0: <BROADCAST,UP> mtu 1500\n"
                  "    inet6 fe80::2/64 scope link\n")
        self.assertIsNone(bootstrap._parse_network_tool_output(output, True))
        with mock.patch.object(bootstrap.socket, "socket", side_effect=OSError("offline")), \
                mock.patch.object(bootstrap, "_network_tool_outputs", return_value=[]):
            self.assertEqual(bootstrap.detect_ip_address(), "UNKNOWN")

    def test_ip_information_failure_does_not_block_status_display(self):
        with mock.patch.object(bootstrap, "detect_ip_address",
                               side_effect=OSError("network tools unavailable")), \
                mock.patch.object(bootstrap, "detect_printer_state",
                                  return_value="STANDBY"):
            info = bootstrap.display_information()
        self.assertEqual(info["ip"], "UNKNOWN")
        self.assertEqual(info["state"], "STANDBY")

    def test_display_reports_observed_network_and_os_without_supported_build(self):
        with mock.patch.object(bootstrap, "detect_ip_address",
                               return_value="192.0.2.99"), \
                mock.patch.object(bootstrap, "detect_printer_state",
                                  return_value="STANDBY"):
            info = bootstrap.display_information()
        self.assertEqual(info["ip"], "192.0.2.99")
        self.assertEqual(info["model"], "UNKNOWN")
        self.assertEqual(info["firmware"], "UNKNOWN")

    def test_busybox_tool_discovery_uses_read_only_local_commands(self):
        completed = test_stock_baseline.types.SimpleNamespace(
            returncode=0, stdout="eth0 Link encap:Ethernet\n inet addr:192.0.2.60\n",
            stderr="")
        which = lambda name, path=None: "/bin/busybox" if name == "busybox" else None
        with mock.patch.object(shutil, "which", side_effect=which), \
                mock.patch.object(bootstrap.subprocess, "run", return_value=completed) as run:
            outputs = list(bootstrap._network_tool_outputs())
        self.assertEqual(outputs[0][0], completed.stdout)
        self.assertEqual(run.call_args_list[0].args[0],
                         ["/bin/busybox", "ip", "addr", "show"])
        self.assertEqual(run.call_args_list[1].args[0],
                         ["/bin/busybox", "ifconfig", "-a"])
        self.assertEqual(bootstrap._parse_network_tool_output(
            completed.stdout, False), "192.0.2.60")

    def test_exact_legacy_layout_and_layout_without_bytecode_are_valid(self):
        self.install_first()
        registry = bootstrap.validate_registry(
            str(self.install / bootstrap.REGISTRY_NAME), str(self.install))
        bootstrap.validate_install_layout(str(self.install), registry)
        self.add_legacy_bytecode()
        bootstrap.validate_install_layout(str(self.install), registry)

    def test_declined_legacy_update_preserves_every_file_byte_for_byte(self):
        self.install_first()
        self.add_legacy_bytecode()
        before = {path.relative_to(self.install).as_posix():
                  (path.read_bytes(), path.stat().st_mode & 0o777)
                  for path in self.install.rglob("*") if path.is_file()}
        bootstrap.bootstrap(
            str(TESTS.parent), str(self.udisk), system_root=str(self.fx.root),
            startup_checker=lambda _path: 0, update=True,
            update_confirmation=lambda: False, staged_checker=lambda _path: 0,
            preflight=lambda *_args: None,
        )
        after = {path.relative_to(self.install).as_posix():
                 (path.read_bytes(), path.stat().st_mode & 0o777)
                 for path in self.install.rglob("*") if path.is_file()}
        self.assertEqual(before, after)

    def test_approved_legacy_update_migrates_without_caches_and_preserves_references(self):
        self.install_first()
        caches = self.add_legacy_bytecode()
        references = {relative: (self.install / relative).read_bytes()
                      for relative in [os.path.join(bootstrap.APPROVED_DIR, name)
                                       for name in bootstrap.REFERENCE_FILES]}
        bootstrap.bootstrap(
            str(TESTS.parent), str(self.udisk), system_root=str(self.fx.root),
            startup_checker=lambda _path: 0, update=True,
            update_confirmation=lambda: True, staged_checker=lambda _path: 0,
            preflight=lambda *_args: None,
        )
        self.assertTrue(all(not path.exists() for path in caches))
        self.assertEqual({relative: (self.install / relative).read_bytes()
                          for relative in references}, references)
        self.assertEqual(list(self.udisk.glob(".stock-first-update-*")), [])

    def test_failed_legacy_migration_restores_previous_install_with_caches(self):
        self.install_first()
        caches = self.add_legacy_bytecode()
        before = {path.relative_to(self.install).as_posix(): path.read_bytes()
                  for path in self.install.rglob("*") if path.is_file()}
        checks = []

        def fail_updated_tree(_path):
            checks.append(1)
            return 2 if len(checks) == 2 else 0

        with self.assertRaisesRegex(RuntimeError, "post-publication verification"):
            bootstrap.bootstrap(
                str(TESTS.parent), str(self.udisk), system_root=str(self.fx.root),
                startup_checker=lambda _path: 0, update=True,
                update_confirmation=lambda: True, staged_checker=fail_updated_tree,
                preflight=lambda *_args: None,
            )
        after = {path.relative_to(self.install).as_posix(): path.read_bytes()
                 for path in self.install.rglob("*") if path.is_file()}
        self.assertEqual(before, after)
        self.assertTrue(all(path.exists() for path in caches))
        self.assertEqual(len(checks), 2)

    def test_unknown_bytecode_and_cache_directory_are_rejected(self):
        self.install_first()
        unknown = self.install / "scripts/unknown.pyc"
        unknown.write_bytes(b"unknown")
        with self.assertRaisesRegex(RuntimeError, "unowned files"):
            bootstrap.validate_install_layout(
                str(self.install), bootstrap.validate_registry(
                    str(self.install / bootstrap.REGISTRY_NAME), str(self.install)))
        unknown.unlink()
        cache_dir = self.install / "scripts/__pycache__"
        cache_dir.mkdir()
        with self.assertRaisesRegex(RuntimeError, "unowned directories"):
            bootstrap.validate_install_layout(
                str(self.install), bootstrap.validate_registry(
                    str(self.install / bootstrap.REGISTRY_NAME), str(self.install)))

    def test_legacy_bytecode_symlink_hardlink_and_unsafe_permissions_are_rejected(self):
        self.install_first()
        cache = self.install / sorted(bootstrap.LEGACY_BYTECODE_PATHS)[0]
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.symlink_to(self.install / "bin/stock-first-bootstrap.py")
        with self.assertRaises(RuntimeError):
            bootstrap.validate_install_layout(
                str(self.install), bootstrap.validate_registry(
                    str(self.install / bootstrap.REGISTRY_NAME), str(self.install)))
        cache.unlink()
        cache.write_bytes(b"legacy")
        os.chmod(cache, 0o666)
        with self.assertRaisesRegex(RuntimeError, "permissions"):
            bootstrap.validate_install_layout(
                str(self.install), bootstrap.validate_registry(
                    str(self.install / bootstrap.REGISTRY_NAME), str(self.install)))
        os.chmod(cache, 0o600)
        linked = cache.with_name("linked.pyc")
        os.link(cache, linked)
        with self.assertRaisesRegex(RuntimeError, "permissions"):
            bootstrap.validate_install_layout(
                str(self.install), bootstrap.validate_registry(
                    str(self.install / bootstrap.REGISTRY_NAME), str(self.install)))

    def test_modified_registered_source_and_non_root_owned_cache_are_rejected(self):
        self.install_first()
        caches = self.add_legacy_bytecode()
        source = self.install / bootstrap.LEGACY_BYTECODE_SOURCES[0]
        source.write_bytes(source.read_bytes() + b"# modified\n")
        with self.assertRaisesRegex(RuntimeError, "hash differs"):
            bootstrap.validate_registry(str(self.install / bootstrap.REGISTRY_NAME),
                                        str(self.install))
        source.write_bytes((TESTS.parent / bootstrap.LEGACY_BYTECODE_SOURCES[0]).read_bytes())
        os.chown(caches[0], 65534, 65534)
        with self.assertRaisesRegex(RuntimeError, "permissions"):
            bootstrap.validate_install_layout(
                str(self.install), bootstrap.validate_registry(
                    str(self.install / bootstrap.REGISTRY_NAME), str(self.install)))

    def test_python_helpers_and_child_checker_do_not_generate_bytecode(self):
        self.install_first()
        for _ in range(2):
            bootstrap.bootstrap(
                str(TESTS.parent), str(self.udisk), system_root=str(self.fx.root),
                startup_checker=lambda _path: 0,
            )
            bootstrap.run_checker(str(self.install), print_output=False)
        self.assertTrue(all("__pycache__" not in str(path)
                            for path in self.install.rglob("*")))
        self.assertTrue(all(path.suffix != ".pyc" for path in self.install.rglob("*")))
        self.assertTrue(bootstrap.sys.dont_write_bytecode)

    def test_operation_scoped_checker_option_is_explicit_and_opt_in(self):
        completed = types.SimpleNamespace(returncode=0, stdout="", stderr="")
        with mock.patch.object(bootstrap.subprocess, "run", return_value=completed) as run:
            self.assertEqual(bootstrap.run_checker_file(
                "/checker.py", "/reference", print_output=False,
                operation_scoped=True), 0)
            scoped_args = run.call_args.args[0]
            self.assertEqual(scoped_args[-1], "--operation-scoped")
        with mock.patch.object(bootstrap.subprocess, "run", return_value=completed) as run:
            self.assertEqual(bootstrap.run_checker_file(
                "/checker.py", "/reference", print_output=False), 0)
            self.assertNotIn("--operation-scoped", run.call_args.args[0])

    def test_checker_history_records_result_and_verification_scope(self):
        (self.install / "scripts").mkdir(parents=True, exist_ok=True)
        (self.install / "scripts/stock-first-reference.py").write_text("# fixture\n")
        library = self.udisk / "stock-reference"
        library.mkdir(mode=0o700)
        recorded = []

        class Reference:
            @staticmethod
            def append_latest_history(_library, _event, details):
                recorded.append(details)

        with mock.patch.object(bootstrap, "run_checker_file", return_value=0), \
                mock.patch.object(bootstrap, "_import_module", return_value=Reference):
            result = bootstrap.run_checker(str(self.install), print_output=False,
                                           operation_scoped=True)
        self.assertEqual(0, result)
        self.assertEqual({"returncode": 0, "result": "PASS",
                          "scope": "operation-scoped"}, recorded[0])

    def test_native_python_ignores_legacy_adjacent_bytecode_when_loading_source(self):
        with tempfile.TemporaryDirectory() as directory:
            source = pathlib.Path(directory) / "legacy_probe.py"
            source.write_text("value = 'verified source'\n")
            marker = pathlib.Path(directory) / "must_not_exist"
            malicious_source = pathlib.Path(directory) / "malicious.py"
            malicious_source.write_text(
                "open({!r}, 'w').write('executed')\n".format(str(marker)))
            py_compile.compile(str(malicious_source),
                               cfile=str(source) + "c", doraise=True)
            module = bootstrap._import_module(str(source), "legacy_probe")
            self.assertEqual(module.value, "verified source")
            self.assertFalse(marker.exists())

    def test_failed_approval_leaves_no_install_or_candidate(self):
        result = bootstrap.bootstrap(
                str(TESTS.parent), str(self.udisk), consent_provider=lambda _review: False,
                system_root=str(self.fx.root), preflight=lambda *_args: None,
                reference_confirmation=lambda _message: True,
                staged_checker=lambda _stage: 0,
            )
        self.assertIsNone(result)
        self.assertFalse(self.install.exists())
        self.assertFalse(list(self.udisk.glob(".stock-first-install-*")))

    def test_interactive_reference_and_install_require_separate_yes_no_prompts(self):
        ui_module = bootstrap._load_ui(str(TESTS.parent))
        output = io.StringIO()
        ui = ui_module.TerminalUI(output, io.StringIO("yes\nno\n"))
        result = bootstrap.bootstrap(
            str(TESTS.parent), str(self.udisk), system_root=str(self.fx.root),
            preflight=lambda *_args: None, staged_checker=lambda _stage: 0,
            ui=ui,
        )
        self.assertIsNone(result)
        self.assertIn("This will install the Creality K2 Plus Helper Script.\n"
                      "Do you want to proceed: yes (y) / no (n)?", output.getvalue())
        self.assertIn("This will create a private device-specific Stock Reference Library entry.",
                      output.getvalue())
        self.assertNotIn("APPROVE", output.getvalue())
        self.assertFalse(self.install.exists())

    def test_interactive_yes_installs_without_hash_or_token_entry(self):
        ui_module = bootstrap._load_ui(str(TESTS.parent))
        output = io.StringIO()
        ui = ui_module.TerminalUI(output, io.StringIO("YeS\nYeS\n"))
        result = bootstrap.bootstrap(
            str(TESTS.parent), str(self.udisk), system_root=str(self.fx.root),
            preflight=lambda *_args: {"model": "Fixture K2 Plus", "firmware": "test",
                                      "state": "IDLE"},
            staged_checker=lambda _path: 0, post_install_checker=lambda _path: 0,
            ui=ui,
        )
        self.assertEqual(result, str(self.install))
        text = output.getvalue()
        self.assertIn("This will install the Creality K2 Plus Helper Script.\n"
                      "Do you want to proceed: yes (y) / no (n)?", text)
        self.assertIn("This will create a private device-specific Stock Reference Library entry.\n"
                      "It records the read-only original ROM tree and a scoped active native snapshot.\n"
                      "The reference is kept outside the Helper Script installation and is never overwritten.\n"
                      "Do you want to proceed: yes (y) / no (n)?", text)
        self.assertNotIn("sha256", text.casefold())
        self.assertNotIn("APPROVE", text)
        self.assertNotIn("TEST,ITEM, DATA", text)

    def test_candidate_tampering_after_yes_is_rejected(self):
        def consent(review):
            candidates = list(self.udisk.glob(".stock-first-install-*/review-candidate/candidate.json"))
            self.assertEqual(len(candidates), 1)
            data = candidates[0].read_text()
            candidates[0].write_text(data.replace('"schema": 3', '"schema": 2', 1))
            return True

        with self.assertRaisesRegex(RuntimeError, "candidate changed"):
            bootstrap.bootstrap(
                str(TESTS.parent), str(self.udisk), consent_provider=consent,
                system_root=str(self.fx.root), preflight=lambda *_args: None,
                reference_confirmation=lambda _message: True,
                staged_checker=lambda _path: 0,
            )
        self.assertFalse(self.install.exists())

    def test_live_configuration_change_after_yes_is_rejected(self):
        def consent(_review):
            path = self.fx.config / "printer.cfg"
            path.write_text(path.read_text() + "\n# changed after consent\n")
            return True

        with self.assertRaisesRegex(RuntimeError, "candidate changed|Live state changed"):
            bootstrap.bootstrap(
                str(TESTS.parent), str(self.udisk), consent_provider=consent,
                system_root=str(self.fx.root), preflight=lambda *_args: None,
                reference_confirmation=lambda _message: True,
                staged_checker=lambda _path: 0,
            )
        self.assertFalse(self.install.exists())

    def test_update_rejects_invalid_incoming_python_before_publication(self):
        self.install_first()
        registry_before = (self.install / bootstrap.REGISTRY_NAME).read_bytes()
        incoming = self.fx.root / "incoming-package"
        for source_rel in bootstrap.SOURCE_COMPONENTS:
            source = TESTS.parent / pathlib.Path(source_rel)
            target = incoming / pathlib.Path(source_rel)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
        target = incoming / "scripts/stock-first-ui.py"
        target.write_text(target.read_text() + "\ndef invalid(:\n")
        with self.assertRaises(SyntaxError):
            bootstrap.bootstrap(
                str(incoming), str(self.udisk), system_root=str(self.fx.root),
                startup_checker=lambda _path: 0, update=True,
                update_confirmation=lambda: True, staged_checker=lambda _path: 0,
                preflight=lambda *_args: None,
            )
        self.assertEqual((self.install / bootstrap.REGISTRY_NAME).read_bytes(), registry_before)
        self.assertFalse(list(self.udisk.glob(".stock-first-update-*")))

    def test_existing_integrity_or_registry_failure_blocks_update_before_consent(self):
        self.install_first()
        called = []
        with self.assertRaisesRegex(RuntimeError, "incoming integrity checker rejected"):
            bootstrap.bootstrap(
                str(TESTS.parent), str(self.udisk), system_root=str(self.fx.root),
                startup_checker=lambda _path: 2, update=True,
                update_confirmation=lambda: called.append(True) or True,
                preflight=lambda *_args: None,
            )
        self.assertEqual(called, [])

    def test_tampered_ownership_registry_or_owned_file_blocks_update(self):
        cases = (
            ("registry", bootstrap.REGISTRY_NAME),
            ("owned file", "scripts/stock-first-menu.py"),
        )
        for label, relative in cases:
            with self.subTest(label=label):
                if self.install.exists():
                    shutil.rmtree(self.install)
                self.install_first()
                target = self.install / relative
                if label == "registry":
                    registry = json.loads(target.read_text())
                    registry["version"] = "tampered"
                    target.write_text(json.dumps(registry, sort_keys=True, indent=2) + "\n")
                else:
                    target.write_bytes(target.read_bytes() + b"tampered\n")
                incoming_calls = []
                confirmation = []

                def incoming(*args):
                    incoming_calls.append(args)
                    return self.incoming_checker_callback(*args)

                with self.assertRaises(RuntimeError):
                    bootstrap.bootstrap(
                        str(TESTS.parent), str(self.udisk),
                        system_root=str(self.fx.root), update=True,
                        incoming_checker=incoming,
                        update_confirmation=lambda: confirmation.append(True) or True,
                        preflight=lambda *_args: None,
                    )
                self.assertEqual(incoming_calls, [])
                self.assertEqual(confirmation, [])

    def test_update_migrates_checker_after_incoming_checker_accepts_native_calibration(self):
        self.install_first()
        legacy = self.install_rejecting_legacy_checker()
        old = subprocess.run(
            [sys.executable, "-B", str(legacy),
             *[str(self.install / bootstrap.APPROVED_DIR / name)
               for name in bootstrap.REFERENCE_FILES]],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
        self.assertEqual(old.returncode, 2)

        profile = test_stock_baseline.Fixture.bed_mesh_profile()
        (self.fx.config / "printer.cfg").write_text(
            self.fx.active_printer(profile))
        reference_bundle = {
            path.relative_to(self.install / "references").as_posix(): path.read_bytes()
            for path in (self.install / "references").rglob("*") if path.is_file()
        }
        approved = {name: (self.install / bootstrap.APPROVED_DIR / name).read_bytes()
                    for name in bootstrap.REFERENCE_FILES}
        incoming_calls = []
        installed_calls = []

        def incoming(checker_path, reference):
            incoming_calls.append((checker_path, reference))
            return self.incoming_checker_callback(checker_path, reference)

        def installed_checker(app_root, print_output=True, logger=None, event=None,
                              *, operation_scoped=False, session=None):
            installed_calls.append((app_root, operation_scoped))
            checker_path = os.path.join(
                app_root, "scripts", "integrity", "stock-integrity-check.py")
            reference = os.path.join(app_root, bootstrap.APPROVED_DIR)
            result = self.run_real_integrity_checker(checker_path, reference)
            if logger:
                logger.record(event or "installed_integrity_check",
                              {"returncode": result})
            return result

        retained_stage = self.udisk / ".stock-first-update-retained-review"
        retained_stage.mkdir(mode=0o700)
        retained_marker = retained_stage / "review.txt"
        retained_marker.write_bytes(b"preserve this unrelated evidence\n")

        ui_module = bootstrap._load_ui(str(TESTS.parent))
        output = io.StringIO()
        ui = ui_module.TerminalUI(output, io.StringIO("yes\n"))
        ownership_calls = []
        verify_ownership = bootstrap._verify_install_snapshot

        def tracked_ownership(path, **kwargs):
            ownership_calls.append(os.path.abspath(path))
            return verify_ownership(path, **kwargs)

        with mock.patch.object(bootstrap, "run_checker",
                               side_effect=installed_checker), \
             mock.patch.object(bootstrap, "_verify_install_snapshot",
                               side_effect=tracked_ownership):
            result = bootstrap.bootstrap(
                str(TESTS.parent), str(self.udisk), system_root=str(self.fx.root),
                update=True, incoming_checker=incoming,
                preflight=lambda *_args: None, ui=ui,
            )
        self.assertEqual(result, str(self.install))
        self.assertEqual(len(incoming_calls), 1)
        self.assertEqual(ownership_calls.count(os.path.abspath(self.install)), 1)
        self.assertEqual(retained_marker.read_bytes(), b"preserve this unrelated evidence\n")
        # Native stock is checked before and after publication. Staged ownership
        # hashes and the exact post-exchange transaction proof avoid a second
        # full ownership hash pass.
        self.assertEqual(len(installed_calls), 1)
        self.assertTrue(all(operation_scoped
                            for _app_root, operation_scoped in installed_calls))
        self.assertEqual((self.install / "scripts/integrity/stock-integrity-check.py").read_bytes(),
                         (TESTS.parent / "scripts/integrity/stock-integrity-check.py").read_bytes())
        self.assertEqual({name: (self.install / bootstrap.APPROVED_DIR / name).read_bytes()
                          for name in bootstrap.REFERENCE_FILES}, approved)
        self.assertEqual({
            path.relative_to(self.install / "references").as_posix(): path.read_bytes()
            for path in (self.install / "references").rglob("*") if path.is_file()
        }, reference_bundle)
        self.assertIn("This will update the Creality K2 Plus Helper Script.\n"
                      "Your existing approved stock reference will be preserved.\n"
                      "Do you want to proceed: yes (y) / no (n)?", output.getvalue())
        logs = "\n".join(path.read_text() for path in self.udisk.rglob("operations.log"))
        self.assertIn("installed_integrity_check_skipped_for_migration", logs)
        self.assertIn("incoming_integrity_check", logs)
        self.assertNotIn("staged_incoming_integrity_check", logs)
        self.assertIn("installed_post_update_transaction_verification", logs)
        self.assertIn("installed_post_update_integrity_check", logs)

    def test_update_tree_metadata_identity_detects_file_and_layout_changes(self):
        with tempfile.TemporaryDirectory(prefix="update-tree-identity-") as temporary:
            root = pathlib.Path(temporary)
            owned = root / "owned.py"
            owned.write_bytes(b"first")
            owned.chmod(0o600)
            initial = bootstrap._update_tree_metadata_identity(str(root))
            self.assertEqual(initial,
                             bootstrap._update_tree_metadata_identity(str(root)))
            owned.write_bytes(b"other")
            self.assertNotEqual(initial,
                                bootstrap._update_tree_metadata_identity(str(root)))
            after_content_change = bootstrap._update_tree_metadata_identity(str(root))
            (root / "unexpected").write_bytes(b"new path")
            self.assertNotEqual(after_content_change,
                                bootstrap._update_tree_metadata_identity(str(root)))

    def test_update_tree_metadata_identity_detects_mount_identity_change(self):
        with tempfile.TemporaryDirectory(prefix="update-mount-identity-") as temporary:
            initial_mount = bootstrap._update_mount_identity(temporary)
            with mock.patch.object(bootstrap, "_update_mount_identity",
                                   return_value=initial_mount):
                original = bootstrap._update_tree_metadata_identity(temporary)
            changed_mount = dict(initial_mount)
            changed_mount["filesystem_id"] = "different mount"
            with mock.patch.object(bootstrap, "_update_mount_identity",
                                   return_value=changed_mount):
                changed = bootstrap._update_tree_metadata_identity(temporary)
            self.assertNotEqual(original, changed)

    def test_published_update_proof_rejects_changed_tree(self):
        self.install_first()
        registry = bootstrap._verify_install_ownership(str(self.install))
        identity = bootstrap._update_tree_metadata_identity(str(self.install))
        inode = bootstrap._update_tree_inode(str(self.install))
        self.assertTrue(bootstrap._verify_published_update(
            str(self.install), inode, registry, identity))
        owned = self.install / "bin/stock-first-menu.sh"
        owned.write_bytes(owned.read_bytes() + b"# changed\n")
        self.assertFalse(bootstrap._verify_published_update(
            str(self.install), inode, registry, identity))

    def test_declined_migration_preserves_legacy_install_and_approved_reference(self):
        self.install_first()
        self.install_rejecting_legacy_checker()
        (self.fx.config / "printer.cfg").write_text(
            self.fx.active_printer(test_stock_baseline.Fixture.bed_mesh_profile()))
        before = {path.relative_to(self.install).as_posix(): path.read_bytes()
                  for path in self.install.rglob("*") if path.is_file()}
        references = {name: (self.install / bootstrap.APPROVED_DIR / name).read_bytes()
                      for name in bootstrap.REFERENCE_FILES}
        checker_calls = []

        def incoming(checker_path, reference):
            checker_calls.append(True)
            return self.incoming_checker_callback(checker_path, reference)

        output = io.StringIO()
        ui = bootstrap._load_ui(str(TESTS.parent)).TerminalUI(
            output, io.StringIO("no\n"))
        result = bootstrap.bootstrap(
            str(TESTS.parent), str(self.udisk), system_root=str(self.fx.root),
            update=True, incoming_checker=incoming,
            preflight=lambda *_args: None, ui=ui,
        )
        self.assertEqual(result, str(self.install))
        self.assertEqual(checker_calls, [True])
        self.assertEqual({path.relative_to(self.install).as_posix(): path.read_bytes()
                          for path in self.install.rglob("*") if path.is_file()}, before)
        self.assertEqual({name: (self.install / bootstrap.APPROVED_DIR / name).read_bytes()
                          for name in bootstrap.REFERENCE_FILES}, references)
        self.assertIn("Do you want to proceed: yes (y) / no (n)?", output.getvalue())
        self.assertFalse(list(self.udisk.glob(".stock-first-update-*")))

    def test_incoming_checker_rejects_unauthorized_stock_change_before_confirmation(self):
        self.install_first()
        (self.fx.config / "printer.cfg").write_text(
            self.fx.active_printer().replace(
                "max_velocity: 300", "max_velocity: 301", 1))
        confirmation = []
        with self.assertRaisesRegex(RuntimeError, "incoming integrity checker rejected"):
            bootstrap.bootstrap(
                str(TESTS.parent), str(self.udisk), system_root=str(self.fx.root),
                update=True,
                incoming_checker=self.incoming_checker_callback,
                update_confirmation=lambda: confirmation.append(True) or True,
                preflight=lambda *_args: None,
            )
        self.assertEqual(confirmation, [])
        self.assertFalse(list(self.udisk.glob(".stock-first-update-*")))

    def test_invalid_approved_reference_bundle_blocks_update(self):
        self.install_first()
        relative = os.path.join(bootstrap.APPROVED_DIR,
                                bootstrap.REFERENCE_FILES[1])
        checksum = self.install / relative
        checksum.write_text("0" * 64 + "\n")
        registry_path = self.install / bootstrap.REGISTRY_NAME
        registry = json.loads(registry_path.read_text())
        for feature in registry["features"].values():
            for entry in feature["owned_paths"]:
                if entry["path"] == relative:
                    entry["sha256"] = bootstrap.sha256_file(str(checksum))
        registry_path.write_text(json.dumps(registry, sort_keys=True, indent=2) + "\n")
        confirmation = []
        with self.assertRaisesRegex(RuntimeError, "incoming integrity checker rejected"):
            bootstrap.bootstrap(
                str(TESTS.parent), str(self.udisk), system_root=str(self.fx.root),
                update=True,
                incoming_checker=self.incoming_checker_callback,
                update_confirmation=lambda: confirmation.append(True) or True,
                preflight=lambda *_args: None,
            )
        self.assertEqual(confirmation, [])

    def test_changed_incoming_package_after_confirmation_is_rejected(self):
        self.install_first()
        incoming_root = self.make_source_copy(self.fx.root / "incoming-package")
        before = {path.relative_to(self.install).as_posix(): path.read_bytes()
                  for path in self.install.rglob("*") if path.is_file()}

        def approve_then_change():
            target = incoming_root / "scripts/stock-first-menu.py"
            target.write_bytes(target.read_bytes() + b"\n# changed after package verification\n")
            return True

        with self.assertRaisesRegex(RuntimeError, "package changed while staging"):
            bootstrap.bootstrap(
                str(incoming_root), str(self.udisk), system_root=str(self.fx.root),
                update=True, incoming_checker=self.incoming_checker_callback,
                update_confirmation=approve_then_change,
                preflight=lambda *_args: None,
            )
        self.assertEqual({path.relative_to(self.install).as_posix(): path.read_bytes()
                          for path in self.install.rglob("*") if path.is_file()}, before)

    def test_normal_startup_is_metadata_only_and_does_not_run_full_checker(self):
        self.install_first()
        self.install_rejecting_legacy_checker()
        with (mock.patch.object(bootstrap, "run_checker",
                                side_effect=AssertionError("full stock scan on startup")),
              mock.patch.object(bootstrap, "_recover_interrupted_updates",
                                side_effect=AssertionError(
                                    "legacy-stage recovery scan on ordinary startup"))):
            result = bootstrap.bootstrap(str(TESTS.parent), str(self.udisk),
                                         system_root=str(self.fx.root))
        self.assertEqual(result, str(self.install))

    def test_core_component_staging_reports_measured_completion(self):
        stage = self.udisk / "progress-stage"
        stage.mkdir(mode=0o700)

        class Progress:
            def __init__(self):
                self.events = []

            def operation_progress(self, *args, **kwargs):
                self.events.append((args, kwargs))

        ui = Progress()
        with mock.patch.object(bootstrap.os, "chown"):
            bootstrap._copy_components(str(TESTS.parent), str(stage),
                                       ui=ui, operation="Core update")
        self.assertTrue(ui.events)
        _args, event = ui.events[-1]
        self.assertTrue(event["finished"])
        self.assertEqual(event["completed"], event["total"])
        self.assertEqual(event["bytes_done"], event["bytes_total"])
        self.assertGreaterEqual(event["elapsed"], 0)

    def test_post_publication_failure_recovers_using_incoming_checker(self):
        self.install_first()
        self.install_rejecting_legacy_checker()
        original = {path.relative_to(self.install).as_posix(): path.read_bytes()
                    for path in self.install.rglob("*") if path.is_file()}
        (self.fx.config / "printer.cfg").write_text(
            self.fx.active_printer(test_stock_baseline.Fixture.bed_mesh_profile()))
        output = io.StringIO()
        ui = bootstrap._load_ui(str(TESTS.parent)).TerminalUI(output, io.StringIO())
        with mock.patch.object(bootstrap, "run_checker", side_effect=lambda app_root, **_kw:
                               self.run_real_integrity_checker(
                                   os.path.join(app_root, "scripts", "integrity",
                                                "stock-integrity-check.py"),
                                   os.path.join(app_root, bootstrap.APPROVED_DIR))):
            with self.assertRaisesRegex(RuntimeError, "post-publication verification"):
                bootstrap.bootstrap(
                    str(TESTS.parent), str(self.udisk), system_root=str(self.fx.root),
                    update=True, incoming_checker=self.incoming_checker_callback,
                    update_confirmation=lambda: True,
                    post_install_checker=lambda _path: 2,
                    preflight=lambda *_args: None, ui=ui,
                )
        self.assertEqual({path.relative_to(self.install).as_posix(): path.read_bytes()
                          for path in self.install.rglob("*") if path.is_file()}, original)
        self.assertIn("Previous installation recovery was verified", output.getvalue())
        self.assertFalse(list(self.udisk.glob(".stock-first-update-*")))

    def test_tampered_registry_core_version_blocks_migration(self):
        self.install_first()
        registry = self.install / bootstrap.REGISTRY_NAME
        data = registry.read_text().replace('"version": "' + bootstrap.APP_VERSION + '"',
                                             '"version": "tampered"', 1)
        registry.write_text(data)
        called = []
        with self.assertRaisesRegex(RuntimeError, "core version is invalid"):
            bootstrap.bootstrap(
                str(TESTS.parent), str(self.udisk), system_root=str(self.fx.root),
                startup_checker=lambda _path: 0, update=True,
                update_confirmation=lambda: called.append(True) or True,
                preflight=lambda *_args: None,
            )
        self.assertEqual(called, [])

    def test_update_staging_and_registry_failures_preserve_old_install(self):
        self.install_first()
        registry_before = (self.install / bootstrap.REGISTRY_NAME).read_bytes()
        with mock.patch.object(bootstrap, "_copy_components",
                               side_effect=OSError("staging failure")):
            with self.assertRaisesRegex(OSError, "staging failure"):
                bootstrap.bootstrap(
                    str(TESTS.parent), str(self.udisk), system_root=str(self.fx.root),
                    startup_checker=lambda _path: 0, update=True,
                    update_confirmation=lambda: True, staged_checker=lambda _path: 0,
                    preflight=lambda *_args: None,
                )
        self.assertEqual((self.install / bootstrap.REGISTRY_NAME).read_bytes(), registry_before)
        with mock.patch.object(bootstrap, "_registry_for_core",
                               side_effect=RuntimeError("registry staging failure")):
            with self.assertRaisesRegex(RuntimeError, "registry staging failure"):
                bootstrap.bootstrap(
                    str(TESTS.parent), str(self.udisk), system_root=str(self.fx.root),
                    startup_checker=lambda _path: 0, update=True,
                    update_confirmation=lambda: True, staged_checker=lambda _path: 0,
                    preflight=lambda *_args: None,
                )
        self.assertEqual((self.install / bootstrap.REGISTRY_NAME).read_bytes(), registry_before)
        self.assertFalse(list(self.udisk.glob(".stock-first-update-*")))

    def test_recovery_mismatch_stops_before_live_check_or_transaction(self):
        self.install_first()
        identity = bootstrap._update_tree_metadata_identity(str(self.install))
        incoming_recovery = TESTS.parent / "scripts/stock-first-recovery.py"
        incoming_recovery.write_bytes(
            incoming_recovery.read_bytes() + b"\n# changed incoming recovery fixture\n")
        output = io.StringIO()
        ui = bootstrap._load_ui(str(TESTS.parent)).TerminalUI(output, io.StringIO())
        live_checks = []
        confirmations = []
        with mock.patch.object(
                    bootstrap, "_tree_valid_safely",
                    side_effect=AssertionError(
                        "package mismatch must be caught before recovery scanning")):
            with self.assertRaisesRegex(
                    RuntimeError, "differs from the retained bundle"):
                bootstrap.bootstrap(
                    str(TESTS.parent), str(self.udisk),
                    system_root=str(self.fx.root), update=True,
                    update_confirmation=lambda: confirmations.append(True) or True,
                    incoming_checker=lambda *_args: live_checks.append(True) or 0,
                    preflight=lambda *_args: None, ui=ui)
        self.assertEqual(bootstrap._update_tree_metadata_identity(str(self.install)),
                         identity)
        self.assertEqual(live_checks, [])
        self.assertEqual(confirmations, [])
        self.assertFalse((self.udisk / bootstrap.CORE_UPDATE_JOURNAL).exists())
        self.assertFalse(list(self.udisk.glob(".stock-first-update-*")))

    def test_prepublication_failure_escalates_when_install_identity_changes(self):
        self.install_first()
        menu_path = self.install / "bin/stock-first-menu.sh"
        original_menu = menu_path.read_bytes()
        output = io.StringIO()
        ui = bootstrap._load_ui(str(TESTS.parent)).TerminalUI(output, io.StringIO())
        import_module = bootstrap._import_module

        def mutate_during_recovery_publication(path, name):
            module = import_module(path, name)
            if name == "stock_first_incoming_bootstrap":
                def fail_after_unexpected_install_change(*_args, **_kwargs):
                    menu_path.write_bytes(original_menu + b"# unexpected change\n")
                    raise RuntimeError("synthetic retained recovery mismatch")
                module._publish_retained_recovery = fail_after_unexpected_install_change
            return module

        with mock.patch.object(bootstrap, "_import_module",
                               side_effect=mutate_during_recovery_publication), \
                mock.patch.object(bootstrap, "_tree_valid_safely",
                                  wraps=bootstrap._tree_valid_safely) as full_check:
            with self.assertRaisesRegex(
                    RuntimeError, "synthetic retained recovery mismatch"):
                bootstrap.bootstrap(
                    str(TESTS.parent), str(self.udisk),
                    system_root=str(self.fx.root), update=True,
                    update_confirmation=lambda: True,
                    incoming_checker=lambda *_args: 0,
                    preflight=lambda *_args: None, ui=ui)
        full_check.assert_called_once()
        self.assertIn("not verified; attention is required", output.getvalue())
        self.assertFalse((self.udisk / bootstrap.CORE_UPDATE_JOURNAL).exists())

    def test_update_preserves_baseline_and_inventory_and_repeated_update(self):
        self.install_first()
        protected = [os.path.join(bootstrap.APPROVED_DIR, name)
                     for name in bootstrap.REFERENCE_FILES]
        protected += [os.path.join(bootstrap.CANDIDATE_DIR, name)
                      for name in bootstrap.CANDIDATE_FILES]
        before = {name: (self.install / name).read_bytes() for name in protected}
        for _ in range(2):
            result = bootstrap.bootstrap(
                str(TESTS.parent), str(self.udisk), system_root=str(self.fx.root),
                startup_checker=lambda _path: 0, update=True,
                update_confirmation=lambda: True,
                staged_checker=lambda _path: 0,
                preflight=lambda *_args: None,
            )
            self.assertEqual(result, str(self.install))
            self.assertEqual({name: (self.install / name).read_bytes()
                              for name in protected}, before)
        self.assertFalse(list(self.udisk.glob(".stock-first-update-*")))
        self.assertFalse(any(path.suffix == ".pyc" or path.name == "__pycache__"
                             for path in self.install.rglob("*")))

    def test_core_update_uses_incoming_recovery_store_and_preserves_old_bundle(self):
        library, key, build, old_bundle = self.make_installed_recovery(94, "0.3.91-dev")
        old_before = {
            path.relative_to(old_bundle).as_posix(): path.read_bytes()
            for path in old_bundle.rglob("*") if path.is_file()}

        result = bootstrap.bootstrap(
            str(TESTS.parent), str(self.udisk), system_root=str(self.fx.root),
            startup_checker=lambda _path: 0, update=True,
            update_confirmation=lambda: True,
            staged_checker=lambda _path: 0,
            incoming_checker=lambda *_args: 0,
            post_install_checker=lambda _path: 0,
            preflight=lambda *_args: None,
        )

        self.assertEqual(result, str(self.install))
        new_bundle = library / bootstrap.RECOVERY_STORE / key
        manifest = bootstrap.verify_retained_recovery(
            str(new_bundle), key,
            bootstrap.load_approved_identity(str(self.install))["build_fingerprint"])
        for relative in bootstrap.RECOVERY_SUPPORT:
            self.assertEqual(manifest["files"][relative],
                             bootstrap.sha256_file(self.install / relative))
        self.assertEqual(old_before, {
            path.relative_to(old_bundle).as_posix(): path.read_bytes()
            for path in old_bundle.rglob("*") if path.is_file()})
        self.assertTrue(old_bundle.is_dir())
        self.assertEqual(list(self.udisk.glob(".stock-first-update-*")), [])

    def test_pending_camera_recovery_uses_exact_retained_bundle_and_lock(self):
        journal = self.udisk / ".stock-first-camera-webcam-transaction.json"
        journal.write_text("{}", encoding="ascii")
        calls = []

        class Manager:
            def __init__(self, _install, _ui, bootstrap_module=None):
                calls.append(("manager", bootstrap_module))

            def _load_reference_module(self, path):
                calls.append(("reference", path))

            def _resume_camera_webcam_journal(self, path, *, _lock_held=False):
                calls.append(("resume", path, _lock_held))

        bootstrap_module = object()
        recovery_module = type("Recovery", (), {"RecoveryManager": Manager})
        with mock.patch.object(bootstrap, "retained_recovery_path",
                return_value="/private/{}/key".format(bootstrap.RECOVERY_STORE)), \
                mock.patch.object(bootstrap, "verify_retained_recovery") as verify, \
                mock.patch.object(bootstrap, "_import_module", side_effect=(
                    bootstrap_module, recovery_module)):
            self.assertTrue(bootstrap._resume_pending_camera_webcam_transaction(
                str(self.install), str(self.udisk / "stock-reference"),
                "a" * 64, "b" * 64, object()))

        expected_recovery = "/private/{}/key".format(bootstrap.RECOVERY_STORE)
        verify.assert_called_once_with(expected_recovery, "a" * 64, "b" * 64)
        self.assertIn(("resume", expected_recovery, True), calls)

    def test_declined_update_does_not_change_installation(self):
        self.install_first()
        before = {path.relative_to(self.install).as_posix(): path.read_bytes()
                  for path in self.install.rglob("*") if path.is_file()}
        bootstrap.bootstrap(
            str(TESTS.parent), str(self.udisk), system_root=str(self.fx.root),
            startup_checker=lambda _path: 0, update=True,
            update_confirmation=lambda: False,
            staged_checker=lambda _path: 0,
            preflight=lambda *_args: None,
        )
        after = {path.relative_to(self.install).as_posix(): path.read_bytes()
                 for path in self.install.rglob("*") if path.is_file()}
        self.assertEqual(before, after)

    def test_declined_update_with_native_bed_mesh_preserves_installed_files(self):
        self.install_first()
        baseline_paths = [os.path.join(bootstrap.APPROVED_DIR, name)
                          for name in bootstrap.REFERENCE_FILES]
        approved_before = {name: (self.install / name).read_bytes()
                           for name in baseline_paths}
        installed_before = {path.relative_to(self.install).as_posix(): path.read_bytes()
                            for path in self.install.rglob("*") if path.is_file()}
        profile = test_stock_baseline.Fixture.bed_mesh_profile()
        (self.fx.config / "printer.cfg").write_text(self.fx.active_printer(profile))
        generator = test_stock_baseline.sb

        def stock_check(_path):
            try:
                generator.checker.validate_printer_config(
                    str(self.fx.config / "printer.cfg"),
                    str(self.fx.root / "rom/usr/share/klipper/config" /
                        self.fx.template / "printer.cfg"))
            except RuntimeError:
                return 2
            return 0

        result = bootstrap.bootstrap(
            str(TESTS.parent), str(self.udisk), system_root=str(self.fx.root),
            startup_checker=stock_check, update=True,
            update_confirmation=lambda: False, staged_checker=lambda _path: 0,
            preflight=lambda *_args: None,
        )
        self.assertEqual(result, str(self.install))
        self.assertEqual({name: (self.install / name).read_bytes()
                          for name in baseline_paths}, approved_before)
        self.assertEqual({path.relative_to(self.install).as_posix(): path.read_bytes()
                          for path in self.install.rglob("*") if path.is_file()},
                         installed_before)

    def test_approved_update_with_native_bed_mesh_preserves_schema3_reference(self):
        self.install_first()
        baseline_paths = [os.path.join(bootstrap.APPROVED_DIR, name)
                          for name in bootstrap.REFERENCE_FILES]
        approved_before = {name: (self.install / name).read_bytes()
                           for name in baseline_paths}
        (self.fx.config / "printer.cfg").write_text(
            self.fx.active_printer(test_stock_baseline.Fixture.bed_mesh_profile()))
        generator = test_stock_baseline.sb

        def stock_check(_path):
            try:
                generator.checker.validate_printer_config(
                    str(self.fx.config / "printer.cfg"),
                    str(self.fx.root / "rom/usr/share/klipper/config" /
                        self.fx.template / "printer.cfg"))
            except RuntimeError:
                return 2
            return 0

        result = bootstrap.bootstrap(
            str(TESTS.parent), str(self.udisk), system_root=str(self.fx.root),
            startup_checker=stock_check, update=True,
            update_confirmation=lambda: True, staged_checker=lambda _path: 0,
            post_install_checker=lambda _path: 0,
            preflight=lambda *_args: None,
        )
        self.assertEqual(result, str(self.install))
        self.assertEqual({name: (self.install / name).read_bytes()
                          for name in baseline_paths}, approved_before)

    def test_update_publication_failure_preserves_old_install_and_stock_fixture(self):
        self.install_first()
        registry_before = (self.install / bootstrap.REGISTRY_NAME).read_bytes()
        baseline_before = {name: (self.install / name).read_bytes()
                           for name in [os.path.join(bootstrap.APPROVED_DIR, item)
                                        for item in bootstrap.REFERENCE_FILES]}
        protected = [self.fx.root / "rom", self.fx.config]
        protected += [self.fx.root / root.lstrip("/")
                      for root in test_stock_baseline.sb.ROOTS]
        fixture_before = {str(path.relative_to(self.fx.root)): path.read_bytes()
                          for root in protected for path in root.rglob("*") if path.is_file()}
        with mock.patch.object(bootstrap, "_rename_exchange",
                               side_effect=OSError("synthetic publication failure")):
            with self.assertRaisesRegex(OSError, "publication failure"):
                bootstrap.bootstrap(
                    str(TESTS.parent), str(self.udisk), system_root=str(self.fx.root),
                    startup_checker=lambda _path: 0, update=True,
                    update_confirmation=lambda: True, staged_checker=lambda _path: 0,
                    preflight=lambda *_args: None,
                )
        self.assertEqual((self.install / bootstrap.REGISTRY_NAME).read_bytes(), registry_before)
        self.assertEqual({name: (self.install / name).read_bytes()
                          for name in baseline_before}, baseline_before)
        fixture_after = {str(path.relative_to(self.fx.root)): path.read_bytes()
                         for root in protected for path in root.rglob("*") if path.is_file()}
        self.assertEqual(fixture_before, fixture_after)
        self.assertFalse(list(self.udisk.glob(".stock-first-update-*")))

    def test_legacy_fluidd_route_digest_uses_registered_feature_server(self):
        with tempfile.TemporaryDirectory(prefix="stock-first-fluidd-route-migration-") as temp:
            install = pathlib.Path(temp) / "stock-first-helper"
            feature_server = install / "features/fluidd/server.py"
            feature_server.parent.mkdir(parents=True)
            feature_server.write_bytes(b"registered v14 Fluidd server bridge")
            feature_server.chmod(0o600)
            relative = "features/fluidd/server.py"
            registry = {"features": {"fluidd": {
                "transaction_state": "active",
                "owned_paths": [bootstrap._registry_entry(str(install), relative)],
            }}}
            service_module = types.ModuleType("stock_first_update_fluidd_service_fixture")
            service_module.SERVER_REL = relative
            captured = {}
            service_module.configure_feature = lambda _feature: None
            service_module._feature_owned_source = (
                lambda _registry, _root, _feature, _relative: str(feature_server))

            def presentation(_files, _root, **kwargs):
                captured.update(kwargs)
                package_digest = "c" * 64
                return {"presentation": {
                    "schema": 1,
                    "native_root": "/usr/share/fluidd",
                    "native_view": "/mnt/UDISK/.stock-first-fluidd-native-view",
                    "target": "/usr/share/fluidd",
                    "public_source": bootstrap.FLUIDD_PUBLIC_PREFIX + package_digest,
                    "native_tree_sha256": "a" * 64,
                    "public_tree_sha256": "b" * 64,
                    "package_sha256": package_digest,
                    "reference_identity_sha256": "d" * 64,
                    "reference_manifest_sha256": "e" * 64,
                }}

            service_module.fluidd_presentation_metadata = presentation
            mounts_module = types.ModuleType("stock_first_update_fluidd_mounts_fixture")
            service_spec = types.SimpleNamespace(loader=types.SimpleNamespace(
                exec_module=lambda _module: None))
            mounts_spec = types.SimpleNamespace(loader=types.SimpleNamespace(
                exec_module=lambda _module: None))
            with mock.patch.object(bootstrap.importlib.util,
                                   "spec_from_file_location",
                                   side_effect=[service_spec, mounts_spec]), \
                    mock.patch.object(bootstrap.importlib.util,
                                      "module_from_spec",
                                      side_effect=[service_module, mounts_module]):
                record = bootstrap._prepare_legacy_fluidd_presentation(
                    str(TESTS.parent), str(install), registry)
            self.assertEqual(record["schema"], 1)
            self.assertEqual(captured["server_source"], str(feature_server))
            self.assertIs(captured["mounts_module"], mounts_module)

    def test_core_update_refreshes_only_fluidd_public_tree_digest(self):
        with tempfile.TemporaryDirectory(prefix="stock-first-fluidd-digest-refresh-") as temp:
            install = pathlib.Path(temp) / "stock-first-helper"
            feature_server = install / "features/fluidd/server.py"
            feature_server.parent.mkdir(parents=True)
            feature_server.write_bytes(b"registered Fluidd bridge")
            feature_server.chmod(0o600)
            relative = "features/fluidd/server.py"
            package_digest = "c" * 64
            prepared = {
                "schema": 1,
                "native_root": "/usr/share/fluidd",
                "native_view": "/mnt/UDISK/.stock-first-fluidd-native-view",
                "target": "/usr/share/fluidd",
                "public_source": bootstrap.FLUIDD_PUBLIC_PREFIX + package_digest,
                "native_tree_sha256": "a" * 64,
                "public_tree_sha256": "f" * 64,
                "package_sha256": package_digest,
                "reference_identity_sha256": "d" * 64,
                "reference_manifest_sha256": "e" * 64,
            }

            def invoke(previous, candidate=None, *, reuse_verified=False):
                registry = {"features": {"fluidd": {
                    "transaction_state": "active",
                    "owned_paths": [bootstrap._registry_entry(str(install), relative)],
                    "presentation": previous,
                }}}
                service_module = types.ModuleType("stock_first_update_fluidd_refresh_service")
                service_module.SERVER_REL = relative
                service_module.configure_feature = lambda _feature: None
                service_module._feature_owned_source = (
                    lambda *_args: str(feature_server))
                service_module.fluidd_presentation_metadata = (
                    lambda *_args, **_kwargs: {
                        "presentation": candidate or prepared})
                mounts_module = types.ModuleType("stock_first_update_fluidd_refresh_mounts")
                service_spec = types.SimpleNamespace(loader=types.SimpleNamespace(
                    exec_module=lambda _module: None))
                mounts_spec = types.SimpleNamespace(loader=types.SimpleNamespace(
                    exec_module=lambda _module: None))
                with (mock.patch.object(bootstrap.importlib.util,
                                        "spec_from_file_location",
                                        side_effect=[service_spec, mounts_spec]),
                      mock.patch.object(bootstrap.importlib.util,
                                        "module_from_spec",
                                        side_effect=[service_module, mounts_module])):
                    return bootstrap._prepare_legacy_fluidd_presentation(
                        str(TESTS.parent), str(install), registry,
                        verified_existing_presentation=reuse_verified)

            previous = dict(prepared, public_tree_sha256="b" * 64)
            self.assertEqual(invoke(previous), prepared)
            self.assertIsNone(invoke(prepared))
            self.assertIsNone(invoke(previous, reuse_verified=True))
            changed_identity = dict(prepared, native_tree_sha256="9" * 64)
            with self.assertRaisesRegex(RuntimeError, "identity changed unexpectedly"):
                invoke(previous, changed_identity)

    def test_core_update_refreshes_fluidd_digest_and_preserves_owned_bytes(self):
        # The route migration must compare active Fluidd against both ROM and
        # the device-specific approved reference. Seed the synthetic native
        # tree before first install so reference capture records that baseline.
        native_rom = self.fx.root / "rom/usr/share/fluidd"
        native_rom.mkdir(parents=True)
        (native_rom / "index.html").write_bytes(b"native Fluidd fixture")
        native_active = self.fx.root / "usr/share/fluidd"
        native_active.mkdir(parents=True)
        (native_active / "index.html").write_bytes(b"native Fluidd fixture")
        self.install_first()
        registry_path = self.install / bootstrap.REGISTRY_NAME
        registry = json.loads(registry_path.read_bytes())
        relative = "features/fluidd/www/index.html"
        feature_file = self.install / relative
        feature_file.parent.mkdir(parents=True, mode=0o700)
        for directory in feature_file.parents:
            if directory == self.install:
                break
            directory.chmod(0o700)
        feature_file.write_bytes(b"<html><head></head><body>Fluidd fixture</body></html>")
        feature_file.chmod(0o600)
        bridge_relative = "features/fluidd/server.py"
        bridge_file = self.install / bridge_relative
        bridge_file.write_bytes((TESTS.parent / "features/fluidd/server.py").read_bytes())
        bridge_file.chmod(0o600)
        manifest_relative = "features/fluidd/manifest.json"
        manifest_file = self.install / manifest_relative
        manifest_file.write_text(json.dumps({
            "schema": 1, "version": "1.38.1", "package_sha256": "d" * 64,
        }), encoding="ascii")
        manifest_file.chmod(0o600)
        prior_presentation = {
            "schema": 1,
            "native_root": "/usr/share/fluidd",
            "native_view": "/mnt/UDISK/.stock-first-fluidd-native-view",
            "target": "/usr/share/fluidd",
            "public_source": bootstrap.FLUIDD_PUBLIC_PREFIX + "d" * 64,
            "native_tree_sha256": "a" * 64,
            "public_tree_sha256": "b" * 64,
            "package_sha256": "d" * 64,
            "reference_identity_sha256": "e" * 64,
            "reference_manifest_sha256": "f" * 64,
        }
        refreshed_presentation = dict(prior_presentation,
                                      public_tree_sha256="9" * 64)
        prior_fluidd_inode = feature_file.stat().st_ino
        registry["features"]["fluidd"] = {
            "version": "1.38.1", "transaction_state": "active",
            "presentation": prior_presentation,
            "owned_paths": [
                bootstrap._registry_entry(str(self.install), relative),
                bootstrap._registry_entry(str(self.install), bridge_relative),
                bootstrap._registry_entry(str(self.install), manifest_relative),
            ],
            "runtime": {
                "pid": 9876, "start_ticks": 4321,
                "boot_id": "12345678-1234-1234-1234-123456789abc",
                "executable": "/usr/bin/python3",
                "executable_sha256": "a" * 64, "argv_sha256": "b" * 64,
                "server_sha256": "c" * 64, "package_sha256": "d" * 64,
                "port": 4408,
            },
        }
        registry_path.write_bytes(bootstrap.canonical(registry))
        expected = json.loads(json.dumps(registry["features"]["fluidd"]))
        expected["presentation"] = refreshed_presentation
        bootstrap.validate_registry(str(registry_path), str(self.install))
        # Core publication must refresh only the derived-tree digest and
        # continue relocating, not copying, active frontend files.
        with (mock.patch.object(bootstrap, "manage_registered_addon_services"),
              mock.patch.object(bootstrap, "_prepare_legacy_fluidd_presentation",
                                return_value=refreshed_presentation)):
            bootstrap.bootstrap(
                str(TESTS.parent), str(self.udisk), system_root=str(self.fx.root),
                startup_checker=lambda _path: 0, update=True,
                update_confirmation=lambda: True, staged_checker=lambda _path: 0,
                preflight=lambda *_args: None,
            )
        actual = bootstrap._verify_install_ownership(str(self.install))
        self.assertEqual(actual["features"]["fluidd"], expected)
        self.assertEqual(feature_file.read_bytes(),
                         b"<html><head></head><body>Fluidd fixture</body></html>")
        self.assertEqual(feature_file.stat().st_ino, prior_fluidd_inode,
                         "Core updates must relocate, not copy, installed frontend assets.")

    def test_core_update_restarts_only_services_with_changed_runtime_dependencies(self):
        with tempfile.TemporaryDirectory(prefix="core-service-impact-") as temporary:
            root = pathlib.Path(temporary)
            runtime = "scripts/stock-first-feature-service.py"
            fluidd = "scripts/fluidd.py"
            bootstrap_source = "scripts/stock-first-bootstrap.py"
            (root / "scripts").mkdir()
            (root / runtime).write_bytes(b"same runtime")
            (root / fluidd).write_bytes(b"same fluidd")
            (root / bootstrap_source).write_bytes(b"old updater")
            impacts = {runtime: frozenset(("fluidd",)),
                       fluidd: frozenset(("fluidd",))}
            components = {runtime: "bin/runtime.py", fluidd: "bin/fluidd.py",
                          bootstrap_source: "bin/stock-first-bootstrap.py"}
            core = {"owned_paths": [
                {"path": components[runtime], "sha256": hashlib.sha256(
                    b"same runtime").hexdigest()},
                {"path": components[fluidd], "sha256": hashlib.sha256(
                    b"same fluidd").hexdigest()},
                {"path": components[bootstrap_source], "sha256": hashlib.sha256(
                    b"old updater").hexdigest()},
            ]}
            registry = {"features": {
                bootstrap.CORE_FEATURE_ID: core,
                "fluidd": {"transaction_state": "active"},
                "mainsail": {"transaction_state": "active"},
                "camera": {"transaction_state": "active"},
            }}
            with (mock.patch.object(bootstrap, "CORE_SERVICE_RUNTIME_IMPACTS", impacts),
                  mock.patch.object(bootstrap, "SOURCE_COMPONENTS", components)):
                self.assertEqual(bootstrap._core_update_affected_services(
                    registry, str(root)), set())
                (root / fluidd).write_bytes(b"changed fluidd runtime")
                self.assertEqual(bootstrap._core_update_affected_services(
                    registry, str(root)), {"fluidd"})
                (root / runtime).write_bytes(b"changed shared runtime")
                self.assertEqual(bootstrap._core_update_affected_services(
                    registry, str(root)), {"fluidd"},
                    "Mainsail and Camera exec into independent servers after startup.")
                (root / runtime).write_bytes(b"same runtime")
                (root / fluidd).write_bytes(b"same fluidd")
                (root / bootstrap_source).write_bytes(b"new updater")
                self.assertEqual(bootstrap._core_update_affected_services(
                    registry, str(root)), set(),
                    "An updater-only change must leave unchanged add-on daemons running.")

    def test_core_service_impact_map_uses_source_component_paths(self):
        with tempfile.TemporaryDirectory(prefix="core-runtime-impact-map-") as temporary:
            root = pathlib.Path(temporary)
            owned_paths = []
            for source_rel in bootstrap.CORE_SERVICE_RUNTIME_IMPACTS:
                self.assertIn(source_rel, bootstrap.SOURCE_COMPONENTS)
                target_rel = bootstrap.SOURCE_COMPONENTS[source_rel]
                target = root / target_rel
                target.parent.mkdir(parents=True, exist_ok=True)
                content = (TESTS.parent / source_rel).read_bytes()
                target.write_bytes(content)
                owned_paths.append({
                    "path": target_rel,
                    "sha256": hashlib.sha256(content).hexdigest(),
                })
            registry = {"features": {
                bootstrap.CORE_FEATURE_ID: {"owned_paths": owned_paths},
                "fluidd": {"transaction_state": "active"},
                "mainsail": {"transaction_state": "active"},
                "camera": {"transaction_state": "active"},
            }}
            self.assertEqual(bootstrap._core_update_affected_services(
                registry, str(TESTS.parent)), set())

    def test_core_update_verifies_unchanged_services_once(self):
        self.install_first()
        service_dir = tempfile.TemporaryDirectory(prefix="stock-first-test-service-", dir="/run")
        self.addCleanup(service_dir.cleanup)
        definition = pathlib.Path(service_dir.name) / "stock-first-mainsail"
        definition.write_bytes(b"synthetic service")
        definition.chmod(0o600)
        feature = self.install / "features/mainsail/settings.json"
        feature.parent.mkdir(parents=True, mode=0o700)
        feature.parent.parent.chmod(0o700)
        feature.write_bytes(b"settings")
        feature.chmod(0o600)
        registry_path = self.install / bootstrap.REGISTRY_NAME
        registry = json.loads(registry_path.read_bytes())
        registry["features"]["mainsail"] = {
            "version": "2.19.0", "transaction_state": "active",
            "owned_paths": [bootstrap._registry_entry(str(self.install),
                            "features/mainsail/settings.json")],
            "service_resources": [{"path": str(definition), "type": "file",
                "sha256": hashlib.sha256(definition.read_bytes()).hexdigest(),
                "mode": 0o600, "uid": 0, "gid": 0}],
        }
        registry_path.write_bytes(bootstrap.canonical(registry))
        allowlist = dict(bootstrap.PROCD_FEATURE_RESOURCES)
        allowlist["mainsail"] = {str(definition): ("file", 0o600)}
        with (mock.patch.object(bootstrap, "PROCD_FEATURE_RESOURCES", allowlist),
              mock.patch.object(bootstrap, "manage_registered_addon_services") as services,
              mock.patch.object(bootstrap, "run_checker", return_value=0)):
            result = bootstrap.bootstrap(
                str(TESTS.parent), str(self.udisk), system_root=str(self.fx.root),
                update=True, update_confirmation=lambda: True,
                incoming_checker=lambda *_args: 0, preflight=lambda *_args: None)
        self.assertEqual(result, str(self.install))
        self.assertEqual([call.args[1] for call in services.call_args_list], ["verify"])
        self.assertEqual(services.call_args.kwargs["feature_ids"], {"mainsail"})

    def test_core_update_readiness_failure_restores_prior_core_and_feature_tree(self):
        library, key, build, old_bundle = self.make_installed_recovery(89, "0.3.86-dev")
        bootstrap_path = self.install / "bin/stock-first-bootstrap.py"
        old_source = bootstrap_path.read_bytes()
        registry_path = self.install / bootstrap.REGISTRY_NAME
        registry = json.loads(registry_path.read_bytes())
        core = registry["features"][bootstrap.CORE_FEATURE_ID]
        feature_path = self.install / "features/mainsail/preserved/settings.json"
        feature_path.parent.mkdir(parents=True, mode=0o700)
        feature_path.parent.parent.chmod(0o700)
        feature_path.parents[2].chmod(0o700)
        feature_path.parent.chmod(0o700)
        feature_path.write_bytes(b"previous feature state")
        feature_path.chmod(0o600)
        service_dir_fixture = tempfile.TemporaryDirectory(
            prefix="stock-first-test-service-", dir="/run")
        self.addCleanup(service_dir_fixture.cleanup)
        service_dir = pathlib.Path(service_dir_fixture.name)
        service_dir.chmod(0o700)
        service_path = service_dir / "stock-first-mainsail"
        service_path.write_bytes(b"synthetic service definition")
        service_path.chmod(0o600)
        prior_feature = {
            "version": "2.19.0", "transaction_state": "active",
            "owned_paths": [bootstrap._registry_entry(
                str(self.install), "features/mainsail/preserved/settings.json")],
            "service_resources": [{
                "path": str(service_path), "type": "file",
                "sha256": hashlib.sha256(service_path.read_bytes()).hexdigest(),
                "mode": 0o600, "uid": 0, "gid": 0,
            }],
        }
        registry["features"]["mainsail"] = prior_feature
        registry_path.write_bytes(bootstrap.canonical(registry))
        service_allowlist = dict(bootstrap.PROCD_FEATURE_RESOURCES)
        service_allowlist["mainsail"] = {str(service_path): ("file", 0o600)}
        with mock.patch.object(bootstrap, "PROCD_FEATURE_RESOURCES", service_allowlist):
            bootstrap.validate_registry(str(registry_path), str(self.install))

        actions = []

        def fake_services(_registry, action, **_kwargs):
            actions.append(action)
            if action == "start" and len([item for item in actions if item == "start"]) == 1:
                self.assertTrue((self.udisk / bootstrap.CORE_UPDATE_JOURNAL).exists())
                raise RuntimeError("simulated candidate service readiness failure")
            if action == "start":
                self.assertFalse((self.udisk / bootstrap.CORE_UPDATE_JOURNAL).exists(),
                                 "Verified prior root must clear the exchange journal before old supervisors start")

        impacts = dict(bootstrap.CORE_SERVICE_RUNTIME_IMPACTS)
        impacts["scripts/stock-first-bootstrap.py"] = frozenset(("mainsail",))
        with (mock.patch.object(bootstrap, "manage_registered_addon_services",
                                side_effect=fake_services),
              mock.patch.object(bootstrap, "CORE_SERVICE_RUNTIME_IMPACTS", impacts),
              mock.patch.object(bootstrap, "PROCD_FEATURE_RESOURCES", service_allowlist)):
            with self.assertRaisesRegex(RuntimeError, "candidate service readiness failure"):
                bootstrap.bootstrap(
                    str(TESTS.parent), str(self.udisk), system_root=str(self.fx.root),
                    startup_checker=lambda _path: 0, update=True,
                    update_confirmation=lambda: True, staged_checker=lambda _path: 0,
                    incoming_checker=lambda *_args: 0,
                    preflight=lambda *_args: None,
                )

        with mock.patch.object(bootstrap, "PROCD_FEATURE_RESOURCES", service_allowlist):
            restored = bootstrap._verify_install_ownership(str(self.install))
        self.assertEqual(restored["features"][bootstrap.CORE_FEATURE_ID]["version"],
                         "0.3.86-dev")
        self.assertEqual(restored["features"]["mainsail"], prior_feature)
        self.assertEqual(feature_path.read_bytes(), b"previous feature state")
        self.assertEqual(bootstrap_path.read_bytes(), old_source)
        self.assertFalse((self.udisk / bootstrap.CORE_UPDATE_JOURNAL).exists())
        self.assertEqual(actions, ["stop", "start", "start"])

    def test_core_update_preserves_optional_files_and_rolls_back_after_exchange(self):
        self.install_first()
        registry_path = self.install / bootstrap.REGISTRY_NAME
        registry = json.loads(registry_path.read_bytes())
        relative = "features/test-camera/runtime/settings"
        feature_file = self.install / relative
        feature_file.parent.mkdir(parents=True)
        for directory in list(feature_file.parents)[:3]:
            directory.chmod(0o700)
        feature_file.write_bytes(b"synthetic configuration")
        feature_file.chmod(0o600)
        expected = {"version": "fixture-1", "transaction_state": "disabled",
                    "owned_paths": [bootstrap._registry_entry(str(self.install), relative)]}
        registry["features"]["test-camera"] = expected
        registry_path.write_bytes(bootstrap.canonical(registry))
        update = dict(update=True, incoming_checker=lambda *_args: 0,
                      update_confirmation=lambda: True, staged_checker=lambda _path: 0,
                      preflight=lambda *_args: None, system_root=str(self.fx.root))
        bootstrap.bootstrap(str(TESTS.parent), str(self.udisk), **update)
        actual = bootstrap._verify_install_ownership(str(self.install))
        self.assertEqual(actual["features"]["test-camera"], expected)
        self.assertEqual(feature_file.read_bytes(), b"synthetic configuration")

        old_inode = self.install.stat().st_ino
        if not hasattr(os, "fork"):
            self.skipTest("Hard interruption fixture needs Linux fork")
        real_exchange = bootstrap._rename_exchange
        pid = os.fork()
        if pid == 0:
            try:
                def stop_after_exchange(left, right):
                    real_exchange(left, right)
                    os._exit(73)
                with mock.patch.object(bootstrap, "_rename_exchange", stop_after_exchange):
                    bootstrap.bootstrap(str(TESTS.parent), str(self.udisk), **update)
            finally:
                os._exit(74)
        self.assertEqual(os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]), 73)
        self.assertNotEqual(self.install.stat().st_ino, old_inode)
        self.assertTrue((self.udisk / bootstrap.CORE_UPDATE_JOURNAL).exists())
        update["update_confirmation"] = lambda: False
        bootstrap.bootstrap(str(TESTS.parent), str(self.udisk), **update)
        self.assertEqual(self.install.stat().st_ino, old_inode)
        self.assertEqual(bootstrap._verify_install_ownership(str(self.install))[
            "features"]["test-camera"], expected)
        self.assertFalse((self.udisk / bootstrap.CORE_UPDATE_JOURNAL).exists())
        self.assertEqual(feature_file.read_bytes(), b"synthetic configuration")

    def test_core_update_recovers_feature_relocation_before_exchange(self):
        self.install_first()
        registry_path = self.install / bootstrap.REGISTRY_NAME
        registry = json.loads(registry_path.read_bytes())
        relative = "features/test-camera/runtime/settings"
        feature_file = self.install / relative
        feature_file.parent.mkdir(parents=True)
        for directory in list(feature_file.parents)[:3]:
            directory.chmod(0o700)
        feature_file.write_bytes(b"synthetic configuration")
        feature_file.chmod(0o600)
        feature = {"version": "fixture-1", "transaction_state": "disabled",
                   "owned_paths": [bootstrap._registry_entry(str(self.install), relative)]}
        registry["features"]["test-camera"] = feature
        registry_path.write_bytes(bootstrap.canonical(registry))
        update = dict(update=True, incoming_checker=lambda *_args: 0,
                      update_confirmation=lambda: True, staged_checker=lambda _path: 0,
                      preflight=lambda *_args: None, system_root=str(self.fx.root))
        if not hasattr(os, "fork"):
            self.skipTest("Hard interruption fixture needs Linux fork")
        real_exchange = bootstrap._rename_exchange
        pid = os.fork()
        if pid == 0:
            try:
                def stop_before_exchange(_left, _right):
                    os._exit(73)
                with mock.patch.object(bootstrap, "_rename_exchange", stop_before_exchange):
                    bootstrap.bootstrap(str(TESTS.parent), str(self.udisk), **update)
            finally:
                os._exit(74)
        self.assertEqual(os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]), 73)
        self.assertTrue((self.udisk / bootstrap.CORE_UPDATE_JOURNAL).exists())
        self.assertFalse((self.install / "features").exists())
        update["update_confirmation"] = lambda: False
        bootstrap.bootstrap(str(TESTS.parent), str(self.udisk), **update)
        actual = bootstrap._verify_install_ownership(str(self.install))
        self.assertEqual(actual["features"]["test-camera"], feature)
        self.assertEqual(feature_file.read_bytes(), b"synthetic configuration")
        self.assertFalse((self.udisk / bootstrap.CORE_UPDATE_JOURNAL).exists())

    def test_feature_registry_rejects_paths_outside_its_directory(self):
        entry = {"path": "features/test-camera/runtime.dat", "mode": 0o600,
                 "uid": 0, "gid": 0, "sha256": "a" * 64}
        registry = {"schema": 1, "transaction_state": "committed", "features": {
            "test-camera": {"version": "fixture", "transaction_state": "disabled",
                            "owned_paths": [entry]}}}
        self.assertTrue(bootstrap.validate_registry_data(
            registry, str(self.install), verify_files=False))
        for unsafe in ("bin/unknown", "features/another-feature/runtime.dat"):
            with self.subTest(path=unsafe):
                entry["path"] = unsafe
                with self.assertRaisesRegex(RuntimeError, "private owned directory"):
                    bootstrap.validate_registry_data(registry, str(self.install), verify_files=False)

    def test_fluidd_service_registry_accepts_only_exact_procd_resources(self):
        target = "../init.d/stock-first-fluidd"
        init_path = "/etc/init.d/stock-first-fluidd"
        start_path = "/etc/rc.d/S95stock-first-fluidd"
        stop_path = "/etc/rc.d/K10stock-first-fluidd"
        init_digest = hashlib.sha256(b"verified init definition").hexdigest()
        link_digest = hashlib.sha256(target.encode("utf-8")).hexdigest()
        resources = [
            {"path": init_path, "type": "file", "sha256": init_digest,
             "mode": 0o755, "uid": 0, "gid": 0},
            {"path": start_path, "type": "symlink", "target": target,
             "sha256": link_digest, "mode": 0o777, "uid": 0, "gid": 0},
            {"path": stop_path, "type": "symlink", "target": target,
             "sha256": link_digest, "mode": 0o777, "uid": 0, "gid": 0},
        ]
        registry = {"schema": 1, "transaction_state": "committed", "features": {
            "stock-first-core": {"version": "0.3.4-dev",
                "transaction_state": "committed", "owned_paths": [
                    {"path": "scripts/stock-first-bootstrap.py", "mode": 0o700,
                     "uid": 0, "gid": 0, "sha256": "a" * 64}]},
            "fluidd": {"version": "1.38.1", "transaction_state": "active",
                "owned_paths": [{"path": "features/fluidd/index.html",
                    "mode": 0o600, "uid": 0, "gid": 0, "sha256": "b" * 64}],
                "service_resources": resources}}}
        self.assertTrue(bootstrap.validate_registry_data(
            registry, str(self.install), verify_files=False))
        registry["features"]["fluidd"]["service_resources"][1]["path"] = "/etc/rc.local"
        with self.assertRaisesRegex(RuntimeError, "exact allowlist"):
            bootstrap.validate_registry_data(registry, str(self.install), verify_files=False)

    def test_prepared_companion_transaction_recovers_after_publication(self):
        self.install_first()
        retained = self.retained_bundle()
        recovery = bootstrap._import_module(
            str(self.install / "scripts/stock-first-recovery.py"), "prepared_fixture_recovery")
        ui = bootstrap._load_ui(str(TESTS.parent)).TerminalUI(io.StringIO(), io.StringIO())
        manager = recovery.RecoveryManager(
            str(self.install), ui, bootstrap_module=bootstrap, stock_check=lambda _root: 0,
            native_check=lambda: (True, "fixture"), state_probe=lambda: {
                "klipper_state": "ready", "print_state": "standby",
                "idle_timeout_state": "ready", "is_paused": False,
                "manual_probe_active": False, "cfs_activity": "unknown"})
        manager._run_checker_bundle = lambda _bundle: 0
        with tempfile.TemporaryDirectory(prefix=".stock-first-companion-", dir=self.udisk) as temp:
            tree = pathlib.Path(temp) / "tree"
            tree.mkdir(mode=0o700)
            source = tree / "server.py"
            source.write_bytes(b"fixture")
            source.chmod(0o600)
            files = {"features/mobileraker/server.py": (
                source, hashlib.sha256(b"fixture").hexdigest(), 0o600)}
            def interrupt(phase):
                if phase == "new-feature-published":
                    raise RuntimeError("interrupted publication")
            with self.assertRaisesRegex(RuntimeError, "interrupted publication"):
                manager.transact_static_feature(
                    "install", "mobileraker", version="1.0.0", files=files,
                    payload_root=temp, adopt_prepared_tree=True, confirm=lambda _: True,
                    phase_hook=interrupt)
            self.assertTrue(manager.run(independent_root=str(retained), complete_confirm=lambda _: True))
            self.assertFalse((self.install / "features/mobileraker").exists())

    def test_static_feature_operations_resume_from_independent_recovery(self):
        self.install_first()
        retained = self.retained_bundle()
        capture = (retained.parent.parent / retained.name / "manifest.json").read_bytes()
        approval = {name: (retained / name).read_bytes() for name in bootstrap._retained_paths()}
        recovery = bootstrap._import_module(
            str(retained / "scripts/stock-first-recovery.py"), "feature_test_recovery")
        installed = self.install
        ui = bootstrap._load_ui(str(TESTS.parent)).TerminalUI(io.StringIO(), io.StringIO())
        manager = recovery.RecoveryManager(
            str(installed), ui, bootstrap_module=bootstrap, stock_check=lambda _root: 0,
            native_check=lambda: (True, "fixture"), state_probe=lambda: {
                "klipper_state": "ready", "print_state": "standby", "idle_timeout_state": "ready",
                "is_paused": False, "manual_probe_active": False, "cfs_activity": "unknown",
            })
        manager._run_checker_bundle = lambda _bundle: 0
        relative = "features/test-camera/data/settings"
        feature = installed / relative
        approve = lambda _message: True

        def interrupt():
            raise RuntimeError("interrupted feature exchange")

        for action, old, updated in (("install", None, b"initial"),
                                     ("update", b"initial", b"updated"),
                                     ("remove", b"updated", None)):
            with self.subTest(action=action):
                kwargs = {}
                if updated:
                    kwargs = dict(version=action, files={
                        relative: (updated, bootstrap.hashlib.sha256(updated).hexdigest(), 0o600),
                    })
                with self.assertRaisesRegex(RuntimeError, "interrupted feature exchange"):
                    manager.transact_static_feature(action, "test-camera", confirm=approve,
                                                    fault_hook=interrupt, **kwargs)
                self.assertTrue(manager.run(independent_root=str(retained), complete_confirm=approve))
                self.assertEqual(feature.read_bytes() if feature.exists() else None, old)
                self.assertTrue(manager.transact_static_feature(
                    action, "test-camera", confirm=approve, **kwargs))
                self.assertEqual(feature.read_bytes() if feature.exists() else None, updated)
                if updated:
                    stranger = feature.parent / "unowned"
                    stranger.write_bytes(b"keep")
                    with self.assertRaisesRegex(RuntimeError, "unowned files"):
                        manager.transact_static_feature("remove", "test-camera", confirm=approve)
                    self.assertEqual(stranger.read_bytes(), b"keep")
                    stranger.unlink()
        self.assertEqual((retained.parent.parent / retained.name / "manifest.json").read_bytes(), capture)
        self.assertEqual({name: (retained / name).read_bytes() for name in approval}, approval)

    def test_static_feature_transaction_preserves_active_frontend(self):
        self.install_first()
        retained = self.retained_bundle()
        recovery = bootstrap._import_module(
            str(self.install / "scripts/stock-first-recovery.py"),
            "active_frontend_feature_transaction_recovery")
        ui = bootstrap._load_ui(str(TESTS.parent)).TerminalUI(
            io.StringIO(), io.StringIO())
        manager = recovery.RecoveryManager(
            str(self.install), ui, bootstrap_module=bootstrap,
            stock_check=lambda _root: 0,
            native_check=lambda: (True, "fixture"),
            state_probe=lambda: {
                "klipper_state": "ready", "print_state": "standby",
                "idle_timeout_state": "ready", "is_paused": False,
                "manual_probe_active": False, "cfs_activity": "unknown",
            })
        manager._run_checker_bundle = lambda _bundle: 0
        approve = lambda _message: True

        fluidd_relative = "features/fluidd/index.html"
        fluidd_bytes = b"synthetic existing Fluidd distribution"
        fluidd_digest = hashlib.sha256(fluidd_bytes).hexdigest()
        self.assertTrue(manager.transact_static_feature(
            "install", "fluidd", version="1.38.1",
            files={fluidd_relative: (fluidd_bytes, fluidd_digest, 0o600)},
            confirm=approve))
        transaction_output = ui.output.getvalue()
        cleanup_position = transaction_output.index(
            "[TIME] fluidd transaction cleanup:")
        total_position = transaction_output.index(
            "[TIME] fluidd total elapsed:")
        self.assertLess(cleanup_position, total_position)

        registry_path = self.install / bootstrap.REGISTRY_NAME
        registry = bootstrap.validate_registry(str(registry_path), str(self.install))
        fluidd = registry["features"]["fluidd"]
        fluidd["transaction_state"] = "active"
        fluidd["runtime"] = {
            "pid": 1234, "start_ticks": 1,
            "boot_id": "00000000-0000-0000-0000-000000000001",
            "executable": "/usr/bin/python3",
            "executable_sha256": "a" * 64, "argv_sha256": "b" * 64,
            "server_sha256": "c" * 64, "package_sha256": "d" * 64,
            "port": 4408,
        }
        recovery._write_atomic(str(registry_path), registry)
        bootstrap.validate_registry(str(registry_path), str(self.install))
        active_fluidd_record = json.loads(json.dumps(fluidd))

        addon_relative = "features/test-addon/config.json"
        addon_bytes = b"synthetic independently owned add-on"
        addon_digest = hashlib.sha256(addon_bytes).hexdigest()
        self.assertTrue(manager.transact_static_feature(
            "install", "test-addon", version="fixture-1",
            files={addon_relative: (addon_bytes, addon_digest, 0o600)},
            confirm=approve))

        final_registry = bootstrap.validate_registry(
            str(registry_path), str(self.install))
        self.assertEqual(final_registry["features"]["fluidd"], active_fluidd_record)
        self.assertEqual((self.install / addon_relative).read_bytes(), addon_bytes)
        with self.assertRaisesRegex(RuntimeError, "Disable all registered add-ons"):
            manager._verify_static_uninstall_preconditions()
        self.assertTrue(retained.is_dir())

    def test_scoped_feature_recovery_at_each_publication_boundary(self):
        self.install_first()
        retained = self.retained_bundle()
        recovery = bootstrap._import_module(
            str(retained / "scripts/stock-first-recovery.py"),
            "scoped_feature_boundary_recovery")
        ui = bootstrap._load_ui(str(TESTS.parent)).TerminalUI(
            io.StringIO(), io.StringIO())
        manager = recovery.RecoveryManager(
            str(self.install), ui, bootstrap_module=bootstrap,
            native_check=lambda: (True, "fixture"),
            state_probe=lambda: {
                "klipper_state": "ready", "print_state": "standby",
                "idle_timeout_state": "ready", "is_paused": False,
                "manual_probe_active": False, "cfs_activity": "unknown",
            })
        manager._run_checker_bundle = lambda _bundle: 0
        approve = lambda _message: True
        relative = "features/test-camera/data/settings"
        old = b"previous feature bytes"
        new = b"replacement feature bytes"
        digest = bootstrap.hashlib.sha256(old).hexdigest()
        manager.transact_static_feature("install", "test-camera", version="old", files={
            relative: (old, digest, 0o600)}, confirm=approve)
        feature_path = self.install / relative
        manager.stock_check = lambda _root: self.fail(
            "Routine feature operations must not run a comprehensive stock audit")
        for phase in ("journal-published", "previous-feature-moved",
                      "new-feature-published", "registry-published"):
            with self.subTest(phase=phase):
                def interrupt(current, expected=phase):
                    if current == expected:
                        raise RuntimeError("simulated power loss at " + current)
                with self.assertRaisesRegex(RuntimeError, "simulated power loss"):
                    manager.transact_static_feature(
                        "update", "test-camera", version="new", files={
                            relative: (new, bootstrap.hashlib.sha256(new).hexdigest(), 0o600)},
                        confirm=approve, phase_hook=interrupt)
                self.assertTrue(manager.run(
                    independent_root=str(retained), complete_confirm=approve))
                self.assertEqual(feature_path.read_bytes(), old)
                registry = bootstrap.validate_registry(
                    str(self.install / bootstrap.REGISTRY_NAME), str(self.install))
                self.assertEqual(registry["features"]["test-camera"]["version"], "old")
                self.assertFalse((self.udisk / bootstrap.FEATURE_UPDATE_JOURNAL).exists())

    def test_update_postcheck_failure_rolls_back_verified_previous_install(self):
        self.install_first()
        old_menu_hash = bootstrap.sha256_file(str(self.install / "bin/stock-first-menu.sh"))
        checks = []

        def checker(_path):
            checks.append(1)
            return 2 if len(checks) == 2 else 0

        with self.assertRaisesRegex(RuntimeError, "post-publication verification"):
            bootstrap.bootstrap(
                str(TESTS.parent), str(self.udisk), system_root=str(self.fx.root),
                startup_checker=lambda _path: 0, update=True,
                update_confirmation=lambda: True, staged_checker=checker,
                preflight=lambda *_args: None,
            )
        self.assertEqual(bootstrap.sha256_file(str(self.install / "bin/stock-first-menu.sh")),
                         old_menu_hash)
        self.assertEqual(len(checks), 2)
        self.assertFalse(list(self.udisk.glob(".stock-first-update-*")))

    def test_update_rollback_restores_complete_active_addon_state(self):
        self.install_first()
        relative = "features/mainsail/settings.json"
        addon_path = self.install / relative
        addon_path.parent.mkdir(mode=0o700, parents=True)
        os.chmod(addon_path.parent.parent, 0o700)
        os.chmod(addon_path.parent, 0o700)
        addon_path.write_bytes(b'{"profile":"preserve-me"}\n')
        os.chmod(addon_path, 0o600)
        registry_path = self.install / bootstrap.REGISTRY_NAME
        registry = bootstrap.validate_registry(str(registry_path), str(self.install))
        registry["features"]["mainsail"] = {
            "version": "fixture-2", "transaction_state": "active",
            "owned_paths": [bootstrap._registry_entry(str(self.install), relative)],
            "runtime": {
                "pid": 4242, "start_ticks": 17,
                "boot_id": "00000000-0000-0000-0000-000000000001",
                "executable": "/usr/bin/python3",
                "executable_sha256": "a" * 64, "argv_sha256": "b" * 64,
                "server_sha256": "c" * 64, "package_sha256": "d" * 64,
                "port": 4499,
            },
        }
        registry_path.write_text(json.dumps(registry, sort_keys=True, indent=2) + "\n")
        os.chmod(registry_path, 0o600)
        bootstrap.validate_registry(str(registry_path), str(self.install))
        prior_addon = json.loads(json.dumps(registry["features"]["mainsail"]))
        prior_bytes = addon_path.read_bytes()

        checks = []

        def checker(_path):
            checks.append(1)
            return 2 if len(checks) == 2 else 0

        with self.assertRaisesRegex(RuntimeError, "post-publication verification"):
            # Keep this fixture focused on journal rollback and exact add-on
            # bytes; real service behavior is covered by lifecycle tests.
            with mock.patch.object(bootstrap, "manage_registered_addon_services"):
                bootstrap.bootstrap(
                    str(TESTS.parent), str(self.udisk), system_root=str(self.fx.root),
                    startup_checker=lambda _path: 0, update=True,
                    update_confirmation=lambda: True, staged_checker=checker,
                    preflight=lambda *_args: None,
                )

        restored = bootstrap.validate_registry(str(registry_path), str(self.install))
        self.assertEqual(restored["features"]["mainsail"], prior_addon)
        self.assertEqual(addon_path.read_bytes(), prior_bytes)
        self.assertEqual(restored["features"]["mainsail"]["owned_paths"][0],
                         bootstrap._registry_entry(str(self.install), relative))
        self.assertEqual(len(checks), 2)
        self.assertFalse(list(self.udisk.glob(".stock-first-update-*")))

    def test_failed_rollback_is_reported_without_claiming_recovery(self):
        self.install_first()
        original_exchange = bootstrap._rename_exchange
        exchange_count = []

        def fail_rollback(left, right):
            exchange_count.append(1)
            if len(exchange_count) == 1:
                return original_exchange(left, right)
            raise OSError("synthetic rollback exchange failure")

        checker_calls = []

        def checker(_path):
            checker_calls.append(1)
            return 2 if len(checker_calls) == 2 else 0

        ui_module = bootstrap._load_ui(str(TESTS.parent))
        output = io.StringIO()
        ui = ui_module.TerminalUI(output, io.StringIO())
        with mock.patch.object(bootstrap, "_rename_exchange", side_effect=fail_rollback):
            with self.assertRaisesRegex(RuntimeError, "post-publication verification"):
                bootstrap.bootstrap(
                    str(TESTS.parent), str(self.udisk), system_root=str(self.fx.root),
                    startup_checker=lambda _path: 0, update=True,
                    update_confirmation=lambda: True, staged_checker=checker,
                    preflight=lambda *_args: None, ui=ui,
                )
        self.assertIn("not verified; attention is required", output.getvalue())
        self.assertTrue(list(self.udisk.glob(".stock-first-update-*")))

    def test_interrupted_update_recovers_previous_install_and_preserves_artifact(self):
        self.install_first()
        old_menu_hash = bootstrap.sha256_file(str(self.install / "bin/stock-first-menu.sh"))
        interrupted = self.udisk / ".stock-first-update-interrupted"
        shutil.copytree(self.install, interrupted, symlinks=True)
        (self.install / "bin/stock-first-menu.sh").write_text("tampered\n")
        bootstrap._recover_interrupted_updates(str(self.udisk), str(self.install),
                                               checker=lambda _path: 0)
        self.assertEqual(bootstrap.sha256_file(str(self.install / "bin/stock-first-menu.sh")),
                         old_menu_hash)
        self.assertTrue(interrupted.exists())

    def test_operation_lock_rejects_concurrent_finalization(self):
        with bootstrap.operation_lock(str(self.udisk)):
            with self.assertRaisesRegex(RuntimeError, "already running"):
                with bootstrap.operation_lock(str(self.udisk)):
                    pass

    def test_symlinked_udisks_destination_is_rejected(self):
        link = self.fx.root / "udisk-link"
        link.symlink_to(self.udisk, target_is_directory=True)
        with self.assertRaisesRegex(RuntimeError, "Symlinked UDISK path"):
            bootstrap.bootstrap(
                str(TESTS.parent), str(link), consent_provider=lambda _review: False,
                system_root=str(self.fx.root), staged_checker=lambda _stage: 0,
            )

    def test_private_review_names_backups_without_printing_contents(self):
        backup = self.fx.config / "printer-20261130_123456.cfg"
        backup.write_text(self.fx.active_printer())
        reviews = []
        with test_stock_baseline.contextlib.redirect_stdout(
                test_stock_baseline.io.StringIO()):
            result = bootstrap.bootstrap(
                    str(TESTS.parent), str(self.udisk),
                    consent_provider=lambda review: reviews.append(review) or False,
                    preflight=lambda *_args: None,
                    system_root=str(self.fx.root), staged_checker=lambda _stage: 0,
                    reference_confirmation=lambda _message: True,
                    post_install_checker=lambda _path: 0,
                )
        self.assertIsNone(result)
        self.assertNotIn("shaper_freq_x = 40", reviews[0])

    def test_staged_integrity_failure_blocks_first_install(self):
        with self.assertRaisesRegex(RuntimeError, "checker rejected"):
            self.install_first(lambda _stage: (_ for _ in ()).throw(
                RuntimeError("checker rejected invalid baseline")))
        self.assertFalse(self.install.exists())
        self.assertFalse(list(self.udisk.glob(".stock-first-install-*")))

    def test_startup_integrity_failure_blocks_features(self):
        self.install_first()
        with self.assertRaisesRegex(RuntimeError, "Integrity guard failed"):
            bootstrap.bootstrap(
                str(TESTS.parent), str(self.udisk), system_root=str(self.fx.root),
                startup_checker=lambda _path: 2,
            )

    def test_registry_tampering_is_rejected(self):
        self.install_first()
        target = self.install / "bin/stock-first-menu.sh"
        target.write_text(target.read_text() + "# tamper\n")
        with self.assertRaisesRegex(RuntimeError, "hash differs"):
            bootstrap._verify_install_ownership(str(self.install))

    def test_invalid_approved_baseline_is_rejected(self):
        self.install_first()
        baseline = self.install / bootstrap.APPROVED_DIR / bootstrap.REFERENCE_FILES[0]
        baseline.write_text('{"schema": 3, "firmware": {}}\n')
        with self.assertRaisesRegex(RuntimeError, "hash differs"):
            bootstrap._verify_install_ownership(str(self.install))

    def test_registry_rejects_unauthorized_paths_and_stock_locations(self):
        registry = {
            "schema": 1, "transaction_state": "committed",
            "features": {"demo": {"version": "1", "transaction_state": "committed",
                "owned_paths": [{"path": "../etc/rc.local", "sha256": "0" * 64,
                                 "mode": 0o600, "uid": 0, "gid": 0}]}},
        }
        with self.assertRaisesRegex(RuntimeError, "outside the dedicated install"):
            bootstrap.validate_registry_data(registry, str(self.install))

    def test_camera_registry_accepts_current_route_and_registered_legacy_row(self):
        owner_id = "a7e690be-9c46-46d3-a909-9b41f7380e93"
        entry = {
            "name": "Stock First Camera", "location": "printer",
            "service": "webrtc-go2rtc", "target_fps": 15,
            "stream_url": "/go2rtc/api/webrtc?src=k2plus",
            "snapshot_url": "/go2rtc/api/frame.jpeg?src=k2plus",
            "flip_horizontal": False, "flip_vertical": False, "rotation": 0,
        }
        registry = {"schema": 1, "transaction_state": "committed", "features": {
            "camera": {"version": "1.9.15", "transaction_state": "committed",
                       "owned_paths": [{
                           "path": "features/camera/camera.json",
                           "sha256": "0" * 64, "mode": 0o600,
                           "uid": 0, "gid": 0}], "webcam": {
                           "owner_id": owner_id, "name": "Stock First Camera",
                           "entry": dict(entry)}}}}
        self.assertTrue(bootstrap.validate_registry_data(
            registry, str(self.install), verify_files=False))
        registry["features"]["camera"]["webcam"]["entry"] = dict(
            entry, stream_url="/go2rtc/webrtc?src=k2plus")
        self.assertTrue(bootstrap.validate_registry_data(
            registry, str(self.install), verify_files=False))
        legacy = dict(entry, service="iframe",
                      stream_url="http://192.0.2.10:4410/",
                      snapshot_url="http://192.0.2.10:4410/snapshot.jpg")
        registry["features"]["camera"]["webcam"]["entry"] = legacy
        self.assertTrue(bootstrap.validate_registry_data(
            registry, str(self.install), verify_files=False))
        registry["features"]["camera"]["webcam"]["entry"]["snapshot_url"] = \
            "http://192.0.2.10:4410/other.jpg"
        with self.assertRaisesRegex(RuntimeError, "webcam ownership record"):
            bootstrap.validate_registry_data(
                registry, str(self.install), verify_files=False)

    def test_camera_nginx_receipt_is_bound_to_core_helper_and_exact_original(self):
        source = TESTS.parent / "features/camera/nginx_routes.py"
        helper_rel = "scripts/stock-first-feature-payload/camera-nginx-routes.py"
        helper_path = self.install / helper_rel
        helper_path.parent.mkdir(parents=True, exist_ok=True)
        helper_path.write_bytes(source.read_bytes())
        os.chmod(helper_path, 0o600)
        spec = importlib.util.spec_from_file_location("route_receipt_fixture", source)
        route_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(route_module)
        original = (b"http {\n server {\n  listen 4408;\n"
                    b"  location /webcam/ { proxy_pass http://camera; }\n }\n}\n")
        receipt = route_module.make_receipt(original)
        registry = {"schema": 1, "transaction_state": "committed", "features": {
            "stock-first-core": {"version": "0.3.22-dev",
                "transaction_state": "committed", "owned_paths": [{
                    "path": helper_rel, "sha256": hashlib.sha256(
                        helper_path.read_bytes()).hexdigest(), "mode": 0o600,
                    "uid": 0, "gid": 0}]},
            "camera": {"version": "1.9.15", "transaction_state": "disabled",
                "owned_paths": [{"path": "features/camera/camera.json",
                    "sha256": "0" * 64, "mode": 0o600, "uid": 0, "gid": 0}],
                "webcam": None, "nginx_route": receipt}}}
        with mock.patch.object(bootstrap, "_import_module",
                               side_effect=AssertionError("metadata check executed feature code")):
            self.assertTrue(bootstrap.validate_registry_data(
                registry, str(self.install), verify_files=False))
        registry["features"]["camera"]["nginx_route"]["routed_sha256"] = "0" * 64
        self.assertTrue(bootstrap.validate_registry_data(
            registry, str(self.install), verify_files=False))
        with self.assertRaisesRegex(RuntimeError, "original-state receipt"):
            helper_entry = next(item for item in
                                registry["features"]["stock-first-core"]["owned_paths"]
                                if item["path"] == helper_rel)
            bootstrap.verify_camera_route_receipt(
                registry["features"]["camera"]["nginx_route"], helper_path,
                helper_entry)

    def test_staged_core_update_skips_redundant_live_stock_rescan(self):
        with (mock.patch.object(bootstrap, "_verify_install_ownership",
                                return_value={"features": {}}) as ownership,
              mock.patch.object(bootstrap, "run_checker",
                                side_effect=AssertionError(
                                    "the default staged check must not rerun live stock")) as checker):
            self.assertTrue(bootstrap._verify_staged_update_tree(
                "/synthetic/stage"))
        ownership.assert_called_once_with("/synthetic/stage")
        checker.assert_not_called()

        injected = mock.Mock(return_value=0)
        with mock.patch.object(bootstrap, "_verify_install_ownership",
                              return_value={"features": {}}):
            self.assertTrue(bootstrap._verify_staged_update_tree(
                "/synthetic/stage", injected))
        injected.assert_called_once_with("/synthetic/stage")

    def test_core_update_recovery_clears_journal_before_restarting_old_services(self):
        with tempfile.TemporaryDirectory(prefix="core-recovery-readiness-") as temporary:
            udisk = pathlib.Path(temporary) / "udisk"
            install = udisk / "stock-first-helper"
            stage = udisk / ".stock-first-update-recovery"
            udisk.mkdir(mode=0o700)
            install.mkdir(mode=0o700)
            stage.mkdir(mode=0o700)
            (install / "old-core").write_bytes(b"old core")
            (stage / "new-core").write_bytes(b"new core")
            (stage / "features").mkdir(mode=0o700)
            (stage / "features" / "payload").write_bytes(b"retained feature")
            tree_digest = "a" * 64
            previous_inode = install.stat().st_ino
            incoming_inode = stage.stat().st_ino
            journal_path = udisk / bootstrap.CORE_UPDATE_JOURNAL
            journal_path.write_bytes(bootstrap.canonical({
                "schema": 2, "stage": stage.name,
                "previous": previous_inode, "incoming": incoming_inode,
                "feature_tree": tree_digest,
            }))
            journal_path.chmod(0o600)
            old_registry = {"features": {"fluidd": {
                "transaction_state": "active", "service_resources": [{
                    "path": "/etc/init.d/stock-first-fluidd"}]}}}
            attempts = []

            def start_old_services(_registry, action, **_kwargs):
                self.assertEqual(action, "start")
                self.assertFalse(journal_path.exists(),
                                 "Restored services must not wait on a completed exchange journal")
                attempts.append(action)

            inode_lookup = lambda path: (previous_inode if path == str(install)
                                         else incoming_inode)
            with (mock.patch.object(bootstrap, "secure_file"),
                  mock.patch.object(bootstrap, "_update_tree_inode", side_effect=inode_lookup),
                  mock.patch.object(bootstrap, "_feature_tree_digest", return_value=tree_digest),
                  mock.patch.object(bootstrap, "_verify_install_tree", return_value=True),
                  mock.patch.object(bootstrap, "validate_registry",
                                    return_value=old_registry),
                  mock.patch.object(bootstrap, "manage_registered_addon_services",
                                    side_effect=start_old_services)):
                self.assertTrue(bootstrap._recover_core_update_journal(
                    str(udisk), str(install), lambda _path: 0,
                    service_feature_ids={"fluidd"}, restart_services=True))
            self.assertEqual(attempts, ["start"])
            self.assertTrue((install / "features" / "payload").is_file())
            self.assertTrue((install / "old-core").is_file())
            self.assertFalse((install / "new-core").exists())
            self.assertFalse(journal_path.exists())

    def test_core_update_recovery_interruption_after_journal_clear_leaves_old_tree_valid(self):
        with tempfile.TemporaryDirectory(prefix="core-recovery-journal-clear-") as temporary:
            udisk = pathlib.Path(temporary) / "udisk"
            install = udisk / "stock-first-helper"
            stage = udisk / ".stock-first-update-recovery"
            udisk.mkdir(mode=0o700)
            install.mkdir(mode=0o700)
            stage.mkdir(mode=0o700)
            (install / "old-core").write_bytes(b"old core")
            (stage / "new-core").write_bytes(b"new core")
            (stage / "features").mkdir(mode=0o700)
            (stage / "features" / "payload").write_bytes(b"retained feature")
            tree_digest = "a" * 64
            prior_inode = install.stat().st_ino
            incoming_inode = stage.stat().st_ino
            journal_path = udisk / bootstrap.CORE_UPDATE_JOURNAL
            journal_path.write_bytes(bootstrap.canonical({
                "schema": 2, "stage": stage.name,
                "previous": prior_inode, "incoming": incoming_inode,
                "feature_tree": tree_digest,
            }))
            journal_path.chmod(0o600)

            def interrupt(phase):
                if phase == "journal-cleared":
                    raise RuntimeError("simulated interruption after durable recovery")

            inode_lookup = lambda path: (prior_inode if path == str(install)
                                         else incoming_inode)
            with (mock.patch.object(bootstrap, "secure_file"),
                  mock.patch.object(bootstrap, "_update_tree_inode", side_effect=inode_lookup),
                  mock.patch.object(bootstrap, "_feature_tree_digest", return_value=tree_digest),
                  mock.patch.object(bootstrap, "_verify_install_tree", return_value=True),
                  mock.patch.object(bootstrap, "validate_registry",
                                    return_value={"features": {}})):
                with self.assertRaisesRegex(RuntimeError, "after durable recovery"):
                    bootstrap._recover_core_update_journal(
                        str(udisk), str(install), lambda _path: 0,
                        recovery_hook=interrupt)
            self.assertFalse(journal_path.exists())
            # The next recovery attempt must treat the durably restored old
            # installation as complete instead of rejecting its retained
            # stage directory or trying to exchange roots again.
            self.assertFalse(bootstrap._recover_core_update_journal(
                str(udisk), str(install), lambda _path: 0))
            self.assertTrue((install / "old-core").is_file())
            self.assertTrue((install / "features" / "payload").is_file())
            self.assertFalse((install / "new-core").exists())

    def test_core_update_recovery_restarts_after_feature_relocation(self):
        self.install_first()
        registry_path = self.install / bootstrap.REGISTRY_NAME
        registry = json.loads(registry_path.read_bytes())
        relative = "features/test-camera/runtime/settings"
        feature_file = self.install / relative
        feature_file.parent.mkdir(parents=True)
        for directory in list(feature_file.parents)[:3]:
            directory.chmod(0o700)
        feature_file.write_bytes(b"recoverable feature bytes")
        feature_file.chmod(0o600)
        feature = {"version": "fixture-1", "transaction_state": "disabled",
                   "owned_paths": [bootstrap._registry_entry(str(self.install), relative)]}
        registry["features"]["test-camera"] = feature
        registry_path.write_bytes(bootstrap.canonical(registry))
        update = dict(update=True, incoming_checker=lambda *_args: 0,
                      update_confirmation=lambda: True, staged_checker=lambda _path: 0,
                      preflight=lambda *_args: None, system_root=str(self.fx.root))
        if not hasattr(os, "fork"):
            self.skipTest("Hard interruption fixture needs Linux fork")

        real_exchange = bootstrap._rename_exchange
        pid = os.fork()
        if pid == 0:
            try:
                def stop_after_exchange(left, right):
                    real_exchange(left, right)
                    os._exit(73)
                with mock.patch.object(bootstrap, "_rename_exchange", stop_after_exchange):
                    bootstrap.bootstrap(str(TESTS.parent), str(self.udisk), **update)
            finally:
                os._exit(74)
        self.assertEqual(os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]), 73)
        stage_name = json.loads((self.udisk / bootstrap.CORE_UPDATE_JOURNAL).read_bytes())["stage"]
        stage = self.udisk / stage_name
        self.assertTrue((self.install / "features").is_dir())
        self.assertFalse((stage / "features").exists())

        def interrupt_recovery(phase):
            if phase == "features-relocated":
                raise RuntimeError("simulated interruption during core recovery")

        with self.assertRaisesRegex(RuntimeError, "interruption during core recovery"):
            bootstrap._recover_core_update_journal(
                str(self.udisk), str(self.install), lambda _path: 0,
                recovery_hook=interrupt_recovery)
        self.assertFalse((self.install / "features").exists())
        self.assertTrue((stage / "features").is_dir())
        shutil.copytree(stage / "features", self.install / "features")
        with self.assertRaisesRegex(RuntimeError, "location is ambiguous"):
            bootstrap._recover_core_update_journal(
                str(self.udisk), str(self.install), lambda _path: 0)
        shutil.rmtree(self.install / "features")
        def interrupt_after_exchange(phase):
            if phase == "roots-restored":
                raise RuntimeError("simulated interruption after root restoration")
        with self.assertRaisesRegex(RuntimeError, "after root restoration"):
            bootstrap._recover_core_update_journal(
                str(self.udisk), str(self.install), lambda _path: 0,
                recovery_hook=interrupt_after_exchange)
        self.assertEqual(self.install.stat().st_ino,
                         json.loads((self.udisk / bootstrap.CORE_UPDATE_JOURNAL).read_bytes())["previous"])
        self.assertTrue(bootstrap._recover_core_update_journal(
            str(self.udisk), str(self.install), lambda _path: 0))
        restored = bootstrap.validate_registry(str(registry_path), str(self.install))
        self.assertEqual(restored["features"]["test-camera"], feature)
        self.assertEqual(feature_file.read_bytes(), b"recoverable feature bytes")
        self.assertFalse((self.udisk / bootstrap.CORE_UPDATE_JOURNAL).exists())

    def test_scoped_feature_recovery_restarts_after_prior_tree_restore(self):
        self.install_first()
        retained = self.retained_bundle()
        recovery = bootstrap._import_module(
            str(retained / "scripts/stock-first-recovery.py"),
            "scoped_recovery_interruption_fixture")
        ui = bootstrap._load_ui(str(TESTS.parent)).TerminalUI(
            io.StringIO(), io.StringIO())
        manager = recovery.RecoveryManager(
            str(self.install), ui, bootstrap_module=bootstrap,
            native_check=lambda: (True, "fixture"),
            state_probe=lambda: {"klipper_state": "ready", "print_state": "standby",
                "idle_timeout_state": "ready", "is_paused": False,
                "manual_probe_active": False, "cfs_activity": "unknown"})
        manager._run_checker_bundle = lambda _bundle: 0
        approve = lambda _message: True
        relative = "features/test-camera/data/settings"
        prior = b"verified prior feature"
        incoming = b"candidate feature"
        manager.transact_static_feature("install", "test-camera", version="old", files={
            relative: (prior, hashlib.sha256(prior).hexdigest(), 0o600)}, confirm=approve)

        def interrupt_publish(phase):
            if phase == "registry-published":
                raise RuntimeError("leave scoped transaction pending")

        with self.assertRaisesRegex(RuntimeError, "leave scoped transaction pending"):
            manager.transact_static_feature("update", "test-camera", version="new", files={
                relative: (incoming, hashlib.sha256(incoming).hexdigest(), 0o600)},
                confirm=approve, phase_hook=interrupt_publish)

        feature_parent = self.install / "features"
        preserved_parent = self.udisk / "features-fixture-preserved"
        os.rename(feature_parent, preserved_parent)
        feature_parent.symlink_to(preserved_parent, target_is_directory=True)
        with self.assertRaisesRegex(RuntimeError, "Symlinked UDISK path"):
            bootstrap._recover_core_update_journal(
                str(self.udisk), str(self.install), lambda _path: 0, feature=True)
        feature_parent.unlink()
        os.rename(preserved_parent, feature_parent)

        def interrupt_recovery(phase):
            if phase == "prior-feature-restored":
                raise RuntimeError("simulated interruption during scoped recovery")

        with self.assertRaisesRegex(RuntimeError, "interruption during scoped recovery"):
            bootstrap._recover_core_update_journal(
                str(self.udisk), str(self.install), lambda _path: 0,
                feature=True, recovery_hook=interrupt_recovery)
        self.assertEqual((self.install / relative).read_bytes(), prior)
        self.assertTrue(bootstrap._recover_core_update_journal(
            str(self.udisk), str(self.install), lambda _path: 0, feature=True))
        self.assertEqual((self.install / relative).read_bytes(), prior)
        registry = bootstrap.validate_registry(
            str(self.install / bootstrap.REGISTRY_NAME), str(self.install))
        self.assertEqual(registry["features"]["test-camera"]["version"], "old")

        candidate = b"second candidate"
        def interrupt_second_publish(phase):
            if phase == "registry-published":
                raise RuntimeError("leave second transaction pending")
        with self.assertRaisesRegex(RuntimeError, "leave second transaction pending"):
            manager.transact_static_feature("update", "test-camera", version="newer", files={
                relative: (candidate, hashlib.sha256(candidate).hexdigest(), 0o600)},
                confirm=approve, phase_hook=interrupt_second_publish)

        def interrupt_after_quarantine(phase):
            if phase == "incoming-feature-quarantined":
                raise RuntimeError("after candidate quarantine")
        with self.assertRaisesRegex(RuntimeError, "after candidate quarantine"):
            bootstrap._recover_core_update_journal(
                str(self.udisk), str(self.install), lambda _path: 0, feature=True,
                recovery_hook=interrupt_after_quarantine)
        self.assertTrue(bootstrap._recover_core_update_journal(
            str(self.udisk), str(self.install), lambda _path: 0, feature=True))
        self.assertEqual((self.install / relative).read_bytes(), prior)

    def test_registry_rejects_symlink_components(self):
        self.install.mkdir(mode=0o700)
        alias = self.install / "alias"
        alias.symlink_to("/etc", target_is_directory=True)
        registry = {
            "schema": 1, "transaction_state": "committed",
            "features": {"demo": {"version": "1", "transaction_state": "committed",
                "owned_paths": [{"path": "alias/passwd", "sha256": "0" * 64,
                                 "mode": 0o600, "uid": 0, "gid": 0}]}},
        }
        with self.assertRaisesRegex(RuntimeError, "Symlinked UDISK path"):
            bootstrap.validate_registry_data(registry, str(self.install))
        registry["features"]["demo"]["owned_paths"][0]["path"] = "/etc/rc.local"
        with self.assertRaisesRegex(RuntimeError, "outside the dedicated install"):
            bootstrap.validate_registry_data(registry, str(self.install))

    def test_duplicate_registry_json_is_rejected(self):
        self.install_first()
        path = self.install / bootstrap.REGISTRY_NAME
        data = path.read_bytes()
        path.write_bytes(data.rstrip()[:-1] + b', "schema": 1}\n')
        with self.assertRaisesRegex(RuntimeError, "Duplicate JSON key"):
            bootstrap.validate_registry(str(path), str(self.install))

    def test_registry_update_requires_exact_authorization_and_is_atomic(self):
        self.install_first()
        path = self.install / bootstrap.REGISTRY_NAME
        current = bootstrap.validate_registry(str(path), str(self.install))
        replacement = json.loads(json.dumps(current))
        replacement["features"]["stock-first-core"]["version"] = "0.1.1-dev"
        digest = bootstrap.registry_digest(replacement)
        before = path.read_bytes()
        with self.assertRaisesRegex(RuntimeError, "approval digest"):
            bootstrap.atomic_registry_update(str(path), str(self.install), replacement, "0" * 64)
        self.assertEqual(path.read_bytes(), before)
        with mock.patch.object(bootstrap.os, "replace", side_effect=OSError("interrupted")):
            with self.assertRaisesRegex(OSError, "interrupted"):
                bootstrap.atomic_registry_update(str(path), str(self.install), replacement, digest)
        self.assertEqual(path.read_bytes(), before)
        self.assertFalse(list(self.install.glob(".registry-*")))
        bootstrap.atomic_registry_update(str(path), str(self.install), replacement, digest)
        updated = bootstrap.validate_registry(str(path), str(self.install))
        self.assertEqual(updated["features"]["stock-first-core"]["version"], "0.1.1-dev")

    def test_camera_webcam_journal_scopes_registry_verification(self):
        self.install_first()
        registry_path = self.install / bootstrap.REGISTRY_NAME
        registry = bootstrap.validate_registry(str(registry_path), str(self.install))
        camera = self.install / "features/camera"
        camera.mkdir(parents=True, mode=0o700)
        camera.parent.chmod(0o700)
        camera.chmod(0o700)
        owner = "12345678-1234-4234-8234-123456789abc"
        identity = {"schema": 1, "owner_id": owner, "printer_host": "fixture.local"}
        (camera / "camera.json").write_bytes(bootstrap.canonical(identity))
        (camera / "camera.json").chmod(0o600)
        (camera / "go2rtc").write_bytes(b"synthetic binary")
        (camera / "go2rtc").chmod(0o700)
        registry["features"]["camera"] = {
            "version": "1.9.15", "transaction_state": "disabled", "webcam": None,
            "service_resources": [], "owned_paths": [
                bootstrap._registry_entry(str(self.install), "features/camera/" + name)
                for name in ("camera.json", "go2rtc")]}
        registry_path.write_bytes(bootstrap.canonical(registry))
        replacement = json.loads(json.dumps(registry))
        replacement["features"]["camera"]["webcam"] = {
            "owner_id": owner, "name": "Stock First Camera",
            "entry": {"name": "Stock First Camera", "location": "printer",
                      "service": "webrtc-go2rtc", "target_fps": 15,
                      "stream_url": bootstrap.CAMERA_STREAM_URL,
                      "snapshot_url": bootstrap.CAMERA_SNAPSHOT_URL,
                      "flip_horizontal": False, "flip_vertical": False, "rotation": 0}}
        journal = {"schema": 2, "transaction": "a" * 32, "operation": "ensure",
                   "owner_id": owner, "printer_host": "fixture.local", "enabled": True,
                   "create_if_missing": True,
                   "prior_registry_digest": bootstrap.registry_digest(registry)}
        journal_path = self.udisk / ".stock-first-camera-webcam-transaction.json"
        bootstrap.write_exclusive(str(journal_path), bootstrap.canonical(journal))
        bad = dict(journal, prior_registry_digest="0" * 64)
        journal_path.write_bytes(bootstrap.canonical(bad))
        with self.assertRaisesRegex(RuntimeError, "does not bind"):
            bootstrap.atomic_registry_update(str(registry_path), str(self.install),
                replacement, bootstrap.registry_digest(replacement))
        journal_path.write_bytes(bootstrap.canonical(journal))
        original_hash = bootstrap.sha256_file
        hashed = []
        def record_hash(path):
            hashed.append(os.path.abspath(path))
            return original_hash(path)
        with mock.patch.object(bootstrap, "sha256_file", side_effect=record_hash):
            bootstrap.atomic_registry_update(str(registry_path), str(self.install),
                replacement, bootstrap.registry_digest(replacement))
        self.assertNotIn(os.path.abspath(camera / "go2rtc"), hashed)
        self.assertEqual(bootstrap.validate_registry(str(registry_path), str(self.install)),
                         replacement)
        removal = json.loads(json.dumps(replacement))
        removal["features"]["camera"]["webcam"] = None
        journal_path.write_bytes(bootstrap.canonical(dict(
            journal, operation="remove", enabled=False, create_if_missing=False,
            prior_registry_digest=bootstrap.registry_digest(replacement))))
        hashed.clear()
        with mock.patch.object(bootstrap, "sha256_file", side_effect=record_hash):
            bootstrap.atomic_registry_update(str(registry_path), str(self.install),
                removal, bootstrap.registry_digest(removal))
        self.assertNotIn(os.path.abspath(camera / "go2rtc"), hashed)
        self.assertEqual(bootstrap.validate_registry(str(registry_path), str(self.install)),
                         removal)

    def test_camera_procd_transition_is_scoped(self):
        resources = [{"path": path} for path in bootstrap.PROCD_FEATURE_RESOURCES["camera"]]
        before = {"schema": 1, "transaction_state": "committed", "features": {
            "camera": {"transaction_state": "active", "service_resources": resources,
                       "webcam": {"fixture": True}}}}
        after = json.loads(json.dumps(before))
        after["features"]["camera"].update(transaction_state="disabled", service_resources=[])
        self.assertEqual(bootstrap._procd_state_transition(before, after), "camera")
        after["features"]["camera"]["webcam"] = None
        self.assertIsNone(bootstrap._procd_state_transition(before, after))

    def test_journal_bound_mainsail_procd_transition_scopes_registry_hashing(self):
        self.install_first()
        registry_path = self.install / bootstrap.REGISTRY_NAME
        registry = bootstrap.validate_registry(str(registry_path), str(self.install))
        feature_root = self.install / "features" / "mainsail"
        feature_root.mkdir(parents=True, mode=0o700)
        os.chmod(feature_root.parent, 0o700)
        os.chmod(feature_root, 0o700)
        feature_path = feature_root / "server.py"
        feature_path.write_bytes(b"verified Mainsail fixture")
        os.chmod(feature_path, 0o600)
        os.chown(feature_path, 0, 0)
        resources_root = pathlib.Path(tempfile.mkdtemp(
            prefix="owned-procd-", dir="/root"))
        self.addCleanup(shutil.rmtree, resources_root, True)
        init_dir = resources_root / "init.d"
        rc_dir = resources_root / "rc.d"
        init_dir.mkdir(parents=True, mode=0o700)
        rc_dir.mkdir(mode=0o700)
        init_path = init_dir / "stock-first-mainsail"
        start_path = rc_dir / "S96stock-first-mainsail"
        stop_path = rc_dir / "K11stock-first-mainsail"
        init_path.write_bytes(b"#!/bin/sh\\nexit 0\\n")
        os.chmod(init_path, 0o755)
        os.chown(init_path, 0, 0)
        start_path.symlink_to("../init.d/stock-first-mainsail")
        stop_path.symlink_to("../init.d/stock-first-mainsail")
        resource_map = {
            str(init_path): ("file", 0o755, None),
            str(start_path): ("symlink", 0o777, "../init.d/stock-first-mainsail"),
            str(stop_path): ("symlink", 0o777, "../init.d/stock-first-mainsail"),
        }
        resources = []
        for resource_path, (kind, mode, target) in resource_map.items():
            info = os.lstat(resource_path)
            item = {"path": resource_path, "type": kind,
                    "sha256": (hashlib.sha256(target.encode()).hexdigest()
                               if kind == "symlink" else
                               bootstrap.sha256_file(resource_path)),
                    "mode": mode, "uid": info.st_uid, "gid": info.st_gid}
            if target is not None:
                item["target"] = target
            resources.append(item)
        mainsail = {
            "version": "2.19.0", "transaction_state": "active",
            "owned_paths": [bootstrap._registry_entry(
                str(self.install), "features/mainsail/server.py")],
            "service_resources": resources,
        }
        registry["features"]["mainsail"] = mainsail
        registry_path.write_bytes(bootstrap.canonical(registry))
        os.chmod(registry_path, 0o600)
        replacement = json.loads(json.dumps(registry))
        replacement_feature = replacement["features"]["mainsail"]
        replacement_feature["transaction_state"] = "disabled"
        replacement_feature["service_resources"] = []
        prior_digest = bootstrap.registry_digest(registry)
        core_file = self.install / "bin" / "stock-first-start.sh"
        original_core = core_file.read_bytes()
        core_mode = stat.S_IMODE(core_file.stat().st_mode)
        core_file.write_bytes(original_core + b"\\nfixture drift")
        with mock.patch.dict(bootstrap.PROCD_FEATURE_RESOURCES,
                             {"mainsail": resource_map}):
            with self.assertRaisesRegex(RuntimeError, "Owned file hash differs"):
                bootstrap.atomic_registry_update(
                    str(registry_path), str(self.install), replacement,
                    bootstrap.registry_digest(replacement))
        core_file.write_bytes(original_core)
        os.chmod(core_file, core_mode)
        os.chown(core_file, 0, 0)
        journal = {
            "schema": 1, "feature": "mainsail", "transaction": "a" * 32,
            "operation": "disable", "phase": "prepared",
            "prior_registry_digest": prior_digest,
            "prior_feature": json.loads(json.dumps(mainsail)),
        }
        journal_path = self.udisk / bootstrap.PROCD_STATE_JOURNAL
        bootstrap.write_exclusive(str(journal_path), bootstrap.canonical(journal), 0o600)
        registry_bytes = registry_path.read_bytes()

        def exact_resources():
            return mock.patch.dict(bootstrap.PROCD_FEATURE_RESOURCES,
                                   {"mainsail": resource_map})

        invalid_journal = json.loads(json.dumps(journal))
        invalid_journal["prior_registry_digest"] = "0" * 64
        journal_path.write_bytes(bootstrap.canonical(invalid_journal))
        os.chmod(journal_path, 0o600)
        with exact_resources():
            with self.assertRaisesRegex(RuntimeError, "journal does not bind"):
                bootstrap.atomic_registry_update(
                    str(registry_path), str(self.install), replacement,
                    bootstrap.registry_digest(replacement))
        journal_path.write_bytes(bootstrap.canonical(journal))
        os.chmod(journal_path, 0o600)

        with exact_resources(), mock.patch.object(
                bootstrap, "_update_mount_identity",
                side_effect=({"mount": "before"}, {"mount": "after"})):
            with self.assertRaisesRegex(RuntimeError, "mount changed"):
                bootstrap.atomic_registry_update(
                    str(registry_path), str(self.install), replacement,
                    bootstrap.registry_digest(replacement))
        self.assertEqual(registry_path.read_bytes(), registry_bytes)
        self.assertFalse(list(self.install.glob(".registry-*")))
        original_hash = bootstrap.sha256_file
        hashed = []

        feature_bytes = feature_path.read_bytes()
        feature_path.write_bytes(feature_bytes + b" modified")
        with exact_resources():
            with self.assertRaisesRegex(RuntimeError, "affected feature file"):
                bootstrap.atomic_registry_update(
                    str(registry_path), str(self.install), replacement,
                    bootstrap.registry_digest(replacement))
        feature_path.write_bytes(feature_bytes)
        os.chmod(feature_path, 0o600)
        os.chown(feature_path, 0, 0)

        def record_hash(path):
            hashed.append(os.path.abspath(path))
            return original_hash(path)

        with exact_resources(), \
                mock.patch.object(bootstrap, "sha256_file", side_effect=record_hash):
            bootstrap.atomic_registry_update(
                str(registry_path), str(self.install), replacement,
                bootstrap.registry_digest(replacement))
        self.assertIn(os.path.abspath(feature_path), hashed)
        self.assertNotIn(os.path.abspath(core_file), hashed,
                         "A journal-bound feature state transition must not hash unrelated core files")
        updated = bootstrap.validate_registry(str(registry_path), str(self.install))
        self.assertEqual(updated["features"]["mainsail"]["transaction_state"], "disabled")

    def test_interrupted_install_does_not_publish_partial_app(self):
        original_import = bootstrap._import_baseline

        def interrupted_import(stage):
            generator = original_import(stage)
            original_rename = generator._rename_noreplace

            def interrupted_rename(source, destination):
                if destination == str(self.install):
                    raise OSError("synthetic interrupted install publication")
                return original_rename(source, destination)

            generator._rename_noreplace = interrupted_rename
            return generator

        with mock.patch.object(bootstrap, "_import_baseline", side_effect=interrupted_import):
            with self.assertRaisesRegex(OSError, "interrupted install publication"):
                self.install_first()
        self.assertFalse(self.install.exists())
        self.assertFalse(list(self.udisk.glob(".stock-first-install-*")))

    def test_integrity_guard_blocks_pre_and_post_failures(self):
        operations = []
        calls = iter((2, 0))
        with self.assertRaisesRegex(RuntimeError, "Pre-operation"):
            bootstrap.guarded_operation(lambda: next(calls), lambda: operations.append(1))
        self.assertEqual(operations, [])
        calls = iter((0, 2))
        with self.assertRaisesRegex(RuntimeError, "Post-operation"):
            bootstrap.guarded_operation(lambda: next(calls), lambda: operations.append(2))
        self.assertEqual(operations, [2])

    def test_development_menu_preserves_legacy_labels_and_public_stub(self):
        menu = (TESTS.parent / "scripts/stock-first-menu.sh").read_text()
        ui_module = bootstrap._load_ui(str(TESTS.parent))
        self.assertEqual(set(ui_module.FEATURES), set(range(1, 33)) - {6, 7, 8, 9, 10, 18, 21, 22, 23, 30})
        self.assertIn("stock-first-menu.py", menu)
        public = (TESTS.parent / "helper.sh").read_text()
        self.assertIn("Installation is temporarily suspended", public)
        self.assertTrue((TESTS.parent / "development-install.sh").is_file())
        for path in (TESTS.parent / "development-install.sh",
                     TESTS.parent / "scripts/stock-first-menu.sh",
                     TESTS.parent / "scripts/stock-first-start.sh"):
            syntax = subprocess.run(["sh", "-n", str(path)],
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                    check=False, text=True)
            self.assertEqual(syntax.returncode, 0, syntax.stderr)

    def test_git_archive_or_staged_blobs_enforce_lf_and_shell_syntax(self):
        repository = str(TESTS.parent)
        git = shutil.which("git")
        if git is None:
            paths = [
                "development-install.sh", "helper.sh",
                "scripts/integrity/stock-baseline.py",
                "scripts/integrity/stock-integrity-check.py",
                "scripts/stock-first-bootstrap.py",
                "scripts/stock-first-dependencies.py",
                "scripts/stock-first-menu.py", "scripts/stock-first-menu.sh",
                "scripts/stock-first-start.sh", "scripts/stock-first-ui.py",
                "tests/test_stock_baseline.py",
                "tests/test_stock_first_bootstrap.py",
                "tests/test_stock_first_dependencies.py",
                "tests/test_stock_first_ui.py",
            ]
            blobs = {path: (pathlib.Path(repository) / path).read_bytes()
                     for path in paths}
        else:
            tracked = subprocess.run(
                [git, "ls-files", "-z", "--", "*.sh", "*.py"],
                cwd=repository, stdout=subprocess.PIPE, check=True,
            ).stdout.decode().split("\0")
            paths = [path for path in tracked if path]
            status = subprocess.run(
                [git, "status", "--porcelain", "--untracked-files=no"],
                cwd=repository, stdout=subprocess.PIPE, check=True,
            ).stdout
            if not status:
                archive = subprocess.run(
                    [git, "archive", "--format=tar", "HEAD"], cwd=repository,
                    stdout=subprocess.PIPE, check=True,
                ).stdout
                with tarfile.open(fileobj=io.BytesIO(archive), mode="r:") as tar:
                    blobs = {path: tar.extractfile(path).read() for path in paths}
            else:
                blobs = {
                    path: subprocess.run(
                        [git, "show", ":" + path], cwd=repository,
                        stdout=subprocess.PIPE, check=True,
                    ).stdout
                    for path in paths
                }
        for path, data in blobs.items():
            self.assertNotIn(b"\r", data, path)
        with tempfile.TemporaryDirectory() as temp_dir:
            for path in paths:
                if not path.endswith(".sh"):
                    continue
                shell_path = pathlib.Path(temp_dir) / pathlib.Path(path).name
                shell_path.write_bytes(blobs[path])
                syntax = subprocess.run(
                    ["sh", "-n", str(shell_path)], stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE, check=False, text=True,
                )
                self.assertEqual(syntax.returncode, 0, path + ": " + syntax.stderr)


if __name__ == "__main__":
    unittest.main()
