"""Focused tests for same-layout component updates and independent recovery."""

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]


def load(relative, name):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


core = load("scripts/stock-first-bootstrap.py", "component_bootstrap")
recovery = load("scripts/stock-first-recovery.py", "component_recovery")
service = load("scripts/stock-first-feature-service.py", "component_service")


@unittest.skipUnless(os.name == "posix" and os.geteuid() == 0, "root-owned Linux fixture")
class ComponentTransactionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.udisk = Path(self.tmp.name)
        self.app = self.udisk / "helper"
        self.feature = self.app / "features" / "example"
        self.feature.mkdir(parents=True, mode=0o700)
        for directory in (self.app, self.app / "features", self.feature):
            directory.chmod(0o700)
        self.paths = ["features/example/" + name for name in ("bridge.py", "other.py", "www")]
        for relative in self.paths:
            core.write_exclusive(str(self.app / relative), relative.encode())
        entries = [core._registry_entry(str(self.app), path) for path in self.paths]
        self.registry = {"schema": 1, "transaction_state": "committed", "features": {
            "example": {"version": "1", "transaction_state": "disabled", "owned_paths": entries}}}
        core.validate_registry_data(self.registry, str(self.app))
        core.write_exclusive(str(self.app / core.REGISTRY_NAME), core.canonical(self.registry))
        self.manager = recovery.RecoveryManager.__new__(recovery.RecoveryManager)
        self.manager.bootstrap = core
        self.manager.app_root = str(self.app)
        self.manager.udisk_root = str(self.udisk)
        self.manager.journal_path = str(self.udisk / recovery.UNINSTALL_JOURNAL) if hasattr(
            recovery, "UNINSTALL_JOURNAL") else str(self.udisk / ".unused")
        self.manager.ui = mock.Mock()
        self.manager.ui.confirm.return_value = True
        self.manager._record_library_event = mock.Mock(return_value=True)
        self.manager._retained_bundle = mock.Mock()
        self.manager._reject_unowned_bytecode = mock.Mock()
        self.manager._verify_static_feature_preconditions = mock.Mock(
            return_value=(self.registry, [], {}))
        self.manager._verify_feature_scope = lambda *_a, **_kw: core.validate_registry(
            str(self.app / core.REGISTRY_NAME), str(self.app))

    def payload(self):
        return {p: (b"new " + p.encode(), hashlib.sha256(b"new " + p.encode()).hexdigest(), 0o600)
                for p in self.paths[:2]}

    def recover(self, hook=None):
        return core._recover_core_update_journal(
            str(self.udisk), str(self.app), lambda *_: 0, feature=True, recovery_hook=hook)

    def test_only_changed_files_are_replaced(self):
        unchanged = self.app / self.paths[2]
        before = unchanged.stat().st_ino
        self.assertTrue(self.manager.transact_feature_components("example", self.payload(), version="2"))
        self.assertEqual(unchanged.stat().st_ino, before)
        self.assertFalse((self.udisk / core.FEATURE_UPDATE_JOURNAL).exists())
        for path, (data, _, _) in self.payload().items():
            self.assertEqual((self.app / path).read_bytes(), data)
        self.assertEqual(core.validate_registry(str(self.app / core.REGISTRY_NAME),
                                               str(self.app))["features"]["example"]["version"], "2")

    def test_interruption_and_recovery_can_be_restarted(self):
        def fail_at(stage):
            def hook(actual):
                if actual == stage:
                    raise RuntimeError("interrupted")
            return hook

        with self.assertRaisesRegex(RuntimeError, "interrupted"):
            self.manager.transact_feature_components(
                "example", self.payload(), version="2", phase_hook=fail_at("registry-published"))
        with self.assertRaisesRegex(RuntimeError, "interrupted"):
            self.recover(fail_at("component-restored"))
        with self.assertRaisesRegex(RuntimeError, "interrupted"):
            self.recover(fail_at("component-registry-restored"))
        self.assertTrue(self.recover())
        self.assertEqual(core.validate_registry(str(self.app / core.REGISTRY_NAME),
                                               str(self.app)), self.registry)

    def test_recovery_before_and_during_file_publication(self):
        for boundary in ("journal-published", "component-published"):
            with self.subTest(boundary=boundary):
                def stop(stage):
                    if stage == boundary:
                        raise RuntimeError("interrupted")
                with self.assertRaisesRegex(RuntimeError, "interrupted"):
                    self.manager.transact_feature_components("example", self.payload(), phase_hook=stop)
                self.assertTrue(self.recover())
                self.assertEqual(core.validate_registry(str(self.app / core.REGISTRY_NAME),
                                                       str(self.app)), self.registry)

    def test_unknown_transaction_content_is_preserved(self):
        with self.assertRaisesRegex(RuntimeError, "interrupted"):
            self.manager.transact_feature_components(
                "example", self.payload(), phase_hook=lambda _: (_ for _ in ()).throw(
                    RuntimeError("interrupted")))
        journal = json.loads((self.udisk / core.FEATURE_UPDATE_JOURNAL).read_bytes())
        unknown = self.udisk / journal["transaction_dir"] / "unknown"
        unknown.write_bytes(b"preserve")
        with self.assertRaisesRegex(RuntimeError, "unknown files"):
            self.recover()
        self.assertEqual(unknown.read_bytes(), b"preserve")

    def test_unknown_content_and_unowned_paths_fail_closed(self):
        with self.assertRaisesRegex(RuntimeError, "interrupted"):
            self.manager.transact_feature_components(
                "example", self.payload(), phase_hook=lambda _: (_ for _ in ()).throw(
                    RuntimeError("interrupted")))
        (self.app / self.paths[0]).write_bytes(b"unexpected")
        with self.assertRaisesRegex(RuntimeError, "outside the transaction"):
            self.recover()
        self.assertTrue((self.udisk / core.FEATURE_UPDATE_JOURNAL).exists())

    def test_ownership_and_mode_cannot_change(self):
        for files in ({"features/example/../escape": (b"x", hashlib.sha256(b"x").hexdigest(), 0o600)},
                      {self.paths[0]: (b"x", hashlib.sha256(b"x").hexdigest(), 0o700)}):
            with self.assertRaises(RuntimeError):
                self.manager.transact_feature_components("example", files)


class FrontendPlanningTests(unittest.TestCase):
    def test_retained_manifest_reuses_assets_and_rejects_mismatches(self):
        with tempfile.TemporaryDirectory() as temporary, service.feature_profile("mainsail"):
            root = Path(temporary)
            manifest = {"schema": 1, "version": service.FEATURE_VERSION,
                        "package_sha256": service.EXPECTED_PACKAGE_SHA256,
                        "files": {"index.html": hashlib.sha256(b"index").hexdigest()}}
            m = root / "manifest.json"
            m.write_text(json.dumps(manifest), encoding="ascii")
            bridge = root / "bridge.py"
            bridge.write_bytes(b"bridge")
            paths = [service.SERVER_REL, service.MANIFEST_REL,
                     service.FEATURE_REL + "/www/index.html"]
            registry = {"features": {"mainsail": {"version": service.FEATURE_VERSION,
                "owned_paths": [{"path": p, "mode": 0o600,
                                 "sha256": manifest["files"]["index.html"]} for p in paths]}}}
            with mock.patch.object(service, "_feature_owned_source", return_value=str(m)), \
                    mock.patch.object(service, "_core_owned_source", return_value=str(bridge)), \
                    mock.patch.object(service.zipfile, "ZipFile", side_effect=AssertionError("extraction")):
                files, _ = service._retained_frontend_component(str(root), core, registry)
                self.assertEqual(set(files), {service.SERVER_REL})
                registry["features"]["mainsail"]["owned_paths"][-1]["sha256"] = "0" * 64
                with self.assertRaises(service.FeatureError):
                    service._retained_frontend_component(str(root), core, registry)


if __name__ == "__main__":
    unittest.main()
