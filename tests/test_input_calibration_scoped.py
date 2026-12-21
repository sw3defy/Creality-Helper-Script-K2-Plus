"""Focused Linux fixtures for scoped calibration persistence. No printer access."""
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest

SPEC = importlib.util.spec_from_file_location(
    "input_calibration", Path(__file__).resolve().parents[1] / "scripts/stock-first-input-calibration.py")
cal = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(cal)

RESULT = {"shaper_type_x": "mzv", "shaper_freq_x": 42.1,
          "shaper_type_y": "ei", "shaper_freq_y": 51.2}
PREVIOUS = {"shaper_type_x": "zv", "shaper_freq_x": 30.,
            "shaper_type_y": "mzv", "shaper_freq_y": 33.}
CONFIG = ("[respond]\n[input_shaper]\nshaper_type_x: zv\n"
          "shaper_freq_x: 30\nshaper_type_y: mzv\nshaper_freq_y: 33\n"
          "damping_ratio_x: 0.1\n[other]\nvalue: retained\n" +
          cal.HEADER + "#*# [bed_mesh example]\n#*# version = 1\n")


@unittest.skipUnless(os.name == "posix" and os.geteuid() == 0, "root-owned Linux fixture required")
class ScopedCalibrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.config = self.root / "printer.cfg"
        self.config.write_text(CONFIG)
        self.state = self.root / "state"
        self.store = cal.Store(str(self.config), str(self.state))

    def tearDown(self):
        self.tmp.cleanup()

    def test_scoped_save_and_history(self):
        before = self.config.read_bytes()
        ident = self.store.begin(RESULT, cal.digest(before), PREVIOUS)
        self.store.commit()
        after = self.config.read_text()
        self.assertIn("damping_ratio_x: 0.1", after)
        self.assertIn("[other]\nvalue: retained", after)
        self.assertIn("#*# [bed_mesh example]\n#*# version = 1", after)
        self.assertEqual(cal._saved_values(after)["shaper_freq_y"], "51.2")
        self.assertTrue((self.state / "history" / (ident + ".json")).is_file())
        self.assertFalse(Path(self.store.journal).exists())

    def test_scoped_save_is_readable_by_stock_checker(self):
        spec = importlib.util.spec_from_file_location(
            "stock_checker", Path(__file__).resolve().parents[1] /
            "scripts/integrity/stock-integrity-check.py")
        checker = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(checker)
        clean = CONFIG.partition(cal.HEADER)[0] + cal.HEADER
        self.config.write_text(cal.rewrite(cal.register_block(clean), RESULT))
        main, saved = checker.parse_saved_config(str(self.config), cal.BLOCK)
        self.assertNotIn("[stock_first_input_calibration]", main)
        self.assertEqual(saved["input_shaper"]["shaper_type_x"], "mzv")
        self.assertEqual(float(saved["input_shaper"]["shaper_freq_y"]), 51.2)

    def test_disabled_restore_requires_matching_private_history(self):
        spec = importlib.util.spec_from_file_location(
            "stock_checker", Path(__file__).resolve().parents[1] /
            "scripts/integrity/stock-integrity-check.py")
        checker = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(checker)
        history = self.state / "history"
        history.mkdir(parents=True, mode=0o700)
        self.state.chmod(0o700)
        previous = dict(PREVIOUS, shaper_freq_x=0.0)
        ident = "a" * 32
        cal._write_private(str(history / (ident + ".json")), json.dumps({
            "schema": 1, "id": ident, "time": 1, "previous": previous, "values": RESULT
        }).encode())
        fields = {k: str(v) for k, v in previous.items()}
        self.assertTrue(checker.recorded_disabled_shapers(fields, str(self.state)))
        self.assertFalse(checker.recorded_disabled_shapers(
            dict(fields, shaper_freq_y="99"), str(self.state)))

    def test_incomplete_and_invalid_results_are_rejected(self):
        for result in ({k: v for k, v in RESULT.items() if k != "shaper_freq_y"},
                       dict(RESULT, shaper_freq_x=float("nan")),
                       dict(RESULT, shaper_type_y="unsupported")):
            with self.assertRaises(ValueError):
                self.store.begin(result, cal.digest(self.config.read_bytes()), PREVIOUS)
            self.assertEqual(self.config.read_text(), CONFIG)
            self.assertFalse(Path(self.store.journal).exists())

    def test_interrupted_save_rolls_back(self):
        before = self.config.read_bytes()
        self.store.begin(RESULT, cal.digest(before), PREVIOUS)
        self.assertNotEqual(self.config.read_bytes(), before)
        self.assertEqual(self.store.recover(), "rolled back")
        self.assertEqual(self.config.read_bytes(), before)
        self.assertFalse(Path(self.store.journal).exists())

    def test_conflicting_native_write_is_preserved(self):
        before = self.config.read_bytes()
        self.store.begin(RESULT, cal.digest(before), PREVIOUS)
        changed = self.config.read_bytes() + b"# external change\n"
        self.config.write_bytes(changed)
        with self.assertRaises(ValueError):
            self.store.recover()
        self.assertEqual(self.config.read_bytes(), changed)
        self.assertTrue(Path(self.store.journal).exists())

    def test_registration_and_removal_preserve_other_settings(self):
        (self.root / "extras").mkdir()
        registration = cal.Registration(str(self.config), str(self.state),
                                        str(self.root / "extras" / "calibration"))
        source = b"def load_config(config):\n    return None\n"
        plan = registration.plan(source)
        registration.install(source, plan)
        self.assertEqual(registration.inspect()["state"], "installed")
        changed = cal.rewrite(self.config.read_text(), RESULT)
        self.config.write_text(changed)
        registration.remove()
        self.assertEqual(self.config.read_text(), cal.rewrite(CONFIG, RESULT))
        self.assertFalse(os.path.lexists(registration.module))
        self.assertFalse(os.path.exists(registration.receipt))
        self.assertFalse(registration.reload_needed())

    def test_registration_conflict_is_not_overwritten(self):
        (self.root / "extras").mkdir()
        registration = cal.Registration(str(self.config), str(self.state),
                                        str(self.root / "extras" / "calibration"))
        plan = registration.plan(b"source")
        self.config.write_text(CONFIG + "# changed\n")
        with self.assertRaises(ValueError):
            registration.install(b"source", plan)
        self.assertTrue(self.config.read_text().endswith("# changed\n"))
        self.assertFalse(os.path.lexists(registration.module))

    def test_registration_removal_restores_unchanged_file_metadata(self):
        (self.root / "extras").mkdir()
        times = (1_700_000_000_000_000_000, 1_700_000_001_000_000_000)
        os.utime(self.config, ns=times)
        registration = cal.Registration(str(self.config), str(self.state),
                                        str(self.root / "extras" / "calibration"))
        source = b"def load_config(config):\n    return None\n"
        registration.install(source, registration.plan(source))
        registration.remove()
        self.assertEqual(self.config.read_text(), CONFIG)
        info = self.config.stat()
        self.assertEqual(info.st_mtime_ns, times[1])


if __name__ == "__main__":
    unittest.main()
