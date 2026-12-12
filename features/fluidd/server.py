#!/usr/bin/env python3
"""Serve official Fluidd assets with a narrow native-auth browser bridge."""

import argparse
import hashlib
import http.server
import json
import os
import posixpath
import re
import stat
import sys
import urllib.parse
import mimetypes


MAX_MANIFEST_BYTES = 2 * 1024 * 1024
MAX_ASSET_BYTES = 64 * 1024 * 1024
MAX_INDEX_BYTES = 2 * 1024 * 1024
AUTH_BRIDGE_PATH = "/__stock_first__/moonraker-http-auth-bridge.js"
DASHBOARD_CAMERA_PATH = "/__stock_first__/camera-dashboard-activation.js"

# Creality Moonraker exposes these authorization methods over HTTP only.
# This browser-side bridge invokes the same native endpoints from the original
# client, preserving Moonraker's real client IP, login, and one-shot token
# binding. All other WebSocket JSON-RPC remains untouched.
AUTH_BRIDGE_JS = r'''(() => {
"use strict";
if (window.__stockFirstMoonrakerAuthBridge) return;
const NativeWebSocket = window.WebSocket;
if (!NativeWebSocket || !NativeWebSocket.prototype) return;
const nativeSend = NativeWebSocket.prototype.send;
const sessions = new WeakMap();
let activeSession = null;
const routes = {
  "access.info": ["GET", "access/info"],
  "access.get_user": ["GET", "access/user"],
  "access.users.list": ["GET", "access/users/list"],
  "access.oneshot_token": ["GET", "access/oneshot_token"],
  "access.get_api_key": ["GET", "access/api_key"],
  "access.login": ["POST", "access/login"],
  "access.logout": ["POST", "access/logout"],
  "access.refresh_jwt": ["POST", "access/refresh_jwt"],
  "access.post_user": ["POST", "access/user"],
  "access.delete_user": ["DELETE", "access/user"],
  "access.user.password": ["POST", "access/user/password"],
  "access.post_api_key": ["POST", "access/api_key"]
};
function nativeBase(socket) {
  const url = new URL(socket.url, window.location.href);
  if (url.protocol === "ws:") url.protocol = "http:";
  else if (url.protocol === "wss:") url.protocol = "https:";
  else return null;
  if (!url.pathname.endsWith("/websocket")) return null;
  url.pathname = url.pathname.slice(0, -"websocket".length);
  if (!url.pathname.endsWith("/")) url.pathname += "/";
  url.search = "";
  url.hash = "";
  return url;
}
function deliver(socket, request, payload) {
  if (request.id === undefined || request.id === null ||
      socket.readyState !== NativeWebSocket.OPEN) return;
  const response = {jsonrpc: "2.0", id: request.id};
  if (payload.error) response.error = payload.error;
  else response.result = payload.result;
  socket.dispatchEvent(new MessageEvent("message", {
    data: JSON.stringify(response)
  }));
}
function nativeError(payload, status) {
  if (payload && payload.error && Number.isInteger(payload.error.code)) {
    return payload.error;
  }
  return {code: status || 502,
          message: "Native Moonraker authorization request was rejected"};
}
function bridgeRequest(socket, request, route) {
  const base = nativeBase(socket);
  if (!base) return false;
  const [method, path] = route;
  const url = new URL(path, base);
  const headers = {"Accept": "application/json"};
  const session = sessions.get(socket) || {};
  if (session.accessToken) headers.Authorization = "Bearer " + session.accessToken;
  else if (session.apiKey) headers["X-Api-Key"] = session.apiKey;
  const options = {method, headers, mode: "cors", credentials: "omit",
                   cache: "no-store", redirect: "error"};
  if (method !== "GET") {
    headers["Content-Type"] = "application/json";
    const body = Object.assign({}, request.params || {});
    if (request.method === "access.login") body.action = "user_logged_in";
    options.body = JSON.stringify(body);
  }
  fetch(url.href, options).then(async response => {
    let payload;
    try { payload = await response.json(); }
    catch (_error) { payload = null; }
    if (!payload || !response.ok || payload.error ||
        !Object.prototype.hasOwnProperty.call(payload, "result")) {
      deliver(socket, request, {error: nativeError(payload, response.status)});
      return;
    }
    const result = payload.result;
    const current = sessions.get(socket) || {};
    if ((request.method === "access.login" ||
         request.method === "access.refresh_jwt") && result &&
        typeof result.token === "string") {
      current.accessToken = result.token;
      current.apiKey = null;
      cameraSession("POST", current);
    } else if (request.method === "access.logout") {
      current.accessToken = null;
      current.apiKey = null;
      cameraSession("DELETE", current);
    } else if (request.method === "access.post_api_key" &&
               typeof result === "string") {
      current.apiKey = result;
      cameraSession("POST", current);
    }
    sessions.set(socket, current);
    deliver(socket, request, {result});
  }).catch(() => {
    deliver(socket, request, {error: {
      code: 502, message: "Native Moonraker authorization endpoint is unavailable"
    }});
  });
  return true;
}
function cameraSession(method, session) {
  const headers = {};
  const options = {method, headers, credentials: "same-origin",
                   cache: "no-store", redirect: "error"};
  if (method === "POST") {
    const credential = session && session.accessToken
      ? {kind:"bearer", value:session.accessToken}
      : session && session.apiKey
        ? {kind:"api-key", value:session.apiKey} : null;
    if (!credential) return;
    headers["Content-Type"] = "application/json";
    options.body = JSON.stringify({credential});
  }
  fetch(new URL("/__stock_first__/camera-session", window.location.href),
        options).catch(() => {});
}
NativeWebSocket.prototype.send = function(data) {
  if (this.readyState !== NativeWebSocket.OPEN || typeof data !== "string") {
    return nativeSend.call(this, data);
  }
  let request;
  try { request = JSON.parse(data); }
  catch (_error) { return nativeSend.call(this, data); }
  if (request && request.method === "server.connection.identify" &&
      request.params && typeof request.params === "object") {
    const params = request.params;
    const token = params.access_token;
    const apiKey = params.api_key;
    const identified = {
      accessToken: typeof token === "string" && token.length <= 8192 &&
        !/[\r\n]/.test(token) ? token : null,
      apiKey: typeof apiKey === "string" && apiKey.length <= 256 &&
        !/[\r\n]/.test(apiKey) ? apiKey : null
    };
    sessions.set(this, identified);
    activeSession = identified;
    cameraSession("POST", identified);
  }
  const route = request && routes[request.method];
  if (route && bridgeRequest(this, request, route)) return;
  return nativeSend.call(this, data);
};
window.addEventListener("message", event => {
  const request = event.data;
  if (!request || request.type !== "stock-first-camera-auth-request" ||
      typeof request.nonce !== "string" || !/^[0-9a-f]{32}$/.test(request.nonce) ||
      !activeSession || (!activeSession.accessToken && !activeSession.apiKey)) return;
  let origin;
  try { origin = new URL(event.origin); }
  catch (_error) { return; }
  if (origin.protocol !== window.location.protocol ||
      origin.hostname !== window.location.hostname || origin.port !== "4410") return;
  const frames = Array.from(document.querySelectorAll("iframe")).filter(frame => {
    try {
      const url = new URL(frame.src, window.location.href);
      return url.protocol === origin.protocol && url.hostname === origin.hostname &&
        url.port === "4410" && url.pathname === "/" && !url.search && !url.hash;
    } catch (_error) { return false; }
  });
  if (frames.length !== 1 || frames[0].contentWindow !== event.source) return;
  const credential = activeSession.accessToken
    ? {kind: "bearer", value: activeSession.accessToken}
    : {kind: "api-key", value: activeSession.apiKey};
  event.source.postMessage({type: "stock-first-camera-auth-response",
    nonce: request.nonce, credential}, origin.origin);
});
window.__stockFirstMoonrakerAuthBridge = true;
})();
'''

# Creality Moonraker normalizes webcam rows and omits the frontend-only
# ``enabled`` flag. Fluidd also appends its own ``/api/ws`` path to the
# configured go2rtc base URL, so its derived client-side record must use the
# proxy prefix rather than `/api/webrtc`. Keep the native database row and the
# official distribution unchanged; adapt only the one reserved owned row.
DASHBOARD_CAMERA_JS = r'''(() => {
"use strict";
if (window.__stockFirstCameraDashboardActivation) return;
const port = window.location.port;
if (port !== "4408" && port !== "4409") return;
const cameraName = "Stock First Camera";
const expectedStream = "/go2rtc/api/webrtc?src=k2plus";
const fluiddStream = "/go2rtc/?src=k2plus";
let attachedStore = null;

function activate(store) {
  try {
    const state = store && store.state;
    const webcamState = port === "4408"
      ? state && state.webcams
      : state && state.gui && state.gui.webcams;
    const webcams = webcamState && webcamState.webcams;
    if (!Array.isArray(webcams)) return;
    const matches = [];
    webcams.forEach((camera, index) => {
      if (camera && camera.name === cameraName &&
          camera.service === "webrtc-go2rtc" &&
          camera.snapshot_url === "/go2rtc/api/frame.jpeg?src=k2plus") {
        matches.push({camera, index});
      }
    });
    if (matches.length !== 1) return;
    const {camera, index} = matches[0];
    if (camera.stream_url !== expectedStream &&
        !(port === "4408" && camera.stream_url === fluiddStream)) return;
    const stream = port === "4408" ? fluiddStream : expectedStream;
    if (camera.enabled === true && camera.stream_url === stream) return;
    const replacement = Object.assign({}, camera, {
      enabled: true,
      stream_url: stream
    });
    if (port === "4408") webcams.splice(index, 1, replacement);
    else webcamState.webcams = webcams.map((item, itemIndex) =>
      itemIndex === index ? replacement : item);
  } catch (_error) {
    // Frontend internals may change; fail closed and leave native data intact.
  }
}

function attach() {
  const app = document.querySelector("#app");
  const store = app && app.__vue__ && app.__vue__.$store;
  if (!store || store === attachedStore || typeof store.subscribe !== "function") return;
  attachedStore = store;
  store.subscribe(() => activate(store));
  activate(store);
}

window.__stockFirstCameraDashboardActivation = true;
let attempts = 0;
const timer = window.setInterval(() => {
  attempts += 1;
  attach();
  if (attachedStore || attempts >= 120) window.clearInterval(timer);
}, 250);
})();
'''


class FluiddError(RuntimeError):
    pass


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise FluiddError("Fluidd manifest contains duplicate JSON keys")
        result[key] = value
    return result


def _sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        while True:
            chunk = stream.read(1024 * 1024)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def _safe_regular(path):
    info = os.lstat(path)
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_gid != 0 or
            stat.S_IMODE(info.st_mode) & 0o022 or info.st_nlink != 1):
        raise FluiddError("Fluidd asset metadata is unsafe")
    return info


def inject_frontend_scripts(page):
    """Return a derived entry document with owned scripts, leaving assets intact."""
    if not isinstance(page, bytes) or len(page) > MAX_INDEX_BYTES:
        raise FluiddError("Fluidd entry document exceeds its limit")
    match = re.search(rb"</head\s*>", page, re.IGNORECASE)
    if match is None:
        raise FluiddError("Fluidd entry document has no head close tag")
    tag = ("<script src=\"{}\"></script><script src=\"{}\"></script>".format(
        AUTH_BRIDGE_PATH, DASHBOARD_CAMERA_PATH)).encode("ascii")
    return page[:match.start()] + tag + page[match.start():]


def load_distribution(feature_root):
    feature_root = os.path.abspath(feature_root)
    if os.path.islink(feature_root) or not os.path.isdir(feature_root):
        raise FluiddError("Fluidd feature root is unavailable")
    info = os.lstat(feature_root)
    if info.st_uid != 0 or stat.S_IMODE(info.st_mode) != 0o700:
        raise FluiddError("Fluidd feature root permissions are unsafe")
    manifest_path = os.path.join(feature_root, "manifest.json")
    manifest_info = _safe_regular(manifest_path)
    if manifest_info.st_size > MAX_MANIFEST_BYTES:
        raise FluiddError("Fluidd manifest is too large")
    with open(manifest_path, "r", encoding="utf-8") as stream:
        manifest = json.load(stream, object_pairs_hook=_unique_pairs)
    if (not isinstance(manifest, dict) or set(manifest) != {
            "schema", "version", "package_sha256", "files"} or
            manifest["schema"] != 1 or manifest["version"] != "1.38.1" or
            not isinstance(manifest["package_sha256"], str) or
            len(manifest["package_sha256"]) != 64 or
            any(ch not in "0123456789abcdef" for ch in manifest["package_sha256"]) or
            not isinstance(manifest["files"], dict) or "index.html" not in manifest["files"]):
        raise FluiddError("Fluidd manifest structure is invalid")
    root = os.path.join(feature_root, "www")
    root_info = os.lstat(root)
    if (not stat.S_ISDIR(root_info.st_mode) or root_info.st_uid != 0 or
            root_info.st_gid != 0 or stat.S_IMODE(root_info.st_mode) != 0o700):
        raise FluiddError("Fluidd web root metadata is unsafe")
    files = {}
    total = 0
    for relative, expected in manifest["files"].items():
        if (not isinstance(relative, str) or not relative or relative.startswith("/") or
                "\\" in relative or posixpath.normpath(relative) != relative or
                relative in (".", "..") or relative.startswith("../") or
                not isinstance(expected, str) or len(expected) != 64 or
                any(ch not in "0123456789abcdef" for ch in expected)):
            raise FluiddError("Fluidd asset manifest entry is invalid")
        target = os.path.abspath(os.path.join(root, *relative.split("/")))
        if os.path.commonpath((root, target)) != root:
            raise FluiddError("Fluidd asset path escaped its web root")
        current = root
        for component in relative.split("/"):
            current = os.path.join(current, component)
            if os.path.islink(current):
                raise FluiddError("Symbolic links are not allowed in Fluidd assets")
        asset_info = _safe_regular(target)
        total += asset_info.st_size
        if total > MAX_ASSET_BYTES:
            raise FluiddError("Fluidd distribution exceeds the asset size limit")
        if _sha256_file(target) != expected:
            raise FluiddError("A Fluidd asset does not match its manifest")
        files[relative] = target
    return root, manifest, files


def make_handler(root, manifest, files):
    package_digest = manifest["package_sha256"]
    version = manifest["version"]

    class FluiddHandler(http.server.BaseHTTPRequestHandler):
        server_version = "StockFirstFluidd/1"
        sys_version = ""

        def log_message(self, _format, *args):
            return None

        def do_POST(self):
            self.send_error(405)

        do_PUT = do_POST
        do_DELETE = do_POST
        do_PATCH = do_POST

        def do_HEAD(self):
            self._serve(head_only=True)

        def do_GET(self):
            self._serve(head_only=False)

        def _serve(self, head_only):
            parsed = urllib.parse.urlsplit(self.path)
            try:
                decoded = urllib.parse.unquote(parsed.path, errors="strict")
            except (UnicodeError, ValueError):
                self.send_error(400)
                return
            if decoded == "/healthz":
                payload = json.dumps({
                    "status": "ok", "feature": "fluidd", "version": version,
                    "package_sha256": package_digest,
                }, sort_keys=True, separators=(",", ":")).encode("ascii")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                if not head_only:
                    self.wfile.write(payload)
                return
            if decoded == AUTH_BRIDGE_PATH:
                payload = AUTH_BRIDGE_JS.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/javascript; charset=utf-8")
                self.send_header("Content-Length", str(len(payload)))
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                if not head_only:
                    self.wfile.write(payload)
                return
            if decoded == DASHBOARD_CAMERA_PATH:
                payload = DASHBOARD_CAMERA_JS.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/javascript; charset=utf-8")
                self.send_header("Content-Length", str(len(payload)))
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                if not head_only:
                    self.wfile.write(payload)
                return
            if ("\\" in decoded or "\x00" in decoded or
                    any(part == ".." for part in decoded.split("/"))):
                self.send_error(404)
                return
            relative = posixpath.normpath(decoded.lstrip("/"))
            if relative in ("", "."):
                relative = "index.html"
            if relative not in files:
                if posixpath.splitext(relative)[1]:
                    self.send_error(404)
                    return
                relative = "index.html"
            target = files[relative]
            if os.path.commonpath((root, target)) != root:
                self.send_error(404)
                return
            try:
                info = _safe_regular(target)
                page = None
                if relative == "index.html":
                    with open(target, "rb") as stream:
                        page = stream.read(MAX_INDEX_BYTES + 1)
                    page = inject_frontend_scripts(page)
                self.send_response(200)
                self.send_header("Content-Type", mimetypes.guess_type(target)[0] or
                                 "application/octet-stream")
                self.send_header("Content-Length", str(len(page) if page is not None
                                                         else info.st_size))
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Cache-Control", "no-cache" if relative == "index.html"
                                 else "public, max-age=31536000, immutable")
                self.end_headers()
                if head_only:
                    return
                if page is not None:
                    self.wfile.write(page)
                    return
                with open(target, "rb") as stream:
                    while True:
                        chunk = stream.read(64 * 1024)
                        if not chunk:
                            break
                        self.wfile.write(chunk)
            except (OSError, FluiddError):
                if not self.wfile.closed:
                    self.send_error(503)

    return FluiddHandler


def serve(feature_root, host, port):
    root, manifest, files = load_distribution(feature_root)
    handler = make_handler(root, manifest, files)
    server = http.server.ThreadingHTTPServer((host, port), handler)
    server.daemon_threads = True
    server.serve_forever(poll_interval=0.25)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--feature-root", required=True)
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument(
        "--port", type=int, required=True,
        help="Explicit isolated test port; production Fluidd is served by native nginx on 4408.")
    args = parser.parse_args(argv)
    if args.host not in ("0.0.0.0", "127.0.0.1") or not 1 <= args.port <= 65535:
        raise SystemExit("Unsafe listener address or port")
    try:
        serve(args.feature_root, args.host, args.port)
    except (OSError, ValueError, FluiddError) as error:
        print("Fluidd static server failed: {}".format(error), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
