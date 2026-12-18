import asyncio
import http.client
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


component = load("standalone_test_component", "features/timelapse/component.py")
with mock.patch.dict(sys.modules, {"component": component}):
    lapse = load("standalone_test_server", "features/timelapse/standalone.py")


class AuthorizationTests(unittest.TestCase):
    def test_encoder_detection_requires_libx264_video_encoder(self):
        with mock.patch.object(lapse.os.path, "isfile", return_value=True), \
                mock.patch.object(lapse.os, "access", return_value=True), \
                mock.patch.object(lapse.subprocess, "run") as run:
            run.return_value = subprocess.CompletedProcess([], 0, b" V....D libx264 H.264\n")
            self.assertTrue(lapse.h264_available())
            self.assertEqual(run.call_args.args[0], [lapse.FFMPEG, "-hide_banner", "-encoders"])
            run.return_value = subprocess.CompletedProcess([], 0, b" A..... libx264 audio\n")
            self.assertFalse(lapse.h264_available())
            run.side_effect = subprocess.TimeoutExpired("ffmpeg", 5)
            self.assertFalse(lapse.h264_available())

    def test_native_identity_and_actual_peer_are_required(self):
        def native(path, headers=None):
            if headers:
                if headers.get("Authorization") == "Bearer " + "x" * 20:
                    return {"username": "fixture-user"}
                raise ValueError("Rejected")
            return ({"username": "_TRUSTED_USER_"} if path == "/access/user" else
                    {"config": {"authorization": {"trusted_clients": ["192.0.2.0/24"]}}})

        self.assertTrue(lapse.authorized("192.0.2.5", {}, native))
        self.assertFalse(lapse.authorized("198.51.100.1",
                                         {"X-Forwarded-For": "192.0.2.5"}, native))
        self.assertTrue(lapse.authorized("198.51.100.1",
                                         {"Authorization": "Bearer " + "x" * 20}, native))
        self.assertFalse(lapse.authorized("192.0.2.5",
                                          {"Authorization": "Bearer " + "z" * 20}, native))
        self.assertFalse(lapse.authorized("192.0.2.5", {"X-Api-Key": "bad"}, native))

    def test_origins_and_settings_are_bounded(self):
        self.assertTrue(lapse.frontend_origin("192.0.2.5:4411",
                        "http://192.0.2.5:4409", "192.0.2.5", 4411))
        self.assertFalse(lapse.frontend_origin("192.0.2.5:4411",
                         "http://192.0.2.6:4409", "192.0.2.5", 4411))
        for change in ({"parkhead": True}, {"mode": "layermacro"},
                       {"output_framerate": True}, {"storage_mib": 1}):
            with self.assertRaises(ValueError):
                lapse.settings_update(lapse.DEFAULT, change)


@unittest.skipUnless(hasattr(os, "O_NOFOLLOW") and hasattr(os, "geteuid"),
                     "POSIX private-file semantics required")
class StandaloneStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "data"
        self.store = lapse.Store(str(self.root))

    def test_automatic_defaults_and_saved_opt_out_survive_restart(self):
        self.assertTrue(self.store.settings["enabled"])
        self.assertTrue(self.store.settings["autorender"])
        self.store.configure({"enabled": False, "autorender": False, "hyperlapse_cycle": 15})
        restored = lapse.Store(str(self.root))
        self.assertFalse(restored.settings["enabled"])
        self.assertFalse(restored.settings["autorender"])
        self.assertEqual(restored.settings["hyperlapse_cycle"], 15)

    def test_missing_encoder_keeps_capture_and_reports_render_failure(self):
        session = "a" * 32
        folder = Path(component._directory(str(self.root / "frames" / session)))
        frame = folder / "frame000001.jpg"
        component._write_new(str(frame), b"\xff\xd8synthetic\xff\xd9")
        self.assertTrue(self.store.settings["enabled"])
        with self.assertRaisesRegex(ValueError, "H.264"):
            asyncio.run(self.store.render_session(session))
        asyncio.run(self.store._render_report(session))
        self.assertEqual(self.store.error, lapse.ENCODER_UNAVAILABLE)
        self.assertEqual(self.store.events[-1][1]["status"], "error")
        self.assertTrue(frame.exists())
        with self.assertRaisesRegex(ValueError, "H.264"):
            self.store.export("machine.timelapse.render")

    def test_new_print_starts_capture_and_completion_schedules_render(self):
        states = iter(("standby", "printing", "complete"))
        original_sleep = asyncio.sleep
        ticks = []

        async def tick(_):
            ticks.append(1)
            await original_sleep(0)
            if len(ticks) == 3:
                raise asyncio.CancelledError

        def capture(session, number):
            folder = component._directory(str(self.root / "frames" / session))
            name = "frame{:06d}.jpg".format(number)
            component._write_new(str(Path(folder) / name), b"\xff\xd8fixture\xff\xd9")
            return name

        def status(_):
            return {"status": {"print_stats": {"state": next(states), "filename": "fixture.gcode"}}}

        with mock.patch.object(lapse, "native_get", side_effect=status), \
                mock.patch.object(self.store, "_room", return_value=True), \
                mock.patch.object(self.store, "_capture", side_effect=capture), \
                mock.patch.object(self.store, "_render_report", new_callable=mock.AsyncMock) as render, \
                mock.patch.object(lapse.asyncio, "sleep", side_effect=tick):
            with self.assertRaises(asyncio.CancelledError):
                asyncio.run(self.store.monitor())
        self.assertEqual(self.store.last["framecount"], 1)
        render.assert_awaited_once()

    def test_owned_files_and_rpc_are_confined(self):
        video = self.root / "videos" / ("a" * 32 + ".mp4")
        component._write_new(str(video), b"0000ftypfixture")
        result = self.store.rpc("server.files.get_directory", {"path": "timelapse"})
        self.assertEqual(result["files"][0]["filename"], video.name)
        for method, params in (("printer.gcode.script", {"script": "no"}),
                               ("server.files.delete_file", {"path": "timelapse/../x"}),
                               ("machine.timelapse.post_settings", {"parkhead": True})):
            with self.assertRaises(ValueError):
                self.store.rpc(method, params)
        self.store.rpc("server.files.move", {"source": "timelapse/" + video.name,
                                           "dest": "timelapse/test.mp4"})
        self.store.rpc("server.files.delete_file", {"path": "timelapse/test.mp4"})
        self.assertFalse(video.exists())

    def test_existing_unowned_data_is_not_adopted(self):
        other = Path(self.tmp.name) / "unknown"
        other.mkdir(mode=0o700)
        (other / "unknown").write_text("preserve")
        with self.assertRaises(ValueError):
            lapse.Store(str(other))
        self.assertEqual((other / "unknown").read_text(), "preserve")

    def test_native_preview_resolves_only_private_owned_frames(self):
        session = "a" * 32
        folder = Path(component._directory(str(self.root / "frames" / session)))
        data = b"\xff\xd8synthetic\xff\xd9"
        component._write_new(str(folder / "frame000001.jpg"), data)
        self.store.last["lastframefile"] = session + "/frame000001.jpg"
        self.assertEqual(self.store.frame("frame000001.jpg"), data)
        self.assertEqual(self.store.frame(session + "/frame000001.jpg"), data)
        with self.assertRaises(ValueError):
            self.store.frame("../frame000001.jpg")

    def test_failed_first_capture_cannot_export_previous_session(self):
        self.store.settings["enabled"] = True
        self.store.state.armed = True
        self.store.last_session = "a" * 32
        self.store.last = {"framecount": 2, "lastframefile": "old"}
        status = {"status": {"print_stats": {"state": "printing", "filename": "new.gcode"}}}
        with mock.patch.object(lapse, "native_get", return_value=status), \
                mock.patch.object(self.store, "_room", return_value=True), \
                mock.patch.object(self.store, "_capture", side_effect=OSError), \
                mock.patch.object(lapse.asyncio, "sleep", side_effect=asyncio.CancelledError):
            with self.assertRaises(asyncio.CancelledError):
                asyncio.run(self.store.monitor())
        self.assertIsNone(self.store.last_session)
        self.assertEqual(self.store.last["framecount"], 0)

    def test_http_origin_and_native_authorization_gate(self):
        server = lapse.Server(("127.0.0.1", 0), lapse.Handler)
        server.store, server.package = self.store, "0" * 64
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join, 3)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        def request(origin):
            conn = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=3)
            try:
                conn.request("POST", "/api/rpc", json.dumps({
                    "method": "machine.timelapse.get_settings", "params": {}}),
                    {"Origin": origin, "Content-Type": "application/json"})
                response = conn.getresponse()
                return response.status, response.read()
            finally:
                conn.close()
        with mock.patch.object(lapse, "authorized", return_value=True):
            status, body = request("http://127.0.0.1:4408")
            self.assertEqual(status, 200)
            self.assertIn("blockedsettings", json.loads(body)["result"])
            self.assertEqual(request("http://evil.invalid:4408")[0], 403)
        with mock.patch.object(lapse, "authorized", return_value=False):
            self.assertEqual(request("http://127.0.0.1:4409")[0], 403)


@unittest.skipUnless(shutil.which("node"), "Node.js required for frontend bridge fixture")
class FrontendBridgeTests(unittest.TestCase):
    def test_native_panels_use_only_owned_timers_and_preserve_other_requests(self):
        fluidd = load("lapse_fluidd_bridge", "features/fluidd/server.py")
        mainsail = load("lapse_mainsail_bridge", "features/mainsail/server.py")
        self.assertEqual(fluidd.AUTH_BRIDGE_JS, mainsail.AUTH_BRIDGE_JS)
        setup = r'''
const assert = require("node:assert/strict");
global.window = {location:{protocol:"http:", hostname:"192.0.2.10", port:"4408",
  href:"http://192.0.2.10:4408/"}, addEventListener(){}, setTimeout(){}};
global.document = {addEventListener(){}};
global.MessageEvent = class {constructor(type, data){this.type=type; this.data=data.data; this.isTrusted=false;}};
class Socket {
  static OPEN=1;
  constructor(){this.url="ws://192.0.2.10:7125/websocket"; this.readyState=1;
    this.handlers={}; this.sent=[]; this.received=[];}
  addEventListener(type, cb){this.handlers[type]=cb;}
  send(data){this.sent.push(JSON.parse(data));}
  dispatchEvent(event){if(this.handlers[event.type]) this.handlers[event.type](event);
    if(!event.stopped) this.received.push(JSON.parse(event.data));}
  native(data){this.dispatchEvent({type:"message", isTrusted:true, data:JSON.stringify(data),
    stopImmediatePropagation(){this.stopped=true;}});}
}
window.WebSocket=Socket;
const calls=[];
global.fetch=async (url, opts) => {
  calls.push({url, opts});
  const data = url.endsWith("/api/capabilities") ? {feature:"timelapse-standalone",version:"2.1.0"} :
    url.includes("/api/events") ? {sequence:0,events:[]} : {result:{enabled:false}};
  return {ok:true,json:async()=>data};
};
'''
        check = r'''
const tick=()=>new Promise(resolve=>setImmediate(resolve));
(async()=>{
  const socket=new Socket();
  socket.send(JSON.stringify({id:1,method:"server.info"}));
  socket.native({id:1,result:{components:["klippy"]}});
  await tick();
  assert.deepEqual(socket.received[0].result.components,["klippy","timelapse"]);
  socket.send(JSON.stringify({id:2,method:"machine.timelapse.get_settings",params:{}}));
  socket.send(JSON.stringify({id:3,method:"printer.gcode.script",params:{script:"fixture"}}));
  await tick();
  assert.deepEqual(socket.sent.map(x=>x.method),["server.info","printer.gcode.script"]);
  assert.equal(socket.received.find(x=>x.id===2).result.enabled,false);
  assert.equal(calls.filter(x=>x.url.endsWith("/api/rpc")).length,1);
  assert.equal(calls.find(x=>x.url.endsWith("/api/rpc")).opts.credentials,"omit");
  socket.send(JSON.stringify({id:4,method:"server.config"}));
  socket.native({id:4,result:{orig:{},config:{}}});
  const config=socket.received.find(x=>x.id===4).result;
  assert.equal(config.orig.timelapse.snapshoturl,"/go2rtc/api/frame.jpeg?src=k2plus");
  assert.equal(config.config.timelapse.snapshoturl,config.orig.timelapse.snapshoturl);
  const reordered=new Socket();
  reordered.send(JSON.stringify({id:5,method:"server.info"}));
  reordered.send(JSON.stringify({id:6,method:"server.config"}));
  reordered.native({id:6,result:{orig:{},config:{}}});
  assert.equal(reordered.received.length,0);
  reordered.native({id:5,result:{components:["klippy"]}});
  await tick();
  assert.equal(reordered.received.find(x=>x.id===6).result.orig.timelapse.snapshoturl,
    "/go2rtc/api/frame.jpeg?src=k2plus");
})().catch(error=>{console.error(error);process.exitCode=1;});
'''
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bridge.js"
            path.write_text(setup + fluidd.AUTH_BRIDGE_JS + check, encoding="utf-8")
            run = subprocess.run([shutil.which("node"), str(path)], capture_output=True,
                                 text=True, timeout=10)
        self.assertEqual(run.returncode, 0, run.stderr + run.stdout)


if __name__ == "__main__":
    unittest.main()
