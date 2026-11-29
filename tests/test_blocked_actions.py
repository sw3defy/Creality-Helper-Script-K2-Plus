"""Behavioral refusal tests for feature entrypoints with disposable helpers."""
import ast
import os
import subprocess
import tempfile
import unittest
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
FEATURES = (
    ("camera", ("remove",)),
    ("backup", ("backup", "restore")),
    *((name, ("install", "remove")) for name in (
        "fans", "useful_macros", "z_offset", "m600", "kamp", "shapers",
        "timelapse", "helixscreen", "entware", "octoeverywhere", "mobileraker", "git_backup",
    )),
)


class BlockedActions(unittest.TestCase):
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
