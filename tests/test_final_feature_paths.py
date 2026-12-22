"""Focused synthetic checks for the newly added native restore and macro paths."""
import importlib.util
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


cal = load("test_final_calibration", "stock-first-input-calibration.py")
restore = load("test_final_restore", "stock-first-config-restore.py")
native = load("test_final_native", "stock-first-native-moonraker-restore.py")


class FinalFeaturePaths(unittest.TestCase):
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
                factory.return_value.inspect.return_value = {"state": "installed"}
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


if __name__ == "__main__":
    unittest.main()
