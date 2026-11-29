"""Behavioral refusal tests for feature entrypoints with disposable helpers."""
import ast
import os
import subprocess
import tempfile
import unittest
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
FEATURES = (
    ("mainsail", ("install", "update", "repair", "remove", "restore")),
    ("camera", ("remove",)),
    ("backup", ("backup", "restore")),
    *((name, ("install", "remove")) for name in (
        "fans", "useful_macros", "z_offset", "m600", "kamp", "shapers",
        "timelapse", "helixscreen", "entware", "octoeverywhere", "mobileraker", "git_backup",
    )),
)


class BlockedActions(unittest.TestCase):
    def test_menu_reports_failures_and_exits_on_eof(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "helper-script/scripts").mkdir(parents=True)
            (root / "printer_data/config").mkdir(parents=True)
            (root / "printer_data/config/printer.cfg").touch()
            system = root / "helper-script/scripts/system.sh"
            system.write_text("id() { echo 0; }; clear() { :; };\n")
            (system.parent / "mainsail.sh").write_bytes(
                (SCRIPTS / "mainsail.sh").read_bytes().replace(b"\r\n", b"\n"))
            menu = root / "helper.sh"
            original = (SCRIPTS.parent / "helper.sh").read_bytes().replace(b"\r\n", b"\n")
            menu.write_bytes(original.replace(b"/mnt/UDISK", os.fsencode(root)))
            for choices, expected in (("", ""),
                                      ("17\n0\n23\n\n29\n", "Log unavailable:")):
                with self.subTest(choices=choices):
                    result = subprocess.run(["/bin/sh", str(menu)], input=choices,
                                            capture_output=True, text=True, timeout=5)
                    self.assertEqual(result.returncode, 0)
                    if expected:
                        self.assertIn(expected, result.stderr)
                        self.assertIn("Safe Update Manager is not yet available", result.stderr)
                        self.assertEqual(result.stderr.count("Action stopped (exit 1)"), 2)
            result = subprocess.run(["/bin/sh", str(menu)], input="3\n\n17\n3\n\n0\n0\n",
                                    capture_output=True, text=True, timeout=5)
            self.assertEqual(result.returncode, 0)
            self.assertEqual(result.stderr.count("Mainsail option 3 is blocked"), 2)

    def test_production_python_parses_with_target_language_version(self):
        for path in SCRIPTS.glob("*.py"):
            with self.subTest(script=path.name):
                ast.parse(path.read_bytes(), filename=str(path), feature_version=(3, 9))

    def test_direct_service_controls_refuse(self):
        for name in ("klipper", "moonraker", "nginx", "camera"):
            result = subprocess.run(["/bin/sh", str(SCRIPTS / "system.sh"), "restart_" + name],
                                    env={"PATH": "/nonexistent"}, capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            self.assertIn("Manual service restart is blocked", result.stdout)

    def test_feature_entrypoints_refuse_without_registry_mutation(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            scripts = base / "scripts"
            scripts.mkdir()
            registry = base / ".installed"
            (scripts / "system.sh").write_text(
                "log_error() { printf '%s\n' \"$1\" >&2; }\n"
                "log_warn() { printf '%s\n' \"$1\" >&2; }\n"
                "log_info() { printf '%s\n' \"$1\"; }\n"
                "is_installed() { echo unexpected-registry-read >&2; exit 92; }\n"
                "mark_installed() { echo unexpected-registry-write >&2; exit 93; }\n"
                "mark_removed() { mark_installed; }\n"
            )
            for name, actions in FEATURES:
                fixture = scripts / (name + ".sh")
                data = (SCRIPTS / fixture.name).read_bytes().replace(b"\r\n", b"\n")
                fixture.write_bytes(data.replace(b"/mnt/UDISK/helper-script", os.fsencode(base)))
                for action in actions:
                    with self.subTest(feature=name, action=action):
                        registry.write_bytes(b"old-component\n")
                        result = subprocess.run(["/bin/sh", str(fixture), action], text=True,
                                                env={"PATH": "/nonexistent"}, capture_output=True, input="y\n")
                        self.assertEqual(result.returncode, 1, result.stderr)
                        self.assertNotIn("unexpected-registry", result.stderr)
                        self.assertEqual(registry.read_bytes(), b"old-component\n")
                        if name == "helixscreen" and action == "install":
                            self.assertIn("mandatory reboot", result.stderr)
                            self.assertIn("First boot may take longer", result.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
