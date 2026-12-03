"""Offline listener-level coexistence check for both frontends and Moonraker."""

import contextlib
import hashlib
import http.server
import importlib.util
import io
import json
import os
import pathlib
import tempfile
import threading
import unittest
import urllib.request
from concurrent.futures import ThreadPoolExecutor


ROOT = pathlib.Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


fluidd = load("coexistence_fluidd_server", ROOT / "features/fluidd/server.py")
mainsail = load("coexistence_mainsail_server", ROOT / "features/mainsail/server.py")


class SyntheticMoonrakerHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, _format, *args):
        return None

    def do_GET(self):
        if self.path != "/server/info":
            self.send_error(404)
            return
        payload = json.dumps({"result": {
            "moonraker_version": "synthetic-offline-fixture",
            "klippy_connected": True,
            "klippy_state": "ready",
        }}).encode("ascii")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


@unittest.skipUnless(hasattr(os, "geteuid") and os.geteuid() == 0,
                     "fixed-port integration fixture requires root-owned static files")
class FrontendCoexistenceTests(unittest.TestCase):
    def test_fluidd_standalone_helper_requires_explicit_port(self):
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as result:
                fluidd.main(["--feature-root", "/unused-synthetic-path"])
        self.assertEqual(result.exception.code, 2)

    @staticmethod
    def _distribution(base, name, version, package_digest, module):
        feature_root = base / name
        web_root = feature_root / "www"
        web_root.mkdir(parents=True, mode=0o700)
        os.chmod(feature_root, 0o700)
        os.chmod(web_root, 0o700)
        index = ("<!doctype html><html><head><title>{}</title></head>"
                 "<body>{}</body></html>\n".format(name, name)).encode("ascii")
        app = ("window.fixtureFrontend = '{}';\n".format(name)).encode("ascii")
        assets = {"index.html": index, "app.js": app}
        files = {}
        for relative, content in assets.items():
            path = web_root / relative
            path.write_bytes(content)
            os.chmod(path, 0o600)
            files[relative] = hashlib.sha256(content).hexdigest()
        manifest = {
            "schema": 1,
            "version": version,
            "package_sha256": package_digest,
            "files": files,
        }
        manifest_path = feature_root / "manifest.json"
        manifest_path.write_text(json.dumps(manifest), encoding="ascii")
        os.chmod(manifest_path, 0o600)
        os.chmod(feature_root, 0o700)
        os.chmod(web_root, 0o700)
        return module.load_distribution(str(feature_root))

    def test_fluidd_mainsail_and_native_api_coexist_on_required_ports(self):
        with tempfile.TemporaryDirectory(prefix="stock-first-coexistence-") as temp:
            base = pathlib.Path(temp)
            os.chmod(base, 0o700)
            fluidd_root, fluidd_manifest, fluidd_files = self._distribution(
                base, "fluidd", "1.38.1", "a" * 64, fluidd)
            mainsail_root, mainsail_manifest, mainsail_files = self._distribution(
                base, "mainsail", "2.19.0", "b" * 64, mainsail)

            servers = []
            threads = []
            try:
                servers.append(http.server.ThreadingHTTPServer(
                    ("127.0.0.1", 7125), SyntheticMoonrakerHandler))
                servers.append(http.server.ThreadingHTTPServer(
                    ("127.0.0.1", 4408),
                    fluidd.make_handler(fluidd_root, fluidd_manifest, fluidd_files)))
                servers.append(http.server.ThreadingHTTPServer(
                    ("127.0.0.1", 4409),
                    mainsail.make_handler(mainsail_root, mainsail_manifest,
                                          mainsail_files)))
                threads = [threading.Thread(
                    target=server.serve_forever,
                    kwargs={"poll_interval": 0.02}, daemon=True)
                           for server in servers]
                for thread in threads:
                    thread.start()

                def get(url):
                    with urllib.request.urlopen(url, timeout=3) as response:
                        return response.status, response.read()

                requests = [
                    ("fluidd-home", "http://127.0.0.1:4408/"),
                    ("fluidd-asset", "http://127.0.0.1:4408/app.js"),
                    ("fluidd-bridge", "http://127.0.0.1:4408" +
                     fluidd.AUTH_BRIDGE_PATH),
                    ("mainsail-home", "http://127.0.0.1:4409/"),
                    ("mainsail-asset", "http://127.0.0.1:4409/app.js"),
                    ("mainsail-bridge", "http://127.0.0.1:4409" +
                     mainsail.AUTH_BRIDGE_PATH),
                    ("native-info", "http://127.0.0.1:7125/server/info"),
                ]
                with ThreadPoolExecutor(max_workers=len(requests)) as pool:
                    responses = dict(pool.map(lambda item: (item[0], get(item[1])),
                                              requests))

                for name, (status, _body) in responses.items():
                    self.assertEqual(status, 200, name)
                self.assertIn(b"fluidd", responses["fluidd-home"][1])
                self.assertIn(b"mainsail", responses["mainsail-home"][1])
                self.assertIn(b"synthetic-offline-fixture",
                              responses["native-info"][1])
                self.assertIn(fluidd.AUTH_BRIDGE_PATH.encode("ascii"),
                              responses["fluidd-home"][1])
                self.assertIn(mainsail.AUTH_BRIDGE_PATH.encode("ascii"),
                              responses["mainsail-home"][1])
                self.assertIn(b"server.connection.identify",
                              responses["fluidd-bridge"][1])
                self.assertIn(b"server.connection.identify",
                              responses["mainsail-bridge"][1])
            finally:
                for server in reversed(servers):
                    if any(thread.ident is not None and thread.is_alive()
                           for thread in threads):
                        server.shutdown()
                    server.server_close()
                for thread in threads:
                    if thread.ident is not None:
                        thread.join(timeout=3)


if __name__ == "__main__":
    unittest.main()
