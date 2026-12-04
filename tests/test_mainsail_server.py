import hashlib
import http.client
import importlib.util
import json
import os
import pathlib
import shutil
import tempfile
import threading
import unittest
from unittest import mock
from http.server import ThreadingHTTPServer


ROOT = pathlib.Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


mainsail = load("mainsail_server_test", ROOT / "features/mainsail/server.py")
fluidd = load("fluidd_server_parity_test", ROOT / "features/fluidd/server.py")


class MainsailServerTests(unittest.TestCase):
    def test_default_port_is_the_permanent_mainsail_assignment(self):
        self.assertEqual(mainsail.DEFAULT_PORT, 4409)

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="stock-first-mainsail-")
        self.addCleanup(self.temporary.cleanup)
        self.feature_root = pathlib.Path(self.temporary.name) / "features" / "mainsail"
        self.web_root = self.feature_root / "www"
        self.web_root.mkdir(parents=True, mode=0o700)
        for path in (self.feature_root.parent, self.feature_root, self.web_root):
            os.chmod(path, 0o700)
        self.index = (b"<!doctype html><html><head><title>Mainsail fixture</title>"
                      b"</head><body>fixture</body></html>\n")
        (self.web_root / "index.html").write_bytes(self.index)
        os.chmod(self.web_root / "index.html", 0o600)
        self.package_digest = "c4d9d96f89851c6ae0709c2f20725447f3fe8c57cf193869b0083441bd93378a"
        manifest = {
            "schema": 1,
            "version": "2.19.0",
            "package_sha256": self.package_digest,
            "files": {"index.html": hashlib.sha256(self.index).hexdigest()},
        }
        manifest_path = self.feature_root / "manifest.json"
        manifest_path.write_text(json.dumps(manifest), encoding="ascii")
        os.chmod(manifest_path, 0o600)

    def test_release_identity_and_fluidd_auth_bridge_are_pinned(self):
        self.assertEqual(mainsail.AUTH_BRIDGE_JS, fluidd.AUTH_BRIDGE_JS)
        self.assertEqual(mainsail.AUTH_BRIDGE_PATH, fluidd.AUTH_BRIDGE_PATH)
        self.assertEqual(mainsail.AUTH_BRIDGE_PATH,
                         "/__stock_first__/moonraker-http-auth-bridge.js")

    @unittest.skipUnless(hasattr(os, "geteuid") and os.geteuid() == 0,
                         "secure static-tree fixture requires root metadata")
    def test_health_static_spa_auth_bridge_and_write_rejection(self):
        root, manifest, files = mainsail.load_distribution(str(self.feature_root))
        server = ThreadingHTTPServer(("127.0.0.1", 0),
                                     mainsail.make_handler(root, manifest, files))
        server.daemon_threads = True
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.addCleanup(thread.join, 2)
        port = server.server_address[1]

        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
        self.addCleanup(connection.close)
        connection.request("GET", "/healthz")
        response = connection.getresponse()
        self.assertEqual(response.status, 503)
        response.read()

        with mock.patch.object(mainsail, "moonraker_http_ready", return_value=True):
            connection.request("GET", "/healthz")
            response = connection.getresponse()
        self.assertEqual(response.status, 200)
        self.assertEqual(json.loads(response.read()), {
            "status": "ok", "feature": "mainsail", "version": "2.19.0",
            "package_sha256": self.package_digest,
        })

        connection.request("GET", "/")
        response = connection.getresponse()
        self.assertEqual(response.status, 200)
        bridge = ("<script src=\"{}\"></script>".format(
            mainsail.AUTH_BRIDGE_PATH).encode("ascii"))
        self.assertEqual(response.read(), self.index.replace(b"</head>", bridge + b"</head>"))

        connection.request("GET", mainsail.AUTH_BRIDGE_PATH)
        response = connection.getresponse()
        self.assertEqual(response.status, 200)
        self.assertEqual(response.read(), mainsail.AUTH_BRIDGE_JS.encode("utf-8"))
        connection.request("POST", "/printer/print/start")
        # With no native Moonraker fixture, a printer write route must fail
        # visibly instead of falling through to the frontend SPA.
        self.assertEqual(connection.getresponse().status, 502)

    @unittest.skipUnless(hasattr(os, "geteuid") and os.geteuid() == 0,
                         "secure static-tree fixture requires root metadata")
    def test_manifest_tampering_and_path_escape_fail_closed(self):
        root, _manifest, _files = mainsail.load_distribution(str(self.feature_root))
        (self.web_root / "index.html").write_bytes(b"changed")
        with self.assertRaises(mainsail.MainsailError):
            mainsail.load_distribution(str(self.feature_root))

        (self.web_root / "index.html").write_bytes(self.index)
        os.chmod(self.web_root / "index.html", 0o600)
        manifest_path = self.feature_root / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="ascii"))
        manifest["files"]["../escape"] = "0" * 64
        manifest_path.write_text(json.dumps(manifest), encoding="ascii")
        os.chmod(manifest_path, 0o600)
        with self.assertRaises(mainsail.MainsailError):
            mainsail.load_distribution(str(self.feature_root))


if __name__ == "__main__":
    unittest.main()
