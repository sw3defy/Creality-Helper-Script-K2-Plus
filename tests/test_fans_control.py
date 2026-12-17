import math
import unittest

from features.fans.control import (
    FanContext, FanPlanError, capture, plan_restore, plan_set,
)


def native_status():
    return {
        "gcode_macro PRINTER_PARAM": {"fans": 3, "fan0_min": 25, "fan2_min": 100},
        "gcode_macro Qmode": {"flag": 0},
        "output_pin fan0": {"value": 0.5},
        "output_pin fan2": {"value": 0.8},
    }


class FanControlTests(unittest.TestCase):
    def setUp(self):
        self.context = FanContext("F008", "1.1.8.0", "a" * 64)

    def test_native_commands_are_bounded(self):
        state = capture(native_status(), self.context)
        self.assertEqual(plan_set(state, 0, 0), "M107 P0")
        self.assertEqual(plan_set(state, 2, 255), "M106 P2 S255")
        for channel, speed in ((1, 50), (-1, 10), (2, 256), (0, -1),
                               (True, 1), (0, "1\nG28"), (0, 1.5)):
            with self.subTest(channel=channel, speed=speed):
                with self.assertRaises(FanPlanError):
                    plan_set(state, channel, speed)

    def test_restore_uses_native_minimums(self):
        saved = capture(native_status(), self.context)
        status = native_status()
        status["output_pin fan0"]["value"] = 0
        status["output_pin fan2"]["value"] = 0
        commands = plan_restore(saved, capture(status, self.context))
        self.assertEqual(len(commands), 2)
        for command, channel, minimum, value in zip(commands, (0, 2), saved.minimums, saved.values):
            prefix = "M106 P%d S" % channel
            self.assertTrue(command.startswith(prefix))
            speed = float(command[len(prefix):])
            self.assertAlmostEqual((minimum + (255 - minimum) * speed / 255) / 255,
                                   value, places=8)

    def test_restore_skips_unchanged_and_turns_off_explicitly(self):
        status = native_status()
        status["output_pin fan0"]["value"] = 0
        saved = capture(status, self.context)
        self.assertEqual(plan_restore(saved, saved), ())
        self.assertEqual(plan_restore(saved, capture(native_status(), self.context)), ("M107 P0",))

    def test_qmode_and_incomplete_or_invalid_values_are_rejected(self):
        status = native_status()
        status["gcode_macro Qmode"]["flag"] = 1
        with self.assertRaises(FanPlanError):
            capture(status, self.context)
        for value in (None, True, float("nan"), float("inf"), -1, 2, "0.5", 10 ** 1000):
            status = native_status()
            status["output_pin fan0"]["value"] = value
            with self.subTest(value=str(value)[:20]):
                with self.assertRaises(FanPlanError):
                    capture(status, self.context)
        with self.assertRaises(FanPlanError):
            capture({}, self.context)

    def test_restore_rejects_changed_identity_parameters_and_unrepresentable_values(self):
        saved = capture(native_status(), self.context)
        other = FanContext("F008", "1.1.8.0", "b" * 64)
        with self.assertRaises(FanPlanError):
            plan_restore(saved, capture(native_status(), other))
        status = native_status()
        status["gcode_macro PRINTER_PARAM"]["fan0_min"] = 30
        with self.assertRaises(FanPlanError):
            plan_restore(saved, capture(status, self.context))
        status = native_status()
        status["output_pin fan0"]["value"] = 0.01
        with self.assertRaises(FanPlanError):
            plan_restore(capture(status, self.context), saved)

    def test_unsupported_identity_and_minimum_are_rejected(self):
        for model, firmware, digest in (("F012", "1.1.8.0", "a" * 64),
                                        ("F008", "unknown", "a" * 64),
                                        ("F008", "1.1.8.0", "bad")):
            with self.assertRaises(FanPlanError):
                FanContext(model, firmware, digest)
        status = native_status()
        status["gcode_macro PRINTER_PARAM"]["fan2_min"] = 255
        with self.assertRaises(FanPlanError):
            capture(status, self.context)


if __name__ == "__main__":
    unittest.main()
