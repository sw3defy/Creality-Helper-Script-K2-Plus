"""Focused tests for transaction-bound stock evidence and menu presentation."""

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


checker = load("scripts/integrity/stock-integrity-check.py", "scoped_checker")
menu = load("scripts/stock-first-menu.py", "scoped_menu")
bootstrap = load("scripts/stock-first-bootstrap.py", "scoped_bootstrap")


class ScopedArchitectureTests(unittest.TestCase):
    @unittest.skipUnless(os.name == "posix" and os.geteuid() == 0, "root-owned package fixture")
    def test_incoming_identity_detects_replacement_and_rejects_unsafe_paths(self):
        with tempfile.TemporaryDirectory() as temporary, mock.patch.object(
                bootstrap, "SOURCE_COMPONENTS", {"scripts/example.py": "scripts/example.py"}):
            root = Path(temporary)
            (root / "scripts").mkdir(mode=0o700)
            path = root / "scripts" / "example.py"
            path.write_bytes(b"first")
            path.chmod(0o600)
            before = bootstrap._source_component_identity(str(root))
            self.assertEqual(before, bootstrap._source_component_identity(str(root)))
            path.write_bytes(b"other")
            self.assertNotEqual(before, bootstrap._source_component_identity(str(root)))
            path.unlink()
            path.symlink_to(root / "missing")
            with self.assertRaises(RuntimeError):
                bootstrap._source_component_identity(str(root))
            with mock.patch.object(bootstrap, "SOURCE_COMPONENTS", {"../escape": "escape"}):
                with self.assertRaisesRegex(RuntimeError, "path is unsafe"):
                    bootstrap._source_component_identity(str(root))

    def test_fast_menu_does_not_load_the_operation_engine_on_exit(self):
        ui = mock.Mock()
        ui.menu.return_value = 0
        ui_module = mock.Mock()
        ui_module.TerminalUI.return_value = ui
        with mock.patch.object(menu, "load_installed", return_value=ui_module) as load_ui, \
             mock.patch.object(menu, "_presentation_registry", return_value={
                 "features": {"stock-first-core": {"version": "test"}}}), \
             mock.patch.object(menu, "_presentation_statuses", return_value={}):
            self.assertEqual(menu.run_fast("/fixture"), 0)
        self.assertEqual(load_ui.call_count, 1)
        self.assertEqual(ui.menu.call_args.args[0]["state"], "PENDING")

    def test_submenu_cancel_never_loads_the_engine_and_stale_choice_is_rejected(self):
        ui = mock.Mock()
        ui.menu.side_effect = [3, 0]
        ui._read.return_value = "cancel"
        ui_module = mock.Mock()
        ui_module.TerminalUI.return_value = ui
        registry = {"features": {"stock-first-core": {"version": "test"},
                                 "fluidd": {"transaction_state": "active"}}}
        with mock.patch.object(menu, "load_installed", return_value=ui_module) as load_ui, \
             mock.patch.object(menu, "_presentation_registry", return_value=registry), \
             mock.patch.object(menu, "_presentation_statuses", return_value={}):
            self.assertEqual(menu.run_fast("/fixture"), 0)
        self.assertEqual(load_ui.call_count, 1)
        with self.assertRaisesRegex(RuntimeError, "state changed"):
            menu._choose_frontend_action(ui, "fluidd", "disabled", ("active", "disable"))

    def test_menu_observations_do_not_delay_first_prompt_or_load_for_listing(self):
        ui, ui_module, engine = mock.Mock(), mock.Mock(), mock.Mock()
        ui_module.TerminalUI.return_value = ui
        engine.detect_menu_runtime.return_value = {
            "state": "standby", "cfs": {"status": "CONNECTED"}, "source": "LIVE_MOONRAKER"}
        engine.detect_device_identity.return_value = {"firmware": "fixture"}
        registry = {"features": {"stock-first-core": {"version": "test"}}}
        seen = []

        def menu_prompt(info, _statuses, *, on_prompt):
            seen.append(dict(info))
            on_prompt()
            return 26 if len(seen) == 1 else 0

        ui.menu.side_effect = menu_prompt
        with mock.patch.object(menu, "load_installed", return_value=ui_module), \
             mock.patch.object(menu, "_presentation_registry", return_value=registry), \
             mock.patch.object(menu, "_presentation_statuses", return_value={}), \
             mock.patch.object(menu, "_latest_integrity_record", return_value={}), \
             mock.patch("threading.Thread") as thread:
            thread.return_value.start.side_effect = lambda: thread.call_args.kwargs["target"]()
            self.assertEqual(menu.run_fast("/fixture", bootstrap_module=engine), 0)
        self.assertEqual(seen[0]["state"], "PENDING")
        self.assertEqual(seen[1]["state"], "standby")
        self.assertEqual(seen[1]["runtime_metadata_source"], "LAST_OBSERVED_MOONRAKER")
        thread.assert_called_once()

    def test_scoped_rom_uses_approved_reference_and_live_extended_scope(self):
        firmware = {"/usr/share/klipper/klippy/a.py": {"sha256": "approved"}}
        with mock.patch.object(checker, "readonly_rom_identity", return_value=(1, 2)), \
             mock.patch.object(checker, "collect") as collect:
            result = checker.collect_scoped_rom_reference(firmware)
        self.assertEqual(result, firmware)
        self.assertEqual(collect.call_args.args[0], "/rom/etc/nginx")
        with mock.patch.object(checker, "readonly_rom_identity", side_effect=[(1, 2), (1, 3)]), \
             mock.patch.object(checker, "collect"):
            with self.assertRaisesRegex(RuntimeError, "ROM mount changed"):
                checker.collect_scoped_rom_reference(firmware)
        with mock.patch.object(checker, "readonly_rom_identity", return_value=None), \
             mock.patch.object(checker, "collect_rom_reference", return_value={"full": True}) as full:
            self.assertEqual(checker.collect_scoped_rom_reference(firmware), {"full": True})
            full.assert_called_once()

    def test_baseline_parse_is_reused_only_after_live_digest_verification(self):
        with tempfile.TemporaryDirectory() as temporary, \
             mock.patch.object(checker, "secure_reference"), \
             mock.patch.object(checker, "validate_reference_metadata") as validate:
            path = Path(temporary) / "baseline.json"
            checksum = Path(temporary) / "baseline.sha256"
            path.write_bytes(b'{"fixture":1}')
            checksum.write_text(hashlib.sha256(path.read_bytes()).hexdigest())
            cache = {}
            first = checker.approved_baseline(str(path), str(checksum), cache)
            self.assertIs(checker.approved_baseline(str(path), str(checksum), cache), first)
            validate.assert_called_once()
            path.write_bytes(b'{"fixture":2}')
            with self.assertRaisesRegex(RuntimeError, "checksum mismatch"):
                checker.approved_baseline(str(path), str(checksum), cache)

    @unittest.skipUnless(os.name == "posix", "descriptor-based Linux fixture")
    def test_reuse_requires_same_open_file_and_never_caches_configuration(self):
        with tempfile.TemporaryDirectory() as temporary, mock.patch.object(
                checker, "_native_code_path", side_effect=lambda p: p.endswith(".py")):
            root = Path(temporary)
            code, config = root / "code.py", root / "printer.cfg"
            code.write_bytes(b"first")
            config.write_bytes(b"config")
            rom = {}
            checker.collect(str(root), rom)
            cache = {}
            first = checker._transaction_code_evidence(cache, rom, (1, 2))
            checker.collect(str(root), {}, code_evidence=first)
            cache.update(identity=(1, 2), files=first["next"])
            self.assertIn(str(code), cache["files"])
            self.assertNotIn(str(config), cache["files"])
            second = checker._transaction_code_evidence(cache, rom, (1, 2))
            checker.collect(str(root), {}, code_evidence=second)
            self.assertEqual(second["reused"], 1)
            code.write_bytes(b"other")
            third = checker._transaction_code_evidence(cache, rom, (1, 2))
            actual = {}
            checker.collect(str(root), actual, code_evidence=third)
            self.assertEqual(third["reused"], 0)
            self.assertEqual(actual[str(code)]["sha256"], hashlib.sha256(b"other").hexdigest())
            self.assertNotIn(str(code), third["next"])
            self.assertEqual(checker._transaction_code_evidence(cache, rom, (1, 3))["previous"], {})
            self.assertIsNone(checker._transaction_code_evidence(cache, rom, None))

    @unittest.skipUnless(os.name == "posix" and os.geteuid() == 0, "root-owned menu fixture")
    def test_menu_metadata_rejects_pending_journal_and_symlinks(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "install"
            root.mkdir(mode=0o700)
            registry = root / "ownership-registry.json"
            registry.write_text(json.dumps({"schema": 1, "transaction_state": "committed", "features": {}}))
            registry.chmod(0o600)
            self.assertEqual(menu._presentation_registry(str(root))["schema"], 1)
            journal = root.parent / ".stock-first-core-update-transaction.json"
            journal.touch()
            with self.assertRaisesRegex(RuntimeError, "interrupted transaction"):
                menu._presentation_registry(str(root))
            journal.unlink()
            registry.rename(root / "other")
            registry.symlink_to(root / "other")
            with self.assertRaises(OSError):
                menu._presentation_registry(str(root))

    @unittest.skipUnless(os.name == "posix" and os.geteuid() == 0, "root-owned menu fixture")
    def test_menu_module_rejects_insecure_parent_before_execution(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "install"
            root.mkdir(mode=0o700)
            scripts = root / "scripts"
            scripts.mkdir(mode=0o700)
            module = scripts / "fixture.py"
            module.write_text("value = 1\n")
            module.chmod(0o700)
            scripts.chmod(0o777)
            with self.assertRaisesRegex(RuntimeError, "directory permissions"):
                menu.load_installed(str(module), "unsafe_fixture")


if __name__ == "__main__":
    unittest.main()
