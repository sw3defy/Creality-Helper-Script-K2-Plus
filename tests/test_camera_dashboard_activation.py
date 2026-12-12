import importlib.util
import http.server
import pathlib
import shutil
import subprocess
import tempfile
import threading
from types import SimpleNamespace
import unittest
import urllib.request
from unittest import mock


ROOT = pathlib.Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


fluidd = load("camera_dashboard_fluidd_server", ROOT / "features/fluidd/server.py")
mainsail = load("camera_dashboard_mainsail_server", ROOT / "features/mainsail/server.py")


class CameraDashboardActivationTests(unittest.TestCase):
    def test_frontend_entry_injection_preserves_official_html_and_script_order(self):
        original = (b"<!doctype html><html><head><title>frontend</title></head>"
                    b"<body><script type=module src='/app.js'></script></body></html>")
        for server in (fluidd, mainsail):
            with self.subTest(frontend=server.__name__):
                result = server.inject_frontend_scripts(original)
                self.assertEqual(original, (b"<!doctype html><html><head><title>frontend</title></head>"
                                           b"<body><script type=module src='/app.js'></script></body></html>"))
                auth = ("<script src=\"{}\"></script>".format(
                    server.AUTH_BRIDGE_PATH)).encode("ascii")
                camera = ("<script src=\"{}\"></script>".format(
                    server.DASHBOARD_CAMERA_PATH)).encode("ascii")
                self.assertLess(result.index(auth), result.index(camera))
                self.assertLess(result.index(camera), result.index(b"<script type=module"))
                self.assertIn(b"frontend", result)
                self.assertNotIn(auth, original)

    def test_both_owned_servers_serve_the_activation_script_and_derived_entry(self):
        original = (b"<!doctype html><html><head></head><body>"
                    b"<script type=module src='/app.js'></script></body></html>")
        for server in (fluidd, mainsail):
            with self.subTest(frontend=server.__name__), tempfile.TemporaryDirectory(
                    prefix="camera-dashboard-http-") as temporary:
                root = pathlib.Path(temporary)
                index = root / "index.html"
                index.write_bytes(original)
                files = {"index.html": str(index)}
                manifest = {"schema": 1, "version": "test", "package_sha256": "0" * 64}
                handler = server.make_handler(str(root), manifest, files)
                httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
                thread = threading.Thread(target=httpd.serve_forever, daemon=True)
                thread.start()
                try:
                    with mock.patch.object(
                            server, "_safe_regular",
                            return_value=SimpleNamespace(st_size=len(original))):
                        with urllib.request.urlopen(
                                "http://127.0.0.1:{}/".format(httpd.server_port), timeout=3) as response:
                            page = response.read()
                        with urllib.request.urlopen(
                                "http://127.0.0.1:{}{}".format(
                                    httpd.server_port, server.DASHBOARD_CAMERA_PATH),
                                timeout=3) as response:
                            script = response.read()
                            self.assertEqual(response.headers.get("Cache-Control"), "no-store")
                            self.assertEqual(response.headers.get("X-Content-Type-Options"), "nosniff")
                    self.assertIn(server.DASHBOARD_CAMERA_PATH.encode("ascii"), page)
                    self.assertEqual(script, server.DASHBOARD_CAMERA_JS.encode("utf-8"))
                    self.assertEqual(index.read_bytes(), original)
                finally:
                    httpd.shutdown()
                    httpd.server_close()
                    thread.join(timeout=3)

    def test_both_frontends_use_the_same_narrow_activation_script(self):
        self.assertEqual(fluidd.DASHBOARD_CAMERA_JS, mainsail.DASHBOARD_CAMERA_JS)
        script = fluidd.DASHBOARD_CAMERA_JS
        self.assertIn('camera.name === cameraName', script)
        self.assertIn('camera.service === "webrtc-go2rtc"', script)
        self.assertIn('camera.snapshot_url === "/go2rtc/api/frame.jpeg?src=k2plus"', script)
        self.assertIn('const fluiddStream = "/go2rtc/?src=k2plus"', script)
        self.assertIn('const expectedStream = "/go2rtc/api/webrtc?src=k2plus"', script)
        self.assertNotIn("fetch(", script)
        self.assertNotIn("new WebSocket", script)


@unittest.skipUnless(shutil.which("node"), "Node.js is required for the JavaScript fixture")
class CameraDashboardActivationJavaScriptTests(unittest.TestCase):
    def _run(self, port, initial, *, late=False):
        setup = r'''const assert = require("node:assert/strict");
const port = process.argv[2];
const camera = JSON.parse(process.argv[3]);
const late = process.argv[4] === "true";
const unrelated = {name:"My Camera", service:"mjpegstreamer", stream_url:"/webcam/?action=streamer"};
const webcamState = {webcams: late ? [] : [camera, unrelated]};
const state = port === "4408" ? {webcams:webcamState} : {gui:{webcams:webcamState}};
const listeners = [];
const store = {state, subscribe(callback) { listeners.push(callback); }};
const intervalCallbacks = [];
global.window = {location:{port}, setInterval(callback) { intervalCallbacks.push(callback); return intervalCallbacks.length; }, clearInterval() {}};
global.document = {querySelector(selector) { return selector === "#app" ? {__vue__:{ $store:store }} : null; }};
'''
        script_source = fluidd.DASHBOARD_CAMERA_JS
        check = r'''
intervalCallbacks[0]();
if (late) {
  webcamState.webcams = [camera, unrelated];
  listeners.forEach(callback => callback({type:"webcams/replace"}, state));
}
const webcams = port === "4408" ? state.webcams.webcams : state.gui.webcams.webcams;
assert.equal(webcams[0].enabled, true);
assert.equal(webcams[1], unrelated);
if (port === "4408") assert.equal(webcams[0].stream_url, "/go2rtc/?src=k2plus");
else assert.equal(webcams[0].stream_url, "/go2rtc/api/webrtc?src=k2plus");
console.log("ok");
'''
        with tempfile.TemporaryDirectory(prefix="camera-dashboard-js-") as temporary:
            path = pathlib.Path(temporary) / "fixture.js"
            with path.open("w", encoding="utf-8", newline="\n") as stream:
                stream.write(setup + script_source + check)
            result = subprocess.run(
                [shutil.which("node"), str(path), port,
                 __import__("json").dumps(initial), str(late).lower()],
                capture_output=True, text=True, timeout=5, check=False)
        self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
        self.assertEqual(result.stdout.strip(), "ok")

    @staticmethod
    def _camera(stream="/go2rtc/api/webrtc?src=k2plus"):
        return {"name":"Stock First Camera", "service":"webrtc-go2rtc",
                "stream_url":stream,
                "snapshot_url":"/go2rtc/api/frame.jpeg?src=k2plus",
                "enabled":False}

    def test_fluidd_adapts_owned_camera_only(self):
        self._run("4408", self._camera())

    def test_mainsail_enables_owned_camera_only(self):
        self._run("4409", self._camera())

    def test_activation_runs_when_native_webcam_list_arrives_after_store(self):
        self._run("4408", self._camera(), late=True)

    def test_duplicate_owned_rows_fail_closed(self):
        source = fluidd.DASHBOARD_CAMERA_JS
        setup = r'''const assert = require("node:assert/strict");
const camera = {name:"Stock First Camera", service:"webrtc-go2rtc", stream_url:"/go2rtc/api/webrtc?src=k2plus", snapshot_url:"/go2rtc/api/frame.jpeg?src=k2plus"};
const state = {webcams:{webcams:[camera,{...camera}]}}; const store={state,subscribe(){}};
global.window={location:{port:"4408"},setInterval(fn){global.activate=fn;return 1},clearInterval(){}};
global.document={querySelector(){return {__vue__:{ $store:store }}}};
'''
        check = r'''activate(); assert.equal(state.webcams.webcams[0].enabled, undefined); assert.equal(state.webcams.webcams[1].enabled, undefined); console.log("ok");'''
        with tempfile.TemporaryDirectory(prefix="camera-dashboard-duplicate-") as temporary:
            path = pathlib.Path(temporary) / "fixture.js"
            with path.open("w", encoding="utf-8", newline="\n") as stream:
                stream.write(setup + source + check)
            result = subprocess.run([shutil.which("node"), str(path)],
                                    capture_output=True, text=True, timeout=5, check=False)
        self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
        self.assertEqual(result.stdout.strip(), "ok")


if __name__ == "__main__":
    unittest.main()
