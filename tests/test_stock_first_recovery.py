import contextlib
import hashlib
import importlib.util
import json
import os
import pathlib
import socket
import tempfile
import threading
import time
import unittest
from unittest import mock


ROOT = pathlib.Path(__file__).resolve().parents[1]
RECOVERY_PATH = ROOT / "scripts" / "stock-first-recovery.py"
spec = importlib.util.spec_from_file_location("stock_first_recovery", RECOVERY_PATH)
recovery = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recovery)
BOOTSTRAP_PATH = ROOT / "scripts" / "stock-first-bootstrap.py"
bootstrap_spec = importlib.util.spec_from_file_location(
    "stock_first_recovery_bootstrap", BOOTSTRAP_PATH)
bootstrap = importlib.util.module_from_spec(bootstrap_spec)
bootstrap_spec.loader.exec_module(bootstrap)
reference_spec = importlib.util.spec_from_file_location(
    "stock_first_recovery_reference", ROOT / "scripts" / "stock-first-reference.py")
reference_history = importlib.util.module_from_spec(reference_spec)
reference_spec.loader.exec_module(reference_history)
menu_spec = importlib.util.spec_from_file_location(
    "stock_first_menu", ROOT / "scripts" / "stock-first-menu.py")
menu_module = importlib.util.module_from_spec(menu_spec)
menu_spec.loader.exec_module(menu_module)


class FakeUI:
    def __init__(self):
        self.confirmations = []
        self.results = []
        self.progress_messages = []
        self.operation_progress_updates = []

    def confirm(self, message):
        self.confirmations.append(message)
        return True

    def final_result(self, *args, **kwargs):
        self.results.append((args, kwargs))

    def progress(self, message):
        self.progress_messages.append(message)

    def operation_progress(self, operation, component, stage, **details):
        self.operation_progress_updates.append(
            (operation, component, stage, details))


class MenuUI(FakeUI):
    def __init__(self):
        super().__init__()
        self.choices = iter((31, 0))

    def progress(self, _message):
        return None

    def status(self, *_args):
        return None

    def line(self, *_args):
        return None

    def menu(self, _info, _statuses):
        return next(self.choices)


class FakeBootstrap:
    REGISTRY_NAME = "ownership-registry.json"
    CORE_UPDATE_JOURNAL = ".stock-first-core-update-transaction.json"
    LEGACY_BYTECODE_PATHS = ("scripts/integrity/example.pyc",)
    timelapse_pending = staticmethod(lambda _root: False)
    _sync_directory = staticmethod(lambda _path: None)
    secure_file = staticmethod(lambda _path: None)
    secure_file = staticmethod(lambda _path: None)
    feature_directories = staticmethod(lambda registry: set(registry.get("fixture_feature_dirs", ())))

    @contextlib.contextmanager
    def operation_lock(self, _root):
        yield

    @staticmethod
    def reject_symlink_components(_path):
        return None

    @staticmethod
    def secure_directory(path, exact_mode=None):
        if not os.path.isdir(path):
            raise RuntimeError("not a directory")
        if exact_mode is not None and os.stat(path).st_mode & 0o777 != exact_mode:
            raise RuntimeError("bad directory mode")

    @staticmethod
    def validate_registry(_path, _root):
        return {"features": {"stock-first-core": {
            "transaction_state": "committed", "owned_paths": []}}}

    @staticmethod
    def validate_install_layout(_root, _registry):
        return None

    @staticmethod
    def run_checker(_root, print_output=False):
        return 0

    load_json_unique = staticmethod(lambda path: json.loads(pathlib.Path(path).read_text()))


class StockFirstRecoveryTests(unittest.TestCase):
    def test_feature_health_scope_checks_metadata_without_hashing_payloads(self):
        with tempfile.TemporaryDirectory(prefix="feature-health-scope-") as temp:
            app_root = pathlib.Path(temp) / bootstrap.APP_NAME
            feature_root = app_root / "features" / "fluidd"
            feature_root.mkdir(parents=True)
            os.chmod(app_root, 0o700)
            os.chmod(app_root / "features", 0o700)
            os.chmod(feature_root, 0o700)
            payload = feature_root / "index.html"
            payload.write_bytes(b"fixture")
            os.chmod(payload, 0o600)
            relative = "features/fluidd/index.html"
            entry = bootstrap._registry_entry(str(app_root), relative)
            registry = {"schema": 1, "transaction_state": "committed",
                        "features": {
                            bootstrap.CORE_FEATURE_ID: {
                                "version": bootstrap.APP_VERSION,
                                "transaction_state": "committed",
                                "owned_paths": []},
                            "fluidd": {"version": "1.38.1",
                                       "transaction_state": "active",
                                       "owned_paths": [entry]}}}
            registry_path = app_root / bootstrap.REGISTRY_NAME
            registry_path.write_text(json.dumps(registry), encoding="ascii")
            os.chmod(registry_path, 0o600)
            manager = recovery.RecoveryManager(
                str(app_root), FakeUI(), bootstrap_module=bootstrap,
                state_probe=lambda: {})
            with mock.patch.object(bootstrap, "validate_registry_data"), \
                    mock.patch.object(bootstrap, "RECOVERY_SUPPORT", ()), \
                    mock.patch.object(bootstrap, "sha256_file",
                                      side_effect=AssertionError("payload hash")), \
                    mock.patch.object(bootstrap, "_registry_entry",
                                      side_effect=AssertionError("payload hash")):
                verified = manager._verify_feature_scope(
                    "fluidd", verify_recovery_support=False,
                    verify_content=False)
            self.assertEqual(verified, registry)
            with mock.patch.object(
                    bootstrap, "load_json_unique",
                    side_effect=AssertionError("reloaded validated registry")), \
                    mock.patch.object(
                        bootstrap, "validate_registry_data",
                        side_effect=AssertionError("revalidated metadata")):
                reused = manager._verify_feature_scope(
                    "fluidd", verify_recovery_support=False,
                    verify_content=False, validated_registry=registry)
            self.assertEqual(reused, registry)

    def test_camera_journal_recovery_completes_pending_service_disable_first(self):
        with tempfile.TemporaryDirectory(prefix="camera-webcam-procd-recovery-") as temp:
            root = pathlib.Path(temp)
            app_root = root / recovery.APP_NAME
            app_root.mkdir(mode=0o700)
            (root / recovery.CAMERA_WEBCAM_JOURNAL).write_text("{}", encoding="ascii")
            (root / recovery.PROCD_JOURNAL).write_text("{}", encoding="ascii")
            events = []

            class IndependentService:
                @staticmethod
                def configure_feature(feature_id):
                    events.append(("configure", feature_id))

                @staticmethod
                def recover_procd_transaction(*_args, **kwargs):
                    events.append(("procd-recovery", kwargs))
                    return True

                @staticmethod
                def recover_camera_webcam_journal(*_args):
                    events.append("webcam-recovery")
                    return True

            fake_spec = mock.Mock()
            fake_spec.loader.exec_module = lambda _module: None
            manager = recovery.RecoveryManager(
                str(app_root), FakeUI(), bootstrap_module=FakeBootstrap())
            manager._load_reference_module = mock.Mock()
            manager._verify_library_history = mock.Mock(return_value=True)
            manager._require_no_owned_exchange = mock.Mock(
                side_effect=lambda **_kwargs: events.append("no-other-journal-validated"))
            manager._validate_camera_webcam_removal_journal = mock.Mock(
                side_effect=lambda: events.append("journal-validated"))
            manager._run_checker_bundle = mock.Mock(return_value=0)
            manager.native_check = mock.Mock(return_value=(True, "native healthy"))
            manager._record_library_event = mock.Mock(return_value=True)
            with mock.patch.object(recovery.importlib.util,
                                   "spec_from_file_location", return_value=fake_spec), \
                    mock.patch.object(recovery.importlib.util,
                                      "module_from_spec", return_value=IndependentService):
                self.assertTrue(manager._resume_camera_webcam_journal(str(root)))

            self.assertLess(events.index("journal-validated"),
                            events.index(("procd-recovery", {
                                "_camera_removal_pending": True})))
            self.assertLess(events.index(("procd-recovery", {
                                "_camera_removal_pending": True})),
                            events.index("webcam-recovery"))
            self.assertTrue(manager.ui.results[-1][1]["success"])

    @unittest.skipUnless(hasattr(os, "geteuid") and os.geteuid() == 0,
                         "secure route journal fixture requires root metadata")
    def test_independent_entry_recovers_pending_camera_nginx_route_transaction(self):
        with tempfile.TemporaryDirectory(prefix="camera-nginx-independent-recovery-") as temp:
            root = pathlib.Path(temp)
            app_root = root / "stock-first-helper"
            app_root.mkdir(mode=0o700)
            bundle = root / "retained-recovery"
            helper_dir = bundle / "scripts/stock-first-feature-payload"
            helper_dir.mkdir(parents=True, mode=0o700)
            helper_path = helper_dir / "camera-nginx-routes.py"
            helper_path.write_bytes((ROOT / "features/camera/nginx_routes.py").read_bytes())
            helper_path.chmod(0o700)
            helper_spec = importlib.util.spec_from_file_location(
                "independent_camera_nginx_recovery_fixture", helper_path)
            helper = importlib.util.module_from_spec(helper_spec)
            helper_spec.loader.exec_module(helper)
            config = (b"http {\n server {\n  listen 4408;\n"
                      b"  location /webcam/ { proxy_pass http://camera; }\n }\n}\n")
            native_path = root / "nginx.conf"
            native_path.write_bytes(config)
            native_path.chmod(0o644)
            info = native_path.stat()
            helper.NGINX_CONFIG_PATH = str(native_path)
            receipt = helper.make_receipt(
                config, path=str(native_path), mode=0o644, uid=info.st_uid,
                gid=info.st_gid, atime_ns=info.st_atime_ns,
                mtime_ns=info.st_mtime_ns)
            journal_path = root / recovery.CAMERA_NGINX_JOURNAL
            helper._write_journal(receipt, "enable", str(journal_path))
            native_path.write_bytes(helper.install_route(config))

            manager = recovery.RecoveryManager(
                str(app_root), FakeUI(), bootstrap_module=FakeBootstrap(),
                state_probe=lambda: {"klipper_state": "ready"},
                camera_nginx_path=str(native_path),
                camera_nginx_journal=str(journal_path),
                camera_nginx_runner=lambda _command: 0)
            manager._load_reference_module = mock.Mock()
            manager._retained_bundle = mock.Mock(return_value=(str(bundle), {}))
            manager._run_checker_bundle = mock.Mock(return_value=0)
            manager._record_library_event = mock.Mock(return_value=True)
            with mock.patch.object(recovery, "evaluate_static_uninstall_status",
                                   return_value=(True, "safe")):
                self.assertTrue(manager.run(independent_root=str(bundle)))
            self.assertEqual(native_path.read_bytes(), helper.install_route(config))
            self.assertFalse(journal_path.exists())
            manager._run_checker_bundle.assert_called_once_with(str(bundle))
            manager._record_library_event.assert_called_once()

    def test_frontend_recovery_uses_assigned_default_and_preserves_runtime_port(self):
        self.assertEqual(recovery.frontend_recovery_port("fluidd", {}), 4408)
        self.assertEqual(recovery.frontend_recovery_port("mainsail", {}), 4409)
        self.assertEqual(recovery.frontend_recovery_port(
            "mainsail", {"runtime": {"port": 4410}}), 4410)
        with self.assertRaises(recovery.RecoveryError):
            recovery.frontend_recovery_port("unknown", {})

    def test_procd_resume_loads_retained_history_before_recovery(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            scripts = root / "scripts"
            scripts.mkdir()
            (scripts / "stock-first-feature-service.py").write_text(
                "FEATURE_ID = 'fluidd'\n"
                "def configure_feature(value):\n    global FEATURE_ID\n    FEATURE_ID = value\n"
                "def recover_procd_transaction(*args):\n    return True\n",
                encoding="utf-8")
            (root / recovery.PROCD_JOURNAL).write_text(json.dumps({
                "feature": "fluidd", "prior_feature": {"service_resources": []}}),
                encoding="utf-8")
            ui = FakeUI()
            manager = recovery.RecoveryManager(
                str(root / recovery.APP_NAME), ui, bootstrap_module=FakeBootstrap())
            checks = mock.Mock()
            checks.history.side_effect = lambda: checks.load.called
            with mock.patch.object(manager, "_load_reference_module", checks.load), \
                    mock.patch.object(manager, "_verify_library_history", checks.history), \
                    mock.patch.object(manager, "_run_checker_bundle", return_value=0), \
                    mock.patch.object(manager, "native_check", return_value=(True, "")), \
                    mock.patch.object(manager, "_record_library_event", return_value=True) as record:
                self.assertTrue(manager._resume_procd_lifecycle(str(root)))
            self.assertEqual(checks.mock_calls[0], mock.call.load(
                str(scripts / "stock-first-reference.py")))
            record.assert_called_once_with("feature_recovery", {
                "feature": "fluidd", "result": "prior-service-state-verified"})
            self.assertTrue(ui.results[-1][1]["success"])

    def test_revert_routes_active_fluidd_through_exact_procd_cleanup(self):
        calls = []
        fake_service = type("Service", (), {
            "configure_feature": staticmethod(lambda _feature_id: None),
            "stop_procd_feature_resources": staticmethod(
                lambda feature: calls.append(("procd", feature))),
            "stop_feature_process": staticmethod(
                lambda *_args: calls.append(("legacy", None))),
        })
        fake_spec = type("Spec", (), {"loader": type("Loader", (), {
            "exec_module": staticmethod(lambda _module: None)})()})()
        with mock.patch.object(recovery.importlib.util,
                               "spec_from_file_location", return_value=fake_spec), \
                mock.patch.object(recovery.importlib.util,
                                  "module_from_spec", return_value=fake_service):
            self.assertTrue(recovery._stop_fluidd(
                "fluidd", {"service_resources": [{"path": "/etc/init.d/stock-first-fluidd"}]},
                "/synthetic/helper"))
        self.assertEqual(calls, [("procd", {"service_resources": [
            {"path": "/etc/init.d/stock-first-fluidd"}]})])

    def test_revert_routes_active_mainsail_through_exact_procd_cleanup(self):
        calls = []
        fake_service = type("Service", (), {
            "configure_feature": staticmethod(
                lambda feature_id: calls.append(("profile", feature_id))),
            "stop_procd_feature_resources": staticmethod(
                lambda feature: calls.append(("procd", feature))),
            "stop_feature_process": staticmethod(
                lambda *_args: calls.append(("legacy", None))),
        })
        fake_spec = type("Spec", (), {"loader": type("Loader", (), {
            "exec_module": staticmethod(lambda _module: None)})()})()
        feature = {"service_resources": [{
            "path": "/etc/init.d/stock-first-mainsail"}]}
        with mock.patch.object(recovery.importlib.util,
                               "spec_from_file_location", return_value=fake_spec), \
                mock.patch.object(recovery.importlib.util,
                                  "module_from_spec", return_value=fake_service):
            self.assertTrue(recovery._stop_owned_frontend(
                "mainsail", feature, "/synthetic/helper"))
        self.assertEqual(calls, [("profile", "mainsail"), ("procd", feature)])

    def test_menu_option_31_invokes_revert_and_returns_to_menu(self):
        with tempfile.TemporaryDirectory() as directory:
            app_root = pathlib.Path(directory) / recovery.APP_NAME
            recovery_path = app_root / "scripts" / "stock-first-recovery.py"
            recovery_path.parent.mkdir(parents=True)
            recovery_path.write_text("fixture")
            ui = MenuUI()

            class MenuBootstrap:
                REGISTRY_NAME = "ownership-registry.json"

                APP_VERSION = "test"
                CORE_UPDATE_JOURNAL = ".core-test-journal"
                FEATURE_UPDATE_JOURNAL = ".feature-test-journal"

                secure_directory = staticmethod(lambda *args, **kwargs: None)
                secure_file = staticmethod(lambda *args, **kwargs: None)
                reject_symlink_components = staticmethod(lambda *args: None)
                load_json_unique = staticmethod(lambda *args: {
                    "schema": 1, "transaction_state": "committed", "features": {}})
                detect_device_identity = staticmethod(lambda *args: {})

                @staticmethod
                def validate_registry(*_args):
                    return {"features": {}}

                @staticmethod
                def validate_install_layout(*_args):
                    return None

                @staticmethod
                def run_checker(*_args, **_kwargs):
                    return 0

                @staticmethod
                def load_approved_identity(*_args):
                    return None

                @staticmethod
                def _live_firmware_identity(*_args):
                    return None

                @staticmethod
                def display_information(*_args):
                    return {}

            class MenuUIExports:
                TerminalUI = staticmethod(lambda: ui)
                FEATURES = {1: "Fluidd"}
                CYAN = ""

                @staticmethod
                def safe_status_from_registry(_registry):
                    return {}

            recovery_calls = []

            class RecoveryManagerExport:
                def __init__(self, root, received_ui, **kwargs):
                    recovery_calls.append((root, received_ui, kwargs))

                @staticmethod
                def revert_to_stock():
                    return True

                @staticmethod
                def complete_uninstall():
                    return True

            class RecoveryExport:
                RecoveryManager = RecoveryManagerExport

            def fake_load(path, _name):
                if path.endswith("stock-first-ui.py"):
                    return MenuUIExports
                if path.endswith("stock-first-bootstrap.py"):
                    return MenuBootstrap
                if path.endswith("stock-first-recovery.py"):
                    return RecoveryExport
                raise AssertionError("Unexpected module path")

            with mock.patch.object(menu_module, "load", side_effect=fake_load):
                result = menu_module.run(str(app_root), already_verified=True)

            self.assertEqual(result, 0)
            self.assertEqual(len(recovery_calls), 1)
            self.assertEqual(recovery_calls[0][0], str(app_root))
            self.assertIs(recovery_calls[0][1], ui)

    def test_idle_gate_fails_closed_for_unknown_cfs_activity(self):
        status = {
            "klipper_state": "ready", "print_state": "standby",
            "idle_timeout_state": "ready", "is_paused": False,
            "manual_probe_active": False, "cfs_activity": "unknown",
        }
        safe, reason = recovery.evaluate_idle_status(status)
        self.assertFalse(safe)
        self.assertIn("CFS", reason)

    def test_static_uninstall_allows_unknown_cfs_only_when_other_states_are_safe(self):
        status = {
            "klipper_state": "ready", "print_state": "standby",
            "idle_timeout_state": "ready", "is_paused": False,
            "manual_probe_active": False, "cfs_activity": "unknown",
        }
        self.assertTrue(recovery.evaluate_static_uninstall_status(status)[0])
        for field, value in (("print_state", "printing"), ("is_paused", True),
                             ("manual_probe_active", True),
                             ("klipper_state", "unknown"),
                             ("idle_timeout_state", "printing")):
            self.assertFalse(recovery.evaluate_static_uninstall_status(
                dict(status, **{field: value}))[0], field)

    def test_idle_gate_rejects_print_pause_probe_and_missing_state(self):
        base = {
            "klipper_state": "ready", "print_state": "standby",
            "idle_timeout_state": "ready", "is_paused": False,
            "manual_probe_active": False, "cfs_activity": "idle",
        }
        self.assertTrue(recovery.evaluate_idle_status(base)[0])
        for field, value in (("print_state", "printing"),
                             ("is_paused", True),
                             ("manual_probe_active", True),
                             ("klipper_state", "unknown"),
                             ("idle_timeout_state", "printing")):
            changed = dict(base, **{field: value})
            self.assertFalse(recovery.evaluate_idle_status(changed)[0], field)
        self.assertFalse(recovery.evaluate_idle_status(None)[0])

    @unittest.skipUnless(hasattr(socket, "AF_UNIX"), "Klipper API socket requires Unix")
    def test_klipper_query_uses_read_only_method_and_returns_sanitized_fields(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "klippy.sock")
            listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            listener.bind(path)
            listener.listen(1)
            observed = {}

            def serve():
                client, _ = listener.accept()
                with client:
                    wire = bytearray()
                    while b"\x03" not in wire:
                        wire.extend(client.recv(4096))
                    request = json.loads(bytes(wire).split(b"\x03", 1)[0])
                    observed.update(request)
                    response = {
                        "id": request["id"],
                        "result": {"status": {
                            "webhooks": {"state": "ready"},
                            "print_stats": {"state": "standby"},
                            "idle_timeout": {"state": "Ready"},
                            "pause_resume": {"is_paused": False},
                            "manual_probe": {"is_active": False},
                            "box": {"state": "connect", "enable": 1,
                                    "sn": "must-not-escape", "uuid": "private"},
                        }},
                    }
                    client.sendall(json.dumps(response).encode() + b"\x03")
                listener.close()

            worker = threading.Thread(target=serve)
            worker.start()
            result = recovery.query_klipper_status(path)
            worker.join(timeout=3)
            self.assertFalse(worker.is_alive())
            self.assertEqual(observed["method"], "objects/query")
            self.assertEqual(observed["params"]["objects"]["box"], ["state", "enable"])
            self.assertEqual(result["klipper_state"], "ready")
            self.assertEqual(result["cfs_activity"], "unknown")
            self.assertNotIn("sn", json.dumps(result))
            self.assertNotIn("uuid", json.dumps(result))

    def test_klipper_query_enforces_one_total_deadline_across_slow_response_chunks(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "slow-klippy.sock")
            listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            listener.bind(path)
            listener.listen(1)

            def serve():
                try:
                    client, _ = listener.accept()
                    with client:
                        wire = bytearray()
                        while b"\x03" not in wire:
                            wire.extend(client.recv(4096))
                        request = json.loads(bytes(wire).split(b"\x03", 1)[0])
                        response = json.dumps({
                            "id": request["id"],
                            "result": {"status": {"webhooks": {"state": "ready"}}},
                        }).encode() + b"\x03"
                        for offset in range(0, len(response), 12):
                            try:
                                client.sendall(response[offset:offset + 12])
                            except OSError:
                                break
                            time.sleep(0.04)
                finally:
                    listener.close()

            worker = threading.Thread(target=serve)
            worker.start()
            with self.assertRaisesRegex(recovery.RecoveryError, "unavailable"):
                recovery.query_klipper_status(path, timeout=0.12)
            worker.join(timeout=2)
            self.assertFalse(worker.is_alive())

    def test_active_unhandled_feature_blocks_before_confirmation(self):
        manager = object.__new__(recovery.RecoveryManager)
        manager.handlers = {}
        registry = {"features": {
            "stock-first-core": {"transaction_state": "committed"},
            "unverified-addon": {"transaction_state": "committed"},
        }}
        with self.assertRaisesRegex(recovery.RecoveryError, "No verified recovery handler"):
            manager._active_features(registry)

    def test_revert_refuses_unknown_cfs_before_consent_or_mutation(self):
        with tempfile.TemporaryDirectory() as directory:
            app_root = os.path.join(directory, recovery.APP_NAME)
            os.mkdir(app_root, 0o700)
            library = pathlib.Path(directory) / "stock-reference"
            library.mkdir(mode=0o700)
            reference_history.append_history(str(library), "stock_capture",
                                             "a" * 64, {"fixture": True})
            ui = FakeUI()
            status = {
                "klipper_state": "ready", "print_state": "standby",
                "idle_timeout_state": "ready", "is_paused": False,
                "manual_probe_active": False, "cfs_activity": "unknown",
            }
            manager = recovery.RecoveryManager(
                app_root, ui, bootstrap_module=FakeBootstrap(),
                state_probe=lambda: dict(status),
                stock_check=lambda _root: 0,
                native_check=lambda: (True, "native services ready"),
            )
            manager.reference_module = reference_history
            with self.assertRaisesRegex(recovery.RecoveryError, "CFS operation state is unknown"):
                manager.revert_to_stock()
            self.assertEqual(ui.confirmations, [])
            self.assertEqual(os.listdir(app_root), [])

    def test_complete_uninstall_blocks_legacy_bytecode_before_confirmation(self):
        with tempfile.TemporaryDirectory() as directory:
            app_root = os.path.join(directory, recovery.APP_NAME)
            cache = os.path.join(app_root, "scripts", "integrity", "example.pyc")
            os.makedirs(os.path.dirname(cache), mode=0o700)
            pathlib.Path(cache).write_bytes(b"preserved legacy cache")
            manager = object.__new__(recovery.RecoveryManager)
            manager.bootstrap = FakeBootstrap()
            manager.app_root = app_root
            with self.assertRaisesRegex(recovery.RecoveryError, "legacy bytecode"):
                manager._reject_unowned_bytecode()
            self.assertTrue(os.path.isfile(cache))

    @unittest.skipUnless(hasattr(os, "geteuid") and os.geteuid() == 0,
                         "ownership-checked uninstall fixture requires root")
    def test_interrupted_uninstall_resumes_from_journal_and_removes_only_owned_files(self):
        with tempfile.TemporaryDirectory() as directory:
            udisk = pathlib.Path(directory)
            app_root = udisk / recovery.APP_NAME
            reference = udisk / "stock-reference" / ("a" * 64)
            reference.mkdir(parents=True, mode=0o700)
            os.chmod(reference.parent, 0o700)
            (reference / "manifest.json").write_text("immutable device reference")
            reference_history.append_history(str(reference.parent), "stock_capture",
                                             "a" * 64, {"fixture": True})
            for relative in ("bin", "scripts/integrity", "references/approved-v3",
                             "review-candidate"):
                (app_root / relative).mkdir(parents=True, exist_ok=True, mode=0o700)
                os.chmod(app_root / relative, 0o700)
            files = {
                "bin/helper-entry.sh": b"owned launcher\n",
                "ownership-registry.json": b"owned registry\n",
                "scripts/stock-first-recovery.py": b"owned recovery entry\n",
                "features/test-camera/runtime/settings": b"owned camera fixture\n",
            }
            entries = []
            for relative, content in files.items():
                target = app_root / relative
                target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                target.write_bytes(content)
                os.chmod(target, 0o600)
                info = target.stat()
                entries.append({
                    "path": relative,
                    "sha256": hashlib.sha256(content).hexdigest(),
                    "mode": 0o600, "uid": info.st_uid, "gid": info.st_gid,
                })
            bundle = pathlib.Path(tempfile.mkdtemp(prefix="retained-", dir=udisk))
            for root, dirs, _files in os.walk(app_root):
                os.chmod(root, 0o700)
            journal_path = udisk / recovery.JOURNAL_NAME
            journal_path.write_text("transaction journal")
            journal = {"entries": entries, "cursor": 0, "transaction": "fixture",
                       "checker_bundle": bundle.name, "phase": "removing",
                       "registry_snapshot": {"fixture_feature_dirs": (
                           "features", "features/test-camera", "features/test-camera/runtime"),
                           "features": {}}}
            manager = object.__new__(recovery.RecoveryManager)
            manager.app_root = str(app_root)
            manager.udisk_root = str(udisk)
            manager.journal_path = str(journal_path)
            manager.bootstrap = FakeBootstrap()
            manager.ui = FakeUI()
            manager.unlink = os.unlink
            manager.reference_module = reference_history
            manager._verify_checker_bundle = lambda _journal: str(bundle)
            manager._load_reference_module = lambda _path: setattr(
                manager, "reference_module", reference_history)
            manager._run_checker_bundle = lambda _bundle: 0
            manager.state_probe = lambda: {
                "klipper_state": "ready", "print_state": "standby",
                "idle_timeout_state": "ready", "is_paused": False,
                "manual_probe_active": False, "cfs_activity": "unknown",
            }
            manager.native_check = lambda: (True, "native services ready")
            manager._write_journal = lambda _journal: None

            def interrupt(index, _item):
                if index == 0:
                    raise RuntimeError("simulated interruption")

            with self.assertRaisesRegex(RuntimeError, "simulated interruption"):
                manager._resume_uninstall(journal, fault_hook=interrupt)
            self.assertEqual(journal["cursor"], 1)
            self.assertFalse((app_root / "bin/helper-entry.sh").exists())
            self.assertTrue((app_root / "ownership-registry.json").exists())
            self.assertTrue((app_root / "scripts/stock-first-recovery.py").exists())

            self.assertTrue(manager._resume_uninstall(journal))
            self.assertFalse(app_root.exists())
            self.assertEqual("immutable device reference",
                             (reference / "manifest.json").read_text())
            self.assertFalse(journal_path.exists())
            self.assertTrue(bundle.exists())
            self.assertTrue(manager.ui.results[-1][1]["success"])
            removal_updates = [item for item in manager.ui.operation_progress_updates
                               if item[0] == "Complete Uninstall" and
                               item[2] == "Removing registered files"]
            self.assertTrue(removal_updates)
            self.assertEqual(removal_updates[-1][3]["completed"], len(entries))
            self.assertEqual(removal_updates[-1][3]["total"], len(entries))
            self.assertFalse(removal_updates[-1][3]["finished"])
            final_update = manager.ui.operation_progress_updates[-1]
            self.assertEqual(final_update[2], "Stock integrity and native services verified")
            self.assertTrue(final_update[3]["finished"])


if __name__ == "__main__":
    unittest.main()
