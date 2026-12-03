import hashlib
import importlib.util
import json
import pathlib
import os
import shutil
import socket
import subprocess
import tempfile
import unittest
import zipfile
from unittest import mock


ROOT = pathlib.Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


service = load("mainsail_lifecycle_test", ROOT / "scripts/stock-first-feature-service.py")
bootstrap = load("mainsail_bootstrap_test", ROOT / "scripts/stock-first-bootstrap.py")
integrity = load("mainsail_integrity_test", ROOT / "scripts/integrity/stock-integrity-check.py")


class MainsailLifecycleProfileTests(unittest.TestCase):
    def setUp(self):
        service.configure_feature("mainsail")

    def test_exact_service_identity_and_resources(self):
        self.assertEqual(service.FEATURE_ID, "mainsail")
        self.assertEqual(service.FEATURE_VERSION, "2.19.0")
        self.assertEqual(service.RUNTIME_PORT, 4409)
        self.assertEqual(service.FEATURE_PROFILES["mainsail"]["port"], 4409)
        self.assertEqual(service.FEATURE_PROFILES["fluidd"]["port"], 4408)
        self.assertEqual(service.procd_resource_paths(True), (
            "/etc/init.d/stock-first-mainsail",
            "/etc/rc.d/S96stock-first-mainsail",
            "/etc/rc.d/K11stock-first-mainsail"))
        definition = service.procd_init_bytes()
        self.assertIn(b"--supervise-mainsail", definition)
        self.assertNotIn(b"--supervise-fluidd", definition)

    def test_mainsail_profile_context_restores_fluidd_defaults(self):
        service.configure_feature("fluidd")
        with service.feature_profile("mainsail"):
            self.assertEqual(service.FEATURE_ID, "mainsail")
            self.assertEqual(service.RUNTIME_PORT, 4409)
        self.assertEqual(service.FEATURE_ID, "fluidd")
        self.assertEqual(service.RUNTIME_PORT, 4408)

    def test_feature_package_is_separate_and_manifest_pinned(self):
        with tempfile.TemporaryDirectory(prefix="mainsail-package-fixture-") as temporary:
            archive = pathlib.Path(temporary) / "fixture.zip"
            with zipfile.ZipFile(archive, "w") as bundle:
                bundle.writestr("index.html", "<html><head></head><body></body></html>")
                bundle.writestr("assets/app.js", "fixture")
            digest = hashlib.sha256(archive.read_bytes()).hexdigest()
            files = service.prepare_fluidd_files(str(archive), digest)
            self.assertIn("features/mainsail/server.py", files)
            self.assertIn("features/mainsail/manifest.json", files)
            self.assertIn("features/mainsail/www/index.html", files)
            self.assertFalse(any(path.startswith("features/fluidd/") for path in files))
            manifest = json.loads(files["features/mainsail/manifest.json"][0])
            self.assertEqual(manifest["version"], "2.19.0")
            self.assertEqual(manifest["package_sha256"], digest)

    def test_exact_mainsail_service_registry_allowlist(self):
        target = "../init.d/stock-first-mainsail"
        resources = [
            {"path": "/etc/init.d/stock-first-mainsail", "type": "file",
             "sha256": hashlib.sha256(b"init").hexdigest(), "mode": 0o755,
             "uid": 0, "gid": 0},
            {"path": "/etc/rc.d/S96stock-first-mainsail", "type": "symlink",
             "target": target, "sha256": hashlib.sha256(target.encode()).hexdigest(),
             "mode": 0o777, "uid": 0, "gid": 0},
            {"path": "/etc/rc.d/K11stock-first-mainsail", "type": "symlink",
             "target": target, "sha256": hashlib.sha256(target.encode()).hexdigest(),
             "mode": 0o777, "uid": 0, "gid": 0},
        ]
        registry = {"schema": 1, "transaction_state": "committed", "features": {
            "mainsail": {"version": "2.19.0", "transaction_state": "active",
                         "owned_paths": [{"path": "features/mainsail/server.py",
                                          "sha256": "a" * 64, "mode": 0o600,
                                          "uid": 0, "gid": 0}],
                         "service_resources": resources}}}
        self.assertTrue(bootstrap.validate_registry_data(
            registry, str(ROOT / "unused-install"), verify_files=False))
        registry["features"]["mainsail"]["service_resources"][1]["path"] = "/etc/rc.local"
        with self.assertRaisesRegex(RuntimeError, "exact allowlist"):
            bootstrap.validate_registry_data(
                registry, str(ROOT / "unused-install"), verify_files=False)

    def test_fluidd_presentation_registry_is_exact_and_fixed(self):
        package = "1" * 64
        presentation = {
            "schema": 1,
            "native_root": "/usr/share/fluidd",
            "native_view": "/mnt/UDISK/.stock-first-fluidd-native-view",
            "target": "/usr/share/fluidd",
            "public_source": "/tmp/stock-first-fluidd-" + package,
            "native_tree_sha256": "2" * 64,
            "public_tree_sha256": "3" * 64,
            "package_sha256": package,
            "reference_identity_sha256": "4" * 64,
            "reference_manifest_sha256": "5" * 64,
        }
        registry = {"schema": 1, "transaction_state": "committed", "features": {
            "fluidd": {"version": "1.38.1", "transaction_state": "disabled",
                       "owned_paths": [{"path": "features/fluidd/server.py",
                                        "sha256": "a" * 64, "mode": 0o600,
                                        "uid": 0, "gid": 0}],
                       "presentation": presentation}}}
        self.assertTrue(bootstrap.validate_registry_data(
            registry, str(ROOT / "unused-install"), verify_files=False))
        registry["features"]["fluidd"]["presentation"]["target"] = "/etc/nginx"
        with self.assertRaisesRegex(RuntimeError, "presentation ownership"):
            bootstrap.validate_registry_data(
                registry, str(ROOT / "unused-install"), verify_files=False)

    def test_native_fluidd_integrity_uses_approved_rom_and_visible_tree(self):
        package = "1" * 64
        native = "2" * 64
        presentation = {
            "schema": 1, "native_root": "/usr/share/fluidd",
            "native_view": "/mnt/UDISK/.stock-first-fluidd-native-view",
            "target": "/usr/share/fluidd",
            "public_source": "/tmp/stock-first-fluidd-" + package,
            "native_tree_sha256": native, "public_tree_sha256": "3" * 64,
            "package_sha256": package, "reference_identity_sha256": "4" * 64,
            "reference_manifest_sha256": "5" * 64,
        }
        mount_module = mock.Mock()
        mount_module._read_mountinfo.return_value = "synthetic mountinfo"
        mount_module.mount_targets.return_value = []
        mount_module.tree_digest.return_value = native
        reference_module = mock.Mock()
        reference_module.validate_reference.return_value = {
            "manifest_sha256": "5" * 64,
            "firmware_identity_sha256": "4" * 64,
        }
        with mock.patch.object(integrity, "_load_owned_module",
                               side_effect=[mount_module, reference_module]):
            self.assertEqual(integrity.verify_fluidd_presentation(
                {"presentation": presentation}, str(ROOT / "synthetic-app")),
                "native-visible")
        self.assertEqual(mount_module.tree_digest.call_count, 2)

    def test_disabled_fluidd_cannot_leave_full_route_mounted(self):
        package = "1" * 64
        native = "2" * 64
        presentation = {
            "schema": 1, "native_root": "/usr/share/fluidd",
            "native_view": "/mnt/UDISK/.stock-first-fluidd-native-view",
            "target": "/usr/share/fluidd",
            "public_source": "/tmp/stock-first-fluidd-" + package,
            "native_tree_sha256": native, "public_tree_sha256": "3" * 64,
            "package_sha256": package, "reference_identity_sha256": "4" * 64,
            "reference_manifest_sha256": "5" * 64,
        }
        mount_module = mock.Mock()
        mount_module._read_mountinfo.return_value = "synthetic mountinfo"
        mount_module.mount_targets.side_effect = [[], [{"target": "/usr/share/fluidd"}]]
        mount_module.tree_digest.return_value = native
        reference_module = mock.Mock()
        reference_module.validate_reference.return_value = {
            "manifest_sha256": "5" * 64,
            "firmware_identity_sha256": "4" * 64,
        }
        with mock.patch.object(integrity, "_load_owned_module",
                               side_effect=[mount_module, reference_module]):
            with self.assertRaisesRegex(RuntimeError, "disabled Full Fluidd"):
                integrity.verify_fluidd_presentation(
                    {"transaction_state": "disabled",
                     "presentation": presentation},
                    str(ROOT / "synthetic-app"))

    @unittest.skipUnless(hasattr(os, "geteuid") and os.geteuid() == 0,
                         "secure service fixture requires root metadata")
    def test_integrity_checker_accepts_only_registered_mainsail_resources(self):
        target = "../init.d/stock-first-mainsail"
        init_path = "/etc/init.d/stock-first-mainsail"
        start_path = "/etc/rc.d/S96stock-first-mainsail"
        stop_path = "/etc/rc.d/K11stock-first-mainsail"
        resources = [
            {"path": init_path, "type": "file", "sha256": hashlib.sha256(b"init").hexdigest(),
             "mode": 0o755, "uid": 0, "gid": 0},
            *[{
                "path": path, "type": "symlink", "target": target,
                "sha256": hashlib.sha256(target.encode()).hexdigest(),
                "mode": 0o777, "uid": 0, "gid": 0,
            } for path in (start_path, stop_path)],
        ]
        with tempfile.TemporaryDirectory(prefix="mainsail-checker-") as temporary:
            registry_path = pathlib.Path(temporary) / "ownership-registry.json"
            registry_path.write_text(json.dumps({
                "schema": 1, "transaction_state": "committed", "features": {
                    "mainsail": {"version": "2.19.0", "transaction_state": "active",
                                 "owned_paths": [], "service_resources": resources},
                }}), encoding="ascii")
            os.chmod(registry_path, 0o600)
            metadata = {
                init_path: {"type": "file", "mode": 0o755, "uid": 0, "gid": 0,
                            "sha256": resources[0]["sha256"]},
                start_path: {"type": "symlink", "mode": 0o777, "uid": 0, "gid": 0,
                             "target": target},
                stop_path: {"type": "symlink", "mode": 0o777, "uid": 0, "gid": 0,
                            "target": target},
            }
            with mock.patch.object(integrity, "metadata", side_effect=metadata.get), \
                    mock.patch.object(integrity.os.path, "lexists", return_value=False):
                additions = integrity.registered_procd_additions(temporary)
                self.assertEqual(additions, {init_path, start_path, stop_path})
                registry = json.loads(registry_path.read_text(encoding="ascii"))
                registry["features"]["mainsail"]["service_resources"][1]["path"] = "/etc/rc.local"
                registry_path.write_text(json.dumps(registry), encoding="ascii")
                with self.assertRaisesRegex(RuntimeError, "exact allowlist"):
                    integrity.registered_procd_additions(temporary)

    @unittest.skipUnless(hasattr(os, "geteuid") and os.geteuid() == 0,
                         "secure service fixture requires root metadata")
    def test_exact_mainsail_process_health_and_shutdown(self):
        service.configure_feature("mainsail")
        with tempfile.TemporaryDirectory(prefix="mainsail-owned-service-") as temporary:
            app_root = pathlib.Path(temporary) / "stock-first-helper"
            feature_root = app_root / "features" / "mainsail"
            web_root = feature_root / "www"
            web_root.mkdir(parents=True, mode=0o700)
            for path in (app_root, app_root / "features", feature_root, web_root):
                os.chmod(path, 0o700)
            server_path = feature_root / "server.py"
            shutil.copyfile(ROOT / "features/mainsail/server.py", server_path)
            os.chmod(server_path, 0o600)
            index = b"<!doctype html><html><head></head><body></body></html>"
            (web_root / "index.html").write_bytes(index)
            os.chmod(web_root / "index.html", 0o600)
            manifest = {"schema": 1, "version": "2.19.0",
                        "package_sha256": service.EXPECTED_PACKAGE_SHA256,
                        "files": {"index.html": hashlib.sha256(index).hexdigest()}}
            manifest_path = feature_root / "manifest.json"
            manifest_path.write_text(json.dumps(manifest), encoding="ascii")
            os.chmod(manifest_path, 0o600)
            diagnostics = pathlib.Path(temporary) / "private-diagnostics"
            probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
            probe.listen(1)
            children = []

            def launch(*args, **kwargs):
                process = subprocess.Popen(*args, **kwargs)
                children.append(process)
                return process

            with self.assertRaisesRegex(service.FeatureError, "already in use"):
                service.start_process(
                    str(app_root), port=port, diagnostics_root=str(diagnostics),
                    popen=launch, timeout=5.0)
            self.assertEqual(children, [])
            probe.close()
            runtime = service.start_process(
                str(app_root), port=port, diagnostics_root=str(diagnostics),
                popen=launch, timeout=5.0)
            try:
                self.assertEqual(runtime["port"], port)
                self.assertTrue(service.health(runtime, str(app_root)))
            finally:
                service.stop_exact(runtime, str(app_root), timeout=3.0)
                children[0].wait(timeout=3.0)
            with self.assertRaises(service.FeatureError):
                service.health(runtime, str(app_root))

    def test_core_update_verifies_mainsail_on_port_4409(self):
        with tempfile.TemporaryDirectory(prefix="mainsail-core-health-") as temporary:
            install_root = pathlib.Path(temporary)
            feature_root = install_root / "features" / "mainsail"
            feature_root.mkdir(parents=True)
            manifest = {"version": "2.19.0", "package_sha256":
                        service.EXPECTED_PACKAGE_SHA256}
            (feature_root / "manifest.json").write_text(
                json.dumps(manifest), encoding="ascii")
            resource = {"path": "/etc/init.d/stock-first-mainsail",
                        "type": "file", "sha256": "a" * 64}
            registry = {"features": {"mainsail": {
                "transaction_state": "active", "service_resources": [resource]}}}
            response_payload = {"status": "ok", "feature": "mainsail",
                                **manifest}

            class Response:
                status = 200

                def __enter__(self):
                    return self

                def __exit__(self, *_args):
                    return None

                def read(self, _limit):
                    return json.dumps(response_payload).encode("ascii")

            urls = []

            def open_url(url, timeout):
                urls.append((url, timeout))
                return Response()

            calls = []
            with mock.patch.object(bootstrap.urllib.request, "urlopen", open_url):
                bootstrap.manage_registered_addon_services(
                    registry, "start", install_root=str(install_root),
                    runner=lambda argv, **_kwargs: calls.append(argv) or
                    type("Result", (), {"returncode": 0})())
            self.assertEqual(calls, [["/etc/init.d/stock-first-mainsail", "start"]])
            self.assertEqual(urls, [("http://127.0.0.1:4409/healthz", 1.0)])


if __name__ == "__main__":
    unittest.main()
