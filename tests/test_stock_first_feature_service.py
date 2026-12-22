"""Offline lifecycle tests using only synthetic web assets and a local process."""

import contextlib
import hashlib
import importlib.util
import io
import json
import os
import pathlib
import shutil
import socket
import stat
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
SERVER_SPEC = importlib.util.spec_from_file_location(
    "stock_first_feature_server_test", ROOT / "features" / "fluidd" / "server.py")
fluidd_server = importlib.util.module_from_spec(SERVER_SPEC)
SERVER_SPEC.loader.exec_module(fluidd_server)
CAMERA_SPEC = importlib.util.spec_from_file_location(
    "stock_first_camera_gateway_test", ROOT / "features" / "camera" / "gateway.py")
camera_gateway = importlib.util.module_from_spec(CAMERA_SPEC)
CAMERA_SPEC.loader.exec_module(camera_gateway)


class CameraLifecycleOrderingTests(unittest.TestCase):
    def test_procd_disable_confirmation_names_selected_feature(self):
        for feature_id, label in (("fluidd", "Fluidd"),
                                  ("mainsail", "Mainsail"),
                                  ("camera", "Camera Support")):
            with service.feature_profile(feature_id):
                self.assertEqual(
                    service._disable_procd_confirmation(),
                    "Disable and stop the independently owned {} service?".format(label))

    def test_procd_health_timeout_names_the_selected_feature(self):
        with service.feature_profile("camera"):
            self.assertEqual(
                service._procd_health_timeout_message(),
                "Camera Support did not become healthy after procd start")

    def test_prepared_camera_package_uses_the_recovered_loopback_source(self):
        binary = bytearray(1024)
        binary[:4] = b"\x7fELF"
        binary[4] = 1
        binary[5] = 1
        binary[18:20] = (40).to_bytes(2, "little")
        with tempfile.TemporaryDirectory(prefix="camera-source-config-") as temp:
            path = pathlib.Path(temp) / "go2rtc_linux_arm"
            path.write_bytes(binary)
            with service.feature_profile("camera"), mock.patch.object(
                    service, "sha256_file",
                    return_value=service.FEATURE_PROFILES["camera"]["package_sha256"]):
                package = service.prepare_camera_files(
                    str(path), "192.0.2.10",
                    expected_sha256=service.FEATURE_PROFILES["camera"]["package_sha256"])

        camera_config = next(value for path, value in package.items()
                             if path.endswith("features/camera/go2rtc.yaml"))
        config = camera_config[0].decode("ascii")
        self.assertEqual(camera_config[0],
                         camera_gateway.make_go2rtc_config("192.0.2.10"))
        self.assertIn(
            "webrtc:http://127.0.0.1:8000/call/webrtc_local#format=creality",
            config)
        self.assertNotIn("192.0.2.10:8000", config)
        self.assertIn("listen: 127.0.0.1:1984", config)
        self.assertIn("    - /api/ws", config)
        self.assertIn("    - /api/frame.jpeg", config)
        self.assertIn("    - /api/webrtc", config)
        self.assertIn("    - mjpeg\n", config)
        self.assertIn("    - webrtc", config)
        packaged = {path: value[0] for path, value in package.items()}
        gateway_path = next(path for path in packaged
                            if path.endswith("features/camera/gateway.py"))
        viewer_path = next(path for path in packaged
                           if path.endswith("features/camera/viewer.js"))
        self.assertIn(b"/snapshot.jpg", packaged[gateway_path])
        self.assertIn(b"/snapshot-frame", packaged[viewer_path])

    def test_untrusted_moonraker_stops_before_camera_file_publication(self):
        lifecycle = object.__new__(service.CameraLifecycle)
        lifecycle.app_root = "/tmp/stock-first-helper"
        lifecycle.recovery = mock.Mock()
        lifecycle.bootstrap = mock.Mock()
        registry = {"features": {}}
        client = mock.Mock()
        client.preflight_install.side_effect = service.FeatureError(
            "Native Moonraker does not authorize this local client")
        lifecycle._webcam_client = mock.Mock(return_value=client)

        with service.feature_profile("camera"), \
                mock.patch.object(service, "_read_registry",
                                  return_value=("registry", registry)), \
                mock.patch.object(service, "prepare_camera_files") as prepare:
            with self.assertRaises(service.FeatureError):
                lifecycle._install_camera(
                    "pinned-go2rtc", printer_host="printer.local",
                    expected_sha256=service.FEATURE_PROFILES["camera"]["package_sha256"],
                    confirm=lambda _message: True, fault_hook=None)

        prepare.assert_not_called()
        lifecycle.recovery.transact_static_feature.assert_not_called()

    def test_native_webcam_row_is_registered_transactionally_before_service_start(self):
        lifecycle = object.__new__(service.CameraLifecycle)
        lifecycle.app_root = "/tmp/stock-first-helper"
        lifecycle.recovery = mock.Mock()
        lifecycle.bootstrap = mock.Mock()
        lifecycle.bootstrap.run_checker.return_value = 0
        lifecycle._camera_sources = mock.Mock(return_value={})
        events = []
        lifecycle.bootstrap.run_checker.side_effect = lambda *_args, **_kwargs: events.append(
            "approved-stock-check-before-route-capture") or 0
        native_client = mock.Mock()
        native_client.preflight_install.side_effect = lambda *_args: events.append(
            "native-api-preflight")
        lifecycle._webcam_client = mock.Mock(return_value=native_client)

        def ensure_row(*, enabled=True):
            events.append("native-webcam-row-registered")
            return {"owner_id": "owner", "name": "Stock First Camera",
                    "entry": {"name": "Stock First Camera"}}

        lifecycle._ensure_webcam_record = ensure_row
        routes = mock.Mock()
        routes.read_receipt.return_value = {"schema": 1}
        routes.check_nginx.return_value = True
        lifecycle._camera_route_module = mock.Mock(return_value=routes)
        lifecycle._enable_camera_route = mock.Mock(
            side_effect=lambda *_args, **_kwargs: events.append("nginx-route-active"))
        registry = {"features": {}}
        with service.feature_profile("camera"), \
                mock.patch.object(service, "_read_registry",
                                  return_value=("registry", registry)), \
                mock.patch.object(service, "prepare_camera_files",
                                  return_value={"files": {}}), \
                mock.patch.object(
                    service, "activate_procd",
                    side_effect=lambda *_args, **_kwargs:
                        events.append("owned-service-healthy") or True):
            result = lifecycle._install_camera(
                "pinned-go2rtc", printer_host="printer.local",
                expected_sha256=service.FEATURE_PROFILES["camera"]["package_sha256"],
                confirm=lambda _message: True, fault_hook=None)
        self.assertTrue(result)
        self.assertEqual(events, [
            "native-api-preflight", "approved-stock-check-before-route-capture",
            "native-webcam-row-registered",
            "owned-service-healthy", "nginx-route-active"])

    def test_route_receipt_is_not_captured_when_approved_stock_check_fails(self):
        lifecycle = object.__new__(service.CameraLifecycle)
        lifecycle.app_root = "/tmp/stock-first-helper"
        lifecycle.bootstrap = mock.Mock()
        lifecycle.bootstrap.run_checker.return_value = 1
        routes = mock.Mock()
        lifecycle._camera_route_module = mock.Mock(return_value=routes)

        with self.assertRaisesRegex(
                service.FeatureError, "Approved stock integrity must pass"):
            lifecycle._capture_camera_route_receipt({"features": {}})

        routes.read_receipt.assert_not_called()
        routes.check_nginx.assert_not_called()

    def test_camera_route_activation_checks_scoped_stock_and_rolls_back_on_failure(self):
        lifecycle = object.__new__(service.CameraLifecycle)
        lifecycle.app_root = "/tmp/stock-first-helper"
        lifecycle.bootstrap = mock.MagicMock()
        routes = mock.Mock()
        routes._validate_live.return_value = (b"verified", "routed")
        lifecycle._camera_route_module = mock.Mock(return_value=routes)
        receipt = {"schema": 1}
        registry = {"features": {"camera": {"nginx_route": receipt}}}
        with service.feature_profile("camera"), mock.patch.object(
                service, "_read_registry", return_value=("registry", registry)):
            lifecycle.bootstrap.run_checker.return_value = 0
            lifecycle._enable_camera_route()
            lifecycle.bootstrap.run_checker.assert_called_once_with(
                lifecycle.app_root, print_output=False, operation_scoped=True)
            routes.disable_route.assert_not_called()
            lifecycle.bootstrap.run_checker.return_value = 1
            with self.assertRaisesRegex(service.FeatureError, "Stock integrity"):
                lifecycle._enable_camera_route()
            routes.disable_route.assert_called_once_with(receipt)

    def test_routine_camera_enable_checks_exact_route_without_full_stock_scan(self):
        lifecycle = object.__new__(service.CameraLifecycle)
        lifecycle.app_root = "/tmp/stock-first-helper"
        lifecycle.bootstrap = mock.MagicMock()
        routes = mock.Mock()
        routes._validate_live.return_value = (b"verified", "routed")
        lifecycle._camera_route_module = mock.Mock(return_value=routes)
        receipt = {"schema": 1}
        registry = {"features": {"camera": {"nginx_route": receipt}}}
        with service.feature_profile("camera"), mock.patch.object(
                service, "_read_registry_metadata", return_value=("registry", registry)):
            lifecycle._enable_camera_route(verify_stock=False)
            lifecycle.bootstrap.run_checker.assert_not_called()
            routes._validate_live.return_value = (b"original", "original")
            with self.assertRaisesRegex(service.FeatureError, "did not activate"):
                lifecycle._enable_camera_route(verify_stock=False)
            routes.disable_route.assert_called_once_with(receipt)

    def test_enable_orders_webcam_service_before_route(self):
        lifecycle = object.__new__(service.CameraLifecycle)
        lifecycle.app_root = "/tmp/stock-first-helper"
        lifecycle.recovery = mock.Mock()
        lifecycle.bootstrap = mock.Mock()
        events = []
        registry = {"features": {"camera": {
            "transaction_state": "disabled", "nginx_route": {"schema": 1}}}}
        lifecycle._ensure_webcam_record = mock.Mock(
            side_effect=lambda *, enabled: events.append(("webcam", enabled)))
        lifecycle._enable_camera_route = mock.Mock(
            side_effect=lambda *_args, **_kwargs: events.append("route-enabled"))
        with service.feature_profile("camera"), \
                mock.patch.object(service, "_read_registry", return_value=("r", registry)), \
                mock.patch.object(service, "activate_procd",
                                  side_effect=lambda *_args, **_kwargs:
                                  events.append("service-enabled") or True):
            self.assertTrue(lifecycle._activate_camera(confirm=lambda _message: True))
        self.assertEqual(events, [("webcam", True), "service-enabled", "route-enabled"])

    def test_activation_rollback_stops_camera_before_removing_webcam_record(self):
        lifecycle = object.__new__(service.CameraLifecycle)
        lifecycle.app_root = "/tmp/stock-first-helper"
        lifecycle.recovery = mock.Mock()
        lifecycle.bootstrap = mock.Mock()
        events = []
        disabled = {"features": {"camera": {
            "transaction_state": "disabled", "nginx_route": {"schema": 1}}}}
        active = {"features": {"camera": {
            "transaction_state": "active", "nginx_route": {"schema": 1}}}}
        lifecycle._ensure_webcam_record = mock.Mock(
            side_effect=lambda **_kwargs: events.append("webcam-created"))
        lifecycle._disable_camera_route = mock.Mock(
            side_effect=lambda *_args: events.append("route-restored"))
        lifecycle._enable_camera_route = mock.Mock(
            side_effect=lambda *_args, **_kwargs:
            (_ for _ in ()).throw(service.FeatureError("route activation failed")))
        read_registry = mock.Mock(side_effect=[("r", disabled), ("r", active)])
        with service.feature_profile("camera"), \
                mock.patch.object(service, "_read_registry", read_registry), \
                mock.patch.object(service, "activate_procd", return_value=True), \
                mock.patch.object(service, "disable_procd",
                                  side_effect=lambda *_args, **_kwargs:
                                  events.append("service-stopped") or True), \
                mock.patch.object(service, "update_camera_record_enabled",
                                  side_effect=lambda *_args, **_kwargs:
                                  events.append("webcam-removed")):
            with self.assertRaisesRegex(service.FeatureError, "route activation failed"):
                lifecycle._activate_camera(confirm=lambda _message: True)
        self.assertEqual(events, ["webcam-created", "service-stopped",
                                  "route-restored", "webcam-removed"])

    def test_disable_restores_route_and_preserves_feature_receipt(self):
        lifecycle = object.__new__(service.CameraLifecycle)
        lifecycle.app_root = "/tmp/stock-first-helper"
        lifecycle.recovery = mock.Mock()
        lifecycle.bootstrap = mock.Mock()
        receipt = {"schema": 1}
        active = {"features": {"camera": {
            "transaction_state": "active", "webcam": {"owner_id": "owner"},
            "nginx_route": receipt}}}
        disabled = {"features": {"camera": {
            "transaction_state": "disabled", "webcam": {"owner_id": "owner"},
            "nginx_route": receipt, "service_resources": []}}}
        events = []
        lifecycle._disable_camera_route = mock.Mock(
            side_effect=lambda *_args, **_kwargs: events.append("route-restored"))
        with service.feature_profile("camera"), \
                mock.patch.object(service, "_read_registry_metadata",
                                  side_effect=[("r", active), ("r", disabled),
                                               ("r", disabled)]), \
                mock.patch.object(service.FluiddLifecycle, "disable",
                                  side_effect=lambda *_args, **_kwargs:
                                  events.append("service-stopped") or True), \
                mock.patch.object(service, "update_camera_record_enabled",
                                  side_effect=lambda *_args, **_kwargs:
                                  events.append("webcam-disabled") or {"entry": {}}):
            self.assertTrue(lifecycle._disable_camera(confirm=lambda _message: True))
        self.assertEqual(events, ["service-stopped", "route-restored", "webcam-disabled"])
        lifecycle._disable_camera_route.assert_called_once_with(disabled, fault_hook=None)

    def test_camera_route_disable_uses_exact_metadata_receipt_not_full_tree_hash(self):
        lifecycle = object.__new__(service.CameraLifecycle)
        lifecycle.app_root = "/tmp/stock-first-helper"
        lifecycle.bootstrap = mock.Mock()
        lifecycle.bootstrap.operation_lock.return_value = contextlib.nullcontext()
        receipt = {"schema": 1, "route_sha256": "a" * 64}
        registry = {"features": {"camera": {
            "transaction_state": "disabled", "nginx_route": receipt}}}
        routes = mock.Mock()
        routes.disable_route.return_value = True
        lifecycle._camera_route_module = mock.Mock(return_value=routes)
        with service.feature_profile("camera"), \
                mock.patch.object(service, "_read_registry_metadata",
                                  return_value=("r", registry)) as metadata, \
                mock.patch.object(service, "_read_registry") as full_registry:
            self.assertTrue(lifecycle._disable_camera_route(registry))
        metadata.assert_called_once_with(lifecycle.bootstrap, lifecycle.app_root)
        full_registry.assert_not_called()
        routes.disable_route.assert_called_once_with(receipt, fault_hook=None)
        routes.restore_original_timestamps.assert_called_once_with(receipt)

    def test_camera_disable_verifies_owned_process_and_listener_absence(self):
        with service.feature_profile("camera"), \
                mock.patch.object(service, "_find_processes", return_value=[]), \
                mock.patch.object(service, "camera_ports_available", return_value=True) as ports:
            self.assertTrue(service._verify_procd_stopped("/tmp/stock-first-helper"))
        ports.assert_called_once_with()

        with service.feature_profile("camera"), \
                mock.patch.object(service, "_find_processes", return_value=[]), \
                mock.patch.object(service, "camera_ports_available", return_value=False):
            with self.assertRaisesRegex(service.FeatureError, "listener remains"):
                service._verify_procd_stopped("/tmp/stock-first-helper")

        with service.feature_profile("camera"), \
                mock.patch.object(service, "_find_processes", return_value=[{"pid": 1}]):
            with self.assertRaisesRegex(service.FeatureError, "process remains"):
                service._verify_procd_stopped("/tmp/stock-first-helper")

    def test_timelapse_stop_waits_for_exact_process_and_fails_at_deadline(self):
        with service.feature_profile("timelapse-standalone"), \
                mock.patch.object(service, "_find_processes",
                                  side_effect=[[{"pid": 42}], []]), \
                mock.patch.object(service, "camera_ports_available") as ports:
            sleeps = []
            self.assertTrue(service._wait_procd_stopped(
                service.INSTALL_ROOT, clock=lambda: 0.0, sleep_fn=sleeps.append))
            self.assertEqual(sleeps, [0.25])
            ports.assert_not_called()
        with service.feature_profile("timelapse-standalone"), \
                mock.patch.object(service, "_find_processes", return_value=[{"pid": 42}]):
            times = iter((0.0, service.PROCD_TERM_TIMEOUT))
            with self.assertRaisesRegex(service.FeatureError, "Timelapse.*remains"):
                service._wait_procd_stopped(
                    service.INSTALL_ROOT, clock=lambda: next(times),
                    sleep_fn=lambda _delay: self.fail("unexpected wait"))

    def test_camera_stop_waits_for_graceful_exit_and_fails_at_deadline(self):
        with service.feature_profile("camera"), \
                mock.patch.object(service, "_find_processes",
                                  side_effect=[[{"pid": 42}], [], []]), \
                mock.patch.object(service, "camera_ports_available",
                                  side_effect=[False, True]):
            sleeps = []
            self.assertTrue(service._wait_camera_procd_stopped(
                service.INSTALL_ROOT, clock=lambda: 0.0, sleep_fn=sleeps.append))
            self.assertEqual(sleeps, [0.25, 0.25])

        with service.feature_profile("camera"), \
                mock.patch.object(service, "_find_processes", return_value=[{"pid": 42}]):
            times = iter((0.0, service.PROCD_TERM_TIMEOUT))
            with self.assertRaisesRegex(service.FeatureError, "remains after procd stop"):
                service._wait_camera_procd_stopped(
                    service.INSTALL_ROOT, clock=lambda: next(times),
                    sleep_fn=lambda _delay: self.fail("unexpected wait"))

    def test_camera_disable_route_failure_restores_active_service_and_webcam(self):
        lifecycle = object.__new__(service.CameraLifecycle)
        lifecycle.app_root = "/tmp/stock-first-helper"
        lifecycle.recovery = mock.Mock()
        lifecycle.bootstrap = mock.Mock()
        receipt = {"schema": 1}
        active = {"features": {"camera": {
            "transaction_state": "active", "webcam": {"owner_id": "owner"},
            "nginx_route": receipt, "service_resources": service.procd_resource_paths(True)}}}
        disabled = {"features": {"camera": {
            "transaction_state": "disabled", "webcam": {"owner_id": "owner"},
            "nginx_route": receipt, "service_resources": []}}}
        lifecycle._disable_camera_route = mock.Mock(
            side_effect=service.FeatureError("nginx reload failed"))
        lifecycle._enable_camera_route = mock.Mock()
        read_registry = mock.Mock(side_effect=[("r", active), ("r", disabled),
                                               ("r", disabled), ("r", active)])
        with service.feature_profile("camera"), \
                mock.patch.object(service, "_read_registry_metadata", read_registry), \
                mock.patch.object(service.FluiddLifecycle, "disable", return_value=True), \
                mock.patch.object(service.FluiddLifecycle, "activate", return_value=True) as activate, \
                mock.patch.object(service, "update_camera_record_enabled") as webcam:
            with self.assertRaisesRegex(service.FeatureError, "nginx reload failed"):
                lifecycle._disable_camera(confirm=lambda _message: True)
        lifecycle._enable_camera_route.assert_called_once_with(disabled)
        activate.assert_called_once()
        webcam.assert_called_once_with("/tmp/stock-first-helper", True)

    def test_camera_disable_declined_confirmation_leaves_active_state_untouched(self):
        lifecycle = object.__new__(service.CameraLifecycle)
        lifecycle.app_root = "/tmp/stock-first-helper"
        lifecycle.recovery = mock.Mock()
        lifecycle.bootstrap = mock.Mock()
        active = {"features": {"camera": {
            "transaction_state": "active",
            "webcam": {"owner_id": "owner"},
            "service_resources": service.procd_resource_paths(True)}}}
        with service.feature_profile("camera"), \
                mock.patch.object(service, "_read_registry_metadata",
                                  return_value=("registry", active)), \
                mock.patch.object(service, "disable_procd") as disable, \
                mock.patch.object(lifecycle, "_disable_camera_route") as route:
            self.assertFalse(lifecycle._disable_camera(confirm=lambda _message: False))
        disable.assert_not_called()
        route.assert_not_called()

    def test_late_interrupt_does_not_roll_back_verified_camera_disable(self):
        lifecycle = object.__new__(service.CameraLifecycle)
        lifecycle.app_root = "/tmp/stock-first-helper"
        lifecycle.recovery = mock.Mock()
        lifecycle.bootstrap = mock.Mock()
        active = {"features": {"camera": {
            "transaction_state": "active", "webcam": {"owner_id": "owner"},
            "service_resources": service.procd_resource_paths(True)}}}
        disabled = {"features": {"camera": {
            "transaction_state": "disabled", "webcam": {"owner_id": "owner"},
            "service_resources": []}}}
        lifecycle._disable_camera_route = mock.Mock()
        with service.feature_profile("camera"), \
                mock.patch.object(service, "_read_registry_metadata",
                                  side_effect=[("r", active), ("r", disabled),
                                               ("r", disabled)]), \
                mock.patch.object(service.FluiddLifecycle, "disable", return_value=True), \
                mock.patch.object(service.FluiddLifecycle, "activate") as activate, \
                mock.patch.object(service, "update_camera_record_enabled"), \
                mock.patch.object(service, "_report_procd_timing",
                                  side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                lifecycle._disable_camera(confirm=lambda _message: True)
        activate.assert_not_called()

    def test_sigint_during_camera_disable_is_deferred_to_safe_boundary(self):
        handlers = []
        previous = object()

        def capture(_number, handler):
            handlers.append(handler)
            return previous

        with mock.patch.object(service.signal, "getsignal", return_value=previous), \
                mock.patch.object(service.signal, "signal", side_effect=capture):
            with service._defer_sigint() as state:
                self.assertTrue(state["supported"])
                handlers[-1](service.signal.SIGINT, None)
                self.assertTrue(state["requested"])
        self.assertIs(handlers[-1], previous)

    def test_update_preserves_route_receipt_across_disable_and_reenable(self):
        lifecycle = object.__new__(service.CameraLifecycle)
        lifecycle.app_root = "/tmp/stock-first-helper"
        lifecycle.recovery = mock.Mock()
        lifecycle.bootstrap = mock.Mock()
        lifecycle._camera_identity = mock.Mock(return_value={
            "owner_id": "owner", "printer_host": "printer.local"})
        lifecycle._camera_sources = mock.Mock(return_value={})
        receipt = {"schema": 1, "original_sha256": "a" * 64}
        active = {"features": {"camera": {
            "version": "1.9.15", "transaction_state": "active",
            "nginx_route": receipt}}}
        disabled = {"features": {"camera": {
            "version": "1.9.15", "transaction_state": "disabled",
            "nginx_route": receipt}}}
        lifecycle._camera_route_module = mock.Mock(return_value=mock.Mock(check_nginx=lambda: True))
        lifecycle.disable = mock.Mock(return_value=True)
        lifecycle.activate = mock.Mock(return_value=True)
        with service.feature_profile("camera"), \
                mock.patch.object(service, "_read_registry",
                                  side_effect=[("r", active), ("r", disabled)]), \
                mock.patch.object(service, "prepare_camera_files", return_value={"new": b"file"}), \
                mock.patch.object(service.CameraLifecycle, "_camera_route_module",
                                  return_value=mock.Mock(check_nginx=lambda: True)), \
                mock.patch.object(service, "FEATURE_PROFILES", {
                    "camera": {"package_sha256": "b" * 64}}), \
                mock.patch.object(service, "EXPECTED_PACKAGE_SHA256", "b" * 64):
            self.assertTrue(lifecycle._update_camera(
                "pinned", printer_host="printer.local", expected_sha256="b" * 64,
                confirm=lambda _message: True, fault_hook=None))
        kwargs = lifecycle.recovery.transact_static_feature.call_args.kwargs
        self.assertEqual(kwargs["feature_metadata"]["nginx_route"], receipt)
        lifecycle.disable.assert_called_once()
        lifecycle.activate.assert_called_once()

    def test_disabled_camera_update_preserves_registered_webcam_migration_context(self):
        lifecycle = object.__new__(service.CameraLifecycle)
        lifecycle.app_root = "/tmp/stock-first-helper"
        lifecycle.recovery = mock.Mock()
        lifecycle.bootstrap = mock.Mock()
        lifecycle._camera_identity = mock.Mock(return_value={
            "owner_id": "owner", "printer_host": "192.0.2.10"})
        lifecycle._camera_sources = mock.Mock(return_value={})
        saved = {"owner_id": "owner", "name": "Stock First Camera",
                 "entry": {"service": "iframe",
                           "stream_url": "http://192.0.2.10:4410/"}}
        receipt = {"schema": 1, "original_sha256": "a" * 64}
        disabled = {"features": {"camera": {
            "version": "1.9.15", "transaction_state": "disabled",
            "webcam": saved, "nginx_route": receipt}}}
        lifecycle._camera_route_module = mock.Mock(
            return_value=mock.Mock(check_nginx=lambda: True))
        with service.feature_profile("camera"), \
                mock.patch.object(service, "_read_registry",
                                  return_value=("r", disabled)), \
                mock.patch.object(service, "prepare_camera_files",
                                  return_value={"new": b"file"}), \
                mock.patch.object(service, "FEATURE_PROFILES", {
                    "camera": {"package_sha256": "b" * 64}}), \
                mock.patch.object(service, "EXPECTED_PACKAGE_SHA256", "b" * 64):
            self.assertTrue(lifecycle._update_camera(
                "pinned", printer_host="192.0.2.10", expected_sha256="b" * 64,
                confirm=lambda _message: True, fault_hook=None))
        metadata = lifecycle.recovery.transact_static_feature.call_args.kwargs[
            "feature_metadata"]
        self.assertEqual(metadata["webcam"], saved)
        self.assertEqual(metadata["nginx_route"], receipt)

    def test_removal_restores_route_before_webcam_and_feature_records(self):
        lifecycle = object.__new__(service.CameraLifecycle)
        lifecycle.app_root = "/tmp/stock-first-helper"
        lifecycle.recovery = mock.Mock()
        lifecycle.bootstrap = mock.Mock()
        registry = {"features": {"camera": {
            "transaction_state": "disabled", "webcam": {"owner_id": "owner"},
            "nginx_route": {"schema": 1}}}}
        events = []
        lifecycle._disable_camera_route = mock.Mock(
            side_effect=lambda *_args, **_kwargs: events.append("route-restored"))
        routes = mock.Mock()
        routes.restore_original_timestamps.side_effect = lambda *_args, **_kwargs: events.append(
            "timestamps-restored")
        lifecycle._camera_route_module = mock.Mock(return_value=routes)
        lifecycle._camera_identity = mock.Mock(return_value={
            "owner_id": "owner", "printer_host": "printer.local"})
        with service.feature_profile("camera"), \
                mock.patch.object(service, "_read_registry", return_value=("r", registry)), \
                mock.patch.object(service, "_camera_webcam_transaction",
                                  side_effect=lambda *_args, **_kwargs:
                                  events.append("webcam-removed")), \
                mock.patch.object(service.FluiddLifecycle, "remove",
                                  side_effect=lambda *_args, **_kwargs:
                                  events.append("feature-removed") or True):
            self.assertTrue(lifecycle._remove_camera(confirm=lambda _message: True))
        self.assertEqual(events, ["route-restored", "webcam-removed", "feature-removed",
                                  "timestamps-restored"])


class CameraWebcamJournalTests(unittest.TestCase):
    def test_interrupted_enable_is_reconciled_disabled_before_registry_recovery(self):
        prior_profile = (service.FEATURE_ID, service.FEATURE_REL,
                         service.RUNTIME_PORT)
        temporary = tempfile.TemporaryDirectory(prefix="camera-webcam-journal-")
        self.addCleanup(temporary.cleanup)
        root = pathlib.Path(temporary.name)
        app_root = root / "stock-first-helper"
        camera_dir = app_root / "features" / "camera"
        camera_dir.mkdir(parents=True)
        owner_id = "12345678-1234-4234-8234-123456789abc"
        identity = {"schema": 1, "owner_id": owner_id,
                    "printer_host": "printer.local"}
        (camera_dir / "camera.json").write_text(json.dumps(identity), encoding="ascii")
        bootstrap_spec = importlib.util.spec_from_file_location(
            "camera_journal_bootstrap_fixture", ROOT / "scripts" / "stock-first-bootstrap.py")
        real_bootstrap = importlib.util.module_from_spec(bootstrap_spec)
        bootstrap_spec.loader.exec_module(real_bootstrap)
        payload_path = app_root / "scripts" / "stock-first-feature-payload" / "camera-webcam-registry.py"
        payload_path.parent.mkdir(parents=True)
        payload_path.write_text("owned", encoding="ascii")
        registry_path = app_root / "ownership-registry.json"
        registry = {"features": {
            "stock-first-core": {"owned_paths": [{
                "path": "scripts/stock-first-feature-payload/camera-webcam-registry.py"}]},
            "camera": {"transaction_state": "active", "webcam": None,
                       "owned_paths": [real_bootstrap._registry_entry(
                           str(app_root), "features/camera/camera.json")]},
        }}
        registry_path.write_text(json.dumps(registry), encoding="ascii")
        udisk_root = root
        independent = root / "independent"
        (independent / "bin").mkdir(parents=True)
        retained_payload = independent / "scripts" / "stock-first-feature-payload"
        retained_payload.mkdir(parents=True)
        (retained_payload / "camera-webcam-registry.py").write_text("recovery", encoding="ascii")
        calls = []

        class Client:
            def ensure_present(self, _owner, _host, *, enabled=True, expected_prior=None):
                calls.append(("ensure", enabled))
                return {"owner_id": owner_id, "name": "Stock First Camera",
                        "entry": {"name": "Stock First Camera"}}

            def remove_by_owner(self, *_args):
                calls.append(("remove",))

            def remove_owned(self, _owner, _saved):
                calls.append(("remove-owned",))

            def remove_legacy_pending(self, *_args):
                calls.append(("remove-legacy",))

        camera_module = type("CameraRegistry", (), {
            "MoonrakerWebcamRegistry": Client,
        })

        class Bootstrap:
            REGISTRY_NAME = "ownership-registry.json"
            reject_symlink_components = staticmethod(real_bootstrap.reject_symlink_components)
            _registry_entry_metadata = staticmethod(real_bootstrap._registry_entry_metadata)
            _registry_entry = staticmethod(real_bootstrap._registry_entry)

            @staticmethod
            def operation_lock(_path):
                return contextlib.nullcontext()

            @staticmethod
            def canonical(value):
                return json.dumps(value, sort_keys=True).encode("ascii")

            @staticmethod
            def write_exclusive(path, content, mode):
                pathlib.Path(path).write_bytes(content)
                os.chmod(path, mode)

            @staticmethod
            def _sync_directory(_path):
                return None

            @staticmethod
            def registry_digest(value):
                return "a" * 64

            @staticmethod
            def atomic_registry_update(_path, _app_root, value, _digest, *, force_full_verification=False):
                if not force_full_verification:
                    raise AssertionError("Interrupted camera recovery must verify the full registry")
                registry.clear()
                registry.update(value)
                registry_path.write_text(json.dumps(registry), encoding="ascii")

            @staticmethod
            def secure_file(_path):
                return None

            @staticmethod
            def load_json_unique(path):
                return json.loads(pathlib.Path(path).read_text(encoding="ascii"))

            @staticmethod
            def validate_registry(_path, _app_root):
                return registry

        bootstrap = Bootstrap()
        def fake_import(_path, name):
            if name in ("stock_first_camera_record_state",
                        "stock_first_independent_camera_webcam_recovery"):
                return camera_module
            return bootstrap

        with mock.patch.object(service, "INSTALL_ROOT", str(app_root)), \
                mock.patch.object(service, "_load_bootstrap_module", return_value=bootstrap), \
                mock.patch.object(service, "_read_registry",
                                  return_value=(str(registry_path), registry)), \
                mock.patch.object(service, "_core_owned_source",
                                  return_value=str(payload_path)), \
                mock.patch.object(service, "_import", side_effect=fake_import):
            with self.assertRaisesRegex(RuntimeError, "cut after native write"):
                service._camera_webcam_transaction(
                    str(app_root), "ensure", enabled=True,
                    fault_hook=lambda phase: (_ for _ in ()).throw(
                        RuntimeError("cut after native write"))
                        if phase == "native-updated" else None)
            journal_path = root / service.CAMERA_WEBCAM_JOURNAL
            self.assertTrue(journal_path.exists())
            self.assertEqual(calls, [("ensure", True)])
            self.assertTrue(service.recover_camera_webcam_journal(
                str(independent), str(app_root)))

            with self.assertRaisesRegex(RuntimeError, "cut after registry publish"):
                service._camera_webcam_transaction(
                    str(app_root), "remove",
                    fault_hook=lambda phase: (_ for _ in ()).throw(
                        RuntimeError("cut after registry publish"))
                        if phase == "registry-published" else None)
            self.assertTrue(journal_path.exists())
            self.assertTrue(service.recover_camera_webcam_journal(
                str(independent), str(app_root)))

        self.assertEqual(calls, [("ensure", True), ("remove-legacy",),
                                 ("remove",), ("remove-legacy",)])
        self.assertIsNone(registry["features"]["camera"]["webcam"])
        self.assertFalse((root / service.CAMERA_WEBCAM_JOURNAL).exists())
        self.assertEqual((service.FEATURE_ID, service.FEATURE_REL,
                          service.RUNTIME_PORT), prior_profile)


class FluiddPackageBindingTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="stock-first-fluidd-package-")
        self.addCleanup(self.temporary.cleanup)
        self.app_root = pathlib.Path(self.temporary.name) / "stock-first-helper"
        self.payload = self.app_root / pathlib.Path(service.RECOVERY_SERVER_REL)
        self.payload.parent.mkdir(parents=True, mode=0o700)
        self.payload.write_bytes((ROOT / service.SERVER_REL).read_bytes())
        info = self.payload.stat()
        core_feature = {
            "version": "0.3.3-dev", "transaction_state": "committed",
            "owned_paths": [{
                "path": service.RECOVERY_SERVER_REL,
                "uid": info.st_uid, "gid": info.st_gid,
                "mode": stat.S_IMODE(info.st_mode),
                "sha256": service.sha256_file(str(self.payload)),
            }],
        }
        self.registry = {"features": {"stock-first-core": core_feature}}
        self.recovery = mock.Mock()
        self.recovery.bootstrap = mock.Mock()
        self.recovery.bootstrap.operation_lock.return_value = mock.MagicMock()
        self.recovery.transact_static_feature.return_value = True

    def test_presentation_record_binds_package_to_latest_approved_native_reference(self):
        identity = "4" * 64
        package = "5" * 64
        native = "6" * 64
        public = "7" * 64
        manifest_digest = "8" * 64
        registry = {"features": {"stock-first-core": {
            "transaction_state": "committed", "owned_paths": []}}}
        reference = mock.Mock()
        reference.validate_history.return_value = [
            {"firmware_identity_sha256": identity}]
        reference.validate_reference_manifest.return_value = {
            "firmware_identity_sha256": identity,
            "firmware_identity": {"build_fingerprint": "approved-build"},
            "manifest_sha256": manifest_digest,
        }
        bootstrap_module = mock.Mock()
        bootstrap_module.load_approved_identity.return_value = {
            "build_fingerprint": "approved-build"}
        mounts = mock.Mock()
        mounts.tree_digest.return_value = native
        mounts.public_tree_path.return_value = "/tmp/stock-first-fluidd-" + package
        mounts.public_tree_digest.return_value = public
        server = type("Server", (), {
            "AUTH_BRIDGE_PATH": "/__stock_first__/bridge.js",
            "AUTH_BRIDGE_JS": "bridge fixture",
            "DASHBOARD_CAMERA_PATH": "/__stock_first__/camera-dashboard.js",
            "DASHBOARD_CAMERA_JS": "camera fixture"})
        files = {
            "features/fluidd/www/index.html": (
                b"<html><head></head></html>",
                service.sha256_bytes(b"<html><head></head></html>"), 0o600),
            service.MANIFEST_REL: (json.dumps({
                "package_sha256": package}).encode("ascii"),
                "a" * 64, 0o600),
        }
        with mock.patch.object(service, "_load_bootstrap_module",
                               return_value=bootstrap_module), \
                mock.patch.object(service, "_read_registry",
                                  return_value=("registry", registry)), \
                mock.patch.object(service, "_core_owned_source",
                                  return_value="core-source"), \
                mock.patch.object(service, "_import",
                                  side_effect=[reference, server]) as import_module, \
                mock.patch.object(service, "_load_fluidd_mounts",
                                  return_value=mounts):
            metadata = service.fluidd_presentation_metadata(
                files, str(self.app_root),
                server_source="registered-feature-fluidd-server")
        record = metadata["presentation"]
        self.assertEqual(record["reference_identity_sha256"], identity)
        self.assertEqual(record["reference_manifest_sha256"], manifest_digest)
        self.assertEqual(record["native_tree_sha256"], native)
        self.assertEqual(record["public_tree_sha256"], public)
        self.assertEqual(record["package_sha256"], package)
        self.assertEqual(record["public_source"], mounts.public_tree_path.return_value)
        reference.validate_reference_manifest.assert_called_once()
        reference.validate_reference.assert_not_called()
        mounts.public_tree_digest.assert_called_once_with(
            {"index.html": b"<html><head></head></html>"},
            "__stock_first__/bridge.js", b"bridge fixture", uid=0, gid=0,
            additional_files={"__stock_first__/camera-dashboard.js":
                              b"camera fixture"})
        self.assertIn(mock.call("registered-feature-fluidd-server",
                                "stock_first_fluidd_presentation_server"),
                      import_module.call_args_list)

    def test_presentation_reuses_verified_registry_only_on_same_mount(self):
        identity = "4" * 64
        package = "5" * 64
        mount_identity = {"device": 77, "mount": {"mount_id": "42"}}
        registry = {"features": {"stock-first-core": {
            "transaction_state": "committed", "owned_paths": []}}}
        reference = mock.Mock()
        reference.validate_history.return_value = [
            {"firmware_identity_sha256": identity}]
        reference.validate_reference_manifest.return_value = {
            "firmware_identity_sha256": identity,
            "firmware_identity": {"build_fingerprint": "approved-build"},
            "manifest_sha256": "8" * 64,
        }
        bootstrap_module = mock.Mock()
        bootstrap_module._update_mount_identity.return_value = mount_identity
        bootstrap_module.load_approved_identity.return_value = {
            "build_fingerprint": "approved-build"}
        mounts = mock.Mock()
        mounts.tree_digest.return_value = "6" * 64
        mounts.public_tree_path.return_value = "/tmp/stock-first-fluidd-" + package
        mounts.public_tree_digest.return_value = "7" * 64
        server = type("Server", (), {
            "AUTH_BRIDGE_PATH": "/__stock_first__/bridge.js",
            "AUTH_BRIDGE_JS": "bridge fixture",
            "DASHBOARD_CAMERA_PATH": "/__stock_first__/camera-dashboard.js",
            "DASHBOARD_CAMERA_JS": "camera fixture"})
        files = {
            "features/fluidd/www/index.html": (
                b"<html><head></head></html>",
                service.sha256_bytes(b"<html><head></head></html>"), 0o600),
            service.MANIFEST_REL: (json.dumps({
                "package_sha256": package}).encode("ascii"),
                "a" * 64, 0o600),
        }
        with mock.patch.object(service, "_load_bootstrap_module",
                               return_value=bootstrap_module), \
                mock.patch.object(service, "_read_registry",
                                  side_effect=AssertionError("verified registry was reread")), \
                mock.patch.object(service, "_core_owned_source",
                                  return_value="core-source"), \
                mock.patch.object(service, "_import",
                                  side_effect=[reference, server]), \
                mock.patch.object(service, "_load_fluidd_mounts",
                                  return_value=mounts):
            result = service.fluidd_presentation_metadata(
                files, str(self.app_root), server_source="registered-server",
                validated_registry=registry,
                verified_mount_identity=mount_identity)
        bootstrap_module.validate_registry_data.assert_called_once_with(
            registry, str(self.app_root), verify_files=False)
        bootstrap_module._update_mount_identity.assert_called_once_with(
            os.path.dirname(os.path.abspath(self.app_root)))
        self.assertEqual(result["presentation"]["public_tree_sha256"], "7" * 64)
        bootstrap_module._update_mount_identity.return_value = {
            "device": 78, "mount": {"mount_id": "43"}}
        with mock.patch.object(service, "_load_bootstrap_module",
                               return_value=bootstrap_module), \
                mock.patch.object(service, "_read_registry",
                                  side_effect=AssertionError("no fallback after mismatch")):
            with self.assertRaisesRegex(service.FeatureError, "mount changed"):
                service.fluidd_presentation_metadata(
                    files, str(self.app_root), server_source="registered-server",
                    validated_registry=registry,
                    verified_mount_identity=mount_identity)
        bootstrap_module.validate_registry_data.assert_called_once()

    def test_active_full_fluidd_overlay_uses_registered_native_view(self):
        reference_digest = "6" * 64
        native_root = "/target/usr/share/fluidd"
        rom_root = "/target/rom/usr/share/fluidd"
        view = "/mnt/UDISK/.stock-first-fluidd-native-view"
        target = "/usr/share/fluidd"
        presentation = {
            "native_root": target,
            "native_view": view,
            "target": target,
            "public_source": "/mnt/UDISK/.stock-first-fluidd-" + "7" * 64,
            "native_tree_sha256": reference_digest,
            "public_tree_sha256": "8" * 64,
        }
        registry = {"features": {"fluidd": {"presentation": presentation}}}
        mounts = mock.Mock()
        mounts._read_mountinfo.return_value = ["fixture mountinfo"]
        mounts.mount_targets.return_value = [{"fixture": True}]
        mounts.tree_digest.side_effect = lambda path: (
            reference_digest if path == rom_root else "9" * 64)
        mounts.fluidd_mount_active.return_value = True

        service._verify_fluidd_native_reference(
            mounts, registry, native_root, rom_root, reference_digest)

        mounts.tree_digest.assert_called_once_with(rom_root)
        mounts.fluidd_mount_active.assert_called_once_with(
            view, presentation["public_source"], target,
            expected_native_digest=reference_digest,
            expected_full_digest=presentation["public_tree_sha256"])

    def test_unmounted_fluidd_route_verifies_visible_native_tree(self):
        reference_digest = "6" * 64
        native_root = "/target/usr/share/fluidd"
        rom_root = "/target/rom/usr/share/fluidd"
        presentation = {
            "native_root": "/usr/share/fluidd",
            "native_view": "/mnt/UDISK/.stock-first-fluidd-native-view",
            "target": "/usr/share/fluidd",
            "public_source": "/mnt/UDISK/.stock-first-fluidd-" + "7" * 64,
            "native_tree_sha256": reference_digest,
            "public_tree_sha256": "8" * 64,
        }
        registry = {"features": {"fluidd": {"presentation": presentation}}}
        mounts = mock.Mock()
        mounts._read_mountinfo.return_value = []
        mounts.mount_targets.return_value = []
        mounts.tree_digest.return_value = reference_digest

        service._verify_fluidd_native_reference(
            mounts, registry, native_root, rom_root, reference_digest)

        self.assertEqual(mounts.tree_digest.call_args_list,
                         [mock.call(rom_root), mock.call(native_root)])
        mounts.fluidd_mount_active.assert_not_called()

    def test_incomplete_registered_fluidd_mount_pair_fails_closed(self):
        reference_digest = "6" * 64
        presentation = {
            "native_root": "/usr/share/fluidd",
            "native_view": "/mnt/UDISK/.stock-first-fluidd-native-view",
            "target": "/usr/share/fluidd",
            "public_source": "/mnt/UDISK/.stock-first-fluidd-" + "7" * 64,
            "native_tree_sha256": reference_digest,
            "public_tree_sha256": "8" * 64,
        }
        registry = {"features": {"fluidd": {"presentation": presentation}}}
        mounts = mock.Mock()
        mounts.tree_digest.return_value = reference_digest
        mounts._read_mountinfo.return_value = ["partial mountinfo"]
        mounts.mount_targets.side_effect = lambda _info, path: (
            [{"fixture": True}] if path == presentation["native_view"] else [])

        with self.assertRaisesRegex(
                service.FeatureError, "incomplete mount pair"):
            service._verify_fluidd_native_reference(
                mounts, registry, "/target/usr/share/fluidd",
                "/target/rom/usr/share/fluidd", reference_digest)
        mounts.fluidd_mount_active.assert_not_called()

    def test_initial_install_uses_core_owned_recovery_server_source(self):
        lifecycle = service.FluiddLifecycle(str(self.app_root), self.recovery)
        with mock.patch.object(service, "_read_registry",
                               return_value=("registry", self.registry)), \
                mock.patch.object(service, "prepare_fluidd_files", return_value={}) as prepare, \
                mock.patch.object(service, "fluidd_presentation_metadata",
                                  return_value={"presentation": {"fixture": True}}) as metadata, \
                mock.patch.object(service, "activate_procd", return_value={"active": True}) as activate:
            result = lifecycle.install_and_activate(
                "official-fluidd.zip", confirm=lambda _message: True)
        self.assertEqual({"active": True}, result)
        self.assertEqual(service.RECOVERY_SERVER_REL,
                         os.path.relpath(prepare.call_args.kwargs["server_source"],
                                         self.app_root).replace(os.sep, "/"))
        self.assertFalse((self.app_root / pathlib.Path(service.SERVER_REL)).exists())
        self.assertEqual(self.recovery.transact_static_feature.call_args.kwargs[
            "feature_metadata"], {"presentation": {"fixture": True}})
        metadata.assert_called_once()
        activate.assert_called_once()

    def test_update_uses_core_owned_recovery_server_source(self):
        feature = {"version": "1.37.0",
                   "transaction_state": "disabled", "owned_paths": []}
        registry = {"features": dict(self.registry["features"], fluidd=feature)}
        lifecycle = service.FluiddLifecycle(str(self.app_root), self.recovery)
        with mock.patch.object(service, "_read_registry",
                               return_value=("registry", registry)), \
                mock.patch.object(service, "prepare_fluidd_files", return_value={}) as prepare, \
                mock.patch.object(service, "fluidd_presentation_metadata",
                                  return_value={"presentation": {"fixture": True}}) as metadata:
            self.assertTrue(lifecycle.update(
                "official-fluidd.zip", confirm=lambda _message: True))
        self.assertEqual(service.RECOVERY_SERVER_REL,
                         os.path.relpath(prepare.call_args.kwargs["server_source"],
                                         self.app_root).replace(os.sep, "/"))
        self.assertEqual(self.recovery.transact_static_feature.call_args.kwargs[
            "feature_metadata"], {"presentation": {"fixture": True}})
        metadata.assert_called_once()

    def test_active_update_restores_native_route_before_metadata_validation(self):
        feature = {"version": "1.37.0",
                   "transaction_state": "active", "owned_paths": []}
        registry = {"features": dict(self.registry["features"], fluidd=feature)}
        lifecycle = service.FluiddLifecycle(str(self.app_root), self.recovery)
        events = []

        def metadata(*_args, **_kwargs):
            events.append("metadata")
            self.assertEqual(events[0], "disabled")
            return {"presentation": {"fixture": True}}

        with mock.patch.object(service, "_read_registry",
                               return_value=("registry", registry)), \
                mock.patch.object(service, "disable_procd",
                                  side_effect=lambda *_args, **_kwargs:
                                  events.append("disabled") or True), \
                mock.patch.object(service, "_core_owned_source",
                                  return_value="core-source"), \
                mock.patch.object(service, "prepare_fluidd_files",
                                  return_value={}), \
                mock.patch.object(service, "fluidd_presentation_metadata",
                                  side_effect=metadata), \
                mock.patch.object(self.recovery, "transact_static_feature",
                                  side_effect=lambda *_args, **_kwargs:
                                  events.append("transaction") or True), \
                mock.patch.object(service, "activate_procd",
                                  side_effect=lambda *_args, **_kwargs:
                                  events.append("activated") or {"active": True}):
            self.assertEqual({"active": True}, lifecycle.update(
                "official-fluidd.zip", confirm=lambda _message: True))

        self.assertEqual(["disabled", "metadata", "transaction", "activated"],
                         events)

    def test_active_update_reactivates_if_metadata_preparation_fails(self):
        feature = {"version": "1.37.0",
                   "transaction_state": "active", "owned_paths": []}
        registry = {"features": dict(self.registry["features"], fluidd=feature)}
        lifecycle = service.FluiddLifecycle(str(self.app_root), self.recovery)
        with mock.patch.object(service, "_read_registry",
                               return_value=("registry", registry)), \
                mock.patch.object(service, "disable_procd", return_value=True), \
                mock.patch.object(service, "_core_owned_source",
                                  return_value="core-source"), \
                mock.patch.object(service, "prepare_fluidd_files", return_value={}), \
                mock.patch.object(service, "fluidd_presentation_metadata",
                                  side_effect=service.FeatureError("metadata rejected")), \
                mock.patch.object(service, "activate_procd",
                                  return_value={"active": True}) as activate, \
                mock.patch.object(self.recovery, "transact_static_feature") as transact:
            with self.assertRaisesRegex(service.FeatureError, "metadata rejected"):
                lifecycle.update("official-fluidd.zip",
                                 confirm=lambda _message: True)
        activate.assert_called_once()
        transact.assert_not_called()

    def test_fluidd_route_reuses_exact_registered_feature_bridge(self):
        feature_root = self.app_root / pathlib.Path(service.FEATURE_REL)
        feature_root.mkdir(parents=True, mode=0o700)
        server_path = feature_root / "server.py"
        server_bytes = b"registered Fluidd bridge source"
        server_path.write_bytes(server_bytes)
        os.chmod(server_path, 0o600)
        server_info = os.lstat(server_path)
        asset_path = feature_root / "www" / "index.html"
        asset_path.parent.mkdir(mode=0o700)
        asset_path.write_bytes(b"<html><head></head></html>")
        expected_tree = "a" * 64
        presentation = {
            "public_source": "/tmp/stock-first-fluidd-" + "b" * 64,
            "public_tree_sha256": expected_tree,
            "native_root": str(self.app_root / "native"),
            "native_view": str(self.app_root / "native-view"),
            "target": str(self.app_root / "target"),
            "native_tree_sha256": "c" * 64,
        }
        registry = {"features": {"fluidd": {
            "transaction_state": "active",
            "presentation": presentation,
            "owned_paths": [{
                "path": service.SERVER_REL,
                "uid": getattr(server_info, "st_uid", 0),
                "gid": getattr(server_info, "st_gid", 0),
                "mode": stat.S_IMODE(server_info.st_mode),
                "sha256": service.sha256_bytes(server_bytes),
            }],
        }}}
        server = mock.Mock()
        server.load_distribution.return_value = (
            str(feature_root), {}, {"index.html": str(asset_path)})
        server.AUTH_BRIDGE_PATH = "/__stock_first__/moonraker-http-auth-bridge.js"
        server.AUTH_BRIDGE_JS = "preserved feature bridge"
        server.DASHBOARD_CAMERA_PATH = "/__stock_first__/camera-dashboard-activation.js"
        server.DASHBOARD_CAMERA_JS = "camera activation fixture"
        mounts = mock.Mock()
        mounts.publish_public_tree.return_value = expected_tree

        with mock.patch.object(service, "_import", return_value=server) as imported, \
                mock.patch.object(service, "_load_fluidd_mounts", return_value=mounts):
            service._activate_fluidd_route(str(self.app_root), registry, presentation)

        imported.assert_called_once_with(str(server_path),
                                         "stock_first_fluidd_route_server")
        mounts.publish_public_tree.assert_called_once_with(
            {"index.html": b"<html><head></head></html>"},
            presentation["public_source"],
            "__stock_first__/moonraker-http-auth-bridge.js",
            b"preserved feature bridge", expected_digest=expected_tree,
            uid=0, gid=0,
            additional_files={
                "__stock_first__/camera-dashboard-activation.js":
                    b"camera activation fixture"})
        mounts.activate_fluidd.assert_called_once_with(
            presentation["native_root"], presentation["native_view"],
            presentation["public_source"], presentation["target"],
            presentation["native_tree_sha256"], expected_tree)


class ProcdServiceContractTests(unittest.TestCase):
    def test_normal_health_metadata_probe_does_not_hash_service_contents(self):
        observations = {
            "/etc": service.types.SimpleNamespace(
                st_mode=service.stat.S_IFDIR | 0o755, st_uid=0, st_gid=0),
            "/etc/init.d": service.types.SimpleNamespace(
                st_mode=service.stat.S_IFDIR | 0o755, st_uid=0, st_gid=0),
            "/etc/init.d/stock-first-fluidd": service.types.SimpleNamespace(
                st_mode=service.stat.S_IFREG | 0o755, st_uid=0, st_gid=0,
                st_nlink=1),
        }
        entry = {"path": "/etc/init.d/stock-first-fluidd", "type": "file",
                 "mode": 0o755, "uid": 0, "gid": 0, "sha256": "a" * 64}
        # Other lifecycle tests select feature profiles on this shared module;
        # pin Fluidd here so the exact registered path is deterministic under
        # full-suite ordering as well as when this test runs alone.
        with service.feature_profile("fluidd"), \
                mock.patch.object(service.os, "lstat",
                                  side_effect=lambda path: observations[path]), \
                mock.patch.object(service, "sha256_file",
                                  side_effect=AssertionError("health hashed service")):
            self.assertTrue(service._verify_procd_entry_metadata(entry))

    def test_feature_process_scan_reads_full_identity_only_for_matching_command(self):
        app_root = "/verified/install"
        expected = service._expected_argv(app_root, 4408)
        argv_by_pid = {"101": ["/usr/bin/unrelated-daemon"], "202": expected}
        record = {"pid": 202, "argv": expected, "uid": 0,
                  "executable": expected[0], "executable_sha256": None}
        with mock.patch.object(service.os, "listdir", return_value=["101", "202"]), \
                mock.patch.object(service, "_proc_argv",
                                  side_effect=lambda pid, _root: argv_by_pid[str(pid)]) as read_argv, \
                mock.patch.object(service, "_proc_record", return_value=record) as read_identity:
            matches = service._find_processes(
                app_root, 4408, verify_executable_content=False)
        self.assertEqual(matches, [record])
        self.assertEqual(read_argv.call_count, 2)
        read_identity.assert_called_once_with(
            202, "/proc", verify_executable_content=False, argv=expected)

    def test_metadata_process_record_does_not_hash_executable_image(self):
        stat_fields = ["0"] * 20
        stat_fields[0] = "S"
        stat_fields[19] = "42"
        files = {
            "/fixture/proc/202/stat": "202 (python3) " + " ".join(stat_fields),
            "/fixture/proc/202/status": "Name:\tpython3\nUid:\t0\t0\t0\t0\n",
            "/fixture/proc/sys/kernel/random/boot_id":
                "01234567-89ab-cdef-0123-456789abcdef\n",
        }

        def open_fixture(path, mode="r", **_kwargs):
            value = files[path]
            return io.BytesIO(value) if "b" in mode else io.StringIO(value)

        with mock.patch.object(service, "_proc_argv",
                                return_value=["/usr/bin/python3"]), \
                mock.patch.object(service.os.path, "realpath",
                                  return_value="/usr/bin/python3"), \
                mock.patch("builtins.open", side_effect=open_fixture), \
                mock.patch.object(service, "sha256_file",
                                  side_effect=AssertionError("process image hash")) as digest:
            record = service._proc_record(
                202, "/fixture/proc", verify_executable_content=False)
        self.assertEqual(record["executable"], "/usr/bin/python3")
        self.assertIsNone(record["executable_sha256"])
        digest.assert_not_called()

    def test_fluidd_route_health_uses_live_mount_identity_without_tree_hashes(self):
        registry = {"features": {"fluidd": {
            "transaction_state": "active",
            "presentation": {"native_view": "/native-view",
                             "public_source": "/full-fluidd",
                             "target": "/usr/share/fluidd",
                             "native_tree_sha256": "a" * 64,
                             "public_tree_sha256": "b" * 64},
        }}}
        mounts = mock.Mock()
        mounts.fluidd_mount_active.return_value = True
        response = mock.MagicMock()
        response.status = 200
        response.headers = {"Content-Type": "text/html"}
        response.__enter__.return_value = response
        with mock.patch.object(service, "_load_fluidd_mounts",
                                return_value=mounts) as load_mounts, \
                mock.patch.object(service, "_find_fluidd_route_supervisors",
                                  return_value=[{"pid": 1}]) as route_processes, \
                mock.patch.object(service.urllib.request, "urlopen",
                                  return_value=response):
            self.assertTrue(service._fluidd_route_is_healthy(
                service.INSTALL_ROOT, object(), registry, verify_content=False))
        route_processes.assert_called_once_with(
            service.INSTALL_ROOT, verify_executable_content=False)
        load_mounts.assert_called_once_with(
            service.INSTALL_ROOT, registry, verify_content=False)
        mounts.fluidd_mount_active.assert_called_once_with(
            "/native-view", "/full-fluidd", "/usr/share/fluidd",
            expected_native_digest=None, expected_full_digest=None)

    def test_metadata_health_checks_owned_helper_without_hashing_content(self):
        with tempfile.TemporaryDirectory() as directory:
            app_root = pathlib.Path(directory)
            owned = app_root / "scripts" / "stock-first-reference.py"
            owned.parent.mkdir()
            owned.write_bytes(b"verified earlier in the transaction")
            info = owned.lstat()
            registry = {"features": {"stock-first-core": {"owned_paths": [{
                "path": "scripts/stock-first-reference.py",
                "mode": service.stat.S_IMODE(info.st_mode),
                "uid": info.st_uid, "gid": info.st_gid,
                "sha256": "a" * 64,
            }]}}}
            with mock.patch.object(service, "sha256_file",
                                    side_effect=AssertionError("unexpected content hash")) as digest:
                result = service._core_owned_source(
                    registry, str(app_root), "scripts/stock-first-reference.py",
                    verify_content=False)
            self.assertEqual(result, str(owned))
            digest.assert_not_called()

    def test_metadata_health_checks_reject_symlinked_core_helper_parent(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            app_root = root / "app"
            outside = root / "outside"
            app_root.mkdir()
            outside.mkdir()
            helper = outside / "helper.py"
            helper.write_bytes(b"not followed")
            (app_root / "scripts").symlink_to(outside, target_is_directory=True)
            info = helper.lstat()
            registry = {"features": {"stock-first-core": {"owned_paths": [{
                "path": "scripts/helper.py", "mode": service.stat.S_IMODE(info.st_mode),
                "uid": info.st_uid, "gid": info.st_gid, "sha256": "a" * 64,
            }]}}}
            with self.assertRaises(service.FeatureError):
                service._core_owned_source(
                    registry, str(app_root), "scripts/helper.py",
                    verify_content=False)

    def test_camera_user_health_uses_metadata_registry_and_helper_scope(self):
        lifecycle = object.__new__(service.CameraLifecycle)
        lifecycle.app_root = service.INSTALL_ROOT
        lifecycle.bootstrap = service.types.ModuleType("fixture_bootstrap")
        webcam = mock.Mock()
        webcam.verify_owned.return_value = True
        registry = {"features": {"camera": {"webcam": {"name": "k2plus"}}}}
        with mock.patch.object(service.FluiddLifecycle, "health", return_value=True), \
                mock.patch.object(service, "_read_registry_metadata",
                                  return_value=("registry", registry)) as read_metadata, \
                mock.patch.object(service, "_read_registry",
                                  side_effect=AssertionError("full registry audit on health")), \
                mock.patch.object(service, "_read_camera_identity",
                                  return_value={"owner_id": "owner"}), \
                mock.patch.object(service.CameraLifecycle, "_webcam_client",
                                  return_value=webcam) as webcam_client:
            with service.feature_profile("camera"):
                self.assertTrue(lifecycle._camera_health())
        read_metadata.assert_called_once_with(lifecycle.bootstrap, lifecycle.app_root)
        webcam_client.assert_called_once_with(
            registry, verify_content=False, timeout=0.75)
        webcam.verify_owned.assert_called_once_with("owner", {"name": "k2plus"})

    def test_activation_readiness_uses_lightweight_feature_and_mount_checks(self):
        manager = mock.Mock()
        manager.bootstrap = object()
        registry = {"features": {"fluidd": {
            "transaction_state": "active",
            "service_resources": [
                {"path": path} for path in service.procd_resource_paths(True)],
        }}}
        with mock.patch.object(service, "_read_registry_metadata",
                                return_value=("registry", registry)), \
                mock.patch.object(service, "_verify_feature_scope") as verify_scope, \
                mock.patch.object(service, "_verify_procd_entry_metadata",
                                  return_value=True) as verify_resources, \
                mock.patch.object(service, "_fluidd_route_is_healthy",
                                  return_value=True) as route_health:
            self.assertTrue(service.procd_health(
                service.INSTALL_ROOT, manager.bootstrap, manager))
        verify_scope.assert_called_once_with(
            manager, "fluidd", verify_content=False,
            verify_recovery_support=False,
            validated_registry=registry)
        self.assertEqual(verify_resources.call_count, 3)
        route_health.assert_called_once_with(
            service.INSTALL_ROOT, manager.bootstrap, registry,
            verify_content=False)

    def test_user_health_check_is_lightweight_and_checks_live_route(self):
        manager = mock.Mock()
        registry = {"features": {"fluidd": {
            "transaction_state": "active",
            "service_resources": [
                {"path": path} for path in service.procd_resource_paths(True)],
        }}}
        with mock.patch.object(service, "_read_registry_metadata",
                                return_value=("registry", registry)), \
                mock.patch.object(service, "_verify_feature_scope") as verify_scope, \
                mock.patch.object(service, "_verify_procd_entry_metadata",
                                  return_value=True) as verify_resources, \
                mock.patch.object(service, "_fluidd_route_is_healthy",
                                  return_value=True) as route_health:
            self.assertTrue(service.procd_health(
                service.INSTALL_ROOT, manager.bootstrap, manager))
        verify_scope.assert_called_once_with(
            manager, "fluidd", verify_content=False,
            verify_recovery_support=False,
            validated_registry=registry)
        self.assertEqual(verify_resources.call_count, 3)
        route_health.assert_called_once_with(
            service.INSTALL_ROOT, manager.bootstrap, registry,
            verify_content=False)

    def test_post_transaction_health_reuses_verified_content_and_checks_live_route(self):
        mount_identity = {"device": 77, "mount": {"mount_id": "42"}}
        registry = {"features": {"fluidd": {
            "transaction_state": "active",
            "service_resources": [
                {"path": path} for path in service.procd_resource_paths(True)],
        }}}
        bootstrap = mock.Mock()
        bootstrap._update_mount_identity.return_value = mount_identity
        with mock.patch.object(service, "_read_registry_metadata",
                                side_effect=AssertionError("verified snapshot must be reused")) as metadata, \
                mock.patch.object(service, "_read_registry") as full_registry, \
                mock.patch.object(service, "_verify_feature_scope",
                                  side_effect=AssertionError("scope was verified before readiness")), \
                mock.patch.object(service, "_verify_procd_entry_metadata",
                                  return_value=True) as verify_resources, \
                mock.patch.object(service, "_fluidd_route_is_healthy",
                                  return_value=True) as route_health:
            self.assertTrue(service.procd_health(
                service.INSTALL_ROOT, bootstrap,
                verified_transaction=True, validated_registry=registry,
                verified_mount_identity=mount_identity))
        metadata.assert_not_called()
        full_registry.assert_not_called()
        verify_resources.assert_not_called()
        route_health.assert_called_once_with(
            service.INSTALL_ROOT, mock.ANY, registry, verify_content=False)
        bootstrap._update_mount_identity.assert_called_once_with(
            os.path.dirname(os.path.abspath(service.INSTALL_ROOT)))

    def test_post_transaction_health_rejects_changed_mount_identity(self):
        mount_identity = {"device": 77, "mount": {"mount_id": "42"}}
        manager = mock.Mock()
        manager.bootstrap._update_mount_identity.return_value = {
            "device": 78, "mount": {"mount_id": "43"}}
        registry = {"features": {"mainsail": {
            "transaction_state": "active",
            "service_resources": [
                {"path": path} for path in service.procd_resource_paths(True)],
        }}}
        with service.feature_profile("mainsail"), \
                mock.patch.object(service, "_read_registry_metadata",
                                  side_effect=AssertionError("stale snapshot must not be used")), \
                mock.patch.object(service, "_find_processes",
                                  side_effect=AssertionError("stale snapshot must not be probed")):
            self.assertFalse(service.procd_health(
                service.INSTALL_ROOT, manager.bootstrap, manager,
                verified_transaction=True, validated_registry=registry,
                verified_mount_identity=mount_identity))

    def test_readiness_reuses_verified_package_only_for_transaction(self):
        mount = {"device": 77}
        core = mock.Mock()
        core._update_mount_identity.return_value = mount
        with service.feature_profile("mainsail"):
            registry = {"features": {"mainsail": {
                "transaction_state": "active",
                "service_resources": [
                    {"path": path} for path in service.procd_resource_paths(True)]}}}
        with service.feature_profile("mainsail"), \
                mock.patch.object(service, "_package_sha_from_feature",
                                  side_effect=AssertionError("repeated manifest read")), \
                mock.patch.object(service, "probe_health", return_value=False) as probe:
            self.assertFalse(service.procd_health(
                service.INSTALL_ROOT, core, verified_transaction=True,
                validated_registry=registry, verified_mount_identity=mount,
                expected_package_sha256="a" * 64))
            probe.assert_called_once_with(service.RUNTIME_PORT, "a" * 64)
            self.assertFalse(service.procd_health(
                service.INSTALL_ROOT, core, verified_transaction=True,
                validated_registry=registry, verified_mount_identity=mount,
                expected_package_sha256="invalid"))
            self.assertEqual(probe.call_count, 1)

    def test_verified_transaction_health_requires_transaction_context(self):
        cases = ((None, {"device": 1}),
                 ({}, None))
        for registry, mount_identity in cases:
            with self.subTest(registry=registry is not None,
                              mount_identity=mount_identity is not None):
                with mock.patch.object(service, "_read_registry_metadata",
                                       side_effect=AssertionError("no read is needed")), \
                        mock.patch.object(service, "_read_registry",
                                          side_effect=AssertionError("full read is forbidden")):
                    self.assertFalse(service.procd_health(
                        service.INSTALL_ROOT, object(),
                        verified_transaction=True, validated_registry=registry,
                        verified_mount_identity=mount_identity))

    def test_activation_health_reuses_post_verified_registry_with_live_process_probe(self):
        manager = mock.Mock()
        mount_identity = {"device": 77, "mount": {"mount_id": "42"}}
        manager.bootstrap._update_mount_identity.return_value = mount_identity
        with service.feature_profile("mainsail"):
            registry = {"features": {"mainsail": {
                "transaction_state": "active",
                "service_resources": [
                    {"path": path} for path in service.procd_resource_paths(True)],
            }}}
            processes = [{
                "argv": ["server", str(service.RUNTIME_PORT)],
                "executable": os.path.realpath(sys.executable),
            }]
        with service.feature_profile("mainsail"), \
                mock.patch.object(service, "_read_registry_metadata",
                                  side_effect=AssertionError("activation snapshot must be reused")), \
                mock.patch.object(service, "_verify_feature_scope",
                                  side_effect=AssertionError("scope was verified before readiness")), \
                mock.patch.object(service, "_verify_procd_entry_metadata",
                                  side_effect=AssertionError("resources were verified before polling")), \
                mock.patch.object(service, "_package_sha_from_feature",
                                  return_value="a" * 64), \
                mock.patch.object(service, "_find_processes", return_value=processes) as find, \
                mock.patch.object(service, "probe_health", return_value=True) as probe:
            self.assertTrue(service.procd_health(
                service.INSTALL_ROOT, manager.bootstrap, manager,
                verified_transaction=True, validated_registry=registry,
                verified_mount_identity=mount_identity))
        find.assert_called_once_with(
            service.INSTALL_ROOT, None, "/proc", procd=True,
            verify_executable_content=False)
        probe.assert_called_once_with(4409, "a" * 64)

    def test_all_service_managed_features_use_the_same_light_health_scope(self):
        for feature_id in ("fluidd", "mainsail", "camera"):
            with self.subTest(feature=feature_id), service.feature_profile(feature_id):
                manager = mock.Mock()
                manager.bootstrap = service.types.ModuleType("fixture_bootstrap")
                registry = {"features": {feature_id: {
                    "transaction_state": "active",
                    "service_resources": [
                        {"path": path} for path in service.procd_resource_paths(True)],
                }}}
                scope_patch = mock.patch.object(service, "_verify_feature_scope")
                process_scan_mock = None
                patches = [
                    mock.patch.object(service, "_read_registry_metadata",
                                      return_value=("registry", registry)),
                    mock.patch.object(service, "_verify_procd_entry_metadata",
                                      return_value=True),
                ]
                if feature_id == "fluidd":
                    patches.append(mock.patch.object(
                        service, "_fluidd_route_is_healthy", return_value=True))
                else:
                    process_scan_mock = mock.Mock(return_value=[{
                        "argv": ["server", str(service.RUNTIME_PORT)],
                        "executable": os.path.realpath(sys.executable),
                    }])
                    patches.extend((
                        mock.patch.object(service, "_package_sha_from_feature",
                                          return_value="a" * 64),
                        mock.patch.object(service, "_find_processes",
                                          new=process_scan_mock),
                        mock.patch.object(service, "probe_health", return_value=True),
                    ))
                with contextlib.ExitStack() as stack:
                    entered = [stack.enter_context(item) for item in patches]
                    scope = stack.enter_context(scope_patch)
                    self.assertTrue(service.procd_health(
                        service.INSTALL_ROOT, manager.bootstrap, manager))
                scope.assert_called_once_with(
                    manager, feature_id, verify_content=False,
                    verify_recovery_support=False,
                    validated_registry=registry)
                if process_scan_mock is not None:
                    process_scan_mock.assert_called_once_with(
                        service.INSTALL_ROOT, None, "/proc", procd=True,
                        verify_executable_content=False)

    def test_disable_publishes_registry_before_removing_verified_resources(self):
        manager = mock.Mock()
        manager.bootstrap.operation_lock.return_value = contextlib.nullcontext()
        manager.bootstrap.run_checker.return_value = 0
        manager.bootstrap.load_json_unique.return_value = {"phase": "prepared"}
        f = {"transaction_state": "active", "service_resources": [
            {"path": p} for p in service.PROCD_RESOURCES]}
        registry = {"features": {"fluidd": f}}
        changes = mock.Mock()
        scope_verify = mock.Mock()
        stopped_verify = mock.Mock()
        with mock.patch.object(service, "_read_registry", return_value=("registry", registry)), \
                mock.patch.object(service, "_verify_feature_scope", scope_verify), \
                mock.patch.object(service, "_verify_procd_stopped", stopped_verify), \
                mock.patch.object(service, "_verify_procd_entry"), \
                mock.patch.object(service, "_write_procd_journal", return_value="journal"), \
                mock.patch.object(service, "_call_procd", changes.procd), \
                mock.patch.object(service, "_set_procd_state", changes.publish), \
                mock.patch.object(service.os, "unlink", changes.remove), \
                mock.patch.object(service, "_replace_journal"), \
                mock.patch.object(service, "_clear_procd_journal"):
            self.assertTrue(service.disable_procd(
                service.INSTALL_ROOT, manager, confirm=lambda _: True))
        self.assertEqual([x[0] for x in changes.mock_calls],
                         ["procd", "publish", "remove", "remove", "remove"])
        self.assertEqual(changes.publish.call_args.args[-2:], (False, []))
        progress = [call.args[0] for call in manager.ui.progress.call_args_list]
        self.assertTrue(any("procd stop command" in item for item in progress))
        self.assertTrue(any("disable total" in item for item in progress))
        stopped_verify.assert_called_once_with(service.INSTALL_ROOT)
        scope_calls = scope_verify.call_args_list
        self.assertEqual(len(scope_calls), 2)
        self.assertEqual(scope_calls[0].kwargs, {})
        self.assertFalse(scope_calls[1].kwargs["verify_content"])
        self.assertFalse(scope_calls[1].kwargs["verify_recovery_support"])
        self.assertIs(scope_calls[1].kwargs["validated_registry"],
                      changes.publish.return_value)

    def test_fluidd_disable_stops_verified_instance_without_route_hook(self):
        core = mock.Mock()
        feature = {"presentation": {"target": "/usr/share/fluidd"}}
        runner = mock.Mock()
        with service.feature_profile("fluidd"):
            service._stop_fluidd_for_disable("/fixture", core, feature, runner)
        call = core._stop_fluidd_supervisor_preserving_route.call_args
        self.assertEqual(call.args[1:], ("/fixture", "/etc/init.d/stock-first-fluidd",
                                        feature, runner, 5))
        self.assertIs(call.args[0]._verify_procd_entry, service._verify_procd_entry)
        runner.assert_not_called()

    def test_fluidd_disable_recovery_accepts_only_absent_service(self):
        core = mock.Mock()
        runner = mock.Mock(return_value=mock.Mock(returncode=0, stdout="{}"))
        with service.feature_profile("fluidd"), mock.patch.object(
                service, "_find_fluidd_route_supervisors", return_value=[]):
            service._stop_fluidd_for_disable("/fixture", core, {}, runner, allow_stopped=True)
            runner.return_value.stdout = '{"stock-first-fluidd": {}}'
            with self.assertRaisesRegex(service.FeatureError, "identity is not verified"):
                service._stop_fluidd_for_disable("/fixture", core, {}, runner, allow_stopped=True)
        core._stop_fluidd_supervisor_preserving_route.assert_not_called()

    def test_procd_disable_timeout_recovers_journaled_prior_state(self):
        manager = mock.Mock()
        manager.bootstrap.operation_lock.return_value = contextlib.nullcontext()
        registry = {"features": {"fluidd": {
            "transaction_state": "active",
            "service_resources": [{"path": path} for path in service.PROCD_RESOURCES]}}}
        with service.feature_profile("fluidd"), \
                mock.patch.object(service, "_read_registry_metadata",
                                  return_value=("registry", registry)), \
                mock.patch.object(service, "_verify_feature_scope"), \
                mock.patch.object(service, "_verify_procd_entry"), \
                mock.patch.object(service, "_write_procd_journal",
                                  return_value="journal"), \
                mock.patch.object(service, "_call_procd",
                                  side_effect=subprocess.TimeoutExpired("procd", 5)) as call, \
                mock.patch.object(service, "recover_procd_transaction",
                                  return_value=True) as recover, \
                mock.patch.object(service.os.path, "lexists", return_value=True):
            with self.assertRaises(subprocess.TimeoutExpired):
                service.disable_procd(
                    service.INSTALL_ROOT, manager, confirm=lambda _message: True)
        call.assert_called_once_with("stop", runner=subprocess.run, timeout=5)
        recover.assert_called_once_with(
            service.INSTALL_ROOT, service.INSTALL_ROOT,
            runner=subprocess.run, health_wait=service.PROCD_HEALTH_TIMEOUT)

    def test_procd_loads_bootstrap_from_production_install_layout(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            installed = root / "bin" / "stock-first-bootstrap.py"
            installed.parent.mkdir()
            shutil.copyfile(ROOT / "scripts" / "stock-first-bootstrap.py", installed)
            core = service._load_bootstrap_module(str(root))
            self.assertEqual(pathlib.Path(core.__file__), installed)

    def test_activation_uses_written_journal_id_and_verifies_owned_process(self):
        manager = mock.Mock()
        manager.bootstrap.operation_lock.return_value = contextlib.nullcontext()
        manager.bootstrap.run_checker.return_value = 0
        manager.native_check.return_value = (True, "")
        recovery = mock.Mock()
        recovery.evaluate_static_uninstall_status.return_value = (True, "")
        moonraker = mock.Mock()
        moonraker.probe_native_runtime.return_value = True
        registry = {"features": {"fluidd": {"transaction_state": "disabled"}}}
        install_path = os.path.normpath(service.INSTALL_ROOT)
        with mock.patch.object(service, "INSTALL_ROOT", install_path), \
                mock.patch.object(service, "_read_registry", return_value=("registry", registry)), \
                mock.patch.object(service, "_import", side_effect=[recovery, moonraker]), \
                mock.patch.object(service, "_write_procd_journal", return_value="journal") as write, \
                mock.patch.object(service, "_write_procd_definition") as publish, \
                mock.patch.object(service, "_make_procd_links"), \
                mock.patch.object(service, "_set_procd_state"), \
                mock.patch.object(service, "_replace_journal"), \
                mock.patch.object(service, "_clear_procd_journal"), \
                mock.patch.object(service, "_call_procd"), \
                mock.patch.object(service, "_verify_feature_scope", return_value={
                    "features": {"fluidd": {"service_resources": [
                        {"path": path} for path in service.procd_resource_paths(True)]}}
                }) as verify_scope, \
                mock.patch.object(service, "_verify_procd_entry_metadata"), \
                mock.patch.object(service, "procd_health", return_value=True) as health:
            manager.bootstrap.load_json_unique.side_effect = lambda _: dict(write.call_args.args[2])
            self.assertTrue(service.activate_procd(install_path, manager,
                                                  confirm=lambda _: True))
        self.assertEqual(publish.call_args.args[2], write.call_args.args[2]["transaction"])
        verify_scope.assert_any_call(manager, "fluidd")
        health.assert_called_once_with(
            install_path, manager.bootstrap, manager,
            verified_transaction=True,
            validated_registry=verify_scope.return_value,
            verified_mount_identity=manager.bootstrap._update_mount_identity.return_value,
            expected_package_sha256=None)
        progress = [call.args[0] for call in manager.ui.progress.call_args_list]
        self.assertTrue(any("procd start command" in item for item in progress))
        self.assertTrue(any("service readiness" in item and "health checks" in item
                            for item in progress))
        self.assertTrue(any("enable total" in item for item in progress))
        moonraker.probe_native_runtime.assert_called_once_with(timeout=1.0)
        moonraker.inspect_installed.assert_not_called()

    def test_activation_fails_closed_when_native_api_is_unready(self):
        manager = mock.Mock()
        manager.bootstrap.operation_lock.return_value = contextlib.nullcontext()
        manager.native_check.return_value = (True, "")
        recovery = mock.Mock()
        recovery.evaluate_static_uninstall_status.return_value = (True, "")
        moonraker = mock.Mock()
        moonraker.probe_native_runtime.return_value = False
        registry = {"features": {"fluidd": {"transaction_state": "disabled"}}}
        install_path = os.path.normpath(service.INSTALL_ROOT)
        with mock.patch.object(service, "INSTALL_ROOT", install_path), \
                mock.patch.object(service, "_read_registry", return_value=("registry", registry)), \
                mock.patch.object(service, "_import", side_effect=[recovery, moonraker]), \
                mock.patch.object(service, "_write_procd_journal") as write_journal:
            with self.assertRaisesRegex(service.FeatureError, "ready native Moonraker API"):
                service.activate_procd(install_path, manager,
                                       confirm=lambda _: True)
        moonraker.probe_native_runtime.assert_called_once_with(timeout=1.0)
        moonraker.inspect_installed.assert_not_called()
        write_journal.assert_not_called()

    def test_supervised_command_matches_procd_process_lookup(self):
        definition = service.procd_init_bytes().decode("ascii")
        self.assertIn("--supervise-fluidd", definition)
        argv = ["/usr/bin/python3", "-B",
                os.path.join(service.INSTALL_ROOT, "scripts",
                             "stock-first-feature-service.py"),
                "--supervise-fluidd"]
        record = {"argv": argv, "uid": 0,
                  "executable": os.path.realpath("/usr/bin/python3")}
        with mock.patch.object(service.os, "listdir", return_value=["123"]), \
                mock.patch.object(service, "_proc_argv", return_value=argv) as process_argv, \
                mock.patch.object(service, "_proc_record", return_value=record) as process_record:
            self.assertEqual(len(service._find_fluidd_route_supervisors(
                service.INSTALL_ROOT, verify_executable_content=False)), 1)
        process_argv.assert_called_once_with(123, "/proc")
        process_record.assert_called_once_with(
            123, "/proc", verify_executable_content=False, argv=argv)

    def test_fluidd_supervisor_skips_republishing_an_already_healthy_route(self):
        class StopLoop(Exception):
            pass

        registry = {"features": {"fluidd": {
            "transaction_state": "active", "presentation": {"schema": 1}}}}
        with (service.feature_profile("fluidd"),
              mock.patch.object(service, "_fluidd_service_enabled", return_value=True),
              mock.patch.object(service, "_wait_for_fluidd_dependencies", return_value=registry),
              mock.patch.object(service, "_load_bootstrap_module", return_value=object()),
              mock.patch.object(service, "_read_registry", return_value=("registry", registry)),
              mock.patch.object(service, "_fluidd_route_is_healthy", return_value=True),
              mock.patch.object(service, "_activate_fluidd_route") as activate,
              mock.patch.object(service.time, "sleep", side_effect=StopLoop)):
            with self.assertRaises(StopLoop):
                service.run_procd_fluidd()
        activate.assert_not_called()

    def test_fluidd_supervisor_activates_when_the_registered_route_is_unhealthy(self):
        class StopLoop(Exception):
            pass

        registry = {"features": {"fluidd": {
            "transaction_state": "active", "presentation": {"schema": 1}}}}
        with (service.feature_profile("fluidd"),
              mock.patch.object(service, "_fluidd_service_enabled", return_value=True),
              mock.patch.object(service, "_wait_for_fluidd_dependencies", return_value=registry),
              mock.patch.object(service, "_load_bootstrap_module", return_value=object()),
              mock.patch.object(service, "_read_registry", return_value=("registry", registry)),
              mock.patch.object(service, "_fluidd_route_is_healthy", return_value=False),
              mock.patch.object(service, "_activate_fluidd_route") as activate,
              mock.patch.object(service.time, "sleep", side_effect=StopLoop)):
            with self.assertRaises(StopLoop):
                service.run_procd_fluidd()
        activate.assert_called_once_with(
            service.INSTALL_ROOT, registry, registry["features"]["fluidd"]["presentation"])

    def test_init_definition_uses_native_procd_and_bounded_respawn(self):
        value = service.procd_init_bytes().decode("ascii")
        self.assertIn("#!/bin/sh /etc/rc.common", value)
        self.assertIn("USE_PROCD=1", value)
        self.assertIn("START=95", value)
        self.assertIn("STOP=10", value)
        self.assertIn("procd_set_param respawn 3600 5 5", value)
        self.assertIn(".stock-first-procd-transaction.json", value)
        self.assertIn(".stock-first-feature-lifecycle.json", value)
        self.assertIn("while [ ! -r /mnt/UDISK/stock-first-helper/scripts/stock-first-feature-service.py ]", value)
        self.assertIn("--supervise-fluidd", value)
        self.assertEqual(value.count("procd_open_instance"), 1)
        self.assertEqual(value.count("procd_close_instance"), 1)
        self.assertEqual(service.procd_resource_paths(True), (
            "/etc/init.d/stock-first-fluidd",
            "/etc/rc.d/S95stock-first-fluidd",
            "/etc/rc.d/K10stock-first-fluidd"))

    def test_camera_procd_waits_for_exact_route_recovery_before_supervising(self):
        with service.feature_profile("camera"):
            value = service.procd_init_bytes().decode("ascii")
        journal = "/mnt/UDISK/.stock-first-camera-nginx-transaction.json"
        self.assertIn("while [ -e {} ]; do sleep 2; done;".format(journal), value)
        self.assertNotIn("[ ! -e {} ] || return 0".format(journal), value)
        self.assertIn("--supervise-camera", value)

    def test_definition_is_bound_to_exact_supported_install_path(self):
        with self.assertRaisesRegex(service.FeatureError, "verified UDISK"):
            service.procd_init_bytes("/tmp/stock-first-helper")

    def test_startup_verifies_only_the_enabled_feature_before_use(self):
        registry = {"features": {"mainsail": {"transaction_state": "active"}}}
        recovery = mock.Mock()
        with (service.feature_profile("mainsail"),
              mock.patch.object(service, "_read_registry_metadata",
                                return_value=("registry", registry)),
              mock.patch.object(service, "_core_owned_source", return_value="recovery"),
              mock.patch.object(service, "_import", return_value=recovery),
              mock.patch.object(service, "_verify_feature_scope") as verify):
            self.assertIs(service._read_verified_startup_registry("core", "/app"), registry)
            recovery.RecoveryManager.assert_called_once_with("/app", None, bootstrap_module="core")
            verify.assert_called_once_with(recovery.RecoveryManager.return_value, "mainsail",
                                           validated_registry=registry)
            verify.side_effect = service.FeatureError("changed")
            with self.assertRaisesRegex(service.FeatureError, "changed"):
                service._read_verified_startup_registry("core", "/app")

    def test_startup_rejects_disabled_feature_before_loading_recovery(self):
        registry = {"features": {"fluidd": {"transaction_state": "disabled"}}}
        with (service.feature_profile("fluidd"),
              mock.patch.object(service, "_read_registry_metadata",
                                return_value=("registry", registry)),
              mock.patch.object(service, "_core_owned_source") as source):
            with self.assertRaisesRegex(service.FeatureError, "not enabled"):
                service._read_verified_startup_registry("core", "/app")
            source.assert_not_called()

    def test_dependency_wait_retries_temporary_tree_failure(self):
        delays = []
        results = iter((RuntimeError("mount pending"), None))
        def fake_registry(*_args):
            value = next(results)
            if value is not None:
                raise value
            return {"features": {"fluidd": {"transaction_state": "active"}}}
        server = type("Server", (), {"load_distribution": staticmethod(lambda _root: (None, {}, {}))})
        response = type("Response", (), {
            "status": 200, "read": staticmethod(lambda _size: b'{"result":{}}')})()
        with mock.patch.object(service, "_load_bootstrap_module", return_value=object()), \
                mock.patch.object(service, "_read_verified_startup_registry", side_effect=fake_registry), \
                mock.patch.object(service, "_import", return_value=server), \
                mock.patch.object(service.urllib.request, "urlopen",
                                  return_value=contextlib.nullcontext(response)), \
                mock.patch.object(service.os.path, "normpath", side_effect=lambda value: value):
            self.assertTrue(service._wait_for_fluidd_dependencies(
                service.INSTALL_ROOT, sleep_fn=delays.append))
        self.assertEqual(delays, [1.0])

    def test_dependency_wait_defers_while_procd_transaction_is_journaled(self):
        delays = []
        procd_path = os.path.join(os.path.dirname(service.INSTALL_ROOT),
                                  service.PROCD_JOURNAL)
        procd_checks = []

        def fake_exists(path):
            if path == procd_path:
                procd_checks.append(path)
                return len(procd_checks) == 1
            return False

        server = type("Server", (), {"load_distribution": staticmethod(
            lambda _root: (None, {}, {}))})
        response = type("Response", (), {
            "status": 200, "read": staticmethod(lambda _size: b'{"result":{}}')})()
        with mock.patch.object(service, "_load_bootstrap_module", return_value=object()), \
                mock.patch.object(service, "_read_verified_startup_registry", return_value={
                    "features": {"fluidd": {"transaction_state": "active"}}}), \
                mock.patch.object(service, "_import", return_value=server), \
                mock.patch.object(service.urllib.request, "urlopen",
                                  return_value=contextlib.nullcontext(response)), \
                mock.patch.object(service.os.path, "lexists", side_effect=fake_exists), \
                mock.patch.object(service.os.path, "normpath", side_effect=lambda value: value):
            self.assertTrue(service._wait_for_fluidd_dependencies(
                service.INSTALL_ROOT, sleep_fn=delays.append))
        self.assertEqual(delays, [1.0])
        self.assertEqual(len(procd_checks), 2)

    def test_dependency_wait_allows_only_verified_atomic_core_update_root(self):
        journal_path = os.path.join(os.path.dirname(service.INSTALL_ROOT),
                                    service.CORE_UPDATE_JOURNAL)
        stage_name = ".stock-first-update-fixture"
        stage_path = os.path.join(os.path.dirname(service.INSTALL_ROOT), stage_name)
        feature_digest = "a" * 64

        class VerifiedBootstrap:
            @staticmethod
            def secure_file(_path, exact_mode=None):
                if exact_mode != 0o600:
                    raise AssertionError("the core journal must be mode 0600")

            @staticmethod
            def load_json_unique(_path):
                return {"schema": 2, "stage": stage_name,
                        "previous": 101, "incoming": 202,
                        "feature_tree": feature_digest}

            @staticmethod
            def _update_tree_inode(path):
                return 101 if path == service.INSTALL_ROOT else 202

            @staticmethod
            def _feature_tree_digest(path):
                if path == os.path.join(service.INSTALL_ROOT, "features"):
                    return feature_digest
                return "b" * 64

        def fake_exists(path):
            return path in (journal_path,
                            os.path.join(service.INSTALL_ROOT, "features"))

        server = type("Server", (), {"load_distribution": staticmethod(
            lambda _root: (None, {}, {}))})
        response = type("Response", (), {
            "status": 200, "read": staticmethod(lambda _size: b'{"result":{}}')})()
        delays = []
        with mock.patch.object(service, "_load_bootstrap_module",
                                return_value=VerifiedBootstrap()), \
                mock.patch.object(service, "_read_verified_startup_registry", return_value={
                    "features": {"fluidd": {"transaction_state": "active"}}}), \
                mock.patch.object(service, "_import", return_value=server), \
                mock.patch.object(service.urllib.request, "urlopen",
                                  return_value=contextlib.nullcontext(response)), \
                mock.patch.object(service.os.path, "lexists", side_effect=fake_exists), \
                mock.patch.object(service.os.path, "normpath", side_effect=lambda value: value):
            self.assertTrue(service._wait_for_fluidd_dependencies(
                service.INSTALL_ROOT, sleep_fn=delays.append))
        self.assertEqual(delays, [])
        self.assertEqual(stage_path, os.path.join(
            os.path.dirname(service.INSTALL_ROOT), stage_name))

    def test_core_update_dependency_wait_rejects_mismatched_root_identity(self):
        class InvalidBootstrap:
            @staticmethod
            def secure_file(_path, exact_mode=None):
                return None

            @staticmethod
            def load_json_unique(_path):
                return {"schema": 2, "stage": ".stock-first-update-fixture",
                        "previous": 101, "incoming": 202,
                        "feature_tree": "a" * 64}

            @staticmethod
            def _update_tree_inode(path):
                return 999 if path == service.INSTALL_ROOT else 202

            @staticmethod
            def _feature_tree_digest(_path):
                return "a" * 64

        with tempfile.TemporaryDirectory(prefix="core-update-journal-gate-") as temp:
            install = pathlib.Path(temp) / "stock-first-helper"
            stage = pathlib.Path(temp) / ".stock-first-update-fixture"
            install.mkdir()
            stage.mkdir()
            (install / "features").mkdir()
            journal_path = pathlib.Path(temp) / service.CORE_UPDATE_JOURNAL
            journal_path.write_text("fixture", encoding="ascii")
            delays = []
            checks = []

            def exists(path):
                return path == os.path.join(
                    os.path.dirname(str(install)), service.CORE_UPDATE_JOURNAL)

            def stop_after_retry():
                checks.append(True)
                return len(checks) > 1

            with mock.patch.object(service, "INSTALL_ROOT", str(install)), \
                    mock.patch.object(service, "_load_bootstrap_module",
                                      return_value=InvalidBootstrap()), \
                    mock.patch.object(service.os.path, "lexists", side_effect=exists):
                self.assertFalse(service._wait_for_fluidd_dependencies(
                    str(install), sleep_fn=delays.append,
                    stop_requested=stop_after_retry))
            self.assertEqual(delays, [1.0])

    def test_webcam_removal_journal_blocks_camera_but_not_frontends(self):
        webcam_path = os.path.join(os.path.dirname(service.INSTALL_ROOT),
                                   service.CAMERA_WEBCAM_JOURNAL)
        server = type("Server", (), {"load_distribution": staticmethod(
            lambda _root: (None, {}, {}))})
        response = type("Response", (), {
            "status": 200, "read": staticmethod(lambda _size: b'{"result":{}}')})()

        def verify(feature_id):
            delays = []
            checks = []

            def fake_exists(path):
                if path == webcam_path:
                    checks.append(path)
                    return len(checks) == 1
                return False

            with service.feature_profile(feature_id), \
                    mock.patch.object(service, "_load_bootstrap_module", return_value=object()), \
                    mock.patch.object(service, "_read_verified_startup_registry", return_value={
                        "features": {feature_id: {"transaction_state": "active"}}}), \
                    mock.patch.object(service, "_import", return_value=server), \
                    mock.patch.object(service.urllib.request, "urlopen",
                                      return_value=contextlib.nullcontext(response)), \
                    mock.patch.object(service.os.path, "lexists", side_effect=fake_exists), \
                    mock.patch.object(service.os.path, "normpath", side_effect=lambda value: value):
                self.assertTrue(service._wait_for_fluidd_dependencies(
                    service.INSTALL_ROOT, sleep_fn=delays.append))
            return delays, checks

        self.assertEqual(verify("fluidd"), ([], []))
        self.assertEqual(verify("mainsail"), ([], []))
        camera_delays, camera_checks = verify("camera")
        self.assertEqual(camera_delays, [1.0])
        self.assertEqual(len(camera_checks), 2)

    def test_interrupted_disable_restores_exact_prior_service_and_boot_links(self):
        self._exercise_interrupted_procd_state("active", "disable")

    def test_interrupted_enable_returns_to_disabled_without_owned_resources(self):
        self._exercise_interrupted_procd_state("disabled", "enable")

    def test_interrupted_enable_repairs_registered_resources_before_rollback(self):
        service.configure_feature("camera")
        try:
            self._exercise_interrupted_procd_state(
                "disabled", "enable", published_active=True)
        finally:
            service.configure_feature("fluidd")

    def test_interrupted_camera_disable_completes_disabled_for_pending_removal(self):
        prior_profile = (service.FEATURE_ID, service.FEATURE_REL,
                         service.RUNTIME_PORT)
        service.configure_feature("camera")
        try:
            with tempfile.TemporaryDirectory(prefix="camera-removal-procd-recovery-") as temp:
                root = pathlib.Path(temp)
                app_root = root / "stock-first-helper"
                camera_dir = app_root / "features" / "camera"
                (app_root / "bin").mkdir(parents=True)
                camera_dir.mkdir(parents=True)
                init_dir = root / "etc" / "init.d"
                rc_dir = root / "etc" / "rc.d"
                init_dir.mkdir(parents=True)
                rc_dir.mkdir(parents=True)
                for patcher in (
                        mock.patch.object(service, "PROCD_INIT",
                                          str(init_dir / "stock-first-camera")),
                        mock.patch.object(service, "PROCD_START_LINK",
                                          str(rc_dir / "S97stock-first-camera")),
                        mock.patch.object(service, "PROCD_STOP_LINK",
                                          str(rc_dir / "K12stock-first-camera")),
                        mock.patch.object(service, "INSTALL_ROOT", str(app_root))):
                    patcher.start()
                    self.addCleanup(patcher.stop)
                owner_id = "12345678-1234-4234-8234-123456789abc"
                identity = {"schema": 1, "owner_id": owner_id,
                            "printer_host": "printer.local"}
                identity_path = camera_dir / "camera.json"
                identity_path.write_text(json.dumps(identity), encoding="ascii")
                os.chmod(identity_path, 0o600)
                paths = service.procd_resource_paths(True)
                init, start, stop = map(pathlib.Path, paths)
                init.parent.mkdir(parents=True, exist_ok=True)
                start.parent.mkdir(parents=True, exist_ok=True)
                init_bytes = service.procd_init_bytes(str(app_root))
                init.write_bytes(init_bytes)
                os.chmod(init, 0o755)
                os.symlink(service.PROCD_LINK_TARGET, start)
                os.symlink(service.PROCD_LINK_TARGET, stop)
                resources = [service._procd_entry(str(path))
                             for path in (init, start, stop)]
                webcam = {"owner_id": owner_id, "name": "Stock First Camera",
                          "entry": {"name": "Stock First Camera"}}
                camera = {"version": "1.9.15", "transaction_state": "active",
                          "owned_paths": [], "service_resources": resources,
                          "webcam": webcam}
                registry = {"schema": 1, "transaction_state": "committed",
                            "features": {
                                "stock-first-core": {"version": "0.3.25-dev",
                                    "transaction_state": "committed", "owned_paths": []},
                                "camera": camera}}
                registry_path = app_root / "ownership-registry.json"
                registry_path.write_text(json.dumps(registry), encoding="ascii")
                os.chmod(registry_path, 0o600)
                tx = "a" * 32
                procd_journal = {"schema": 1, "feature": "camera",
                                 "transaction": tx, "operation": "disable",
                                 "phase": "prepared",
                                 "prior_registry_digest": "b" * 64,
                                 "prior_feature": json.loads(json.dumps(camera))}
                procd_path = root / service.PROCD_JOURNAL
                procd_path.write_text(json.dumps(procd_journal), encoding="ascii")
                os.chmod(procd_path, 0o600)
                camera_journal = {"schema": 1, "transaction": "c" * 32,
                                  "operation": "remove", "owner_id": owner_id,
                                  "printer_host": "printer.local", "enabled": False,
                                  "create_if_missing": False}
                camera_journal_path = root / service.CAMERA_WEBCAM_JOURNAL
                camera_journal_path.write_text(json.dumps(camera_journal), encoding="ascii")
                os.chmod(camera_journal_path, 0o600)
                published = []

                def load_json(path):
                    path = str(path)
                    if path == str(procd_path):
                        return procd_journal
                    if path == str(camera_journal_path):
                        return camera_journal
                    if path == str(identity_path):
                        return identity
                    return registry

                fake_bootstrap = type("Bootstrap", (), {
                    "REGISTRY_NAME": "ownership-registry.json",
                    "secure_file": staticmethod(lambda *_args, **_kwargs: None),
                    "load_json_unique": staticmethod(load_json),
                    "validate_registry": staticmethod(lambda *_args: registry),
                    "validate_registry_data": staticmethod(lambda *_args, **_kwargs: True),
                    "validate_install_layout": staticmethod(lambda *_args, **_kwargs: True),
                    "sha256_file": staticmethod(service.sha256_file),
                    "registry_digest": staticmethod(lambda _value: "d" * 64),
                    "atomic_registry_update": staticmethod(
                        lambda *args: published.append(args[2])),
                    "canonical": staticmethod(lambda value: json.dumps(value).encode("ascii")),
                    "_sync_directory": staticmethod(lambda _path: None),
                })
                calls = []
                with mock.patch.object(service, "_import", return_value=fake_bootstrap), \
                        mock.patch.object(service, "configure_feature",
                                          side_effect=lambda _feature: None), \
                        mock.patch.object(service, "_call_procd",
                                          side_effect=lambda action, **_kwargs:
                                          calls.append(action)), \
                        mock.patch.object(service, "procd_init_bytes",
                                          return_value=init_bytes), \
                        mock.patch.object(service.os.path, "normpath",
                                          side_effect=lambda value: value):
                    self.assertTrue(service.recover_procd_transaction(
                        str(root), str(app_root), _camera_removal_pending=True))

                self.assertEqual(calls, ["stop"])
                self.assertEqual(published[-1]["features"]["camera"]["transaction_state"],
                                 "disabled")
                self.assertEqual(published[-1]["features"]["camera"]["service_resources"], [])
                self.assertFalse(any(os.path.lexists(path) for path in paths))
                self.assertFalse(procd_path.exists())
                self.assertTrue(camera_journal_path.exists())
        finally:
            service.configure_feature(prior_profile[0])

    def _exercise_interrupted_procd_state(self, prior_state, operation,
                                          published_active=False):
        with tempfile.TemporaryDirectory(prefix="stock-first-procd-recovery-") as temp:
            root = pathlib.Path(temp)
            app_root = root / "stock-first-helper"
            (app_root / "bin").mkdir(parents=True)
            udisk = app_root.parent
            init_dir = root / "etc" / "init.d"
            rc_dir = root / "etc" / "rc.d"
            init_dir.mkdir(parents=True)
            rc_dir.mkdir(parents=True)
            init = init_dir / "stock-first-fluidd"
            start = rc_dir / "S95stock-first-fluidd"
            stop = rc_dir / "K10stock-first-fluidd"
            init_bytes = service.procd_init_bytes()
            patchers = [
                mock.patch.object(service, "PROCD_INIT", str(init)),
                mock.patch.object(service, "PROCD_START_LINK", str(start)),
                mock.patch.object(service, "PROCD_STOP_LINK", str(stop)),
                mock.patch.object(service, "INSTALL_ROOT", str(app_root)),
                mock.patch.object(service, "_service_directory"),
                mock.patch.object(service, "procd_init_bytes",
                                  side_effect=lambda *_args: init_bytes),
                mock.patch.object(service.os.path, "normpath",
                                  side_effect=lambda value: value),
            ]
            for patcher in patchers:
                patcher.start()
                self.addCleanup(patcher.stop)
            prior_resources = []
            init.write_bytes(service.procd_init_bytes())
            os.chmod(init, 0o755)
            if prior_state == "active":
                prior_resources.append(service._procd_entry(str(init)))
                os.symlink(service.PROCD_LINK_TARGET, start)
                os.symlink(service.PROCD_LINK_TARGET, stop)
                prior_resources.extend((service._procd_entry(str(start)),
                                        service._procd_entry(str(stop))))
            prior = {"version": service.FEATURE_VERSION,
                     "transaction_state": prior_state,
                     "owned_paths": [], "service_resources": prior_resources}
            journal = {"schema": 1, "transaction": "1" * 32,
                       "operation": operation, "phase": "prepared",
                       "prior_registry_digest": "a" * 64,
                       "prior_feature": prior}
            journal_path = udisk / service.PROCD_JOURNAL
            journal_path.write_text(json.dumps(journal), encoding="ascii")
            os.chmod(journal_path, 0o600)
            published = dict(prior)
            if published_active:
                published["transaction_state"] = "active"
                published["service_resources"] = [
                    {"path": str(init), "mode": 0o755, "uid": 0, "gid": 0,
                     "type": "file", "sha256": hashlib.sha256(init_bytes).hexdigest()},
                    {"path": str(start), "mode": 0o777, "uid": 0, "gid": 0,
                     "type": "symlink", "target": service.PROCD_LINK_TARGET,
                     "sha256": hashlib.sha256(
                         service.PROCD_LINK_TARGET.encode("utf-8")).hexdigest()},
                    {"path": str(stop), "mode": 0o777, "uid": 0, "gid": 0,
                     "type": "symlink", "target": service.PROCD_LINK_TARGET,
                     "sha256": hashlib.sha256(
                         service.PROCD_LINK_TARGET.encode("utf-8")).hexdigest()},
                ]
                init.unlink()
            registry = {"schema": 1, "transaction_state": "committed",
                        "features": {
                            "stock-first-core": {"version": "0.3.4-dev",
                                "transaction_state": "committed", "owned_paths": []},
                            service.FEATURE_ID: published}}
            publication = []

            def publish_registry(*args):
                if published_active:
                    self.assertTrue(init.is_file())
                    self.assertTrue(start.is_symlink())
                    self.assertTrue(stop.is_symlink())
                publication.append(args[2])

            fake_bootstrap = type("Bootstrap", (), {
                "REGISTRY_NAME": "ownership-registry.json",
                "secure_file": staticmethod(lambda *_args, **_kwargs: None),
                "load_json_unique": staticmethod(
                    lambda path: journal if path == str(journal_path) else registry),
                "validate_registry_data": staticmethod(lambda *_args, **_kwargs: True),
                "validate_install_layout": staticmethod(lambda *_args, **_kwargs: True),
                "sha256_file": staticmethod(service.sha256_file),
                "registry_digest": staticmethod(lambda _value: "b" * 64),
                "atomic_registry_update": staticmethod(publish_registry),
                "canonical": staticmethod(lambda value: json.dumps(value).encode("ascii")),
                "_sync_directory": staticmethod(lambda _path: None),
            })
            calls = []

            def fake_procd(action, **_kwargs):
                if action == "start":
                    self.assertFalse(journal_path.exists())
                calls.append(action)

            with mock.patch.object(service, "_import", return_value=fake_bootstrap), \
                    mock.patch.object(service, "_call_procd", side_effect=fake_procd), \
                    mock.patch.object(service, "procd_health", return_value=True):
                self.assertTrue(service.recover_procd_transaction(
                    str(root), str(app_root)))
            self.assertEqual(calls, ["stop"] + (["start"] if prior_state == "active" else []))
            self.assertFalse(journal_path.exists())
            self.assertEqual(publication[-1]["features"][service.FEATURE_ID]["transaction_state"], prior_state)
            self.assertEqual(start.exists() or start.is_symlink(), prior_state == "active")
            self.assertEqual(stop.exists() or stop.is_symlink(), prior_state == "active")
            self.assertEqual(init.exists(), prior_state == "active")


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
        self.asset = (b"<!doctype html><html><head><title>fixture</title></head>"
                      b"<body><script src=\"/app.js\"></script></body></html>\n")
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
        bridge = ("<script src=\"{}\"></script>".format(
            fluidd_server.AUTH_BRIDGE_PATH).encode("ascii"))
        camera = ("<script src=\"{}\"></script>".format(
            fluidd_server.DASHBOARD_CAMERA_PATH).encode("ascii"))
        self.assertEqual(response.read(), self.asset.replace(
            b"</head>", bridge + camera + b"</head>"))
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
        self.independent = self.root / "approved-recovery-v4"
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
            "configure_feature": staticmethod(lambda _feature_id: None),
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
            "port": 4408,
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
            "port": 4408,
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
            "port": 4408,
        }
        with self.assertRaisesRegex(service.FeatureError, "identity changed"):
            self._run_recovery(phase="process-ready", operation="activate",
                               runtime=runtime, live=False)
        self.assertTrue(self.journal_path.exists())
        self.assertEqual(self.stops, [])


if __name__ == "__main__":
    unittest.main()
