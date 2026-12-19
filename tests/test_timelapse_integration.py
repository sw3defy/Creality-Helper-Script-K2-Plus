"""Focused synthetic tests for Option 12's ownership and recovery integration."""

import hashlib
import contextlib
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


integration = load("timelapse_integration", "scripts/stock-first-timelapse.py")
life = load("timelapse_files", "features/timelapse/lifecycle.py")
core = load("timelapse_core", "scripts/stock-first-bootstrap.py")
menu = load("timelapse_menu", "scripts/stock-first-menu.py")


@unittest.skipUnless(hasattr(os, "geteuid") and os.geteuid() == 0,
                     "ownership fixtures require root on isolated Linux")
class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        for directory in ("config", "native", "state", "app/features/timelapse"):
            (self.root / directory).mkdir(mode=0o700, parents=True)
        self.config = self.root / "config/moonraker.conf"
        self.module = self.root / "native/timelapse.py"
        self.state = self.root / "state"
        self.source = self.root / "app" / integration.FEATURE_SOURCE
        self.config.write_bytes(b"[server]\nport: 7125\n")
        self.config.chmod(0o600)
        self.source.write_bytes(b"# owned component\n")
        self.source.chmod(0o600)
        self.entry = {"path": integration.FEATURE_SOURCE, "mode": 0o600,
                      "uid": 0, "gid": 0,
                      "sha256": hashlib.sha256(self.source.read_bytes()).hexdigest()}
        self.registry = {"schema": 1, "transaction_state": "committed", "features": {
            "timelapse": {"version": "1.0.0", "transaction_state": "disabled",
                          "owned_paths": [self.entry]}}}
        self.tx = life.FileTransaction(str(self.config), str(self.module), str(self.source),
                                       str(self.state / "receipt.json"))

    def inspect(self):
        return integration.inspect_registered(str(self.root / "app"), self.registry,
            config=str(self.config), module=str(self.module), state=str(self.state), lifecycle=life)

    def stage(self):
        self.tx.install(life.digest(self.config.read_bytes()), self.entry["sha256"],
                        native_section_absent=True, bytecode_disabled=True, recovery_ready=True)

    def test_registry_and_receipt_lifecycle(self):
        core.validate_registry_data(self.registry, str(self.root / "app"), verify_files=False)
        self.assertIsNone(self.inspect())
        self.stage()
        self.assertTrue(self.inspect()["pending"])
        self.tx.commit(native_verified=True)
        self.assertTrue(self.inspect()["pending"])
        self.registry["features"]["timelapse"]["transaction_state"] = "active"
        self.assertFalse(self.inspect()["pending"])
        core.validate_registry_data(self.registry, str(self.root / "app"), verify_files=False)
        self.tx.remove()
        self.assertTrue(self.inspect()["pending"])
        self.registry["features"]["timelapse"]["transaction_state"] = "disabled"
        self.tx.finish_restore(native_verified=True)
        self.assertIsNone(self.inspect())

    def test_tampering_and_missing_active_receipt_fail_closed(self):
        self.registry["features"]["timelapse"]["transaction_state"] = "active"
        with self.assertRaisesRegex(ValueError, "no recovery receipt"):
            self.inspect()
        self.registry["features"]["timelapse"]["transaction_state"] = "disabled"
        self.stage()
        self.config.write_bytes(self.config.read_bytes() + b"# unrelated edit\n")
        with self.assertRaisesRegex(ValueError, "outside the transaction"):
            self.inspect()

    def test_source_and_registry_cannot_be_substituted(self):
        self.stage()
        self.source.write_bytes(b"# changed\n")
        with self.assertRaisesRegex(ValueError, "content changed"):
            self.inspect()
        self.registry["features"]["timelapse"]["owned_paths"][0]["path"] = "features/other/file"
        with self.assertRaises(RuntimeError):
            core.validate_registry_data(self.registry, str(self.root / "app"), verify_files=False)

    def test_recovery_rejects_unexpected_link(self):
        self.stage()
        self.module.unlink()
        self.module.symlink_to(self.config)
        with self.assertRaisesRegex(ValueError, "not the registered link"):
            self.inspect()

    def test_interrupted_native_stage_is_recovered_without_removing_unknown_data(self):
        self.stage()
        receipt, original = self.tx._load()
        receipt["state"] = "removing"
        self.tx._save(receipt)
        temporary = Path(self.tx.temporary)
        temporary.write_bytes(b"unrelated data")
        temporary.chmod(0o600)
        with self.assertRaisesRegex(ValueError, "Unrecognized"):
            self.inspect()
        with self.assertRaisesRegex(ValueError, "Unrecognized"):
            self.tx.recover()
        self.assertEqual(temporary.read_bytes(), b"unrelated data")
        temporary.write_bytes(original[:8])
        self.assertTrue(self.inspect()["pending"])
        self.assertEqual(self.tx.recover(), "native verification required")
        self.assertFalse(temporary.exists())
        self.assertEqual(self.config.read_bytes(), original)

    def test_registry_requires_exact_owned_path_and_no_service(self):
        self.registry["features"]["timelapse"]["runtime"] = {}
        with self.assertRaises(RuntimeError):
            core.validate_registry_data(self.registry, str(self.root / "app"), verify_files=False)

    def test_independent_lifecycle_uses_retained_verified_source(self):
        retained = self.root / "retained"
        path = retained / integration.CORE_LIFECYCLE
        path.parent.mkdir(parents=True)
        data = b"RECOVERY_MARKER = True\n"
        path.write_bytes(data)
        path.chmod(0o700)
        self.registry["features"]["stock-first-core"] = {"owned_paths": [{
            "path": integration.CORE_LIFECYCLE, "sha256": hashlib.sha256(data).hexdigest()}]}
        loaded = integration._load_lifecycle(str(self.root / "app"), self.registry, str(retained))
        self.assertTrue(loaded.RECOVERY_MARKER)
        path.write_bytes(b"RECOVERY_MARKER = False\n")
        with self.assertRaisesRegex(ValueError, "content differs"):
            integration._load_lifecycle(str(self.root / "app"), self.registry, str(retained))


class NativeBoundaryTests(unittest.TestCase):
    def test_readiness_checks_component_and_effective_config(self):
        def api(path):
            return ({"klippy_connected": True, "klippy_state": "ready", "failed_components": [],
                     "components": ["timelapse"]} if path == "/server/info" else
                    {"config": {"timelapse": {}}})
        self.assertTrue(integration._native_ready(True, api))
        self.assertFalse(integration._native_ready(False, api))

    def test_restart_is_never_replayed_after_failure(self):
        restart = Mock(side_effect=ValueError("ambiguous"))
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            integration._restart_and_verify(True, restart)
        restart.assert_called_once_with()

    def test_registry_version_and_legacy_support_sets_are_distinct(self):
        self.assertEqual(core.RECOVERY_STORE, "approved-recovery-v89")
        self.assertEqual(set(core.V71_RECOVERY_SUPPORT) - set(core.LEGACY_RECOVERY_SUPPORT),
                         set(core.TIMELAPSE_RECOVERY_SUPPORT))
        self.assertEqual(len(core.LEGACY_RECOVERY_SUPPORT), 17)
        self.assertEqual(set(core.V77_RECOVERY_SUPPORT) - set(core.V71_RECOVERY_SUPPORT),
                         set(core.STANDALONE_RECOVERY_SUPPORT))
        self.assertEqual(set(core.V78_RECOVERY_SUPPORT) - set(core.V77_RECOVERY_SUPPORT),
                         set(core.V78_RESTORE_RECOVERY_SUPPORT))
        self.assertEqual(set(core.V79_RETAINED_SUPPORT) - set(core.V78_RECOVERY_SUPPORT),
                         set(core.V79_RECOVERY_SUPPORT))
        self.assertEqual(set(core.V81_RETAINED_SUPPORT) - set(core.V79_RETAINED_SUPPORT),
                         set(core.V80_RECOVERY_SUPPORT))
        self.assertEqual(set(core.V84_RETAINED_SUPPORT) - set(core.V81_RETAINED_SUPPORT),
                         set(core.V82_RECOVERY_SUPPORT))
        self.assertEqual(set(core.RECOVERY_SUPPORT) - set(core.V84_RETAINED_SUPPORT),
                         {"scripts/stock-first-core-components.py"})

    def test_update_check_reports_core_managed_timelapse_without_network(self):
        fetch = Mock()
        result = dict(menu._addon_update_results(
            {"features": {"timelapse": {"version": "1.0.0"}}}, fetch))
        self.assertIn("Helper Script core", result["Moonraker Timelapse"])
        fetch.assert_not_called()

    def test_interrupted_activation_recovers_to_disabled_only_after_verification(self):
        manager = Mock()
        manager.bootstrap = core
        manager.udisk_root = "/synthetic"
        manager._activity_status.return_value = (True, "idle")
        manager._retained_bundle.return_value = ("/synthetic/bundle", {})
        manager.ui.confirm.return_value = True
        coordinator = integration.Coordinator("/synthetic/app", manager)
        registry = {"features": {"timelapse": {"transaction_state": "active"}}}
        tx = Mock()
        with contextlib.ExitStack() as stack:
            stack.enter_context(patch.object(core, "operation_lock", return_value=contextlib.nullcontext()))
            stack.enter_context(patch.object(coordinator, "_registry", return_value=registry))
            stack.enter_context(patch.object(integration, "_load_lifecycle"))
            publish = stack.enter_context(patch.object(coordinator, "_publish_state"))
            stack.enter_context(patch.object(integration, "inspect_registered",
                                             return_value={"pending": True, "state": "installed"}))
            stack.enter_context(patch.object(integration, "_native_loader"))
            stack.enter_context(patch.object(integration, "_approved_references", return_value={}))
            stack.enter_context(patch.object(integration, "_verified_init", return_value="a" * 64))
            stack.enter_context(patch.object(integration, "_transaction", return_value=tx))
            stack.enter_context(patch.object(integration, "_restart_and_verify",
                                             side_effect=ValueError("ambiguous")))
            stack.enter_context(patch.object(integration, "_cleanup_state"))
            with self.assertRaisesRegex(ValueError, "ambiguous"):
                coordinator.recover()
        tx.rollback.assert_called_once_with()
        tx.finish_restore.assert_not_called()
        publish.assert_not_called()

    def test_recovery_refuses_unknown_hardware_state(self):
        manager = Mock()
        manager.bootstrap = core
        manager.udisk_root = "/synthetic"
        manager._activity_status.return_value = (False, "unknown")
        coordinator = integration.Coordinator("/synthetic/app", manager)
        with contextlib.ExitStack() as stack:
            stack.enter_context(patch.object(core, "operation_lock", return_value=contextlib.nullcontext()))
            transaction = stack.enter_context(patch.object(integration, "_transaction"))
            with self.assertRaisesRegex(ValueError, "unknown"):
                coordinator.recover()
        transaction.assert_not_called()


if __name__ == "__main__":
    unittest.main()
