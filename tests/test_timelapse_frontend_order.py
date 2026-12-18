import importlib.util
import pathlib
import shutil
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def bridge(frontend):
    spec = importlib.util.spec_from_file_location(
        "timelapse_" + frontend, ROOT / "features" / frontend / "server.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.AUTH_BRIDGE_JS


@unittest.skipUnless(shutil.which("node"), "Node.js is required for the bridge fixture")
class TimelapseFrontendOrderTests(unittest.TestCase):
    def test_frontend_receives_only_the_projected_response(self):
        setup = r"""
global.window = {location:{protocol:"http:", hostname:"192.0.2.10", port:"4408",
  href:"http://192.0.2.10:4408/"}, addEventListener(){}, setTimeout(){return 1;}};
global.MessageEvent = class {
  constructor(type, data) { this.type=type; this.data=data.data; this.isTrusted=false; }
  stopImmediatePropagation() { this.stopped=true; }
};
class Socket {
  static OPEN=1;
  constructor(url) { this.url=url; this.readyState=1; this.listeners={}; this.sent=[]; }
  addEventListener(type, cb) { (this.listeners[type] ||= []).push(cb); }
  set onmessage(cb) { this.addEventListener("message", cb); }
  send(data) { this.sent.push(data); }
  dispatchEvent(event) {
    for (const cb of this.listeners[event.type] || []) {
      cb(event);
      if (event.stopped) break;
    }
  }
  receive(result) {
    const event=new MessageEvent("message",{data:JSON.stringify(result)});
    event.isTrusted=true;
    this.dispatchEvent(event);
  }
}
window.WebSocket=Socket;
let available=true;
global.fetch=async url => ({ok:available, json:async()=>String(url).endsWith("/api/capabilities")
  ? {feature:"timelapse-standalone",version:"2.1.0"} : {sequence:0,events:[]}});
"""
        check = r"""
const assert=require("node:assert/strict");
const tick=()=>new Promise(resolve=>setImmediate(resolve));
(async()=>{
  const socket=new window.WebSocket("ws://192.0.2.10:7125/websocket");
  assert.ok(socket instanceof Socket);
  assert.equal(window.WebSocket.OPEN,1);
  const received=[];
  socket.onmessage=event=>received.push({trusted:event.isTrusted, data:JSON.parse(event.data)});
  socket.send(JSON.stringify({id:1,method:"server.info"}));
  socket.send(JSON.stringify({id:2,method:"server.config"}));
  socket.receive({id:2,result:{orig:{},config:{}}});
  socket.receive({id:1,result:{components:["history"]}});
  await tick(); await tick();
  assert.deepEqual(received.map(x=>[x.data.id,x.trusted]),[[1,false],[2,false]]);
  assert.ok(received[0].data.result.components.includes("timelapse"));
  assert.ok(received[1].data.result.config.timelapse);
  assert.equal(socket.sent.length,2);

  available=false;
  const absent=new window.WebSocket("ws://192.0.2.10:7125/websocket");
  const fallback=[];
  absent.onmessage=event=>fallback.push(JSON.parse(event.data));
  absent.send(JSON.stringify({id:3,method:"server.info"}));
  absent.receive({id:3,result:{components:["history"]}});
  await tick(); await tick();
  assert.deepEqual(fallback,[{id:3,result:{components:["history"]}}]);

  const other=new window.WebSocket("ws://192.0.2.11:7125/websocket");
  assert.equal((other.listeners.message || []).length,0);
})().catch(error=>{console.error(error);process.exitCode=1;});
"""
        with tempfile.TemporaryDirectory(prefix="timelapse-order-") as temp:
            script = pathlib.Path(temp) / "fixture.js"
            for frontend in ("fluidd", "mainsail"):
                with self.subTest(frontend=frontend):
                    script.write_text(setup + bridge(frontend) + check, encoding="utf-8")
                    result = subprocess.run([shutil.which("node"), str(script)],
                                            capture_output=True, text=True, timeout=10)
                    self.assertEqual(result.returncode, 0, result.stderr + result.stdout)


if __name__ == "__main__":
    unittest.main()
