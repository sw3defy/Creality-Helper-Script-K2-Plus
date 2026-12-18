import asyncio
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


tl = load("timelapse_test", "features/timelapse/component.py")
life = load("timelapse_lifecycle_test", "features/timelapse/lifecycle.py")
timing = load("acceptance_timing_test", "tools/acceptance_timing.py")
JPEG = b"\xff\xd8synthetic frame\xff\xd9"


class FakeKlippy:
    def __init__(self):
        self.state = "standby"
        self.queries = []

    async def query_objects(self, objects):
        self.queries.append(objects)
        return {"print_stats": {"state": self.state, "filename": "test.gcode"}}


class FakeServer:
    error = staticmethod(lambda message, code: RuntimeError(message, code))

    def __init__(self):
        self.klippy = FakeKlippy()
        self.endpoints = {}
        self.events = []
        self.directories = []

    def lookup_component(self, name):
        if name == "klippy_apis":
            return self.klippy
        if name == "file_manager":
            return self
        raise AssertionError(name)

    def register_directory(self, *args, **kwargs):
        self.directories.append((args, kwargs))

    def register_notification(self, name):
        self.notification = name

    def register_endpoint(self, path, methods, callback):
        self.endpoints[path] = (methods, callback)

    def send_event(self, name, event):
        self.events.append((name, event))


class FakeConfig:
    def __init__(self, server):
        self.server = server

    def get_server(self):
        return self.server


class FakeRequest:
    def __init__(self, values):
        self.values = values

    def get_action(self):
        return "POST"

    def get_args(self):
        return self.values

    def get_boolean(self, key):
        return self.values[key]

    def get_int(self, key):
        return self.values[key]


class TimelapseTests(unittest.TestCase):
    def test_state_only_arms_after_observed_idle_and_handles_pause(self):
        s = tl.CaptureState()
        self.assertEqual(s.observe("printing", "a", True, 0, 30), [])
        s.observe("standby", "", True, 1, 30)
        first = s.observe("printing", "a", True, 2, 30)
        self.assertEqual(first[0][0], "frame")
        s.captured()
        self.assertEqual(s.observe("paused", "a", True, 40, 30), [])
        self.assertEqual(s.observe("printing", "a", True, 41, 30)[0][0], "frame")
        self.assertEqual(s.observe("complete", "a", True, 42, 30), [("complete", first[0][1])])

    def test_unknown_cancel_disable_and_filename_change_do_not_render(self):
        for state in ("unknown", "cancelled", "error"):
            s = tl.CaptureState()
            s.observe("standby", "", True, 0, 30)
            s.observe("printing", "a", True, 1, 30)
            self.assertEqual(s.observe(state, "a", True, 2, 30), [])
        s = tl.CaptureState()
        s.observe("standby", "", True, 0, 30)
        s.observe("printing", "a", True, 1, 30)
        self.assertEqual(s.observe("printing", "b", True, 2, 30), [])
        self.assertEqual(s.observe("printing", "b", False, 3, 30), [])

    def test_settings_and_native_endpoints_are_restricted(self):
        with tempfile.TemporaryDirectory() as root:
            server = FakeServer()
            feature = tl.Timelapse(FakeConfig(server), root)
            self.assertEqual(set(server.endpoints), {
                "/machine/timelapse/settings", "/machine/timelapse/lastframeinfo",
                "/machine/timelapse/render", "/machine/timelapse/saveframes"})
            self.assertFalse(server.directories[0][1]["full_access"])
            response = asyncio.run(feature.web_settings(
                FakeRequest({"enabled": True, "hyperlapse_cycle": 20})))
            self.assertTrue({"mode", "modeOptions", "parkhead", "camera", "snapshoturl"}
                            .issubset(response["blockedsettings"]))
            restored = tl.Timelapse(FakeConfig(FakeServer()), root)
            self.assertTrue(restored.settings["enabled"])
            self.assertEqual(restored.settings["hyperlapse_cycle"], 20)
            for values in ({"snapshoturl": "http://example.invalid"}, {"parkhead": True},
                           {"mode": "layermacro"}, {"hyperlapse_cycle": 0}):
                with self.assertRaises(RuntimeError):
                    asyncio.run(feature.web_settings(FakeRequest(values)))
            self.assertTrue(all(set(q) == {"print_stats"} for q in server.klippy.queries))

    def test_capture_save_and_reject_active_export(self):
        with tempfile.TemporaryDirectory() as root, patch.object(tl, "fetch_snapshot", return_value=JPEG):
            server = FakeServer()
            feature = tl.Timelapse(FakeConfig(server), root)
            session = "a" * 32
            self.assertEqual(feature._capture(session, 1), "frame000001.jpg")
            with self.assertRaises(FileExistsError):
                feature._capture(session, 1)
            feature.last_session = session
            feature.last = {"framecount": 1, "lastframefile": "frame000001.jpg"}
            server.klippy.state = "printing"
            with self.assertRaises(RuntimeError):
                asyncio.run(feature.web_save(None))
            server.klippy.state = "complete"
            result = asyncio.run(feature.web_save(None))
            self.assertEqual(result["status"], "finished")
            self.assertTrue((Path(root) / "videos" / (session + "_frames.zip")).is_file())
            with self.assertRaises(ValueError):
                feature._capture("../escape", 1)

    def test_jpeg_and_settings_reject_untrusted_paths(self):
        with self.assertRaises(ValueError):
            tl.settings_update(tl.DEFAULTS, {"extraoutputparams": "-x"})
        with self.assertRaises(ValueError):
            tl.settings_update(tl.DEFAULTS, {"output_framerate": True})
        with tempfile.TemporaryDirectory() as root:
            target = Path(root) / "target"
            target.mkdir(mode=0o700)
            (Path(root) / "link").symlink_to(target, target_is_directory=True)
            with self.assertRaises(ValueError):
                tl._directory(str(Path(root) / "link" / "data"))

    def test_render_uses_fixed_arguments_and_preserves_frames(self):
        with tempfile.TemporaryDirectory() as root:
            server = FakeServer()
            feature = tl.Timelapse(FakeConfig(server), root)
            session = "b" * 32
            binary = Path(root) / "ffmpeg-fixture"
            binary.write_bytes(b"fixture")
            binary.chmod(0o700)
            with patch.object(tl, "fetch_snapshot", return_value=JPEG):
                feature._capture(session, 1)
            feature.last_session = session
            feature.last = {"framecount": 1, "lastframefile": session + "/frame000001.jpg"}
            server.klippy.state = "complete"
            calls = []

            class Process:
                async def wait(self):
                    return 0

            async def spawn(*args, **kwargs):
                calls.append(args)
                Path(args[-1]).write_bytes(bytes((0, 0, 0, 24)) + b"ftyp" + b"synthetic output")
                return Process()

            with patch.object(tl, "FFMPEG", str(binary)), patch.object(
                    tl.asyncio, "create_subprocess_exec", side_effect=spawn):
                result = asyncio.run(feature.web_render(None))
            self.assertEqual(result["status"], "success")
            self.assertEqual(calls[0][0], str(binary))
            self.assertIn("-nostdin", calls[0])
            self.assertIn("-n", calls[0])
            self.assertTrue((Path(root) / "frames" / session / "frame000001.jpg").exists())
            self.assertTrue((Path(root) / "videos" / (session + ".mp4")).exists())
            self.assertTrue(all(set(q) == {"print_stats"} for q in server.klippy.queries))


class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        for name in ("config", "native", "source", "private"):
            (self.root / name).mkdir(mode=0o700)
        self.config = self.root / "config" / "moonraker.conf"
        self.module = self.root / "native" / "timelapse.py"
        self.source = self.root / "source" / "component.py"
        self.journal = self.root / "private" / "receipt.json"
        self.config.write_bytes(b"[server]\nport: 7125\n")
        self.source.write_bytes(b"# component fixture\n")
        self.original = self.config.read_bytes()
        self.tx = life.FileTransaction(*(str(p) for p in
            (self.config, self.module, self.source, self.journal)))

    def install(self):
        self.tx.install(life.digest(self.original), life.digest(self.source.read_bytes()),
                        native_section_absent=True, bytecode_disabled=True, recovery_ready=True)
        self.tx.commit(native_verified=True)

    def test_install_remove_preserves_bytes_and_metadata(self):
        before = self.config.stat()
        self.install()
        self.assertEqual(self.tx.recover(), "installed")
        self.assertTrue(self.module.is_symlink())
        self.tx.remove()
        self.assertTrue(self.journal.exists())
        with self.assertRaises(ValueError):
            self.tx.finish_restore(native_verified=False)
        self.tx.finish_restore(native_verified=True)
        self.assertEqual(self.config.read_bytes(), self.original)
        self.assertEqual(self.config.stat().st_mode, before.st_mode)
        self.assertEqual(self.config.stat().st_mtime_ns, before.st_mtime_ns)
        self.assertFalse(os.path.lexists(self.module))
        self.assertFalse(self.journal.exists())

    def test_interrupted_install_and_removal_are_restartable(self):
        self.install()
        receipt, original = self.tx._load()
        receipt["state"] = "removing"
        self.tx._save(receipt)
        # Simulate interruption after the configuration was restored.
        self.config.write_bytes(original)
        self.assertEqual(self.tx.recover(), "native verification required")
        self.assertEqual(self.tx.recover(), "native verification required")
        self.tx.finish_restore(native_verified=True)
        self.assertEqual(self.tx.recover(), "no transaction")
        self.install()
        receipt, _ = self.tx._load()
        receipt["state"] = "prepared"
        self.tx._save(receipt)
        self.config.write_bytes(original)
        self.assertEqual(self.tx.recover(), "native verification required")
        self.tx.finish_restore(native_verified=True)
        self.assertFalse(os.path.lexists(self.module))

    def test_staged_install_requires_native_verification_or_rolls_back(self):
        self.tx.install(life.digest(self.original), life.digest(self.source.read_bytes()),
                        native_section_absent=True, bytecode_disabled=True, recovery_ready=True)
        with self.assertRaises(ValueError):
            self.tx.commit(native_verified=False)
        self.assertEqual(self.tx.recover(), "native verification required")
        self.assertEqual(self.config.read_bytes(), self.original)
        self.assertFalse(os.path.lexists(self.module))
        self.tx.finish_restore(native_verified=True)

    def test_foreign_changes_are_preserved(self):
        self.install()
        self.config.write_bytes(b"foreign change")
        with self.assertRaises(ValueError):
            self.tx.remove()
        self.assertEqual(self.config.read_bytes(), b"foreign change")
        self.assertTrue(self.journal.exists())

    def test_unverified_preconditions_and_collisions_fail_closed(self):
        with self.assertRaises(ValueError):
            self.tx.install(life.digest(self.original), life.digest(self.source.read_bytes()),
                            native_section_absent=True, bytecode_disabled=False, recovery_ready=True)
        self.module.write_bytes(b"native")
        with self.assertRaises(ValueError):
            self.install()
        self.assertEqual(self.module.read_bytes(), b"native")
        self.assertEqual(self.config.read_bytes(), self.original)

    def test_changed_source_blocks_removal(self):
        self.install()
        self.source.write_bytes(b"unexpected")
        with self.assertRaises(ValueError):
            self.tx.remove()
        self.assertTrue(self.module.is_symlink())

    def controller(self, verification):
        events = []
        def authorize(operation):
            events.append(operation)
            return True
        def preflight():
            return dict(native_section_absent=True, bytecode_disabled=True, recovery_ready=True)
        def reload():
            events.append("reload")
        def verify(expected):
            events.append(("verify", expected))
            return verification(expected)
        return life.LifecycleController(self.tx, authorize, preflight, reload, verify), events

    def test_controller_commits_and_removes_only_after_native_verification(self):
        controller, events = self.controller(lambda expected: True)
        controller.install(life.digest(self.original), life.digest(self.source.read_bytes()))
        self.assertEqual(self.tx.recover(), "installed")
        controller.remove()
        self.assertEqual(self.config.read_bytes(), self.original)
        self.assertFalse(self.journal.exists())
        self.assertEqual(events, ["install", "install-reload", "reload", ("verify", True),
                                  "remove", "remove-reload", "reload", ("verify", False)])

    def test_failed_native_activation_rolls_back_and_retains_unverified_recovery(self):
        controller, _ = self.controller(lambda expected: False)
        with self.assertRaises(ValueError):
            controller.install(life.digest(self.original), life.digest(self.source.read_bytes()))
        self.assertEqual(self.config.read_bytes(), self.original)
        self.assertFalse(os.path.lexists(self.module))
        self.assertTrue(self.journal.exists())
        controller, _ = self.controller(lambda expected: True)
        self.assertEqual(controller.recover(), "native verification required")
        self.assertFalse(self.journal.exists())

    def test_controller_denies_mutation_without_authorization(self):
        controller, _ = self.controller(lambda expected: True)
        controller.authorize = lambda operation: False
        with self.assertRaises(ValueError):
            controller.install(life.digest(self.original), life.digest(self.source.read_bytes()))
        self.assertEqual(self.config.read_bytes(), self.original)
        self.assertFalse(self.journal.exists())


class TimingTests(unittest.TestCase):
    def test_success_after_confirmation_and_ansi_split_prompt(self):
        now = [10.0]
        t = timing.MenuTiming(2.0, 1.5, clock=lambda: now[0])
        self.assertFalse(t.observe(b"Select an option: "))
        t.confirm_sent()
        self.assertFalse(t.observe(b"\n\x1b[32mUPDATE SUCCESSFUL\x1b[0m\nSelect an "))
        now[0] = 15.0
        self.assertTrue(t.observe(b"option: "))
        self.assertFalse(t.observe(b"more"))
        result = t.report(0)
        self.assertTrue(result["success"])
        self.assertEqual(result["preparation_to_ready_seconds"], 13.0)
        self.assertEqual(result["launch_to_ready_seconds"], 5.0)
        self.assertEqual(result["external_transfer_seconds"], 1.5)

    def test_failure_retains_elapsed_without_inventing_ready(self):
        t = timing.MenuTiming(1, 2, clock=lambda: 5)
        t.confirm_sent()
        self.assertFalse(t.observe(b"UPDATE FAILED\nSelect an option: "))
        result = t.report(1)
        self.assertFalse(result["success"])
        self.assertIsNone(result["preparation_to_ready_seconds"])
        self.assertEqual(result["elapsed_seconds"], 4)


if __name__ == "__main__":
    unittest.main()
