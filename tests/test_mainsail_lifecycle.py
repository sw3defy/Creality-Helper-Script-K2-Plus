import hashlib
import base64
import importlib.util
import urllib.request
import importlib.machinery
import json
import pathlib
import os
import shutil
import socket
import socketserver
import subprocess
import stat
import tempfile
import threading
import types
import unittest
import zipfile
import http.server
import http.client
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
mainsail_server = load("mainsail_server_test", ROOT / "features/mainsail/server.py")


class ScopedStockCheckTests(unittest.TestCase):
    def test_rom_reuse_is_limited_to_an_unchanged_readonly_mount(self):
        cache = {}
        def collect(path, entries, prefix):
            entries[path[len(prefix):]] = {"path": path}
        with mock.patch.object(integrity, "ROOTS", ("/native",)), \
                mock.patch.object(integrity, "collect", side_effect=collect) as scan, \
                mock.patch.object(integrity, "readonly_rom_identity",
                                  side_effect=["mount-a", "mount-a", "mount-a",
                                               "mount-b", "mount-b", None, None]):
            first = integrity.collect_rom_reference(cache)
            self.assertIs(integrity.collect_rom_reference(cache), first)
            self.assertIsNot(integrity.collect_rom_reference(cache), first)
            integrity.collect_rom_reference(cache)
            integrity.collect_rom_reference(cache)
            self.assertEqual(scan.call_count, 4)
            self.assertEqual(cache, {})

    def test_rom_mount_change_during_scan_fails_closed(self):
        with mock.patch.object(integrity, "ROOTS", ("/native",)), \
                mock.patch.object(integrity, "collect"), \
                mock.patch.object(integrity, "readonly_rom_identity",
                                  side_effect=["mount-a", "mount-b"]):
            with self.assertRaisesRegex(RuntimeError, "ROM mount changed"):
                integrity.collect_rom_reference({})

    def test_update_checker_rejects_changed_code(self):
        with tempfile.TemporaryDirectory() as root:
            checker = pathlib.Path(root) / "scripts/integrity/stock-integrity-check.py"
            checker.parent.mkdir(parents=True)
            checker.write_text("changed", encoding="utf-8")
            session = bootstrap.ScopedStockCheckSession(root, "0" * 64)
            with self.assertRaisesRegex(RuntimeError, "checker changed"):
                session.check(str(checker), [])


class MainsailNativeProxyTests(unittest.TestCase):
    def _start_frontend(self, upstream_port):
        root = pathlib.Path(tempfile.mkdtemp(prefix="mainsail-proxy-fixture-"))
        index = b"<!doctype html><html><head></head><body></body></html>"
        (root / "index.html").write_bytes(index)
        manifest = {"version": "2.19.0", "package_sha256": "a" * 64}
        handler = mainsail_server.make_handler(str(root), manifest,
                                               {"index.html": str(root / "index.html")})
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        server.daemon_threads = True
        server_thread = threading.Thread(target=server.serve_forever, daemon=True)
        server_thread.start()
        return root, server, server_thread

    @staticmethod
    def _close_server(server, thread):
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)

    def test_native_http_proxy_preserves_auth_and_forwards_once(self):
        received = []

        class NativeHandler(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                body = self.rfile.read(int(self.headers.get("Content-Length", "0")))
                received.append((self.command, self.path, body,
                                 self.headers.get("Authorization"),
                                 self.headers.get("Origin"),
                                 self.headers.get("X-Real-IP")))
                payload = b'{"result":{"accepted":true}}'
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def log_message(self, *_args):
                pass

        upstream = http.server.ThreadingHTTPServer(("127.0.0.1", 0), NativeHandler)
        upstream.daemon_threads = True
        upstream_thread = threading.Thread(target=upstream.serve_forever, daemon=True)
        upstream_thread.start()
        root = None
        frontend = frontend_thread = None
        try:
            root, frontend, frontend_thread = self._start_frontend(upstream.server_port)
            with mock.patch.object(mainsail_server, "MOONRAKER_PORT", upstream.server_port):
                connection = http.client.HTTPConnection("127.0.0.1", frontend.server_port,
                                                        timeout=3)
                body = b'{"script":"G28"}'
                connection.request("POST", "/printer/gcode/script?source=test",
                                   body=body, headers={
                                       "Authorization": "Bearer synthetic-session",
                                       "Origin": "http://printer.example:4409",
                                       "Content-Type": "application/json"})
                response = connection.getresponse()
                payload = response.read()
                connection.close()
            self.assertEqual(response.status, 200)
            self.assertEqual(json.loads(payload), {"result": {"accepted": True}})
            self.assertEqual(len(received), 1)
            method, path, forwarded_body, authorization, origin, real_ip = received[0]
            self.assertEqual(method, "POST")
            self.assertEqual(path, "/printer/gcode/script?source=test")
            self.assertEqual(forwarded_body, body)
            self.assertEqual(authorization, "Bearer synthetic-session")
            self.assertEqual(origin, "http://printer.example:4409")
            self.assertEqual(real_ip, "127.0.0.1")
        finally:
            if frontend is not None:
                self._close_server(frontend, frontend_thread)
            if root is not None:
                shutil.rmtree(root)
            self._close_server(upstream, upstream_thread)

    def test_native_websocket_proxy_upgrades_and_relays_json_rpc_once(self):
        requests = []

        class NativeWebSocketHandler(socketserver.BaseRequestHandler):
            def handle(self):
                buffer = bytearray()
                while not buffer.endswith(b"\r\n\r\n"):
                    piece = self.request.recv(1)
                    if not piece:
                        return
                    buffer.extend(piece)
                header_text = buffer.decode("latin-1")
                request_line, *header_lines = header_text.split("\r\n")
                headers = {}
                for line in header_lines:
                    if ":" in line:
                        name, value = line.split(":", 1)
                        headers[name.lower()] = value.strip()
                key = headers["sec-websocket-key"]
                accept = base64.b64encode(hashlib.sha1(
                    (key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode("ascii")
                ).digest()).decode("ascii")
                self.request.sendall((
                    "HTTP/1.1 101 Switching Protocols\r\n"
                    "Upgrade: websocket\r\nConnection: Upgrade\r\n"
                    "Sec-WebSocket-Accept: {}\r\n\r\n".format(accept)
                ).encode("ascii"))
                frame_header = self.request.recv(2)
                if len(frame_header) != 2:
                    return
                length = frame_header[1] & 0x7f
                if length == 126:
                    length = int.from_bytes(self.request.recv(2), "big")
                elif length == 127:
                    length = int.from_bytes(self.request.recv(8), "big")
                mask = self.request.recv(4)
                payload = bytearray()
                while len(payload) < length:
                    payload.extend(self.request.recv(length - len(payload)))
                decoded = bytes(byte ^ mask[index % 4]
                                for index, byte in enumerate(payload))
                requests.append((request_line, headers.get("origin"), decoded))
                reply = json.dumps({"jsonrpc": "2.0", "id": 71,
                                    "result": {"klippy_connected": True,
                                               "klippy_state": "ready"}}).encode("utf-8")
                self.request.sendall(bytes((0x81, len(reply))) + reply)

        upstream = socketserver.ThreadingTCPServer(("127.0.0.1", 0),
                                                    NativeWebSocketHandler)
        upstream.daemon_threads = True
        upstream_thread = threading.Thread(target=upstream.serve_forever, daemon=True)
        upstream_thread.start()
        root = None
        frontend = frontend_thread = None
        client = None
        try:
            root, frontend, frontend_thread = self._start_frontend(upstream.server_address[1])
            handler = frontend.RequestHandlerClass
            native_proxy = handler._proxy_websocket

            def proxy_to_fixture(instance, **_kwargs):
                return native_proxy(instance, upstream_port=upstream.server_address[1])

            with mock.patch.object(handler, "_proxy_websocket", proxy_to_fixture):
                client = socket.create_connection(("127.0.0.1", frontend.server_port), 3)
                client.settimeout(3)
                key = base64.b64encode(b"synthetic-websocket-key").decode("ascii")
                client.sendall((
                    "GET /websocket?client=test HTTP/1.1\r\n"
                    "Host: printer.example:4409\r\n"
                    "Origin: http://printer.example:4409\r\n"
                    "Upgrade: websocket\r\nConnection: keep-alive, Upgrade\r\n"
                    "Sec-WebSocket-Key: {}\r\nSec-WebSocket-Version: 13\r\n"
                    "Authorization: Bearer synthetic-session\r\n\r\n".format(key)
                ).encode("ascii"))
                response_head = bytearray()
                while not response_head.endswith(b"\r\n\r\n"):
                    response_head.extend(client.recv(1))
                self.assertIn(b"101 Switching Protocols", response_head)
                message = json.dumps({"jsonrpc": "2.0", "method": "server.info",
                                      "id": 71}).encode("utf-8")
                mask = b"abcd"
                masked = bytes(byte ^ mask[index % 4]
                               for index, byte in enumerate(message))
                client.sendall(bytes((0x81, 0x80 | len(message))) + mask + masked)
                first = client.recv(2)
                self.assertEqual(first[0], 0x81)
                length = first[1] & 0x7f
                if length == 126:
                    length = int.from_bytes(client.recv(2), "big")
                response_payload = bytearray()
                while len(response_payload) < length:
                    response_payload.extend(client.recv(length - len(response_payload)))
            response_json = json.loads(response_payload)
            self.assertEqual(response_json["id"], 71)
            self.assertTrue(response_json["result"]["klippy_connected"])
            self.assertEqual(len(requests), 1)
            self.assertEqual(requests[0][0], "GET /websocket?client=test HTTP/1.1")
            self.assertEqual(requests[0][1], "http://printer.example:4409")
            self.assertEqual(json.loads(requests[0][2])["method"], "server.info")
        finally:
            if client is not None:
                client.close()
            if frontend is not None:
                self._close_server(frontend, frontend_thread)
            if root is not None:
                shutil.rmtree(root)
            upstream.shutdown()
            upstream.server_close()
            upstream_thread.join(timeout=3)


class MainsailLifecycleProfileTests(unittest.TestCase):
    def setUp(self):
        service.configure_feature("mainsail")

    def test_exact_pinned_payload_comparison_is_path_digest_and_mode_scoped(self):
        payload = {
            "features/mainsail/server.py": (b"server", hashlib.sha256(b"server").hexdigest(), 0o600),
            "features/mainsail/www/index.html": (b"index", hashlib.sha256(b"index").hexdigest(), 0o600),
        }
        feature = {"version": "2.19.0", "owned_paths": [
            {"path": path, "sha256": entry[1], "mode": entry[2]}
            for path, entry in payload.items()]}
        self.assertTrue(service._feature_payload_matches_registry(
            feature, "mainsail", "2.19.0", payload))
        self.assertFalse(service._feature_payload_matches_registry(
            feature, "mainsail", "2.20.0", payload))
        altered = dict(payload)
        altered["features/mainsail/www/index.html"] = (
            b"changed", hashlib.sha256(b"changed").hexdigest(), 0o600)
        self.assertFalse(service._feature_payload_matches_registry(
            feature, "mainsail", "2.19.0", altered))
        altered_path = dict(payload)
        altered_path["features/mainsail/extra.js"] = (
            b"extra", hashlib.sha256(b"extra").hexdigest(), 0o600)
        self.assertFalse(service._feature_payload_matches_registry(
            feature, "mainsail", "2.19.0", altered_path))

    def test_identical_pinned_update_skips_stop_and_republication(self):
        payload = {
            "features/mainsail/server.py": (b"server", hashlib.sha256(b"server").hexdigest(), 0o600),
            "features/mainsail/manifest.json": (b"manifest", hashlib.sha256(b"manifest").hexdigest(), 0o600),
        }
        feature = {"version": "2.19.0", "transaction_state": "active",
                   "owned_paths": [
                       {"path": path, "sha256": entry[1], "mode": entry[2]}
                       for path, entry in payload.items()]}
        registry = {"features": {"mainsail": feature}}
        recovery = mock.Mock()
        recovery.bootstrap.operation_lock.return_value = mock.MagicMock()
        lifecycle = service.MainsailLifecycle(service.INSTALL_ROOT, recovery)
        with mock.patch.object(service, "_read_registry_metadata",
                                return_value=("registry", registry)), \
                mock.patch.object(service, "_verify_feature_scope"), \
                mock.patch.object(service, "_retained_frontend_component", return_value=(
                    {service.SERVER_REL: payload[service.SERVER_REL]}, {})), \
                mock.patch.object(service, "prepare_fluidd_files") as prepare, \
                mock.patch.object(service, "disable_procd") as disable, \
                mock.patch.object(service, "activate_procd") as activate:
            self.assertTrue(lifecycle.update("pinned-mainsail.zip",
                                             confirm=lambda _message: True))
        disable.assert_not_called()
        activate.assert_not_called()
        prepare.assert_not_called()
        recovery.bootstrap.operation_lock.assert_called_once_with(recovery.udisk_root)
        recovery._require_no_owned_exchange.assert_called_once_with()
        recovery.transact_static_feature.assert_not_called()
        recovery.ui.progress.assert_called_once()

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

    def test_operation_scope_uses_reference_manifest_without_full_tree_audit(self):
        package = "1" * 64
        presentation = {
            "schema": 1, "native_root": "/usr/share/fluidd",
            "native_view": "/mnt/UDISK/.stock-first-fluidd-native-view",
            "target": "/usr/share/fluidd",
            "public_source": "/tmp/stock-first-fluidd-" + package,
            "native_tree_sha256": "2" * 64, "public_tree_sha256": "3" * 64,
            "package_sha256": package, "reference_identity_sha256": "4" * 64,
            "reference_manifest_sha256": "5" * 64,
        }
        mount_module = mock.Mock()
        mount_module._read_mountinfo.return_value = "synthetic mountinfo"
        mount_module.mount_targets.return_value = []
        mount_module.tree_digest.return_value = "2" * 64
        reference_module = mock.Mock()
        reference_module.validate_reference_manifest.return_value = {
            "manifest_sha256": "5" * 64,
            "firmware_identity_sha256": "4" * 64,
        }
        with mock.patch.object(integrity, "_load_owned_module",
                               side_effect=[mount_module, reference_module]) as loader:
            self.assertEqual(integrity.verify_fluidd_presentation(
                {"presentation": presentation}, str(ROOT / "synthetic-app"),
                reference_scope="operation"), "native-visible")
        expected_reference = os.path.abspath(os.path.join(
            os.path.dirname(integrity.__file__), os.pardir,
            "stock-first-reference.py"))
        self.assertEqual(loader.call_args_list[1].args[0], expected_reference)
        self.assertTrue(loader.call_args_list[1].kwargs["package_component"])
        reference_module.validate_reference_manifest.assert_called_once()
        reference_module.validate_reference.assert_not_called()
        self.assertEqual(mount_module.tree_digest.call_count, 2)

    def test_core_update_checks_native_fluidd_view_without_scanning_addon(self):
        presentation = {
            "schema": 1, "native_root": "/usr/share/fluidd",
            "native_view": "/mnt/UDISK/.stock-first-fluidd-native-view",
            "target": "/usr/share/fluidd", "public_source": "/tmp/stock-first-fluidd-" + "1" * 64,
            "native_tree_sha256": "2" * 64, "public_tree_sha256": "3" * 64,
            "package_sha256": "1" * 64, "reference_identity_sha256": "4" * 64,
            "reference_manifest_sha256": "5" * 64,
        }
        mounts = mock.Mock()
        mounts._read_mountinfo.return_value = "synthetic mountinfo"
        mounts.mount_targets.side_effect = [[{"mount_options": "ro"}], [{"mount_options": "ro"}]]
        mounts.tree_digest.return_value = "2" * 64
        reference = mock.Mock()
        reference.validate_reference_manifest.return_value = {
            "manifest_sha256": "5" * 64, "firmware_identity_sha256": "4" * 64}
        source = types.SimpleNamespace(st_mode=stat.S_IFDIR | 0o755, st_uid=0, st_gid=0)
        with mock.patch.object(integrity, "_load_owned_module", side_effect=[mounts, reference]), \
                mock.patch.object(integrity, "_approved_fluidd_tree_digest", return_value="2" * 64), \
                mock.patch.object(integrity.os, "lstat", return_value=source):
            result = integrity.verify_fluidd_presentation(
                {"transaction_state": "active", "presentation": presentation},
                str(ROOT / "synthetic-app"), reference_scope="operation", core_update=True)
        self.assertEqual(result, "active")
        mounts.verify_bind.assert_called_once_with(presentation["public_source"],
                                                   presentation["target"], read_only=True)
        mounts.tree_digest.assert_called_once_with(presentation["native_view"])
        self.assertNotIn(mock.call(presentation["target"]), mounts.tree_digest.call_args_list)

    def test_approved_fluidd_inventory_matches_tree_digest(self):
        mounts = load("stock-first-mounts", ROOT / "scripts/stock-first-mounts.py")
        with tempfile.TemporaryDirectory() as temp:
            tree = pathlib.Path(temp) / "usr/share/fluidd"
            tree.mkdir(parents=True)
            (tree / "assets").mkdir()
            (tree / "assets/index.html").write_bytes(b"native")
            entries = []
            for path in (tree, tree / "assets", tree / "assets/index.html"):
                info = path.stat()
                entry = {"path": path.relative_to(tree.parents[2]).as_posix(),
                         "mode": stat.S_IMODE(info.st_mode), "uid": info.st_uid,
                         "gid": info.st_gid, "kind": "directory" if path.is_dir() else "file"}
                if path.is_file():
                    entry["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
                entries.append(entry)
            self.assertEqual(integrity._approved_fluidd_tree_digest({"rom_entries": entries}),
                             mounts.tree_digest(str(tree)))
            with self.assertRaises(RuntimeError):
                integrity._approved_fluidd_tree_digest({"rom_entries": entries + [entries[-1]]})

    def test_incoming_package_reference_helper_accepts_safe_archive_mode_only(self):
        with tempfile.TemporaryDirectory(prefix="incoming-reference-helper-") as temp:
            helper = pathlib.Path(temp) / "reference_helper.py"
            helper.write_text("VALUE = 'verified-package'\n")
            os.chmod(helper, 0o644)
            with self.assertRaisesRegex(RuntimeError, "component is insecure"):
                integrity._load_owned_module(str(helper), "strict_reference_helper")
            loaded = integrity._load_owned_module(
                str(helper), "incoming_reference_helper", package_component=True)
            self.assertEqual(loaded.VALUE, "verified-package")

            os.chmod(helper, 0o666)
            with self.assertRaisesRegex(RuntimeError, "component is insecure"):
                integrity._load_owned_module(
                    str(helper), "writable_reference_helper", package_component=True)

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
    def test_integrity_checker_accepts_only_registered_camera_resources(self):
        target = "../init.d/stock-first-camera"
        paths = ("/etc/init.d/stock-first-camera",
                 "/etc/rc.d/S97stock-first-camera",
                 "/etc/rc.d/K12stock-first-camera")
        resources = [
            {"path": paths[0], "type": "file",
             "sha256": hashlib.sha256(b"camera init").hexdigest(),
             "mode": 0o755, "uid": 0, "gid": 0},
            *[{
                "path": path, "type": "symlink", "target": target,
                "sha256": hashlib.sha256(target.encode()).hexdigest(),
                "mode": 0o777, "uid": 0, "gid": 0,
            } for path in paths[1:]],
        ]
        with tempfile.TemporaryDirectory(prefix="camera-checker-") as temporary:
            registry_path = pathlib.Path(temporary) / "ownership-registry.json"
            registry_path.write_text(json.dumps({
                "schema": 1, "transaction_state": "committed", "features": {
                    "camera": {"version": "1.9.15", "transaction_state": "active",
                               "owned_paths": [], "service_resources": resources},
                }}), encoding="ascii")
            os.chmod(registry_path, 0o600)
            metadata = {
                paths[0]: {"type": "file", "mode": 0o755, "uid": 0, "gid": 0,
                           "sha256": resources[0]["sha256"]},
                **{path: {"type": "symlink", "mode": 0o777, "uid": 0,
                          "gid": 0, "target": target} for path in paths[1:]},
            }
            with mock.patch.object(integrity, "metadata", side_effect=metadata.get), \
                    mock.patch.object(integrity.os.path, "lexists", return_value=False):
                self.assertEqual(integrity.registered_procd_additions(temporary),
                                 set(paths))
                registry = json.loads(registry_path.read_text(encoding="ascii"))
                registry["features"]["camera"]["service_resources"][1]["path"] = \
                    "/etc/rc.local"
                registry_path.write_text(json.dumps(registry), encoding="ascii")
                with self.assertRaisesRegex(RuntimeError, "exact allowlist"):
                    integrity.registered_procd_additions(temporary)

    @unittest.skipUnless(hasattr(os, "geteuid") and os.geteuid() == 0,
                         "secure service fixture requires root metadata")
    def test_integrity_checker_accepts_only_registered_timelapse_resources(self):
        target = "../init.d/stock-first-timelapse-standalone"
        paths = ("/etc/init.d/stock-first-timelapse-standalone",
                 "/etc/rc.d/S98stock-first-timelapse-standalone",
                 "/etc/rc.d/K13stock-first-timelapse-standalone")
        resources = [
            {"path": paths[0], "type": "file",
             "sha256": hashlib.sha256(b"timelapse-standalone init").hexdigest(),
             "mode": 0o755, "uid": 0, "gid": 0},
            *[{
                "path": path, "type": "symlink", "target": target,
                "sha256": hashlib.sha256(target.encode()).hexdigest(),
                "mode": 0o777, "uid": 0, "gid": 0,
            } for path in paths[1:]],
        ]
        with tempfile.TemporaryDirectory(prefix="timelapse-standalone-checker-") as temporary:
            registry_path = pathlib.Path(temporary) / "ownership-registry.json"
            registry_path.write_text(json.dumps({
                "schema": 1, "transaction_state": "committed", "features": {
                    "timelapse-standalone": {"version": "2.1.0", "transaction_state": "active",
                               "owned_paths": [], "service_resources": resources},
                }}), encoding="ascii")
            os.chmod(registry_path, 0o600)
            metadata = {
                paths[0]: {"type": "file", "mode": 0o755, "uid": 0, "gid": 0,
                           "sha256": resources[0]["sha256"]},
                **{path: {"type": "symlink", "mode": 0o777, "uid": 0,
                          "gid": 0, "target": target} for path in paths[1:]},
            }
            with mock.patch.object(integrity, "metadata", side_effect=metadata.get), \
                    mock.patch.object(integrity.os.path, "lexists", return_value=False):
                self.assertEqual(integrity.registered_procd_additions(temporary),
                                 set(paths))
                registry = json.loads(registry_path.read_text(encoding="ascii"))
                registry["features"]["timelapse-standalone"]["version"] = "unexpected"
                registry_path.write_text(json.dumps(registry), encoding="ascii")
                with self.assertRaisesRegex(RuntimeError, "Unrecognized Helper Script service owner"):
                    integrity.registered_procd_additions(temporary)
                registry["features"]["timelapse-standalone"]["version"] = "2.1.0"
                registry["features"]["timelapse-standalone"]["service_resources"][1]["path"] = \
                    "/etc/rc.local"
                registry_path.write_text(json.dumps(registry), encoding="ascii")
                with self.assertRaisesRegex(RuntimeError, "exact allowlist"):
                    integrity.registered_procd_additions(temporary)

    def _legacy_firmware_scope_fixture(self):
        rom = {
            path: {"type": "directory", "mode": 0o755, "uid": 0, "gid": 0}
            for path in integrity.ROOTS
        }
        rom["/etc/nginx/nginx.conf"] = {
            "type": "file", "mode": 0o644, "uid": 0, "gid": 0,
            "sha256": hashlib.sha256(b"stock nginx").hexdigest(),
        }
        firmware = {path: value for path, value in rom.items()
                    if not integrity.is_within(path, integrity.NGINX_ROOT)}
        return rom, firmware, dict(rom)

    def test_integrity_checker_accepts_legacy_reference_with_rom_checked_nginx_scope(self):
        rom, firmware, active = self._legacy_firmware_scope_fixture()
        expected = integrity.reconcile_reference_scope(
            rom, firmware, active, worker_identity=None)
        self.assertEqual(expected, rom)

    def test_legacy_scope_reconciliation_allows_roots_absent_from_both_snapshots(self):
        rom, firmware, active = self._legacy_firmware_scope_fixture()
        absent_root = "/etc/rc.local"
        rom.pop(absent_root)
        firmware.pop(absent_root)
        expected = integrity.reconcile_reference_scope(
            rom, firmware, active, worker_identity=None)
        self.assertEqual(expected, rom)

    def test_integrity_checker_recognizes_only_empty_nginx_worker_temp_directories(self):
        rom, firmware, active = self._legacy_firmware_scope_fixture()
        path = integrity.NGINX_RUNTIME_DIRECTORIES[0]
        entry = {"type": "directory", "mode": 0o700, "uid": 65534, "gid": 0}
        active[path] = entry
        info = types.SimpleNamespace(st_mode=stat.S_IFDIR | 0o700)
        with mock.patch.object(integrity.os, "lstat", return_value=info), \
                mock.patch.object(integrity.os, "listdir", return_value=[]):
            expected = integrity.reconcile_reference_scope(
                rom, firmware, active, worker_identity=(65534, 65534))
        self.assertEqual(expected[path], entry)

        active[path] = dict(entry, uid=0)
        with mock.patch.object(integrity.os, "lstat", return_value=info), \
                mock.patch.object(integrity.os, "listdir", return_value=[]):
            with self.assertRaisesRegex(RuntimeError, "Unverified native nginx runtime"):
                integrity.reconcile_reference_scope(
                    rom, firmware, active, worker_identity=(65534, 65534))

        active[path] = dict(entry, gid=65534)
        with mock.patch.object(integrity.os, "lstat", return_value=info), \
                mock.patch.object(integrity.os, "listdir", return_value=[]):
            with self.assertRaisesRegex(RuntimeError, "Unverified native nginx runtime"):
                integrity.reconcile_reference_scope(
                    rom, firmware, active, worker_identity=(65534, 65534))

    def test_integrity_checker_does_not_whitelist_unregistered_nginx_files(self):
        rom, firmware, active = self._legacy_firmware_scope_fixture()
        path = "/etc/nginx/unexpected.conf"
        active[path] = {"type": "file", "mode": 0o644, "uid": 0,
                        "gid": 0, "sha256": hashlib.sha256(b"unexpected").hexdigest()}
        expected = integrity.reconcile_reference_scope(
            rom, firmware, active, worker_identity=None)
        self.assertIn(path, set(active) - set(expected))

    def test_camera_nginx_receipt_original_must_match_rom(self):
        with tempfile.TemporaryDirectory(prefix="camera-nginx-rom-") as temporary:
            path = pathlib.Path(temporary) / "nginx.conf"
            path.write_bytes(b"approved ROM nginx bytes")
            integrity.verify_nginx_receipt_original(path.read_bytes(), str(path))
            with self.assertRaisesRegex(RuntimeError, "does not match the ROM"):
                integrity.verify_nginx_receipt_original(b"unapproved bytes", str(path))

    @unittest.skipUnless(hasattr(os, "geteuid") and os.geteuid() == 0,
                         "secure nginx ownership fixture requires root metadata")
    def test_integrity_checker_accepts_only_exact_registered_camera_nginx_diff(self):
        original = (b"http {\n server {\n  listen 4408;\n"
                    b"  location /webcam/ { proxy_pass http://camera; }\n }\n}\n")
        with tempfile.TemporaryDirectory(prefix="camera-nginx-checker-") as temporary:
            root = pathlib.Path(temporary)
            helper_rel = "scripts/stock-first-feature-payload/camera-nginx-routes.py"
            helper_path = root / helper_rel
            helper_path.parent.mkdir(parents=True, mode=0o700)
            helper_path.write_bytes((ROOT / "features/camera/nginx_routes.py").read_bytes())
            helper_path.chmod(0o600)
            native_path = root / "native-nginx.conf"
            native_path.write_bytes(original)
            native_path.chmod(0o644)
            native_info = native_path.stat()
            helper_module = load("camera_route_checker_receipt",
                                 ROOT / "features/camera/nginx_routes.py")
            prior_path = helper_module.NGINX_CONFIG_PATH
            helper_module.NGINX_CONFIG_PATH = str(native_path)
            try:
                receipt = helper_module.make_receipt(
                    original, path=str(native_path), mode=0o644,
                    uid=native_info.st_uid, gid=native_info.st_gid,
                    atime_ns=native_info.st_atime_ns, mtime_ns=native_info.st_mtime_ns)
            finally:
                helper_module.NGINX_CONFIG_PATH = prior_path
            helper_hash = hashlib.sha256(helper_path.read_bytes()).hexdigest()
            registry = {"schema": 1, "transaction_state": "committed", "features": {
                "stock-first-core": {"owned_paths": [{"path": helper_rel,
                    "sha256": helper_hash, "mode": 0o600, "uid": 0, "gid": 0}]},
                "camera": {"version": "1.9.15", "transaction_state": "active",
                    "owned_paths": [], "service_resources": [],
                    "nginx_route": receipt},
            }}
            registry_path = root / "ownership-registry.json"
            registry_path.write_text(json.dumps(registry), encoding="ascii")
            registry_path.chmod(0o600)
            native_path.write_bytes(helper_module.install_route(original))
            self.assertEqual(integrity.registered_procd_additions(
                temporary, native_nginx_path=str(native_path)), {str(native_path)})

            tampered = native_path.read_bytes().replace(b"proxy_buffering off;",
                                                        b"proxy_buffering on;")
            tampered = tampered.replace(b"location /webcam/", b"location /private/")
            native_path.write_bytes(tampered)
            with self.assertRaisesRegex(RuntimeError, "differs outside"):
                integrity.registered_procd_additions(
                    temporary, native_nginx_path=str(native_path))

    @unittest.skipUnless(hasattr(os, "geteuid") and os.geteuid() == 0,
                         "secure service fixture requires root metadata")
    def test_exact_mainsail_process_health_and_shutdown(self):
        service.configure_feature("mainsail")
        class NativeHealthHandler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                results = {
                    "/server/info": {"klippy_connected": True, "klippy_state": "ready"},
                    "/printer/info": {"state": "ready"},
                    "/printer/objects/list": {"objects": ["gcode_macro fixture"]},
                }
                payload = json.dumps({"result": results.get(self.path)}).encode("ascii")
                self.send_response(200 if self.path in results else 404)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def log_message(self, *_args):
                pass

        try:
            native = http.server.ThreadingHTTPServer(
                ("127.0.0.1", 7125), NativeHealthHandler)
        except OSError:
            self.skipTest("the native Moonraker test port is already in use")
        native.daemon_threads = True
        native_thread = threading.Thread(target=native.serve_forever, daemon=True)
        native_thread.start()
        self.addCleanup(native_thread.join, 3)
        self.addCleanup(native.server_close)
        self.addCleanup(native.shutdown)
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
            runtime = None
            try:
                runtime = service.start_process(
                    str(app_root), port=port, diagnostics_root=str(diagnostics),
                    popen=launch, timeout=5.0)
                self.assertEqual(runtime["port"], port)
                self.assertTrue(service.health(runtime, str(app_root)))
            finally:
                if runtime is not None:
                    service.stop_exact(runtime, str(app_root), timeout=3.0)
                for child in children:
                    if child.poll() is None:
                        child.terminate()
                    child.wait(timeout=3.0)
            if runtime is not None:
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

            health_service = type("MainsailHealthService", (), {
                "PROCD_HEALTH_TIMEOUT": 20.0,
                "RUNTIME_PORT": 4409,
                "configure_feature": staticmethod(lambda _feature: None),
            })

            class Loader:
                def create_module(self, _spec):
                    return health_service

                def exec_module(self, _module):
                    return None

            service_spec = importlib.machinery.ModuleSpec("mainsail_health", Loader())
            calls = []
            with (mock.patch.object(urllib.request, "urlopen", open_url),
                  mock.patch.object(bootstrap.importlib.util,
                                    "spec_from_file_location", return_value=service_spec)):
                bootstrap.manage_registered_addon_services(
                    registry, "start", install_root=str(install_root),
                    runner=lambda argv, **_kwargs: calls.append(argv) or
                    type("Result", (), {"returncode": 0})())
            self.assertEqual(calls, [["/etc/init.d/stock-first-mainsail", "start"]])
            self.assertEqual(urls, [("http://127.0.0.1:4409/healthz", 1.0)])

    def test_scoped_service_verification_does_not_restart_unaffected_features(self):
        configured = []
        health_calls = []
        module = type("MainsailVerifyService", (), {
            "PROCD_HEALTH_TIMEOUT": 1.0,
            "SCOPED_POST_TRANSACTION_HEALTH": True,
            "configure_feature": staticmethod(configured.append),
            "_load_bootstrap_module": staticmethod(lambda _root: "bootstrap"),
            "procd_health": staticmethod(
                lambda _root, _bootstrap, **kwargs:
                health_calls.append(kwargs) or True),
        })

        class Loader:
            def create_module(self, _spec):
                return module

            def exec_module(self, _module):
                return None

        spec = importlib.machinery.ModuleSpec("mainsail_verify_only", Loader())
        registry = {"features": {
            "fluidd": {"transaction_state": "active", "service_resources": [{
                "path": "/etc/init.d/stock-first-fluidd"}]},
            "mainsail": {"transaction_state": "active", "service_resources": [{
                "path": "/etc/init.d/stock-first-mainsail"}]},
        }}
        commands = []
        verified_mount = {"device": 77, "mount": {"mount_id": "42"}}
        with mock.patch.object(bootstrap.importlib.util,
                               "spec_from_file_location", return_value=spec), \
                mock.patch.object(bootstrap, "secure_file"), \
                mock.patch.object(bootstrap, "load_json_unique", return_value=registry), \
                mock.patch.object(bootstrap, "validate_registry_data"), \
                mock.patch.object(bootstrap, "_update_mount_identity",
                                  return_value=verified_mount):
            bootstrap.manage_registered_addon_services(
                registry, "verify", feature_ids={"mainsail"},
                install_root="/tmp/verify-only",
                runner=lambda argv, **_kwargs: commands.append(argv),
                verified_registry=registry,
                verified_mount_identity=verified_mount)
        self.assertEqual(configured, ["mainsail"])
        self.assertEqual(commands, [])
        self.assertEqual(health_calls, [{
            "verified_transaction": True,
            "validated_registry": registry,
            "verified_mount_identity": verified_mount,
        }])

    def test_core_transaction_start_prepares_only_the_verified_fluidd_route(self):
        with tempfile.TemporaryDirectory(prefix="core-route-start-window-") as temporary:
            udisk = pathlib.Path(temporary)
            install = udisk / "stock-first-helper"
            stage = udisk / ".stock-first-update-fixture"
            install.mkdir(mode=0o700)
            stage.mkdir(mode=0o700)
            os.chmod(install, 0o700)
            os.chmod(stage, 0o700)
            journal = {
                "schema": 2, "stage": stage.name,
                "previous": 101, "incoming": 102,
                "feature_tree": None,
            }
            journal_path = udisk / bootstrap.CORE_UPDATE_JOURNAL
            journal_path.write_text(json.dumps(journal), encoding="utf-8")
            os.chmod(journal_path, 0o600)
            actions = []

            class Mounts:
                @staticmethod
                def fluidd_mount_active(*_args, **_kwargs):
                    return True

            module = type("FluiddTransactionService", (), {
                "PROCD_HEALTH_TIMEOUT": 1.0,
                "SCOPED_POST_TRANSACTION_HEALTH": True,
                "configure_feature": staticmethod(actions.append),
                "ensure_registered_fluidd_route": staticmethod(
                    lambda root, registry: actions.append(("route", root))),
                "_load_fluidd_mounts": staticmethod(
                    lambda *_args, **_kwargs: Mounts),
                "_load_bootstrap_module": staticmethod(lambda _root: "bootstrap"),
                "procd_health": staticmethod(lambda *_args, **_kwargs: True),
            })

            class Loader:
                def create_module(self, _spec):
                    return module

                def exec_module(self, _module):
                    return None

            spec = importlib.machinery.ModuleSpec("fluidd_transaction_service", Loader())
            commands = []
            registry = {"features": {"fluidd": {
                "transaction_state": "active",
                "presentation": {"native_view": "/native-view",
                                  "public_source": "/public-source",
                                  "target": "/usr/share/fluidd"},
                "service_resources": [{"path": "/etc/init.d/stock-first-fluidd"}],
            }}}
            registry_path = install / bootstrap.REGISTRY_NAME
            registry_path.write_bytes(bootstrap.canonical(registry))
            registry_path.chmod(0o600)
            verified_mount = {"device": 77, "mount": {"mount_id": "42"}}
            response = mock.MagicMock(status=200)
            response.__enter__.return_value = response
            with mock.patch.object(bootstrap.importlib.util,
                                   "spec_from_file_location", return_value=spec), \
                    mock.patch.object(bootstrap, "secure_file"), \
                    mock.patch.object(bootstrap, "validate_registry_data"), \
                    mock.patch.object(bootstrap, "_update_tree_inode",
                                      side_effect=lambda path: 101 if path == str(install) else 102), \
                    mock.patch.object(bootstrap, "_update_mount_identity",
                                      return_value=verified_mount), \
                    mock.patch.object(urllib.request, "urlopen",
                                      return_value=response):
                bootstrap.manage_registered_addon_services(
                    registry, "start", install_root=str(install),
                    feature_ids={"fluidd"}, allow_pending_core_update=True,
                    verified_registry=registry,
                    verified_mount_identity=verified_mount,
                    runner=lambda argv, **_kwargs: commands.append(argv) or
                    type("Result", (), {"returncode": 0})())
            self.assertEqual(commands, [["/etc/init.d/stock-first-fluidd", "start"]])
            self.assertEqual(actions, ["fluidd", ("route", str(install)), "fluidd"])

    def test_core_update_preserves_fluidd_route_without_republishing(self):
        with tempfile.TemporaryDirectory(prefix="core-route-preserve-") as temporary:
            udisk = pathlib.Path(temporary)
            install = udisk / "stock-first-helper"
            stage = udisk / ".stock-first-update-fixture"
            install.mkdir(mode=0o700)
            stage.mkdir(mode=0o700)
            os.chmod(install, 0o700)
            os.chmod(stage, 0o700)
            journal = {
                "schema": 2, "stage": stage.name,
                "previous": 101, "incoming": 102,
                "feature_tree": None,
            }
            journal_path = udisk / bootstrap.CORE_UPDATE_JOURNAL
            journal_path.write_text(json.dumps(journal), encoding="utf-8")
            os.chmod(journal_path, 0o600)
            registry = {"features": {"fluidd": {
                "transaction_state": "active",
                "presentation": {
                    "native_view": "/mnt/UDISK/native-view",
                    "public_source": "/tmp/full-fluidd",
                    "target": "/usr/share/fluidd",
                },
                "service_resources": [{
                    "path": "/etc/init.d/stock-first-fluidd"}],
            }}}
            registry_path = install / bootstrap.REGISTRY_NAME
            registry_path.write_bytes(bootstrap.canonical(registry))
            registry_path.chmod(0o600)
            verified_mount = {"device": 77, "mount": {"mount_id": "42"}}
            mount_checks = []

            class Mounts:
                active = True

                @staticmethod
                def fluidd_mount_active(*args, **kwargs):
                    mount_checks.append((args, kwargs))
                    return Mounts.active

            actions = []
            module = type("FluiddRoutePreservationService", (), {
                "configure_feature": staticmethod(actions.append),
                "_load_fluidd_mounts": staticmethod(
                    lambda *_args, **_kwargs: Mounts),
                "ensure_registered_fluidd_route": staticmethod(
                    lambda root, _registry: (actions.append(("route", root)),
                                             setattr(Mounts, "active", True))),
            })

            class Loader:
                def create_module(self, _spec):
                    return module

                def exec_module(self, _module):
                    return None

            spec = importlib.machinery.ModuleSpec(
                "fluidd_route_preservation_service", Loader())
            commands = []

            class Response:
                status = 200

                def __enter__(self):
                    return self

                def __exit__(self, *_args):
                    return None

            with (mock.patch.object(bootstrap.importlib.util,
                                    "spec_from_file_location", return_value=spec),
                  mock.patch.object(bootstrap, "secure_file"),
                  mock.patch.object(bootstrap, "load_json_unique",
                                    side_effect=lambda path: (journal if path == str(journal_path)
                                                              else registry)),
                  mock.patch.object(bootstrap, "validate_registry_data"),
                  mock.patch.object(bootstrap, "_stop_fluidd_supervisor_preserving_route",
                                    side_effect=lambda *_args: commands.append("procd-stop")),
                  mock.patch.object(bootstrap, "_update_tree_inode",
                                    side_effect=lambda path: 101 if path == str(install) else 102),
                  mock.patch.object(bootstrap, "_update_mount_identity",
                                    return_value=verified_mount),
                  mock.patch.object(urllib.request, "urlopen",
                                    return_value=Response())):
                bootstrap.manage_registered_addon_services(
                    registry, "stop", install_root=str(install),
                    feature_ids={"fluidd"}, preserve_fluidd_route=True,
                    verified_registry=registry,
                    verified_mount_identity=verified_mount,
                    fluidd_route_restorer=lambda *_args:
                    actions.append("unexpected-route-restoration"),
                    runner=lambda *_args, **_kwargs: self.fail("unexpected init hook"))

            self.assertEqual(commands, ["procd-stop"])
            self.assertEqual(actions, ["fluidd", "fluidd"])
            self.assertEqual(len(mount_checks), 2)
            self.assertTrue(Mounts.active)
            journal_path.unlink()
            with self.assertRaisesRegex(
                    RuntimeError, "requires a verified core-update journal"):
                bootstrap.manage_registered_addon_services(
                    registry, "stop", install_root=str(install),
                    feature_ids={"fluidd"}, preserve_fluidd_route=True,
                    verified_registry=registry,
                    verified_mount_identity=verified_mount,
                    runner=lambda argv, **_kwargs: commands.append(argv) or
                    type("Result", (), {"returncode": 0})())
            self.assertEqual(commands, ["procd-stop"])

    def test_preserved_fluidd_stop_checks_live_procd_identity(self):
        definition = b"    procd_set_param command /bin/sh -c 'exec fluidd'\n"
        feature = {"service_resources": [{"path": "/etc/init.d/stock-first-fluidd"}]}
        live = {"stock-first-fluidd": {"instances": {"instance1": {
            "command": ["/bin/sh", "-c", "exec fluidd"], "running": True, "pid": 42}}}}
        service_fixture = mock.Mock()
        service_fixture.procd_init_bytes.return_value = definition
        service_fixture._find_fluidd_route_supervisors.side_effect = [[{"pid": 42}], []]
        replies = [live, None, {}]
        calls = []

        def runner(argv, **_kwargs):
            calls.append(argv[3])
            reply = replies.pop(0)
            return type("Result", (), {"returncode": 0, "stdout": json.dumps(reply)})()

        with mock.patch.object(bootstrap, "read_bytes", return_value=definition):
            bootstrap._stop_fluidd_supervisor_preserving_route(
                service_fixture, "/fixture", "/etc/init.d/stock-first-fluidd",
                feature, runner, 20)
        self.assertEqual(calls, ["list", "delete", "list"])

        live["stock-first-fluidd"]["instances"]["instance1"]["pid"] = 99
        replies[:] = [live]
        calls.clear()
        service_fixture._find_fluidd_route_supervisors.side_effect = [[{"pid": 42}]]
        with mock.patch.object(bootstrap, "read_bytes", return_value=definition), \
                self.assertRaisesRegex(RuntimeError, "identity is not verified"):
            bootstrap._stop_fluidd_supervisor_preserving_route(
                service_fixture, "/fixture", "/etc/init.d/stock-first-fluidd",
                feature, runner, 20)
        self.assertEqual(calls, ["list"])

    def test_core_transaction_route_preparation_rejects_mismatched_root_identity(self):
        with tempfile.TemporaryDirectory(prefix="core-route-mismatched-roots-") as temporary:
            udisk = pathlib.Path(temporary)
            install = udisk / "stock-first-helper"
            stage = udisk / ".stock-first-update-fixture"
            install.mkdir(mode=0o700)
            stage.mkdir(mode=0o700)
            os.chmod(install, 0o700)
            os.chmod(stage, 0o700)
            journal = {
                "schema": 2, "stage": stage.name,
                "previous": bootstrap._update_tree_inode(str(install)),
                "incoming": bootstrap._update_tree_inode(str(stage)) + 100,
                "feature_tree": None,
            }
            journal_path = udisk / bootstrap.CORE_UPDATE_JOURNAL
            journal_path.write_text(json.dumps(journal), encoding="utf-8")
            os.chmod(journal_path, 0o600)
            commands = []
            registry = {"features": {"fluidd": {
                "transaction_state": "active",
                "service_resources": [{"path": "/etc/init.d/stock-first-fluidd"}],
            }}}
            with self.assertRaisesRegex(RuntimeError, "do not match the durable journal"):
                bootstrap.manage_registered_addon_services(
                    registry, "start", install_root=str(install),
                    feature_ids={"fluidd"}, allow_pending_core_update=True,
                    runner=lambda argv, **_kwargs: commands.append(argv) or
                    type("Result", (), {"returncode": 0})())
            self.assertEqual(commands, [])

    def test_core_recovery_reuses_legacy_fluidd_route_publisher(self):
        with tempfile.TemporaryDirectory(prefix="core-route-legacy-recovery-") as temporary:
            udisk = pathlib.Path(temporary)
            install = udisk / "stock-first-helper"
            stage = udisk / ".stock-first-update-fixture"
            install.mkdir(mode=0o700)
            stage.mkdir(mode=0o700)
            os.chmod(install, 0o700)
            os.chmod(stage, 0o700)
            journal = {
                "schema": 2, "stage": stage.name,
                "previous": 101, "incoming": 102,
                "feature_tree": None,
            }
            journal_path = udisk / bootstrap.CORE_UPDATE_JOURNAL
            journal_path.write_text(json.dumps(journal), encoding="utf-8")
            os.chmod(journal_path, 0o600)
            actions = []

            class Mounts:
                checks = 0

                @classmethod
                def fluidd_mount_active(cls, *_args, **_kwargs):
                    cls.checks += 1
                    return cls.checks > 1

            presentation = {"native_view": "/native-view",
                            "public_source": "/public-source",
                            "target": "/usr/share/fluidd"}
            module = type("LegacyFluiddRecoveryService", (), {
                "PROCD_HEALTH_TIMEOUT": 1.0,
                "SCOPED_POST_TRANSACTION_HEALTH": True,
                "configure_feature": staticmethod(actions.append),
                "_load_bootstrap_module": staticmethod(lambda _root: "bootstrap"),
                "_load_fluidd_mounts": staticmethod(
                    lambda *_args, **_kwargs: Mounts),
                "_activate_fluidd_route": staticmethod(
                    lambda *_args: actions.append("legacy-route-published")),
                "procd_health": staticmethod(lambda *_args, **_kwargs: True),
            })

            class Loader:
                def create_module(self, _spec):
                    return module

                def exec_module(self, _module):
                    return None

            spec = importlib.machinery.ModuleSpec("legacy_fluidd_recovery", Loader())
            commands = []
            registry = {"features": {"fluidd": {
                "transaction_state": "active", "presentation": presentation,
                "service_resources": [{"path": "/etc/init.d/stock-first-fluidd"}],
            }}}
            verified_mount = {"device": 77, "mount": {"mount_id": "42"}}
            response = mock.MagicMock(status=200)
            response.__enter__.return_value = response
            load_json = bootstrap.load_json_unique
            with mock.patch.object(bootstrap.importlib.util,
                                   "spec_from_file_location", return_value=spec), \
                    mock.patch.object(bootstrap, "secure_file"), \
                    mock.patch.object(bootstrap, "load_json_unique",
                                      side_effect=lambda path: (
                                          registry if str(path).endswith(
                                              bootstrap.REGISTRY_NAME)
                                          else load_json(path))), \
                    mock.patch.object(bootstrap, "validate_registry_data"), \
                    mock.patch.object(bootstrap, "_update_tree_inode",
                                      side_effect=lambda path: 101 if path == str(install) else 102), \
                    mock.patch.object(bootstrap, "_update_mount_identity",
                                      return_value=verified_mount), \
                    mock.patch.object(urllib.request, "urlopen",
                                      return_value=response):
                bootstrap.manage_registered_addon_services(
                    registry, "start", install_root=str(install),
                    feature_ids={"fluidd"}, allow_pending_core_update=True,
                    verified_registry=registry,
                    verified_mount_identity=verified_mount,
                    runner=lambda argv, **_kwargs: commands.append(argv) or
                    type("Result", (), {"returncode": 0})())
            self.assertEqual(commands, [["/etc/init.d/stock-first-fluidd", "start"]])
            self.assertEqual(actions, ["fluidd", "legacy-route-published", "fluidd"])

    def test_core_update_uses_shared_scoped_readiness_for_all_service_features(self):
        for feature_id in ("fluidd", "mainsail", "camera"):
            with self.subTest(feature=feature_id):
                configured = []
                health_calls = []
                health_service = type("ScopedFeatureHealthService", (), {
                    "PROCD_HEALTH_TIMEOUT": 2.0,
                    "SCOPED_POST_TRANSACTION_HEALTH": True,
                    "configure_feature": staticmethod(
                        lambda selected: configured.append(selected)),
                    "_load_bootstrap_module": staticmethod(
                        lambda _root: "verified-bootstrap"),
                    "procd_health": staticmethod(
                        lambda root, core, **kwargs: health_calls.append(
                            (root, core, kwargs)) or True),
                })

                class Loader:
                    def create_module(self, _spec):
                        return health_service

                    def exec_module(self, _module):
                        return None

                spec = importlib.machinery.ModuleSpec(
                    "{}_scoped_health".format(feature_id), Loader())
                registry = {"features": {feature_id: {
                    "transaction_state": "active",
                    "service_resources": [{
                        "path": "/etc/init.d/stock-first-{}".format(feature_id)}],
                }}}
                verified_mount = {"device": 77, "mount": {"mount_id": "42"}}
                with (mock.patch.object(
                        bootstrap.importlib.util, "spec_from_file_location",
                        return_value=spec),
                      mock.patch.object(
                        urllib.request, "urlopen",
                        side_effect=AssertionError("HTTP-only fallback used")),
                      mock.patch.object(bootstrap, "secure_file"),
                      mock.patch.object(bootstrap, "load_json_unique",
                                        return_value=registry),
                      mock.patch.object(bootstrap, "validate_registry_data"),
                      mock.patch.object(bootstrap, "_update_mount_identity",
                                        return_value=verified_mount)):
                    bootstrap.manage_registered_addon_services(
                        registry, "start", install_root="/tmp/scoped-health-" + feature_id,
                        runner=lambda _argv, **_kwargs:
                        type("Result", (), {"returncode": 0})(),
                        verified_registry=registry,
                        verified_mount_identity=verified_mount)
                self.assertEqual(configured, [feature_id])
                self.assertEqual(health_calls, [(
                    "/tmp/scoped-health-" + feature_id,
                    "verified-bootstrap", {
                        "verified_transaction": True,
                        "validated_registry": registry,
                        "verified_mount_identity": verified_mount,
                    })])

    def test_core_update_manages_independent_services_concurrently(self):
        action_barrier = threading.Barrier(2)
        health_barrier = threading.Barrier(2)
        configured = []
        checked = []
        modules = {}
        for feature_id in ("mainsail", "camera"):
            module = types.ModuleType("{}_parallel_health".format(feature_id))
            module.PROCD_HEALTH_TIMEOUT = 2.0
            module.SCOPED_POST_TRANSACTION_HEALTH = True
            module.configure_feature = lambda selected: configured.append(selected)
            module._load_bootstrap_module = lambda _root: "verified-bootstrap"

            def health(_root, _bootstrap, *, verified_transaction,
                       validated_registry, verified_mount_identity, _id=feature_id):
                self.assertTrue(verified_transaction)
                self.assertIsInstance(validated_registry, dict)
                self.assertIsInstance(verified_mount_identity, dict)
                health_barrier.wait(timeout=2.0)
                checked.append(_id)
                return True

            module.procd_health = health
            modules[feature_id] = module

        class FixtureLoader:
            def __init__(self, module):
                self.module = module

            def create_module(self, _spec):
                return self.module

            def exec_module(self, _module):
                return None

        def make_spec(name, _path):
            feature_id = next(item for item in modules if item in name)
            return importlib.machinery.ModuleSpec(
                name, FixtureLoader(modules[feature_id]))

        registry = {"features": {
            feature_id: {
                "transaction_state": "active",
                "service_resources": [{
                    "path": "/etc/init.d/stock-first-" + feature_id}],
            }
            for feature_id in modules
        }}
        actions = []

        def runner(argv, **_kwargs):
            action_barrier.wait(timeout=2.0)
            actions.append(tuple(argv))
            return type("Result", (), {"returncode": 0})()

        verified_mount = {"device": 77, "mount": {"mount_id": "42"}}
        with (mock.patch.object(
                  bootstrap.importlib.util, "spec_from_file_location", make_spec),
              mock.patch.object(bootstrap, "secure_file"),
              mock.patch.object(bootstrap, "load_json_unique", return_value=registry),
              mock.patch.object(bootstrap, "validate_registry_data"),
              mock.patch.object(bootstrap, "_update_mount_identity",
                                return_value=verified_mount)):
            bootstrap.manage_registered_addon_services(
                registry, "start", install_root="/tmp/parallel-service-fixture",
                runner=runner, verified_registry=registry,
                verified_mount_identity=verified_mount)

        self.assertEqual(set(actions), {
            ("/etc/init.d/stock-first-mainsail", "start"),
            ("/etc/init.d/stock-first-camera", "start"),
        })
        self.assertEqual(set(configured), set(modules))
        self.assertEqual(set(checked), set(modules))

    def test_core_update_can_verify_legacy_fluidd_rollback_profile(self):
        legacy = type("LegacyFluiddService", (), {
            "FEATURE_ID": "fluidd",
            "_load_bootstrap_module": staticmethod(lambda _root: "legacy-bootstrap"),
            "procd_health": staticmethod(lambda root, bootstrap: (
                root == "/tmp/legacy-app" and bootstrap == "legacy-bootstrap")),
        })

        class Loader:
            def create_module(self, _spec):
                return legacy

            def exec_module(self, _module):
                return None

        spec = importlib.machinery.ModuleSpec("legacy_fluidd_service", Loader())
        registry = {"features": {"fluidd": {
            "transaction_state": "active",
            "service_resources": [{"path": "/etc/init.d/stock-first-fluidd"}],
        }}}
        verified_mount = {"device": 77, "mount": {"mount_id": "42"}}
        calls = []
        with mock.patch.object(bootstrap.importlib.util,
                               "spec_from_file_location", return_value=spec):
            bootstrap.manage_registered_addon_services(
                registry, "start", install_root="/tmp/legacy-app",
                runner=lambda argv, **_kwargs: calls.append(argv) or
                type("Result", (), {"returncode": 0})())
        self.assertEqual(calls, [["/etc/init.d/stock-first-fluidd", "start"]])

    def test_core_update_uses_bounded_fluidd_service_health_timeout(self):
        clock = [0.0]
        service_module = type("FluiddService", (), {
            "FEATURE_ID": "fluidd",
            "PROCD_HEALTH_TIMEOUT": 20.0,
            "SCOPED_POST_TRANSACTION_HEALTH": True,
            "configure_feature": staticmethod(lambda _feature: None),
            "_load_bootstrap_module": staticmethod(lambda _root: "bootstrap"),
            "procd_health": staticmethod(lambda _root, _bootstrap, **kwargs: (
                kwargs.get("verified_transaction") is True and
                isinstance(kwargs.get("validated_registry"), dict) and
                isinstance(kwargs.get("verified_mount_identity"), dict) and
                clock[0] >= 16.0)),
        })

        class Loader:
            def create_module(self, _spec):
                return service_module

            def exec_module(self, _module):
                return None

        spec = importlib.machinery.ModuleSpec("fluidd_health_timeout", Loader())
        registry = {"features": {"fluidd": {
            "transaction_state": "active",
            "service_resources": [{"path": "/etc/init.d/stock-first-fluidd"}],
        }}}
        verified_mount = {"device": 77, "mount": {"mount_id": "42"}}

        def advance(_seconds):
            clock[0] += 1.0

        with (mock.patch.object(bootstrap.importlib.util,
                                "spec_from_file_location", return_value=spec),
              mock.patch.object(bootstrap.time, "monotonic", lambda: clock[0]),
              mock.patch.object(bootstrap.time, "sleep", advance),
              mock.patch.object(bootstrap, "secure_file"),
              mock.patch.object(bootstrap, "load_json_unique", return_value=registry),
              mock.patch.object(bootstrap, "validate_registry_data"),
              mock.patch.object(bootstrap, "_update_mount_identity",
                                return_value=verified_mount)):
            bootstrap.manage_registered_addon_services(
                registry, "start", install_root="/tmp/fluidd-health-timeout",
                runner=lambda _argv, **_kwargs:
                type("Result", (), {"returncode": 0})(),
                verified_registry=registry,
                verified_mount_identity=verified_mount)
        self.assertEqual(clock[0], 16.0)

    def test_stopping_fluidd_restores_only_the_registered_route(self):
        actions = []
        service_module = type("FluiddService", (), {
            "configure_feature": staticmethod(lambda feature: actions.append(
                ("profile", feature))),
            "restore_registered_fluidd_route": staticmethod(lambda root: actions.append(
                ("restore", root))),
        })

        class Loader:
            def create_module(self, _spec):
                return service_module

            def exec_module(self, _module):
                return None

        spec = importlib.machinery.ModuleSpec("fluidd_route_restore", Loader())
        registry = {"features": {"fluidd": {
            "transaction_state": "active",
            "service_resources": [{"path": "/etc/init.d/stock-first-fluidd"}],
        }}}

        def runner(argv, **_kwargs):
            actions.append(("service", argv[1]))
            return type("Result", (), {"returncode": 0})()

        with mock.patch.object(bootstrap.importlib.util,
                               "spec_from_file_location", return_value=spec):
            bootstrap.manage_registered_addon_services(
                registry, "stop", install_root="/tmp/fluidd-route-restore",
                runner=runner)
        self.assertEqual(actions, [
            ("service", "stop"), ("profile", "fluidd"),
            ("restore", "/tmp/fluidd-route-restore"),
        ])

    def test_core_update_uses_incoming_mount_recovery_before_replacing_core(self):
        calls = []
        service_module = types.ModuleType("incoming_fluidd_service_fixture")
        mounts_module = types.ModuleType("incoming_fluidd_mounts_fixture")

        class Loader:
            def __init__(self, module):
                self.module = module

            def create_module(self, _spec):
                return self.module

            def exec_module(self, _module):
                return None

        service_module.configure_feature = lambda feature: calls.append(
            ("profile", feature))
        service_module.restore_registered_fluidd_route = (
            lambda root, registry=None, recovery_helper=None: calls.append(
                ("restore", root, registry, recovery_helper)))
        specs = [
            importlib.machinery.ModuleSpec("incoming_service", Loader(service_module)),
            importlib.machinery.ModuleSpec("incoming_mounts", Loader(mounts_module)),
        ]
        registry = {"features": {"fluidd": {
            "transaction_state": "active",
            "service_resources": [{"path": "/etc/init.d/stock-first-fluidd"}],
        }}}
        restorer = None
        with mock.patch.object(bootstrap.importlib.util,
                               "spec_from_file_location", side_effect=specs):
            restorer = bootstrap._incoming_fluidd_route_restorer("/verified/package")
        bootstrap.manage_registered_addon_services(
            registry, "stop", install_root="/tmp/previous-install",
            runner=lambda _argv, **_kwargs:
            type("Result", (), {"returncode": 0})(),
            fluidd_route_restorer=restorer)
        self.assertEqual(calls, [
            ("profile", "fluidd"),
            ("restore", "/tmp/previous-install", registry, mounts_module),
        ])

    def test_core_update_prepares_verified_legacy_fluidd_presentation(self):
        with tempfile.TemporaryDirectory(prefix="legacy-fluidd-route-") as temporary:
            root = pathlib.Path(temporary)
            feature_root = root / "features" / "fluidd"
            www_root = feature_root / "www"
            www_root.mkdir(parents=True)
            assets = {
                "features/fluidd/manifest.json": json.dumps({
                    "schema": 1, "version": "1.38.1",
                    "package_sha256": "a" * 64,
                }).encode("ascii"),
                "features/fluidd/server.py": b"registered Fluidd bridge fixture",
                "features/fluidd/www/index.html": b"<html>fluidd</html>",
            }
            owned = []
            for relative, data in assets.items():
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
                owned.append({
                    "path": relative, "type": "file", "mode": 0o644,
                    "sha256": hashlib.sha256(data).hexdigest(),
                })
            registry = {"features": {"fluidd": {
                "transaction_state": "active", "owned_paths": owned,
            }}}
            package_digest = "a" * 64
            expected = {"presentation": {
                "schema": 1,
                "native_root": "/usr/share/fluidd",
                "native_view": "/mnt/UDISK/.stock-first-fluidd-native-view",
                "target": "/usr/share/fluidd",
                "public_source": bootstrap.FLUIDD_PUBLIC_PREFIX + package_digest,
                "native_tree_sha256": "b" * 64,
                "public_tree_sha256": "c" * 64,
                "package_sha256": package_digest,
                "reference_identity_sha256": "d" * 64,
                "reference_manifest_sha256": "e" * 64,
            }}
            captured = {}

            class Loader:
                def __init__(self, kind):
                    self.kind = kind

                def create_module(self, _spec):
                    return None

                def exec_module(self, module):
                    if self.kind == "mounts":
                        captured["mounts_module"] = module
                        return
                    module.configure_feature = lambda value: captured.setdefault(
                        "profile", value)
                    module.SERVER_REL = "features/fluidd/server.py"
                    module._feature_owned_source = (
                        lambda _registry, _root, _feature, relative:
                        str(root / relative))

                    def metadata(files, app_root, system_root="/", mounts_module=None,
                                 server_source=None):
                        captured["files"] = files
                        captured["app_root"] = app_root
                        captured["system_root"] = system_root
                        captured["passed_mounts_module"] = mounts_module
                        captured["server_source"] = server_source
                        return expected

                    module.fluidd_presentation_metadata = metadata

            service_spec = importlib.machinery.ModuleSpec(
                "fake_fluidd", Loader("service"))
            mounts_spec = importlib.machinery.ModuleSpec(
                "fake_mounts", Loader("mounts"))

            def spec_for(name, _path):
                return (mounts_spec if name == "stock_first_update_fluidd_mounts"
                        else service_spec)

            with mock.patch.object(bootstrap.importlib.util,
                                   "spec_from_file_location", side_effect=spec_for):
                result = bootstrap._prepare_legacy_fluidd_presentation(
                    str(ROOT), str(root), registry, system_root="/target-root")
            self.assertEqual(result, expected["presentation"])
            self.assertEqual(captured["profile"], "fluidd")
            self.assertEqual(captured["app_root"], str(root))
            self.assertEqual(captured["system_root"], "/target-root")
            self.assertEqual(captured["server_source"],
                             str(root / "features/fluidd/server.py"))
            self.assertIs(captured["passed_mounts_module"],
                          captured["mounts_module"])
            self.assertEqual(set(captured["files"]), set(assets))
            self.assertEqual(captured["files"]["features/fluidd/www/index.html"][0],
                             assets["features/fluidd/www/index.html"])


if __name__ == "__main__":
    unittest.main()
