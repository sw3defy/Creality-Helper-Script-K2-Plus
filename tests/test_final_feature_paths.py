"""Focused synthetic checks for the newly added native restore and macro paths."""
import importlib.util
import base64
import json
import os
from pathlib import Path
import tempfile
import types
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


menu = load("test_final_menu", "stock-first-menu.py")
recovery = load("test_final_recovery", "stock-first-recovery.py")
cal = load("test_final_calibration", "stock-first-input-calibration.py")
restore = load("test_final_restore", "stock-first-config-restore.py")
native = load("test_final_native", "stock-first-native-moonraker-restore.py")


class FinalFeaturePaths(unittest.TestCase):
    def test_stock_mode_uses_static_gate_without_authorizing_klipper_reload(self):
        manager = menu._stock_mode_manager(recovery, "/tmp/helper", mock.Mock(), object())
        status = {"klipper_state": "ready", "print_state": "standby",
                  "idle_timeout_state": "ready", "is_paused": False,
                  "manual_probe_active": False, "cfs_activity": "unknown"}
        manager.state_probe = lambda: dict(status)
        self.assertTrue(manager._activity_status()[0])
        self.assertFalse(recovery.evaluate_idle_status(status)[0])
        status["print_state"] = "printing"
        self.assertFalse(manager._activity_status()[0])
        dispatch = mock.Mock()
        strict = mock.Mock()
        strict._activity_status.return_value = (False, "CFS state unknown")
        with self.assertRaisesRegex(ValueError, "CFS state unknown"):
            menu._reload_klipper_with_cfs_guard(strict, dispatch)
        dispatch.assert_not_called()
        strict._activity_status.return_value = (True, "verified")
        menu._reload_klipper_with_cfs_guard(strict, dispatch)
        dispatch.assert_called_once_with()

    def test_stock_mode_journals_each_owned_feature_before_native_reload(self):
        import contextlib
        registry = {"features": {name: {"transaction_state": "active"}
                                 for name in ("fluidd", "mainsail")}}
        events = []
        core = mock.Mock()
        core.REGISTRY_NAME = "ownership-registry.json"
        core.operation_lock.side_effect = lambda _root: contextlib.nullcontext()
        core.registry_digest.return_value = "a" * 64
        core.atomic_registry_update.side_effect = lambda _path, _root, value, _digest: events.append(
            "publish:" + next(name for name, f in value["features"].items()
                              if f["transaction_state"] == "disabled" and
                              "publish:" + name not in events))
        manager = mock.Mock(bootstrap=core, udisk_root="/tmp", app_root="/tmp/helper")
        manager._validate_installation.return_value = registry
        manager._verify_preconditions.return_value = registry
        manager._active_features.side_effect = lambda r: list(r["features"].items())
        manager._record_library_event.return_value = True
        manager.handlers = {name: mock.Mock(return_value=True) for name in registry["features"]}
        manager._write_lifecycle_journal.side_effect = lambda j: events.append("prepare:" + j["feature"])
        manager._clear_lifecycle_journal.side_effect = lambda: events.append("clear")
        ui = mock.Mock()
        ui.confirm.return_value = True
        self.assertTrue(menu._disable_stock_features(manager, recovery, ui))
        self.assertEqual(events, ["prepare:fluidd", "publish:fluidd", "clear",
                                  "prepare:mainsail", "publish:mainsail", "clear"])
        manager._verify_postconditions.assert_called_once_with()

    def test_exact_macro_blocks_and_mesh_coordinates(self):
        source = "[respond]\n# unchanged\n"
        for kind in cal.ADVANCED:
            registration = cal.AdvancedRegistration(kind)
            installed = registration.register(source)
            self.assertEqual(registration.unregister(installed), source)
            with self.assertRaises(ValueError):
                registration.register(installed)
            with self.assertRaises(ValueError):
                registration.unregister(installed.replace(registration.macro, "CHANGED"))
            with mock.patch.object(registration, "reload_needed", return_value=False):
                with self.assertRaisesRegex(ValueError, "pending native reload"):
                    registration.plan(b"source")
        registration = cal.Registration()
        with mock.patch.object(registration, "reload_needed", return_value=False):
            with self.assertRaisesRegex(ValueError, "pending native reload"):
                registration.plan(b"source")
        direct = types.SimpleNamespace(APP="/selected")
        with mock.patch.dict(cal.sys.modules, {"stock_first_direct_loader": direct}):
            with mock.patch.object(cal, "Registration") as factory:
                factory.return_value.inspect.return_value = {"state": "installed", "block": cal.CURRENT_BLOCK}
                self.assertEqual(cal.inspect_registered("/selected", {"features": {}})["state"], "installed")
        params = dict(min_x=10, max_x=20, min_y=30, max_y=40, x_count=2, y_count=2)
        profiles = {"a": {"points": [[0, 0], [0, 0]], "mesh_params": params},
                    "b": {"points": [[-1, 0], [0, 2]], "mesh_params": dict(params)}}
        result = cal.mesh_comparison(profiles, "a", "b")
        self.assertEqual(result["minimum"], (10, 30, -1.0))
        self.assertEqual(result["maximum"], (20, 40, 2.0))
        self.assertEqual(result["variation"], 3)
        profiles["b"]["mesh_params"]["max_x"] = 21
        with self.assertRaises(ValueError):
            cal.mesh_comparison(profiles, "a", "b")
        profiles["b"]["mesh_params"] = dict(params, algo="bicubic")
        with self.assertRaises(ValueError):
            cal.mesh_comparison(profiles, "a", "b")

    def test_graph_and_scoped_response_restore(self):
        svg = cal.spectrum_svg([[5, 1], [10, 4], [15, 1]], "x",
                               {"shaper_type_x": "mzv", "shaper_freq_x": 10})
        self.assertIn(b"10.0 Hz", svg)
        prior = b"[respond]\ndefault_type: error\n[printer]\nmax_velocity: 10\n"
        target = restore.set_respond_value(prior, None)
        self.assertEqual(target, b"[respond]\n[printer]\nmax_velocity: 10\n")
        self.assertTrue(restore._approved("a"*64, "printer.cfg", restore._sha(prior),
                                         restore._sha(target), prior, target))
        altered = target.replace(b"velocity: 10", b"velocity: 20")
        self.assertFalse(restore._approved("a"*64, "printer.cfg", restore._sha(prior),
                                          restore._sha(altered), prior, altered))
        native_without_respond = b"[printer]\nmax_velocity: 10\n"
        self.assertIsNone(restore.respond_value(native_without_respond))
        self.assertEqual(restore.set_respond_value(native_without_respond, None), native_without_respond)
        with self.assertRaises(ValueError):
            restore.set_respond_value(native_without_respond, "echo")

    @unittest.skipUnless(os.name == "posix" and os.geteuid() == 0, "root Linux file semantics required")
    def test_native_plan_only_restores_verified_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            live, rom, ref = root / "live", root / "rom", root / "ref"
            for directory in (live, rom, ref / "usr/share/moonraker"):
                directory.mkdir(parents=True)
            service = root / "service"
            service.write_bytes(b"native service")
            service.chmod(0o644)
            for directory, data in ((live, b"broken = True\n"), (rom, b"valid = True\n"),
                                    (ref / "usr/share/moonraker", b"valid = True\n")):
                (directory / "moonraker.py").write_bytes(data)
                (directory / "moonraker.py").chmod(0o644)
            (live / "moonraker.conf").write_bytes(b"private settings\n")
            manifest = {"rom_entries": [
                {"path": "etc/init.d/moonraker", "kind": "file", "mode": 0o644,
                 "sha256": native.sha(b"native service")},
                {"path": "usr/share/moonraker/moonraker.py", "kind": "file", "mode": 0o644,
                 "uid": 0, "gid": 0, "sha256": native.sha(b"valid = True\n")},
                {"path": "usr/share/moonraker/moonraker.conf", "kind": "file"}]}
            with mock.patch.multiple(native, LIVE=str(live), ROM=str(rom), SERVICE=str(service)), \
                 mock.patch.object(native, "native_process", return_value=True):
                plan = native.plan(str(ref), manifest)
                self.assertEqual([entry[0] for entry in plan], ["moonraker.py"])
                self.assertEqual((live / "moonraker.py").read_bytes(), b"broken = True\n")
                self.assertEqual((live / "moonraker.conf").read_bytes(), b"private settings\n")
                (rom / "moonraker.py").write_bytes(b"unverified = True\n")
                with self.assertRaisesRegex(ValueError, "ROM source"):
                    native.plan(str(ref), manifest)

    @unittest.skipUnless(os.name == "posix" and os.geteuid() == 0, "root Linux file semantics required")
    def test_native_transaction_and_rollback_on_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            live = Path(tmp) / "live"
            live.mkdir()
            path = live / "module.py"
            path.write_bytes(b"old = True\n")
            path.chmod(0o644)
            source = Path(native.__file__).read_bytes()
            recovery_source = Path(tmp) / "source.py"
            recovery_source.write_bytes(source)
            recovery_source.chmod(0o600)
            before = native.read(str(path))
            after = (b"new = True\n", dict(before[1]))
            state = {"running": True}
            def service(action):
                state["running"] = action == "start"
            with mock.patch.multiple(native, UDISK=tmp, LIVE=str(live),
                                     STATE=str(Path(tmp) / "state"), __file__=str(recovery_source)), \
                 mock.patch.object(native, "idle", return_value=None), \
                 mock.patch.object(native, "native_process", side_effect=lambda: state["running"]), \
                 mock.patch.object(native, "service", side_effect=service), \
                 mock.patch.object(native, "wait_ready", side_effect=ValueError("not ready")):
                with self.assertRaisesRegex(ValueError, "not ready"):
                    native.apply([("module.py", before, after)], "a"*64, lambda _: True, lambda: None)
                self.assertEqual(path.read_bytes(), before[0])
                self.assertTrue(state["running"])
                self.assertFalse(Path(native.active()).exists())

    def test_calibration_prompt_and_legacy_registration_round_trip(self):
        source = "[printer]\nkinematics: corexy\n"
        for block in (cal.BLOCK, cal.V2_BLOCK, cal.LEGACY_BLOCK):
            registered = cal._register_block(source, block)
            self.assertEqual(cal.unregister_block(registered), source)
        self.assertIn("action_respond_info", cal.BLOCK)
        self.assertNotIn("RESPOND TYPE=", cal.BLOCK)
        self.assertIn("STOCK_FIRST_INPUT_PREPARE\n  _SF_ABIC_SHOW", cal.BLOCK)
        self.assertIn("_SF_ABIC_CANCEL]\ngcode:\n  STOCK_FIRST_INPUT_CANCEL", cal.BLOCK)

    def test_calibration_cancel_revokes_confirmation(self):
        feature = cal.KlipperFeature.__new__(cal.KlipperFeature)
        feature.registered = mock.Mock()
        feature.calibration = mock.Mock()
        command = mock.Mock()
        command.error.side_effect = ValueError
        feature.prepare(command)
        token = feature.nonce
        feature.cancel(command)
        self.assertEqual((feature.nonce, feature.deadline), ("", 0))
        command.respond_info.assert_called_once_with("action:prompt_end")
        command.get.return_value = token
        with self.assertRaises(ValueError):
            feature.calibrate(command)
        feature.calibration.run.assert_not_called()

    def test_legacy_registration_receipt_remains_recoverable(self):
        before = "[printer]\nkinematics: corexy\n"
        after = cal._register_block(before, cal.LEGACY_BLOCK)
        record = {"schema": 1, "id": "a" * 32, "state": "installed",
                  "source_sha256": "b" * 64, "original_sha256": cal.digest(before.encode()),
                  "original_times_ns": [0, 0], "metadata": {},
                  "before": base64.b64encode(before.encode()).decode(),
                  "after": base64.b64encode(after.encode()).decode()}
        with mock.patch.object(cal, "read_file", return_value=(json.dumps(record).encode(), None)):
            self.assertEqual(cal.Registration()._load()[2], after.encode())
        with mock.patch.object(cal, "BLOCK", cal.CURRENT_BLOCK), mock.patch.object(cal, "Registration") as factory:
            factory.return_value.inspect.return_value = {"state": "installed", "block": cal.LEGACY_BLOCK}
            with mock.patch.dict(cal.sys.modules, {"stock_first_direct_loader": types.SimpleNamespace(APP="/selected")}):
                self.assertEqual(cal.inspect_registered("/selected", {"features": {}})["block"], cal.LEGACY_BLOCK)
        self.assertEqual(cal.unregister_block(cal._register_block(before, cal.CURRENT_BLOCK)), before)

    def test_native_macro_discovery_rejects_collisions_and_unknown(self):
        with mock.patch.object(cal, "_klippy_read", side_effect=[{"HELP": "help"}, {"objects": ["gcode_macro Existing"]}]):
            cal.check_native_macro_names("resonance-graphs")
        for help_entries, objects in (({"RESONANCE_GRAPHS": "native"}, []),
                                      ({"HELP": "help"}, ["gcode_macro resonance_graphs"]),
                                      ({}, [])):
            with mock.patch.object(cal, "_klippy_read", side_effect=[help_entries, {"objects": objects}]):
                with self.assertRaises(ValueError):
                    cal.check_native_macro_names("resonance-graphs")


if __name__ == "__main__":
    unittest.main()
