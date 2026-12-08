import importlib.util
import pathlib
import os
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "stock_first_camera_nginx_routes", ROOT / "features/camera/nginx_routes.py")
routes = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(routes)


CONFIG = b'''worker_processes 1;
http {
    upstream mjpgstreamer1 { server 127.0.0.1:8080; }
    server {
        listen 4408 default_server;
        root /usr/share/fluidd;
        location /webcam/ {
            proxy_pass http://mjpgstreamer1/;
        }
        location /websocket { proxy_pass http://127.0.0.1:7125/websocket; }
    }
    server {
        listen 8090;
        root /usr/share/fluidd;
    }
}
'''


class CameraNginxRouteTests(unittest.TestCase):
    def transaction_receipt(self, path, config=CONFIG, mode=0o644):
        info = path.stat()
        prior = routes.NGINX_CONFIG_PATH
        routes.NGINX_CONFIG_PATH = str(path)
        try:
            return routes.make_receipt(
                config, path=str(path), mode=mode, uid=info.st_uid, gid=info.st_gid,
                atime_ns=info.st_atime_ns, mtime_ns=info.st_mtime_ns)
        finally:
            routes.NGINX_CONFIG_PATH = prior

    def test_exact_route_is_inserted_once_and_removal_restores_original_bytes(self):
        changed = routes.install_route(CONFIG)
        self.assertIn(b"location ^~ /go2rtc/", changed)
        self.assertIn(b"X-StockFirst-Client-IP $remote_addr", changed)
        self.assertIn(b"location = /__stock_first__/camera-session", changed)
        self.assertNotIn(b"/api/config", changed)
        self.assertEqual(routes.install_route(changed), changed)
        self.assertEqual(routes.remove_route(changed), CONFIG)
        self.assertEqual(routes.remove_route(CONFIG), CONFIG)

    def test_crlf_config_preserves_line_endings_and_round_trips(self):
        config = CONFIG.replace(b"\n", b"\r\n")
        changed = routes.install_route(config)
        self.assertNotIn(b"\n", changed.replace(b"\r\n", b""))
        self.assertEqual(routes.remove_route(changed), config)

    def test_ambiguous_listener_duplicate_or_unexpected_route_fails_closed(self):
        for invalid in (
                CONFIG.replace(b"listen 8090", b"listen 4408"),
                CONFIG.replace(b"location /webcam/", b"location /go2rtc/"),
                CONFIG.replace(b"location /webcam/", b"location /camera/"),
                CONFIG.replace(b"listen 4408", b"listen 4409")):
            with self.subTest(config=invalid), self.assertRaises(routes.NginxRouteError):
                routes.install_route(invalid)

    def test_changed_managed_block_is_never_removed(self):
        changed = routes.install_route(CONFIG)
        tampered = changed.replace(b"$remote_addr", b"$http_x_forwarded_for")
        with self.assertRaises(routes.NginxRouteError):
            routes.remove_route(tampered)

    @unittest.skipUnless(os.name == "posix", "native metadata transaction requires POSIX")
    def test_enable_disable_are_transactional_and_preserve_unrelated_native_edits(self):
        with tempfile.TemporaryDirectory(prefix="camera-nginx-transaction-") as temp:
            path = pathlib.Path(temp) / "nginx.conf"
            journal = pathlib.Path(temp) / "route-journal.json"
            path.write_bytes(CONFIG)
            os.chmod(path, 0o640)
            receipt = self.transaction_receipt(path, mode=0o640)
            calls = []

            def runner(command):
                calls.append(tuple(command))
                return 0

            self.assertTrue(routes.enable_route(
                receipt, path=str(path), journal_path=str(journal), runner=runner))
            routed = path.read_bytes()
            self.assertEqual(routes.sha256(routed), receipt["routed_sha256"])
            self.assertFalse(journal.exists())
            self.assertEqual(calls, [("nginx", "-t"), ("/etc/init.d/nginx", "reload")])
            self.assertFalse(routes.enable_route(
                receipt, path=str(path), journal_path=str(journal), runner=runner))

            unrelated = routed.replace(b"root /usr/share/fluidd;",
                                       b"root /usr/share/fluidd;\n        add_header X-Test retained;")
            path.write_bytes(unrelated)
            self.assertTrue(routes.disable_route(
                receipt, path=str(path), journal_path=str(journal), runner=runner))
            self.assertEqual(path.read_bytes(), routes.remove_route(unrelated))
            self.assertIn(b"add_header X-Test retained;", path.read_bytes())
            self.assertFalse(journal.exists())

    @unittest.skipUnless(os.name == "posix", "native metadata transaction requires POSIX")
    def test_nginx_test_failure_rolls_back_and_interrupted_enable_finishes_intent(self):
        with tempfile.TemporaryDirectory(prefix="camera-nginx-failure-") as temp:
            path = pathlib.Path(temp) / "nginx.conf"
            journal = pathlib.Path(temp) / "route-journal.json"
            path.write_bytes(CONFIG)
            receipt = self.transaction_receipt(path)
            count = {"test": 0}

            def runner(command):
                if tuple(command) == ("nginx", "-t"):
                    count["test"] += 1
                    return 1 if count["test"] == 1 else 0
                return 0

            with self.assertRaises(routes.NginxRouteError):
                routes.enable_route(receipt, path=str(path),
                                    journal_path=str(journal), runner=runner)
            self.assertEqual(path.read_bytes(), CONFIG)
            self.assertFalse(journal.exists())
            routes._write_journal(receipt, "enable", str(journal))
            path.write_bytes(routes.install_route(CONFIG))
            calls = []
            self.assertTrue(routes.recover_route_journal(
                path=str(path), journal_path=str(journal),
                runner=lambda command: calls.append(tuple(command)) or 0))
            self.assertEqual(path.read_bytes(), routes.install_route(CONFIG))
            self.assertEqual(calls, [("nginx", "-t"), ("/etc/init.d/nginx", "reload")])
            self.assertFalse(journal.exists())
            path.write_bytes(CONFIG)
            routes._write_journal(receipt, "enable", str(journal))
            self.assertTrue(routes.recover_route_journal(
                path=str(path), journal_path=str(journal), runner=lambda _command: 0))
            self.assertEqual(path.read_bytes(), routes.install_route(CONFIG))

    @unittest.skipUnless(os.name == "posix", "native metadata transaction requires POSIX")
    def test_external_native_change_fails_closed_before_publication(self):
        with tempfile.TemporaryDirectory(prefix="camera-nginx-precondition-") as temp:
            path = pathlib.Path(temp) / "nginx.conf"
            journal = pathlib.Path(temp) / "route-journal.json"
            path.write_bytes(CONFIG)
            receipt = self.transaction_receipt(path)
            changed = CONFIG.replace(b"listen 8090", b"listen 8080")
            path.write_bytes(changed)
            with self.assertRaises(routes.NginxRouteError):
                routes.enable_route(receipt, path=str(path), journal_path=str(journal),
                                    runner=lambda _command: 0)
            self.assertEqual(path.read_bytes(), changed)
            self.assertFalse(journal.exists())

    @unittest.skipUnless(os.name == "posix", "native metadata transaction requires POSIX")
    def test_interrupted_disable_reloads_restored_native_configuration(self):
        with tempfile.TemporaryDirectory(prefix="camera-nginx-disable-recovery-") as temp:
            path = pathlib.Path(temp) / "nginx.conf"
            journal = pathlib.Path(temp) / "route-journal.json"
            path.write_bytes(CONFIG)
            receipt = self.transaction_receipt(path)
            routes._write_journal(receipt, "disable", str(journal))
            calls = []
            result = routes.recover_route_journal(
                path=str(path), journal_path=str(journal),
                runner=lambda command: calls.append(tuple(command)) or 0)
            self.assertTrue(result)
            self.assertEqual(calls, [("nginx", "-t"), ("/etc/init.d/nginx", "reload")])
            restored_info = path.stat()
            self.assertEqual(restored_info.st_atime_ns, receipt["atime_ns"])
            self.assertEqual(restored_info.st_mtime_ns, receipt["mtime_ns"])
            self.assertEqual(path.read_bytes(), CONFIG)

    @unittest.skipUnless(os.name == "posix", "secure journal metadata requires POSIX")
    def test_journal_refuses_group_or_world_writable_parent(self):
        with tempfile.TemporaryDirectory(prefix="camera-nginx-journal-parent-") as temp:
            parent = pathlib.Path(temp) / "unsafe"
            parent.mkdir(mode=0o700)
            os.chmod(parent, 0o777)
            path = parent / "nginx.conf"
            path.write_bytes(CONFIG)
            receipt = self.transaction_receipt(path)
            journal = parent / "route-journal.json"
            with self.assertRaisesRegex(routes.NginxRouteError, "journal directory is unsafe"):
                routes._write_journal(receipt, "enable", str(journal))
            self.assertFalse(journal.exists())

    @unittest.skipUnless(os.name == "posix", "secure recovery journal requires POSIX")
    def test_recovery_keeps_journal_until_post_verification_passes(self):
        with tempfile.TemporaryDirectory(prefix="camera-nginx-postverify-") as temp:
            path = pathlib.Path(temp) / "nginx.conf"
            journal = pathlib.Path(temp) / "route-journal.json"
            path.write_bytes(CONFIG)
            receipt = self.transaction_receipt(path)
            routes._write_journal(receipt, "enable", str(journal))
            with self.assertRaisesRegex(routes.NginxRouteError, "post-verification"):
                routes.recover_route_journal(
                    path=str(path), journal_path=str(journal),
                    runner=lambda _command: 0, post_verify=lambda: False)
            self.assertTrue(journal.exists())
            self.assertEqual(path.read_bytes(), routes.install_route(CONFIG))
            self.assertTrue(routes.recover_route_journal(
                path=str(path), journal_path=str(journal), runner=lambda _command: 0,
                post_verify=lambda: True))
            self.assertFalse(journal.exists())


if __name__ == "__main__":
    unittest.main()
