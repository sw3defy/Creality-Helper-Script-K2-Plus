#!/usr/bin/env python3
"""Option 1 integration tests on disposable Linux files with mocked services."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import moonraker_activation as activation
import moonraker_install as install
import moonraker_lifecycle as lifecycle
import moonraker_remove_entry as removal
from moonraker_journal import prepare_backup
from moonraker_ownership import load
from moonraker_service_guard import firmware_guard


class Interrupted(BaseException):
    pass


class Lifecycle(unittest.TestCase):
    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        self.base = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        self.root = self.base / "backups"
        self.root.mkdir()
        self.registry = self.base / ".installed"
        self.config = self.base / "moonraker.conf"
        self.module = self.base / "preprocess_cancellation.py"
        self.service = self.base / "moonraker"
        self.original = b"[file_manager]\nenable_object_processing: False\n"
        self.config.write_bytes(self.original)
        self.module.write_bytes(b"original")
        self.config.chmod(0o640)
        self.module.chmod(0o644)
        self.service.write_bytes(b"canonical service")
        self.protected_files = {}
        for name in ("go2rtc.yaml", "nginx.conf", "camera_watchdog.py", "box.cfg",
                     "gcode_macro.cfg", "printer.cfg", "user-moonraker.conf", "S56moonraker"):
            path = self.base / name
            data = ("protected fixture for " + name).encode()
            path.write_bytes(data)
            self.protected_files[path] = data
        self.protected = self.base / "go2rtc.yaml"
        self.components = []
        self.settings = {}
        self.processing = False
        self.restarts = []
        self.fail = []
        self.verified = stack.enter_context(patch.object(install, "functional_verify"))
        for module in (install, removal):
            stack.enter_context(patch.multiple(
                module, ROOT=self.root, REGISTRY=self.registry, CONFIG=self.config,
                MODULE=self.module, SERVICE=self.service, api=self.api, guard=lambda: None,
                firmware_guard=lambda: None, recover_service=self.restart,
            ))
        stack.enter_context(patch.object(install, "prepare_module",
                                         lambda data: {b"original": b"corrected", b"corrected": b"corrected"}[data]))

    def tearDown(self):
        for path, data in self.protected_files.items():
            self.assertEqual(path.read_bytes(), data)
        self.assertEqual(self.service.read_bytes(), b"canonical service")

    def api(self, route):
        return {
            "/server/info": {"warnings": [], "components": self.components},
            "/server/config": {"config": {"file_manager": {"enable_object_processing": self.processing}}},
            "/printer/gcode/help": dict.fromkeys(("EXCLUDE_OBJECT_DEFINE", "EXCLUDE_OBJECT_START", "EXCLUDE_OBJECT_END")),
            "/printer/objects/query?configfile": {"status": {"configfile": {"settings": self.settings}}},
        }[route]

    def restart(self, state, service):
        self.assertEqual(service, self.service.read_bytes())
        self.restarts.append(state)
        if self.fail:
            failure = self.fail.pop(0)
            if failure is not None:
                raise failure
        self.processing = state

    def installed(self):
        return lifecycle.MARKER in lifecycle.registry_bytes(self.registry).splitlines()

    def originals(self):
        self.assertEqual(self.config.read_bytes(), self.original)
        self.assertEqual(self.module.read_bytes(), b"original")

    def test_fresh(self):
        before = [(p.stat().st_mode, p.stat().st_uid, p.stat().st_gid) for p in (self.config, self.module)]
        self.verified.side_effect = lambda: self.assertFalse(self.installed())
        install.install()
        self.assertTrue(self.installed())
        self.assertEqual(load(self.root)[0]["kind"], "owned")
        self.assertEqual(before, [(p.stat().st_mode, p.stat().st_uid, p.stat().st_gid) for p in (self.config, self.module)])

    def test_adopt_and_remove(self):
        self.config.write_bytes(install.prepare_config(self.original))
        self.module.write_bytes(b"corrected")
        self.processing = True
        install.install()
        self.assertTrue(self.installed())
        self.assertEqual(load(self.root)[0], {"kind": "adopted"})
        removal.remove()
        self.assertFalse(self.installed())
        self.assertEqual(self.module.read_bytes(), b"corrected")
        install.install()
        self.assertTrue(self.installed())
        self.assertEqual(self.restarts, [])

    def test_repeated_install_and_registry_preservation(self):
        self.registry.write_bytes(b"fluidd\r\n")
        install.install()
        install.install()
        self.assertEqual(self.registry.read_bytes(), b"fluidd\r\nmoonraker_extensions\n")
        self.assertEqual(self.restarts, [True])
        removal.remove()
        self.assertEqual(self.registry.read_bytes(), b"fluidd\r\n")

    def test_owned_removal_repeated_and_reinstall(self):
        for _ in range(2):
            install.install()
            _, journal = load(self.root)
            backup = (journal / "0.original").read_bytes()
            removal.remove()
            removal.remove()
            self.originals()
            self.assertFalse(self.installed())
            self.assertEqual(self.config.stat().st_mode & 0o777, 0o640)
            self.assertEqual((journal / "0.original").read_bytes(), backup)
            self.assertTrue((journal / "RETIRED-ownership.json").is_file())
        self.assertEqual(self.restarts, [True, False, True, False])

    def test_pending_install(self):
        self.fail = [Interrupted()]
        with self.assertRaises(Interrupted):
            install.install()
        self.assertFalse(self.installed())
        install.install()
        self.assertTrue(self.installed())
        self.assertEqual(self.restarts, [True, False, True])
        self.assertEqual(len(list(self.root.glob("*/ROLLED_BACK"))), 1)

    def test_pending_removal(self):
        install.install()
        self.fail = [Interrupted()]
        with self.assertRaises(Interrupted):
            removal.remove()
        self.assertTrue(self.installed())
        removal.remove()
        self.originals()
        self.assertFalse(self.installed())
        self.assertEqual(self.restarts, [True, False, True, False])

    def test_commit_before_registration(self):
        with patch.object(install, "register", side_effect=Interrupted()):
            with self.assertRaises(Interrupted):
                install.install()
        self.assertFalse(self.installed())
        install.install()
        self.assertTrue(self.installed())
        self.assertEqual(self.restarts, [True])

    def test_registration_before_marker(self):
        with patch.object(install, "set_installed", side_effect=Interrupted()):
            with self.assertRaises(Interrupted):
                install.install()
        self.assertFalse(self.installed())
        self.assertEqual(load(self.root)[0]["kind"], "owned")
        install.install()
        self.assertTrue(self.installed())
        self.assertEqual(self.restarts, [True])

    def test_removal_commit_before_registry_change(self):
        install.install()
        with patch.object(removal, "finish_removal", side_effect=Interrupted()):
            with self.assertRaises(Interrupted):
                removal.remove()
        self.assertTrue(self.installed())
        removal.remove()
        self.assertFalse(self.installed())
        self.assertEqual(self.restarts, [True, False])

    def test_removal_marker_before_retirement(self):
        install.install()
        with patch.object(lifecycle, "retire_owned", side_effect=Interrupted()):
            with self.assertRaises(Interrupted):
                removal.remove()
        self.assertFalse(self.installed())
        removal.remove()
        install.install()
        self.assertTrue(self.installed())

    def test_failed_initial_restart_rolls_back(self):
        self.fail = [RuntimeError("restart failed")]
        with self.assertRaisesRegex(RuntimeError, "restart failed"):
            install.install()
        self.originals()
        self.assertFalse(self.installed())
        self.assertEqual(self.restarts, [True, False])

    def test_failed_removal_restart_rolls_back(self):
        install.install()
        self.fail = [RuntimeError("restart failed")]
        with self.assertRaisesRegex(RuntimeError, "restart failed"):
            removal.remove()
        self.assertTrue(self.installed())
        self.assertEqual(self.module.read_bytes(), b"corrected")
        self.assertEqual(self.restarts, [True, False, True])

    def test_failed_functional_verification_rolls_back(self):
        self.verified.side_effect = RuntimeError("metadata failed")
        with self.assertRaisesRegex(RuntimeError, "metadata failed"):
            install.install()
        self.originals()
        self.assertFalse(self.installed())

    def test_failed_preflight_does_not_restart(self):
        with patch.object(install, "guard", side_effect=[None, None, RuntimeError("Printer is busy")]):
            with self.assertRaisesRegex(RuntimeError, "Printer is busy"):
                install.install()
        self.originals()
        self.assertFalse(self.installed())
        self.assertEqual(self.restarts, [])

    def test_failed_rollback_restart_retains_recoverable_journal(self):
        self.fail = [RuntimeError("restart failed"), RuntimeError("rollback restart failed")]
        with self.assertRaisesRegex(RuntimeError, "rollback restart failed"):
            install.install()
        self.originals()
        self.assertFalse(self.installed())
        self.assertEqual(len(list(self.root.glob("*/PENDING"))), 1)
        install.install()
        self.assertTrue(self.installed())

    def test_tampered_original(self):
        install.install()
        (load(self.root)[1] / "0.original").write_bytes(b"tampered")
        with self.assertRaisesRegex(RuntimeError, "fingerprint"):
            removal.remove()
        self.assertTrue(self.installed())

    def test_tampered_retirement(self):
        install.install()
        journal = load(self.root)[1]
        removal.remove()
        link = journal / "retirement.json"
        record = json.loads(link.read_text())
        record["manifest"] = "bad"
        link.write_text(json.dumps(record))
        with self.assertRaisesRegex(RuntimeError, "manifest changed"):
            install.install()
        self.originals()

    def test_unknown_pending_and_committed(self):
        for state in ("PENDING", "COMMITTED"):
            with self.subTest(state=state):
                journal = self.root / "moonraker-unknown"
                journal.mkdir()
                marker = journal / state
                marker.touch()
                for operation in (install.install, removal.remove):
                    with self.assertRaisesRegex(RuntimeError, "Unrecognized"):
                        operation()
                marker.unlink()
                journal.rmdir()
        self.originals()

    def test_unauthorized_pending_path(self):
        journal = prepare_backup(self.root, [(self.protected, b"changed")],
                                 lifecycle.intent_for("install", False, self.service.read_bytes()))
        with self.assertRaisesRegex(RuntimeError, "paths or manifest"):
            install.install()
        self.assertTrue((journal / "PENDING").is_file())

    def test_user_modified_file(self):
        install.install()
        self.config.write_bytes(self.config.read_bytes() + b"# user change\n")
        with self.assertRaisesRegex(RuntimeError, "Installed file changed"):
            removal.remove()
        self.assertTrue(self.installed())
        self.assertTrue(self.config.read_bytes().endswith(b"# user change\n"))

    def test_dependency_markers_and_runtime(self):
        install.install()
        before = self.registry.read_bytes()
        for name in (b"kamp", b"moonraker_timelapse"):
            self.registry.write_bytes(before + name + b"\n")
            with self.assertRaisesRegex(RuntimeError, "Remove"):
                removal.remove()
        self.registry.write_bytes(before)
        self.components.append("timelapse")
        with self.assertRaisesRegex(RuntimeError, "active Moonraker Timelapse"):
            removal.remove()
        self.components.clear()
        self.settings["gcode_macro SMART_PARK"] = {}
        with self.assertRaisesRegex(RuntimeError, "active KAMP"):
            removal.remove()
        self.assertTrue(self.installed())

    def test_lock_contention(self):
        with lifecycle.locked(self.root):
            for operation in (install.install, removal.remove):
                with self.assertRaisesRegex(RuntimeError, "Another Moonraker operation"):
                    operation()
        self.originals()

    def test_unknown_firmware(self):
        with patch("moonraker_service_guard.subprocess.check_output",
                   side_effect=["CR0CN240110C10\n", "0.0.0.0\n"]):
            with self.assertRaisesRegex(RuntimeError, "firmware version"):
                firmware_guard()

    def test_ambiguous_marker_refused(self):
        self.registry.write_bytes(b"moonraker_extensions\n")
        for operation in (install.install, removal.remove):
            with self.assertRaisesRegex(RuntimeError, "no matching ownership"):
                operation()
        self.originals()

    def test_interrupted_partial_write_with_independent_edit(self):
        actual = activation.atomic_replace
        def interrupt(path, data):
            actual(path, data)
            raise Interrupted()
        with patch.object(activation, "atomic_replace", side_effect=interrupt):
            with self.assertRaises(Interrupted):
                install.install()
        self.config.write_bytes(b"independent edit")
        with self.assertRaisesRegex(RuntimeError, "Independent modification"):
            install.install()
        self.assertEqual(self.config.read_bytes(), b"independent edit")
        self.assertFalse(self.installed())


if __name__ == "__main__":
    unittest.main(verbosity=2)
