"""Offline lifecycle tests using only synthetic web assets and a local process."""

import hashlib
import importlib.util
import json
import os
import pathlib
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock


ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "stock_first_feature_service_test",
    ROOT / "scripts" / "stock-first-feature-service.py")
service = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(service)


class FluiddPackageBindingTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="stock-first-fluidd-package-")
        self.addCleanup(self.temporary.cleanup)
        self.app_root = pathlib.Path(self.temporary.name) / "stock-first-helper"
        self.payload = self.app_root / pathlib.Path(service.RECOVERY_SERVER_REL)
        self.payload.parent.mkdir(parents=True, mode=0o700)
        self.payload.write_bytes((ROOT / service.SERVER_REL).read_bytes())
        core_feature = {
            "version": "0.3.3-dev", "transaction_state": "committed",
            "owned_paths": [{"path": service.RECOVERY_SERVER_REL}],
        }
        self.registry = {"features": {"stock-first-core": core_feature}}
        self.recovery = mock.Mock()
        self.recovery.bootstrap = object()
        self.recovery.transact_static_feature.return_value = True

    def test_initial_install_uses_core_owned_recovery_server_source(self):
        lifecycle = service.FluiddLifecycle(str(self.app_root), self.recovery)
        with mock.patch.object(service, "_read_registry",
                               return_value=("registry", self.registry)), \
                mock.patch.object(service, "prepare_fluidd_files", return_value={}) as prepare, \
                mock.patch.object(service, "activate", return_value={"active": True}) as activate:
            result = lifecycle.install_and_activate(
                "official-fluidd.zip", confirm=lambda _message: True)
        self.assertEqual({"active": True}, result)
        self.assertEqual(service.RECOVERY_SERVER_REL,
                         os.path.relpath(prepare.call_args.kwargs["server_source"],
                                         self.app_root).replace(os.sep, "/"))
        self.assertFalse((self.app_root / pathlib.Path(service.SERVER_REL)).exists())
        activate.assert_called_once()

    def test_update_uses_core_owned_recovery_server_source(self):
        feature = {"version": service.FEATURE_VERSION,
                   "transaction_state": "disabled", "owned_paths": []}
        registry = {"features": dict(self.registry["features"], fluidd=feature)}
        lifecycle = service.FluiddLifecycle(str(self.app_root), self.recovery)
        with mock.patch.object(service, "_read_registry",
                               return_value=("registry", registry)), \
                mock.patch.object(service, "prepare_fluidd_files", return_value={}) as prepare:
            self.assertTrue(lifecycle.update(
                "official-fluidd.zip", confirm=lambda _message: True))
        self.assertEqual(service.RECOVERY_SERVER_REL,
                         os.path.relpath(prepare.call_args.kwargs["server_source"],
                                         self.app_root).replace(os.sep, "/"))


class FluiddProcessLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="stock-first-fluidd-")
        self.addCleanup(self.temporary.cleanup)
        self.root = pathlib.Path(self.temporary.name)
        self.app_root = self.root / "stock-first-helper"
        self.feature_root = self.app_root / "features" / "fluidd"
        self.web_root = self.feature_root / "www"
        self.web_root.mkdir(parents=True, mode=0o700)
        os.chmod(self.app_root, 0o700)
        os.chmod(self.app_root / "features", 0o700)
        os.chmod(self.feature_root, 0o700)
        self.server_path = self.feature_root / "server.py"
        shutil.copyfile(ROOT / "features" / "fluidd" / "server.py", self.server_path)
        os.chmod(self.server_path, 0o600)
        self.asset = b"<!doctype html><title>fixture</title>\n"
        (self.web_root / "index.html").write_bytes(self.asset)
        os.chmod(self.web_root / "index.html", 0o600)
        self.package_sha = service.EXPECTED_PACKAGE_SHA256
        manifest = {
            "schema": 1,
            "version": service.FEATURE_VERSION,
            "package_sha256": self.package_sha,
            "files": {"index.html": hashlib.sha256(self.asset).hexdigest()},
        }
        manifest_path = self.feature_root / "manifest.json"
        manifest_path.write_text(json.dumps(manifest), encoding="ascii")
        os.chmod(manifest_path, 0o600)
        self.diagnostics = self.root / "private-diagnostics"
        self.children = []
        self.real_popen = subprocess.Popen

    def _port(self):
        probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            probe.bind(("127.0.0.1", 0))
            return probe.getsockname()[1]
        finally:
            probe.close()

    def _launch(self, *args, **kwargs):
        child = self.real_popen(*args, **kwargs)
        self.children.append(child)
        return child

    def _start(self, port=None):
        return service.start_process(
            str(self.app_root), port=port or self._port(),
            diagnostics_root=str(self.diagnostics), popen=self._launch,
            timeout=5.0)

    def _reap_sleep(self, _delay):
        for child in self.children:
            child.poll()
        time.sleep(0.01)

    def _stop(self, runtime):
        return service.stop_exact(
            runtime, str(self.app_root), sleep_fn=self._reap_sleep, timeout=3.0)

    def tearDown(self):
        for child in self.children:
            if child.poll() is None:
                try:
                    child.terminate()
                    child.wait(timeout=2)
                except (OSError, subprocess.SubprocessError):
                    child.kill()
                    child.wait(timeout=2)

    def test_start_health_stop_and_restart(self):
        runtime = self._start()
        self.assertTrue(service.health(runtime, str(self.app_root)))
        self.assertTrue(self._stop(runtime))
        restarted = self._start(runtime["port"])
        self.assertTrue(service.health(restarted, str(self.app_root)))
        self.assertTrue(self._stop(restarted))

    def test_duplicate_start_is_refused_without_second_process(self):
        runtime = self._start()
        try:
            with self.assertRaisesRegex(service.FeatureError, "already running"):
                self._start(self._port())
            self.assertEqual(len(self.children), 1)
        finally:
            self._stop(runtime)

    def test_port_collision_is_refused(self):
        listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 0)
        listener.bind(("0.0.0.0", 0))
        listener.listen(1)
        self.addCleanup(listener.close)
        with self.assertRaisesRegex(service.FeatureError, "already in use"):
            self._start(listener.getsockname()[1])
        self.assertEqual(self.children, [])

    def test_pid_reuse_blocks_signal(self):
        runtime = self._start()
        signals = []
        wrong_identity = dict(runtime, start_ticks=runtime["start_ticks"] + 1)
        try:
            with self.assertRaisesRegex(service.FeatureError, "no longer matches"):
                service.stop_exact(
                    wrong_identity, str(self.app_root),
                    kill_fn=lambda *args: signals.append(args))
            self.assertEqual(signals, [])
        finally:
            self._stop(runtime)

    def test_unexpected_exit_fails_health(self):
        runtime = self._start()
        self.assertEqual(len(self.children), 1)
        self.children[0].terminate()
        self.children[0].wait(timeout=3)
        with self.assertRaises(service.FeatureError):
            service.health(runtime, str(self.app_root))

    def test_static_frontend_is_read_only_and_health_is_exact(self):
        runtime = self._start()
        self.addCleanup(self._stop, runtime)
        connection = service.http.client.HTTPConnection(
            "127.0.0.1", runtime["port"], timeout=2)
        self.addCleanup(connection.close)
        connection.request("GET", "/")
        response = connection.getresponse()
        self.assertEqual(response.status, 200)
        self.assertEqual(response.read(), self.asset)
        connection.request("POST", "/moonraker/printer/print/start")
        response = connection.getresponse()
        self.assertEqual(response.status, 405)
        self.assertTrue(service.probe_health(runtime["port"], self.package_sha))


class IndependentLifecycleRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="stock-first-recovery-")
        self.addCleanup(self.temporary.cleanup)
        self.root = pathlib.Path(self.temporary.name)
        self.app_root = self.root / "stock-first-helper"
        self.app_root.mkdir(mode=0o700)
        self.independent = self.root / "approved-recovery-v3"
        payload = self.independent / "scripts" / "stock-first-feature-payload"
        payload.mkdir(parents=True, mode=0o700)
        retained = payload / "fluidd-server.py"
        shutil.copyfile(ROOT / "features" / "fluidd" / "server.py", retained)
        os.chmod(retained, 0o600)
        self.retained_server_hash = service.sha256_file(str(retained))
        self.journal_path = self.root / service.LIFECYCLE_JOURNAL
        self.feature = {
            "version": service.FEATURE_VERSION,
            "transaction_state": "disabled",
            "owned_paths": [{"path": "features/fluidd/index.html",
                             "sha256": "a" * 64, "mode": 0o600,
                             "uid": 0, "gid": 0}],
        }
        self.registry = {"features": {"fluidd": dict(self.feature)}}
        self.stops = []

    def _run_recovery(self, *, phase, operation, runtime=None, live=True):
        if runtime is not None:
            self.registry["features"]["fluidd"] = dict(
                self.feature, transaction_state="active", runtime=runtime)
        fake_core = type("Core", (), {
            "REGISTRY_NAME": "ownership-registry.json",
            "APPROVED_DIR": "references/approved-v3",
            "secure_file": staticmethod(lambda _path: None),
            "load_json_unique": staticmethod(lambda path: json.loads(
                pathlib.Path(path).read_text(encoding="utf-8"))),
            "run_checker_file": staticmethod(lambda *_args, **_kwargs: 0),
            "_sync_directory": staticmethod(lambda _path: None),
        })

        def fake_stop(recorded, app_root, **kwargs):
            self.stops.append((recorded, app_root, kwargs))
            return True

        fake_service = type("Service", (), {
            "_load_runtime_runtime": staticmethod(lambda value: value),
            "_identity_is_live": staticmethod(lambda *_args, **_kwargs: live),
            "stop_exact": staticmethod(fake_stop),
            "_find_processes": staticmethod(lambda *_args, **_kwargs: []),
            "_runtime_from_record": staticmethod(lambda *_args, **_kwargs: None),
        })

        def fake_set_runtime(_core, _app_root, _path, registry, _feature_id,
                             enabled, runtime_value=None):
            feature = registry["features"]["fluidd"]
            feature["transaction_state"] = "active" if enabled else "disabled"
            if enabled:
                feature["runtime"] = runtime_value
            else:
                feature.pop("runtime", None)
            return registry

        event_args = []
        def fake_import(_path, name):
            if "bootstrap" in name:
                return fake_core
            if "service" in name:
                return fake_service
            return object()

        journal = {
            "schema": 1, "transaction": "1" * 32,
            "operation": operation, "feature": "fluidd", "phase": phase,
            "prior_registry_digest": "b" * 64,
            "prior_feature": self.feature, "runtime": runtime,
            "port": 8088,
            "package_sha256": service.EXPECTED_PACKAGE_SHA256,
        }
        self.journal_path.write_text(json.dumps(journal), encoding="ascii")
        os.chmod(self.journal_path, 0o600)
        with mock.patch.object(service, "_import", side_effect=fake_import), \
                mock.patch.object(service, "_read_registry",
                                  return_value=("registry", self.registry)), \
                mock.patch.object(service, "_set_feature_runtime",
                                  side_effect=fake_set_runtime), \
                mock.patch.object(service, "_record",
                                  side_effect=lambda *args: event_args.append(args)), \
                mock.patch.object(service, "sha256_file",
                                  wraps=service.sha256_file):
            recovered = service.recover_lifecycle_journal(
                str(self.independent), str(self.app_root))
        return recovered, event_args

    def test_interrupted_activation_with_frontend_unavailable_recovers_disabled(self):
        recovered, events = self._run_recovery(
            phase="prepared", operation="activate", runtime=None)
        self.assertTrue(recovered)
        self.assertFalse(self.journal_path.exists())
        self.assertEqual(self.registry["features"]["fluidd"]["transaction_state"],
                         "disabled")
        self.assertEqual(self.stops, [])
        self.assertEqual(events[0][2], "feature_recovery")

    def test_interrupted_shutdown_stops_exact_owned_runtime(self):
        runtime = {
            "pid": 99999999, "start_ticks": 4321,
            "boot_id": "12345678-1234-1234-1234-123456789abc",
            "executable": "/usr/bin/python3",
            "executable_sha256": "a" * 64, "argv_sha256": "b" * 64,
            "server_sha256": self.retained_server_hash,
            "package_sha256": service.EXPECTED_PACKAGE_SHA256,
            "port": 8088,
        }
        recovered, events = self._run_recovery(
            phase="process-ready", operation="disable", runtime=runtime)
        self.assertTrue(recovered)
        self.assertFalse(self.journal_path.exists())
        self.assertEqual(len(self.stops), 1)
        self.assertEqual(self.stops[0][0], runtime)
        self.assertEqual(self.stops[0][2]["server_source_override"], str(
            self.independent / "scripts/stock-first-feature-payload/fluidd-server.py"))
        self.assertEqual(self.registry["features"]["fluidd"]["transaction_state"],
                         "disabled")
        self.assertEqual(events[0][2], "feature_recovery")

    def test_interrupted_recovery_refuses_a_reused_live_pid(self):
        runtime = {
            "pid": os.getpid(), "start_ticks": 4321,
            "boot_id": "12345678-1234-1234-1234-123456789abc",
            "executable": "/usr/bin/python3",
            "executable_sha256": "a" * 64, "argv_sha256": "b" * 64,
            "server_sha256": self.retained_server_hash,
            "package_sha256": service.EXPECTED_PACKAGE_SHA256,
            "port": 8088,
        }
        with self.assertRaisesRegex(service.FeatureError, "identity changed"):
            self._run_recovery(phase="process-ready", operation="activate",
                               runtime=runtime, live=False)
        self.assertTrue(self.journal_path.exists())
        self.assertEqual(self.stops, [])


if __name__ == "__main__":
    unittest.main()
