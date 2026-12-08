import http.server
import importlib.util
import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import threading
import unittest
import urllib.request
from unittest import mock


ROOT = pathlib.Path(__file__).resolve().parents[1]
SERVER_PATH = ROOT / "features" / "fluidd" / "server.py"
SPEC = importlib.util.spec_from_file_location("stock_first_fluidd_auth_bridge_test", SERVER_PATH)
fluidd = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fluidd)


class FluiddAuthBridgeHttpTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="stock-first-fluidd-bridge-")
        self.addCleanup(self.temporary.cleanup)
        self.root = pathlib.Path(self.temporary.name)
        self.index_bytes = (
            b"<!doctype html><html><head><title>Fluidd fixture</title>"
            b"</head><body><script type=module src=\"/app.js\"></script></body></html>"
        )
        self.index_path = self.root / "index.html"
        self.index_path.write_bytes(self.index_bytes)
        manifest = {"package_sha256": "0" * 64, "version": "1.38.1"}
        handler = fluidd.make_handler(str(self.root), manifest, {
            "index.html": str(self.index_path)})
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        def stop_server():
            self.server.shutdown()
            self.server.server_close()
            self.thread.join(timeout=3)
        self.addCleanup(stop_server)

    def _get(self, path, method="GET"):
        request = urllib.request.Request(
            "http://127.0.0.1:{}{}".format(self.server.server_port, path),
            method=method)
        try:
            return urllib.request.urlopen(request, timeout=3)
        except Exception as error:
            if hasattr(error, "read"):
                error.read()
            if hasattr(error, "close"):
                error.close()
            return error

    def test_injects_owned_bridge_before_official_frontend_code(self):
        with mock.patch.object(fluidd, "_safe_regular", side_effect=os.lstat):
            response = self._get("/")
            payload = response.read()
        self.assertEqual(response.status, 200)
        tag = ("<script src=\"{}\"></script>".format(
            fluidd.AUTH_BRIDGE_PATH)).encode("ascii")
        self.assertLess(payload.index(tag), payload.index(b"<script type=module"))
        self.assertEqual(self.index_path.read_bytes(), self.index_bytes)
        self.assertEqual(int(response.headers["Content-Length"]), len(payload))

    def test_serves_adapter_source_as_independently_owned_runtime_code(self):
        with mock.patch.object(fluidd, "_safe_regular", side_effect=os.lstat):
            response = self._get(fluidd.AUTH_BRIDGE_PATH)
            payload = response.read()
        self.assertEqual(response.status, 200)
        self.assertEqual(payload, fluidd.AUTH_BRIDGE_JS.encode("utf-8"))
        self.assertIn(b"access.oneshot_token", payload)
        self.assertIn(b"credentials: \"omit\"", payload)

    def test_missing_head_close_tag_fails_without_serving_unbridged_app(self):
        self.index_path.write_bytes(b"<!doctype html><html><body>broken</body></html>")
        with mock.patch.object(fluidd, "_safe_regular", side_effect=os.lstat):
            response = self._get("/")
        self.assertEqual(response.code, 503)

    def test_post_api_remains_non_proxying(self):
        import http.client

        connection = http.client.HTTPConnection(
            "127.0.0.1", self.server.server_port, timeout=3)
        with mock.patch.object(fluidd, "_safe_regular", side_effect=os.lstat):
            connection.request("POST", "/server/files/upload", body=b"synthetic-only")
            response = connection.getresponse()
            response.read()
        self.assertEqual(response.status, 405)
        connection.close()


@unittest.skipUnless(shutil.which("node"), "Node.js is required for JavaScript bridge fixtures")
class FluiddAuthBridgeJavaScriptTests(unittest.TestCase):
    def test_camera_auth_handoff_works_without_referrer_and_checks_parent_origin(self):
        setup = r'''const listeners = {};
const sent = [];
const parent = {postMessage(payload, targetOrigin) { sent.push({payload, targetOrigin}); }};
let now = 100000;
let watchdog = null;
const elements = {
  camera:{addEventListener(){}, play:async()=>{}, readyState:0, currentTime:0,
    videoWidth:640, videoHeight:360},
  message:{textContent:""},
  snapshot:{disabled:true, addEventListener(){}}
};
global.window = {parent, location:{protocol:"http:", hostname:"192.0.2.10", port:"4410"},
  addEventListener(type, cb){listeners[type]=cb;},
  removeEventListener(){}, setTimeout(){return 1;}, clearTimeout(){},
  setInterval(cb, interval){watchdog={cb, interval}; return 2;}, clearInterval(){}};
global.location = window.location;
global.document = {referrer:"", getElementById(id){return elements[id];},
  createElement(name){assert.equal(name,"canvas"); return {width:0,height:0,
    getContext(){return {drawImage(){}};}, toBlob(callback){callback(new Blob(["jpeg"]));}};}};
global.crypto = {getRandomValues(bytes){bytes.fill(7); return bytes;}};
const NativeDate = Date;
global.Date = class extends NativeDate { static now(){return now;} };
class FakePeer {
  constructor(){this.iceGatheringState="complete"; this.connectionState="new";
    this.iceConnectionState="new"; this.localDescription=null;}
  addTransceiver(){}
  createOffer(){return Promise.resolve({type:"offer",sdp:"v=0\r\n"});}
  setLocalDescription(value){this.localDescription=value; return Promise.resolve();}
  addEventListener(){}
  removeEventListener(){}
  setRemoteDescription(){return Promise.resolve();}
  getSenders(){return [];}
  close(){}
}
global.RTCPeerConnection = FakePeer;
const calls = [];
global.fetch = async (url, options) => {
  calls.push({url:String(url), options});
  return {ok:true, status:String(url)==="/webrtc" ? 201 : 204,
    headers:{get(name){return name==="X-StockFirst-Camera-Session" ? "s".repeat(43) : null;}},
    text:async()=>"v=0\r\n"};
};
'''
        check = r'''const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const viewer = fs.readFileSync(process.argv[2], "utf8");
const tick = () => new Promise(resolve => setImmediate(resolve));
(async () => {
  eval(viewer);
  assert.equal(document.referrer, "");
  assert.equal(sent.length, 1);
  assert.equal(sent[0].targetOrigin, "*");
  const request = sent[0].payload;
  assert.equal(request.type, "stock-first-camera-auth-request");
  assert.match(request.nonce, /^[0-9a-f]{32}$/);
  const response = {type:"stock-first-camera-auth-response", nonce:request.nonce,
    credential:{kind:"bearer", value:"synthetic-native-jwt"}};
  listeners.message({source:parent, origin:"http://192.0.2.10:8090", data:response});
  await tick();
  assert.equal(calls.length, 0);
  listeners.message({source:parent, origin:"http://192.0.2.10:4409", data:response});
  await tick(); await tick(); await tick();
  assert.equal(calls.length, 1);
  assert.equal(calls[0].url, "/webrtc");
  assert.equal(calls[0].options.headers.Authorization, "Bearer synthetic-native-jwt");
  assert.equal(watchdog.interval, 2500);
  elements.camera.readyState = 2;
  elements.camera.currentTime = 1;
  now += 2500;
  watchdog.cb();
  await tick();
  assert.equal(elements.message.textContent, "Live camera");
  assert.equal(elements.snapshot.disabled, false);
  assert.equal(calls.length, 2);
  assert.equal(calls[1].url, "/snapshot-frame");
  assert.equal(calls[1].options.headers.Authorization, "Bearer synthetic-native-jwt");
  assert.equal(calls[1].options.headers["X-StockFirst-Camera-Session"], "s".repeat(43));
  assert.equal(calls[1].options.credentials, "same-origin");
  now += 15000;
  watchdog.cb();
  assert.match(elements.message.textContent, /video stalled; reconnecting/);
  assert.equal(elements.snapshot.disabled, true);
  process.stdout.write("camera auth handoff fixture passed\n");
})().catch(error => { console.error(error); process.exitCode = 1; });
'''
        with tempfile.TemporaryDirectory(prefix="stock-first-camera-viewer-") as temp:
            script = pathlib.Path(temp) / "camera-viewer-test.js"
            with script.open("w", encoding="utf-8", newline="\n") as stream:
                stream.write(setup + check)
            result = subprocess.run(
                [shutil.which("node"), str(script),
                 str(ROOT / "features" / "camera" / "viewer.js")],
                capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertIn("camera auth handoff fixture passed", result.stdout)

    def test_camera_credential_reply_is_bound_to_exact_camera_frame(self):
        setup = r'''const location = new URL("http://192.0.2.10:4408/");
const listeners = {};
const sent = [];
const frameWindow = {postMessage(payload, origin) { sent.push({payload, origin}); }};
const frame = {src: "http://192.0.2.10:4410/", contentWindow: frameWindow};
global.fetch = async () => ({ok:false, status:401, json:async () => ({})});
global.window = {location,
  addEventListener(type, callback) { listeners[type] = callback; }};
global.document = {querySelectorAll() { return [frame]; }};
global.MessageEvent = class { constructor(type, values) { this.type = type; this.data = values.data; } };
class FakeWebSocket {
  static OPEN = 1;
  constructor(url) { this.url = url; this.readyState = 1; this.sent = []; this.events = []; }
  send(data) { this.sent.push(data); }
  dispatchEvent(event) { this.events.push(event); return true; }
}
window.WebSocket = FakeWebSocket;
'''
        check = r'''
const assert = require("node:assert/strict");
const ws = new window.WebSocket("ws://192.0.2.10:7125/websocket");
ws.send(JSON.stringify({method:"server.connection.identify",
                        params:{access_token:"synthetic-camera-jwt"}}));
const request = {type:"stock-first-camera-auth-request", nonce:"0123456789abcdef0123456789abcdef"};
listeners.message({origin:"http://192.0.2.10:4410", source:{}, data:request});
listeners.message({origin:"http://192.0.2.10:4410", source:frameWindow, data:request});
assert.equal(sent.length, 1);
assert.equal(sent[0].origin, "http://192.0.2.10:4410");
assert.equal(sent[0].payload.credential.value, "synthetic-camera-jwt");
document.querySelectorAll = () => [frame, frame];
listeners.message({origin:"http://192.0.2.10:4410", source:frameWindow, data:request});
assert.equal(sent.length, 1);
document.querySelectorAll = () => [{src:"http://evil.invalid:4410/", contentWindow:frameWindow}];
listeners.message({origin:"http://192.0.2.10:4410", source:frameWindow, data:request});
assert.equal(sent.length, 1);
process.stdout.write("camera credential frame binding passed\n");
'''
        with tempfile.TemporaryDirectory(prefix="stock-first-camera-bridge-") as temp:
            script = pathlib.Path(temp) / "camera-bridge-test.js"
            with script.open("w", encoding="utf-8", newline="\n") as stream:
                stream.write(setup + fluidd.AUTH_BRIDGE_JS + check)
            result = subprocess.run(
                [shutil.which("node"), str(script)], capture_output=True,
                text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertIn("camera credential frame binding passed", result.stdout)

    def test_native_rpc_http_mapping_and_error_preservation(self):
        setup = r'''global.window = {location: {href: "http://fluidd.test/"},
  addEventListener() {}};
global.MessageEvent = class { constructor(type, values) { this.type = type; this.data = values.data; } };
class FakeWebSocket {
  static OPEN = 1;
  constructor(url) { this.url = url; this.readyState = 1; this.sent = []; this.events = []; }
  send(data) { this.sent.push(data); }
  dispatchEvent(event) { this.events.push(event); return true; }
}
window.WebSocket = FakeWebSocket;
const calls = [];
const replies = [
  {ok: true, status: 200, payload: {result: {username: "_TRUSTED_USER_", source: "moonraker"}}},
  {ok: true, status: 200, payload: {result: "native-one-shot-fixture"}},
  {ok: true, status: 200, payload: {result: {username: "fixture-user", token: "fixture-login-jwt", refresh_token: "fixture-refresh", action: "user_logged_in"}}},
  {ok: true, status: 200, payload: {result: {username: "fixture-user", source: "moonraker"}}},
  {ok: false, status: 401, payload: {error: {code: 401, message: "JWT Expired"}}},
  {ok: false, status: 401, payload: {error: {code: 401, message: "Invalid session"}}}
];
global.fetch = async (url, options) => {
  if (String(url).endsWith("/__stock_first__/camera-session")) {
    return {ok:false, status:401, json:async () => ({})};
  }
  calls.push({url: String(url), options});
  const reply = replies.shift();
  return {ok: reply.ok, status: reply.status, json: async () => reply.payload};
};
'''
        check = r'''
const assert = require("node:assert/strict");
const tick = () => new Promise(resolve => setImmediate(resolve));
(async () => {
  const ws = new window.WebSocket("ws://printer.test:7125/websocket");
  ws.send(JSON.stringify({jsonrpc:"2.0", method:"server.connection.identify", params:{}}));
  ws.send(JSON.stringify({jsonrpc:"2.0", id:1, method:"access.get_user"}));
  await tick();
  assert.equal(ws.sent.length, 1);
  assert.equal(calls.length, 1);
  assert.equal(calls[0].url, "http://printer.test:7125/access/user");
  assert.equal(calls[0].options.headers.Authorization, undefined);
  assert.deepEqual(JSON.parse(ws.events[0].data), {
    jsonrpc:"2.0", id:1,
    result:{username:"_TRUSTED_USER_", source:"moonraker"}
  });
  ws.send(JSON.stringify({jsonrpc:"2.0", id:2, method:"access.oneshot_token"}));
  await tick();
  assert.equal(calls[1].url, "http://printer.test:7125/access/oneshot_token");
  assert.equal(JSON.parse(ws.events[1].data).result, "native-one-shot-fixture");
  ws.send(JSON.stringify({jsonrpc:"2.0", id:3, method:"access.login",
                          params:{username:"fixture-user", password:"synthetic-only", source:"moonraker"}}));
  await tick();
  assert.equal(calls[2].url, "http://printer.test:7125/access/login");
  assert.equal(calls[2].options.method, "POST");
  const loginBody = JSON.parse(calls[2].options.body);
  assert.equal(loginBody.action, "user_logged_in");
  assert.equal(loginBody.password, "synthetic-only");
  assert.equal(JSON.parse(ws.events[2].data).result.token, "fixture-login-jwt");
  ws.send(JSON.stringify({jsonrpc:"2.0", id:4, method:"access.get_user"}));
  await tick();
  assert.equal(calls[3].options.headers.Authorization, "Bearer fixture-login-jwt");
  ws.send(JSON.stringify({jsonrpc:"2.0", id:5, method:"access.get_user"}));
  await tick();
  assert.deepEqual(JSON.parse(ws.events[4].data).error,
                   {code:401, message:"JWT Expired"});
  ws.send(JSON.stringify({jsonrpc:"2.0", id:6, method:"access.oneshot_token"}));
  await tick();
  assert.deepEqual(JSON.parse(ws.events[5].data).error,
                   {code:401, message:"Invalid session"});
  ws.send(JSON.stringify({jsonrpc:"2.0", id:7, method:"printer.info"}));
  assert.equal(ws.sent.length, 2);
  assert.equal(JSON.parse(ws.sent[1]).method, "printer.info");
  process.stdout.write("bridge JavaScript fixtures passed\n");
})().catch(error => { console.error(error); process.exitCode = 1; });
'''
        with tempfile.TemporaryDirectory(prefix="stock-first-fluidd-js-") as temp:
            script = pathlib.Path(temp) / "bridge-test.js"
            with script.open("w", encoding="utf-8", newline="\n") as stream:
                stream.write(setup + fluidd.AUTH_BRIDGE_JS + check)
            result = subprocess.run(
                [shutil.which("node"), str(script)], capture_output=True,
                text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertIn("bridge JavaScript fixtures passed", result.stdout)

    def test_native_commands_are_single_dispatch_and_auth_responses_keep_ids(self):
        setup = r'''global.window = {location: {href: "http://fluidd.test/"},
  addEventListener() {}};
global.MessageEvent = class { constructor(type, values) { this.type = type; this.data = values.data; } };
class FakeWebSocket {
  static OPEN = 1;
  constructor(url) { this.url = url; this.readyState = 1; this.sent = []; this.events = []; }
  send(data) { this.sent.push(data); }
  dispatchEvent(event) { this.events.push(event); return true; }
}
window.WebSocket = FakeWebSocket;
const pending = [];
const cameraSessions = [];
global.fetch = (url, options) => {
  if (String(url).endsWith("/__stock_first__/camera-session")) {
    cameraSessions.push({url, options});
    return Promise.resolve({ok:false, status:401, json:async () => ({})});
  }
  return new Promise(resolve => pending.push({url, options, resolve}));
};
'''
        check = r'''
const assert = require("node:assert/strict");
const tick = () => new Promise(resolve => setImmediate(resolve));
(async () => {
  const ws = new window.WebSocket("ws://printer.test:7125/websocket");
  const identify = JSON.stringify({jsonrpc:"2.0", method:"server.connection.identify",
                                   params:{access_token:"synthetic-token-a"}});
  ws.send(identify);
  const ws2 = new window.WebSocket("ws://printer.test:7125/websocket");
  ws2.send(JSON.stringify({jsonrpc:"2.0", method:"server.connection.identify",
                           params:{access_token:"synthetic-token-b"}}));
  await tick();
  assert.equal(cameraSessions.length, 2);
  assert.deepEqual(cameraSessions.map(item => JSON.parse(item.options.body)), [
    {credential:{kind:"bearer", value:"synthetic-token-a"}},
    {credential:{kind:"bearer", value:"synthetic-token-b"}}
  ]);
  const user = JSON.stringify({jsonrpc:"2.0", id:41, method:"access.get_user"});
  const users = JSON.stringify({jsonrpc:"2.0", id:42, method:"access.users.list"});
  ws.send(user);
  ws.send(users);
  ws2.send(user);
  assert.equal(pending.length, 3);
  assert.equal(pending[0].options.headers.Authorization, "Bearer synthetic-token-a");
  assert.equal(pending[1].options.headers.Authorization, "Bearer synthetic-token-a");
  assert.equal(pending[2].options.headers.Authorization, "Bearer synthetic-token-b");

  const motion = JSON.stringify({jsonrpc:"2.0", id:43, method:"printer.gcode.script",
                                 params:{script:"G28"}});
  const print = JSON.stringify({jsonrpc:"2.0", id:44, method:"printer.print.start",
                                params:{filename:"synthetic-only.gcode"}});
  ws.send(motion);
  ws.send(print);
  assert.equal(ws.sent.length, 3);
  assert.equal(ws.sent[1], motion);
  assert.equal(ws.sent[2], print);
  assert.equal(pending.length, 3);

  pending[1].resolve({ok:true, status:200, json:async () => ({result:["native-user"]})});
  pending[0].resolve({ok:true, status:200, json:async () => ({result:{username:"native-user"}})});
  pending[2].resolve({ok:true, status:200, json:async () => ({result:{username:"other-user"}})});
  await tick();
  await tick();
  assert.deepEqual(ws.events.map(event => JSON.parse(event.data).id), [42, 41]);
  assert.deepEqual(JSON.parse(ws.events[0].data).result, ["native-user"]);
  assert.deepEqual(JSON.parse(ws.events[1].data).result, {username:"native-user"});
  assert.deepEqual(JSON.parse(ws2.events[0].data), {
    jsonrpc:"2.0", id:41, result:{username:"other-user"}
  });
  process.stdout.write("single-dispatch and correlation fixtures passed\n");
})().catch(error => { console.error(error); process.exitCode = 1; });
'''
        with tempfile.TemporaryDirectory(prefix="stock-first-fluidd-correlation-") as temp:
            script = pathlib.Path(temp) / "bridge-correlation-test.js"
            with script.open("w", encoding="utf-8", newline="\n") as stream:
                stream.write(setup + fluidd.AUTH_BRIDGE_JS + check)
            result = subprocess.run(
                [shutil.which("node"), str(script)], capture_output=True,
                text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertIn("single-dispatch and correlation fixtures passed", result.stdout)


if __name__ == "__main__":
    unittest.main()
