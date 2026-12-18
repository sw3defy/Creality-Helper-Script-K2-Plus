#!/usr/bin/env python3
"""Serve official Mainsail assets with a narrow native-auth browser bridge."""

import argparse
import base64
import hashlib
import http.client
import http.server
import json
import os
import posixpath
import re
import select
import socket
import stat
import sys
import urllib.parse
import mimetypes


MAX_MANIFEST_BYTES = 2 * 1024 * 1024
MAX_ASSET_BYTES = 64 * 1024 * 1024
MAX_INDEX_BYTES = 2 * 1024 * 1024
AUTH_BRIDGE_PATH = "/__stock_first__/moonraker-http-auth-bridge.js"
DASHBOARD_CAMERA_PATH = "/__stock_first__/camera-dashboard-activation.js"
DEFAULT_PORT = 4409
MOONRAKER_HOST = "127.0.0.1"
MOONRAKER_PORT = 7125
CAMERA_GATEWAY_HOST = "127.0.0.1"
CAMERA_GATEWAY_PORT = 4410
CAMERA_HTTP_PATHS = frozenset((
    "/go2rtc/api/frame.jpeg", "/go2rtc/api/webrtc",
    "/__stock_first__/camera-session"))
MOONRAKER_HTTP_PREFIXES = ("/printer", "/api", "/access", "/machine", "/server")
PROXY_HOP_HEADERS = frozenset((
    "connection", "keep-alive", "proxy-authenticate", "proxy-authorization",
    "te", "trailer", "transfer-encoding", "upgrade", "proxy-connection"))
MAX_WEBSOCKET_HEADER = 65536
PROXY_IO_TIMEOUT = 30.0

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
// The optional service owns timelapse data. Project its capability only into
// this frontend, after an authenticated probe; native Moonraker stays intact.
const lapseSockets = new WeakMap();
let lapseFileSocket = null;
function lapseEndpoint(socket) {
  if (!window.location.hostname || !["4408", "4409"].includes(window.location.port)) return null;
  const host = window.location.hostname;
  const octets = host.split(".");
  if (window.location.protocol !== "http:" || !["4408", "4409"].includes(window.location.port) ||
      octets.length !== 4 || octets.some(x => !/^\d{1,3}$/.test(x) || Number(x) > 255)) return null;
  const base = nativeBase(socket);
  return base && base.hostname === host ? "http://" + host + ":4411" : null;
}
function lapseFetch(socket, path, body) {
  const endpoint = lapseEndpoint(socket);
  if (!endpoint) return Promise.reject(Error("Timelapse unavailable"));
  const session = sessions.get(socket) || {};
  const headers = {};
  if (session.accessToken) headers.Authorization = "Bearer " + session.accessToken;
  else if (session.apiKey) headers["X-Api-Key"] = session.apiKey;
  if (body) headers["Content-Type"] = "application/json";
  const controller = path === "/api/capabilities" && typeof AbortController !== "undefined" ?
    new AbortController() : null;
  const timeout = controller ? setTimeout(() => controller.abort(), 2000) : null;
  return fetch(endpoint + path, {method: body ? "POST" : "GET", headers,
    body: body ? JSON.stringify(body) : undefined, credentials: "omit",
    cache: "no-store", mode: "cors", redirect: "error",
    signal: controller ? controller.signal : undefined}).then(response => {
      if (!response.ok) throw Error("Timelapse request rejected");
      return response;
    }).finally(() => { if (timeout !== null) clearTimeout(timeout); });
}
function lapseState(socket) {
  let state = lapseSockets.get(socket);
  if (state) return state;
    state = {enabled: false, pending: new Map(), sequence: -1, polling: false,
      probing: 0, configResponses: []};
  lapseSockets.set(socket, state);
  socket.addEventListener("close", () => {
    state.enabled = false;
    if (lapseFileSocket === socket) lapseFileSocket = null;
  });
  socket.addEventListener("message", event => {
    if (!event.isTrusted) return;
    let response;
    try { response = JSON.parse(event.data); } catch (_error) { return; }
    if (!response || !state.pending.has(response.id)) return;
    const method = state.pending.get(response.id);
    state.pending.delete(response.id);
      if (method === "server.config" && (state.probing ||
          Array.from(state.pending.values()).includes("server.info"))) {
        if (state.configResponses.length >= 16) return;
        event.stopImmediatePropagation();
        state.configResponses.push(response);
        return;
      }
    if (method === "server.info" && response.result && Array.isArray(response.result.components) &&
        !response.result.components.includes("timelapse")) {
      event.stopImmediatePropagation();
        state.probing++;
      lapseFetch(socket, "/api/capabilities").then(r => r.json()).then(cap => {
        if (cap.feature === "timelapse-standalone" && cap.version === "2.1.0") {
          state.enabled = true;
          lapseFileSocket = socket;
          response.result.components.push("timelapse");
          if (!state.polling) {
            state.polling = true;
            lapseEvents(socket, state);
          }
        }
      }).catch(() => {}).then(() => {
          state.probing--;
        if (socket.readyState === NativeWebSocket.OPEN)
          socket.dispatchEvent(new MessageEvent("message", {data: JSON.stringify(response)}));
          lapseFlushConfig(socket, state);
      });
      } else if (method === "server.info") {
        Promise.resolve().then(() => lapseFlushConfig(socket, state));
      } else if (method === "server.config" && lapseProjectConfig(response, state)) {
        event.stopImmediatePropagation();
        socket.dispatchEvent(new MessageEvent("message", {data: JSON.stringify(response)}));
      } else if (method === "server.files.roots" && state.enabled && Array.isArray(response.result) &&
               !response.result.some(root => root.name === "timelapse")) {
      event.stopImmediatePropagation();
      response.result.push({name: "timelapse", permissions: "rw"});
      socket.dispatchEvent(new MessageEvent("message", {data: JSON.stringify(response)}));
    }
  }, true);
  return state;
}
  function lapseProjectConfig(response, state) {
    if (!state.enabled || !response.result || !response.result.orig || !response.result.config)
      return false;
    // Mainsail reads config.orig.timelapse for its preview. This only changes
    // the frontend response, never the native configuration.
    if (!response.result.orig.timelapse)
      response.result.orig.timelapse = {snapshoturl: "/go2rtc/api/frame.jpeg?src=k2plus"};
    if (!response.result.config.timelapse)
      response.result.config.timelapse = {snapshoturl: "/go2rtc/api/frame.jpeg?src=k2plus"};
    return true;
  }
  function lapseFlushConfig(socket, state) {
    if (state.probing || Array.from(state.pending.values()).includes("server.info")) return;
    for (const response of state.configResponses.splice(0)) {
      lapseProjectConfig(response, state);
      if (socket.readyState === NativeWebSocket.OPEN)
        socket.dispatchEvent(new MessageEvent("message", {data: JSON.stringify(response)}));
    }
  }
function lapseEvents(socket, state) {
  if (!state.enabled || socket.readyState !== NativeWebSocket.OPEN) return;
  lapseFetch(socket, "/api/events?since=" + state.sequence).then(r => r.json()).then(data => {
    if (!Number.isInteger(data.sequence) || !Array.isArray(data.events)) return;
    state.sequence = data.sequence;
    for (const event of data.events) {
      socket.dispatchEvent(new MessageEvent("message", {data: JSON.stringify({
        jsonrpc: "2.0", method: "notify_timelapse_event", params: [event]})}));
      if (event.action === "render" && event.status === "success")
        socket.dispatchEvent(new MessageEvent("message", {data: JSON.stringify({
          jsonrpc: "2.0", method: "notify_filelist_changed",
          params: [{action: "create_file", item: {root: "timelapse", path: event.filename}}]})}));
    }
  }).catch(() => {}).then(() => {
    if (state.enabled && socket.readyState === NativeWebSocket.OPEN)
      window.setTimeout(() => lapseEvents(socket, state), 10000);
  });
}
function lapseRequest(socket, request) {
    if (!request || typeof socket.addEventListener !== "function" || !lapseEndpoint(socket)) return false;
  const state = lapseState(socket);
    if (["server.info", "server.config", "server.files.roots"].includes(request.method) &&
      request.id !== undefined && request.id !== null) state.pending.set(request.id, request.method);
  if (!state.enabled) return false;
  const method = request.method;
  const params = request.params || {};
  const supported = ["machine.timelapse.get_settings", "machine.timelapse.post_settings",
    "machine.timelapse.lastframeinfo", "machine.timelapse.render", "machine.timelapse.saveframes"];
  const file = (method === "server.files.get_directory" && params.path === "timelapse") ||
    (method === "server.files.delete_file" && typeof params.path === "string" &&
      params.path.startsWith("timelapse/")) ||
    (method === "server.files.move" && typeof params.source === "string" &&
      params.source.startsWith("timelapse/"));
  if (!supported.includes(method) && !file) return false;
  lapseFetch(socket, "/api/rpc", {method, params}).then(r => r.json()).then(data => {
    if (!Object.prototype.hasOwnProperty.call(data, "result")) throw Error("Invalid response");
    deliver(socket, request, {result: data.result});
    if (method === "server.files.delete_file" || method === "server.files.move" ||
        (method === "machine.timelapse.saveframes" && data.result.zipfile)) {
      const item = method === "server.files.delete_file" ? {root:"timelapse", path:params.path} :
        method === "server.files.move" ? {root:"timelapse", path:params.dest} :
        {root:"timelapse", path:"timelapse/" + data.result.zipfile};
      const action = method === "server.files.delete_file" ? "delete_file" :
        method === "server.files.move" ? "move_file" : "create_file";
      socket.dispatchEvent(new MessageEvent("message", {data: JSON.stringify({
        jsonrpc:"2.0", method:"notify_filelist_changed", params:[{action, item}]})}));
    }
  }).catch(() => deliver(socket, request, {error: {code: 400, message: "Timelapse request rejected"}}));
  return true;
}
function lapseFile(url) {
  if (!lapseFileSocket || !lapseSockets.get(lapseFileSocket).enabled || !url) return null;
  let parsed;
  try { parsed = new URL(url, window.location.href); } catch (_error) { return null; }
  if (parsed.hostname !== window.location.hostname || parsed.protocol !== "http:" ||
      !["4408", "4409", "7125"].includes(parsed.port)) return null;
  const framePrefix = "/server/files/timelapse_frames/";
  if (parsed.pathname.startsWith(framePrefix)) {
    let frame;
    try { frame = decodeURIComponent(parsed.pathname.slice(framePrefix.length)); } catch (_error) { return null; }
    return /^(?:[0-9a-f]{32}\/)?frame[0-9]{6}\.jpg$/.test(frame) ? "frame/" + frame : null;
  }
  const prefix = "/server/files/timelapse/";
  if (!parsed.pathname.startsWith(prefix)) return null;
  let name;
  try { name = decodeURIComponent(parsed.pathname.slice(prefix.length)); } catch (_error) { return null; }
  if (!/^[A-Za-z0-9][A-Za-z0-9 _.-]{0,100}\.(mp4|zip)$/.test(name)) return null;
  return name;
}
function lapseResource(name) {
  return name.startsWith("frame/") ? "/api/frame/" +
    name.slice(6).split("/").map(encodeURIComponent).join("/") :
    "/api/file/" + encodeURIComponent(name);
}
function lapseBlob(name) {
  const session = sessions.get(lapseFileSocket) || {};
  const headers = {};
  if (session.accessToken) headers.Authorization = "Bearer " + session.accessToken;
  else if (session.apiKey) headers["X-Api-Key"] = session.apiKey;
  const host = window.location.hostname;
  return fetch("http://" + host + ":4411" + lapseResource(name), {
    headers, credentials: "omit", mode: "cors", redirect: "error", cache: "no-store"
  }).then(response => {
    if (!response.ok) throw Error("Timelapse file unavailable");
    return response.blob();
  }).then(blob => URL.createObjectURL(blob));
}
  if (["4408", "4409"].includes(window.location.port) && typeof document !== "undefined" &&
      typeof document.addEventListener === "function") document.addEventListener("click", event => {
  const link = event.target && event.target.closest && event.target.closest("a");
  const name = link && lapseFile(link.href);
  if (!name || !link.download) return;
  event.preventDefault();
  event.stopImmediatePropagation();
  lapseBlob(name).then(blob => {
    const copy = document.createElement("a");
    copy.href = blob;
    copy.download = link.download;
    document.body.appendChild(copy);
    copy.click();
    copy.remove();
    window.setTimeout(() => URL.revokeObjectURL(blob), 60000);
  }).catch(() => {});
}, true);
if (window.XMLHttpRequest) {
  const proto = window.XMLHttpRequest.prototype;
  const open = proto.open, send = proto.send, files = new WeakSet();
  proto.open = function(method, url, ...args) {
    files.delete(this);
    const name = method.toUpperCase() === "GET" && lapseFile(url);
    if (!name) return open.call(this, method, url, ...args);
    files.add(this);
    return open.call(this, method, "http://" + window.location.hostname +
      ":4411" + lapseResource(name), ...args);
  };
  proto.send = function(...args) {
    if (files.has(this)) {
      const session = sessions.get(lapseFileSocket) || {};
      if (session.accessToken) this.setRequestHeader("Authorization", "Bearer " + session.accessToken);
      else if (session.apiKey) this.setRequestHeader("X-Api-Key", session.apiKey);
    }
    return send.apply(this, args);
  };
}
// Only rewrite the optional timelapse root, never native print files.
const originalOpen = window.open;
if (originalOpen) window.open = function(url, ...args) {
  const name = lapseFile(url);
  if (!name) return originalOpen.call(this, url, ...args);
  const popup = originalOpen.call(this, "about:blank", ...args);
  lapseBlob(name).then(blob => {
    if (popup) popup.location.href = blob;
    window.setTimeout(() => URL.revokeObjectURL(blob), 60000);
  }).catch(() => { if (popup) popup.close(); });
  return popup;
};
for (const type of [window.HTMLMediaElement, window.HTMLImageElement].filter(Boolean)) {
  const proto = type.prototype;
  const descriptor = Object.getOwnPropertyDescriptor(proto, "src");
  if (descriptor && descriptor.set && descriptor.get && descriptor.configurable) {
    Object.defineProperty(proto, "src", {...descriptor, set(value) {
      const name = lapseFile(value);
      if (!name) return descriptor.set.call(this, value);
      const element = this;
      lapseBlob(name).then(blob => {
        descriptor.set.call(element, blob);
        element.addEventListener("emptied", () => URL.revokeObjectURL(blob), {once: true});
      }).catch(() => {});
    }});
  }
}
if (window.HTMLMediaElement && window.Element) {
  const setAttribute = Element.prototype.setAttribute;
  Element.prototype.setAttribute = function(key, value) {
    const name = (this instanceof window.HTMLMediaElement ||
      (window.HTMLImageElement && this instanceof window.HTMLImageElement)) && key.toLowerCase() === "src" &&
      lapseFile(value);
    if (!name) return setAttribute.call(this, key, value);
    const element = this;
    lapseBlob(name).then(blob => {
      setAttribute.call(element, key, blob);
      element.addEventListener("emptied", () => URL.revokeObjectURL(blob), {once: true});
    }).catch(() => {});
  };
}
// Register before the frontend assigns onmessage. On WebSocket targets,
// a listener added on first send can run after that handler, exposing the
// unprojected response before the timelapse capability is available.
window.WebSocket = new Proxy(NativeWebSocket, {construct(target, args, newTarget) {
  const socket = Reflect.construct(target, args, newTarget);
  if (typeof socket.addEventListener === "function" && lapseEndpoint(socket)) lapseState(socket);
  return socket;
}});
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
  if (lapseRequest(this, request)) return;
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

# Creality Moonraker omits the frontend-only `enabled` bit from database rows.
# Restore it only in the browser's derived state for the unique reserved camera
# row. No native webcam/database data or official Mainsail asset is changed.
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


def inject_frontend_scripts(page):
    """Return a derived entry document with owned scripts, leaving assets intact."""
    if not isinstance(page, bytes) or len(page) > MAX_INDEX_BYTES:
        raise MainsailError("Mainsail entry document exceeds its limit")
    match = re.search(rb"</head\s*>", page, re.IGNORECASE)
    if match is None:
        raise MainsailError("Mainsail entry document has no head close tag")
    tag = ("<script src=\"{}\"></script><script src=\"{}\"></script>".format(
        AUTH_BRIDGE_PATH, DASHBOARD_CAMERA_PATH)).encode("ascii")
    return page[:match.start()] + tag + page[match.start():]


class MainsailError(RuntimeError):
    pass


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise MainsailError("Mainsail manifest contains duplicate JSON keys")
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
        raise MainsailError("Mainsail asset metadata is unsafe")
    return info


def load_distribution(feature_root):
    feature_root = os.path.abspath(feature_root)
    if os.path.islink(feature_root) or not os.path.isdir(feature_root):
        raise MainsailError("Mainsail feature root is unavailable")
    info = os.lstat(feature_root)
    if info.st_uid != 0 or stat.S_IMODE(info.st_mode) != 0o700:
        raise MainsailError("Mainsail feature root permissions are unsafe")
    manifest_path = os.path.join(feature_root, "manifest.json")
    manifest_info = _safe_regular(manifest_path)
    if manifest_info.st_size > MAX_MANIFEST_BYTES:
        raise MainsailError("Mainsail manifest is too large")
    with open(manifest_path, "r", encoding="utf-8") as stream:
        manifest = json.load(stream, object_pairs_hook=_unique_pairs)
    if (not isinstance(manifest, dict) or set(manifest) != {
            "schema", "version", "package_sha256", "files"} or
            manifest["schema"] != 1 or manifest["version"] != "2.19.0" or
            not isinstance(manifest["package_sha256"], str) or
            len(manifest["package_sha256"]) != 64 or
            any(ch not in "0123456789abcdef" for ch in manifest["package_sha256"]) or
            not isinstance(manifest["files"], dict) or "index.html" not in manifest["files"]):
        raise MainsailError("Mainsail manifest structure is invalid")
    root = os.path.join(feature_root, "www")
    root_info = os.lstat(root)
    if (not stat.S_ISDIR(root_info.st_mode) or root_info.st_uid != 0 or
            root_info.st_gid != 0 or stat.S_IMODE(root_info.st_mode) != 0o700):
        raise MainsailError("Mainsail web root metadata is unsafe")
    files = {}
    total = 0
    for relative, expected in manifest["files"].items():
        if (not isinstance(relative, str) or not relative or relative.startswith("/") or
                "\\" in relative or posixpath.normpath(relative) != relative or
                relative in (".", "..") or relative.startswith("../") or
                not isinstance(expected, str) or len(expected) != 64 or
                any(ch not in "0123456789abcdef" for ch in expected)):
            raise MainsailError("Mainsail asset manifest entry is invalid")
        target = os.path.abspath(os.path.join(root, *relative.split("/")))
        if os.path.commonpath((root, target)) != root:
            raise MainsailError("Mainsail asset path escaped its web root")
        current = root
        for component in relative.split("/"):
            current = os.path.join(current, component)
            if os.path.islink(current):
                raise MainsailError("Symbolic links are not allowed in Mainsail assets")
        asset_info = _safe_regular(target)
        total += asset_info.st_size
        if total > MAX_ASSET_BYTES:
            raise MainsailError("Mainsail distribution exceeds the asset size limit")
        if _sha256_file(target) != expected:
            raise MainsailError("A Mainsail asset does not match its manifest")
        files[relative] = target
    return root, manifest, files


def make_handler(root, manifest, files):
    package_digest = manifest["package_sha256"]
    version = manifest["version"]

    class MainsailHandler(http.server.BaseHTTPRequestHandler):
        server_version = "StockFirstMainsail/1"
        sys_version = ""
        protocol_version = "HTTP/1.1"

        def log_message(self, _format, *args):
            return None

        def do_GET(self):
            self._dispatch(head_only=False)

        def do_HEAD(self):
            self._dispatch(head_only=True)

        def do_POST(self):
            self._dispatch(head_only=False)

        def do_PUT(self):
            self._dispatch(head_only=False)

        def do_PATCH(self):
            self._dispatch(head_only=False)

        def do_DELETE(self):
            self._dispatch(head_only=False)

        def do_OPTIONS(self):
            self._dispatch(head_only=False)

        def _dispatch(self, head_only):
            parsed = urllib.parse.urlsplit(self.path)
            raw_path = parsed.path
            if raw_path == "/go2rtc/api/ws":
                if self.command != "GET" or head_only:
                    self.send_error(405)
                    return
                self._proxy_websocket(
                    upstream_host=CAMERA_GATEWAY_HOST,
                    upstream_port=CAMERA_GATEWAY_PORT,
                    preserve_client_ip=True)
                return
            if raw_path in CAMERA_HTTP_PATHS:
                self._proxy_camera_http(head_only=head_only)
                return
            if raw_path == DASHBOARD_CAMERA_PATH:
                if self.command not in ("GET", "HEAD"):
                    self.send_error(405)
                    return
                self._serve(head_only=head_only)
                return
            if (raw_path.startswith("/go2rtc/") or
                    raw_path.startswith("/__stock_first__/camera-")):
                self.send_error(404)
                return
            if raw_path == "/websocket":
                if self.command != "GET" or head_only:
                    self.send_error(405)
                    return
                self._proxy_websocket()
                return
            if any(raw_path == prefix or raw_path.startswith(prefix + "/")
                   for prefix in MOONRAKER_HTTP_PREFIXES):
                self._proxy_http(head_only=head_only)
                return
            if self.command not in ("GET", "HEAD"):
                self.send_error(404)
                return
            self._serve(head_only=head_only)

        def _proxy_headers(self, connection, camera=False):
            connection_tokens = set(token.strip().lower() for token in
                                    self.headers.get("Connection", "").split(","))
            excluded = PROXY_HOP_HEADERS | connection_tokens | {
                "host", "x-real-ip", "x-forwarded-for", "x-scheme",
                "x-stockfirst-client-ip"}
            connection.putrequest(self.command, self.path, skip_host=True,
                                  skip_accept_encoding=True)
            for name, value in self.headers.items():
                if name.lower() not in excluded:
                    connection.putheader(name, value)
            if "chunked" in self.headers.get("Transfer-Encoding", "").lower():
                connection.putheader("Transfer-Encoding", "chunked")
            host = self.headers.get("Host")
            if host:
                connection.putheader("Host", host)
            client_ip = self.client_address[0]
            if camera:
                connection.putheader("X-StockFirst-Client-IP", client_ip)
            else:
                connection.putheader("X-Real-IP", client_ip)
                connection.putheader("X-Forwarded-For", client_ip)
                connection.putheader("X-Scheme", "http")
            connection.endheaders()

        def _proxy_http(self, head_only=False):
            connection = http.client.HTTPConnection(
                MOONRAKER_HOST, MOONRAKER_PORT, timeout=PROXY_IO_TIMEOUT)
            response_started = False
            try:
                self._proxy_headers(connection)
                transfer_encoding = self.headers.get("Transfer-Encoding", "").lower()
                if "chunked" in transfer_encoding:
                    self._forward_chunked_request(connection)
                else:
                    length_text = self.headers.get("Content-Length")
                    length = int(length_text) if length_text is not None else 0
                    if length < 0:
                        raise ValueError("negative content length")
                    remaining = length
                    while remaining:
                        chunk = self.rfile.read(min(65536, remaining))
                        if not chunk:
                            raise OSError("incomplete request body")
                        connection.send(chunk)
                        remaining -= len(chunk)
                response = connection.getresponse()
                self.send_response(response.status, response.reason)
                response_hop = PROXY_HOP_HEADERS | set(
                    token.strip().lower() for token in
                    response.getheader("Connection", "").split(","))
                for name, value in response.getheaders():
                    if name.lower() not in response_hop:
                        self.send_header(name, value)
                self.send_header("Connection", "close")
                self.end_headers()
                response_started = True
                self.close_connection = True
                if not head_only:
                    while True:
                        chunk = response.read(65536)
                        if not chunk:
                            break
                        self.wfile.write(chunk)
            except (OSError, ValueError, http.client.HTTPException):
                if not response_started and not self.wfile.closed:
                    self.close_connection = True
                    self.send_error(502, "Native Moonraker HTTP route is unavailable")
                else:
                    self.close_connection = True
            finally:
                connection.close()

        def _proxy_camera_http(self, head_only=False):
            parsed = urllib.parse.urlsplit(self.path)
            if (parsed.path not in CAMERA_HTTP_PATHS or
                    (parsed.path == "/go2rtc/api/frame.jpeg" and
                     self.command != "GET") or
                    (parsed.path == "/go2rtc/api/webrtc" and
                     (self.command != "POST" or
                      parsed.query != "src=k2plus")) or
                    (parsed.path == "/__stock_first__/camera-session" and
                     self.command not in ("POST", "DELETE", "OPTIONS"))):
                self.send_error(404)
                return
            connection = http.client.HTTPConnection(
                CAMERA_GATEWAY_HOST, CAMERA_GATEWAY_PORT,
                timeout=PROXY_IO_TIMEOUT)
            response_started = False
            try:
                if self.headers.get("Transfer-Encoding"):
                    self.send_error(400, "Chunked camera requests are not accepted")
                    return
                self._proxy_headers(connection, camera=True)
                transfer_encoding = self.headers.get("Transfer-Encoding", "").lower()
                if "chunked" in transfer_encoding:
                    self._forward_chunked_request(connection)
                else:
                    length_text = self.headers.get("Content-Length")
                    length = int(length_text) if length_text is not None else 0
                    maximum = (128 * 1024 if parsed.path == "/go2rtc/api/webrtc"
                               else 16 * 1024)
                    if length < 0 or length > maximum:
                        raise ValueError("camera request exceeds its size limit")
                    remaining = length
                    while remaining:
                        chunk = self.rfile.read(min(65536, remaining))
                        if not chunk:
                            raise OSError("incomplete camera request")
                        connection.send(chunk)
                        remaining -= len(chunk)
                response = connection.getresponse()
                self.send_response(response.status, response.reason)
                response_hop = PROXY_HOP_HEADERS | set(
                    token.strip().lower() for token in
                    response.getheader("Connection", "").split(","))
                for name, value in response.getheaders():
                    if name.lower() not in response_hop:
                        self.send_header(name, value)
                self.send_header("Connection", "close")
                self.end_headers()
                response_started = True
                self.close_connection = True
                if not head_only:
                    while True:
                        chunk = response.read(65536)
                        if not chunk:
                            break
                        self.wfile.write(chunk)
            except (OSError, ValueError, http.client.HTTPException):
                if not response_started and not self.wfile.closed:
                    self.close_connection = True
                    self.send_error(502, "Camera route is unavailable")
                else:
                    self.close_connection = True
            finally:
                connection.close()

        def _forward_chunked_request(self, connection):
            while True:
                line = self.rfile.readline(65537)
                if not line.endswith(b"\r\n"):
                    raise OSError("invalid chunked request")
                try:
                    size = int(line.split(b";", 1)[0].strip(), 16)
                except ValueError:
                    raise OSError("invalid chunked request")
                connection.send(line)
                if size == 0:
                    while True:
                        trailer = self.rfile.readline(65537)
                        if not trailer.endswith(b"\r\n"):
                            raise OSError("invalid chunked trailer")
                        connection.send(trailer)
                        if trailer == b"\r\n":
                            return
                remaining = size
                while remaining:
                    chunk = self.rfile.read(min(65536, remaining))
                    if not chunk:
                        raise OSError("incomplete chunked request")
                    connection.send(chunk)
                    remaining -= len(chunk)
                ending = self.rfile.read(2)
                if ending != b"\r\n":
                    raise OSError("invalid chunk ending")
                connection.send(ending)

        def _proxy_websocket(self, upstream_host=MOONRAKER_HOST,
                             upstream_port=MOONRAKER_PORT,
                             preserve_client_ip=False):
            upgrade = self.headers.get("Upgrade", "").lower()
            connection_tokens = set(token.strip().lower() for token in
                                    self.headers.get("Connection", "").split(","))
            key = self.headers.get("Sec-WebSocket-Key", "")
            if (upgrade != "websocket" or "upgrade" not in connection_tokens or
                    self.headers.get("Sec-WebSocket-Version") != "13" or not key):
                self.send_error(400, "Invalid WebSocket upgrade request")
                return
            upstream = None
            response_started = False
            try:
                upstream = socket.create_connection(
                    (upstream_host, upstream_port), timeout=PROXY_IO_TIMEOUT)
                upstream.settimeout(PROXY_IO_TIMEOUT)
                request = ["GET {} HTTP/1.1\r\n".format(self.path)]
                excluded = {"host", "x-real-ip", "x-forwarded-for", "x-scheme",
                            "x-stockfirst-client-ip", "proxy-connection"}
                for name, value in self.headers.items():
                    if name.lower() not in excluded:
                        request.append("{}: {}\r\n".format(name, value))
                host = self.headers.get("Host")
                if host:
                    request.append("Host: {}\r\n".format(host))
                client_ip = self.client_address[0]
                if preserve_client_ip:
                    request.append("X-StockFirst-Client-IP: {}\r\n".format(client_ip))
                else:
                    request.extend(("X-Real-IP: {}\r\n".format(client_ip),
                                    "X-Forwarded-For: {}\r\n".format(client_ip),
                                    "X-Scheme: http\r\n"))
                request.append("\r\n")
                upstream.sendall("".join(request).encode("latin-1"))
                response_head = bytearray()
                while not response_head.endswith(b"\r\n\r\n"):
                    chunk = upstream.recv(1)
                    if not chunk:
                        raise OSError("Moonraker closed the WebSocket handshake")
                    response_head.extend(chunk)
                    if len(response_head) > MAX_WEBSOCKET_HEADER:
                        raise OSError("Moonraker WebSocket headers exceed the limit")
                lines = response_head.decode("latin-1").split("\r\n")
                status_parts = lines[0].split(" ", 2)
                if len(status_parts) < 2 or status_parts[1] != "101":
                    self.connection.sendall(response_head)
                    response_started = True
                    self._relay_until_close(upstream)
                    return
                response_headers = {}
                for line in lines[1:]:
                    if ":" in line:
                        name, value = line.split(":", 1)
                        response_headers[name.strip().lower()] = value.strip()
                expected_accept = base64.b64encode(hashlib.sha1(
                    (key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode("ascii")
                ).digest()).decode("ascii")
                if (response_headers.get("upgrade", "").lower() != "websocket" or
                        "upgrade" not in response_headers.get("connection", "").lower() or
                        response_headers.get("sec-websocket-accept") != expected_accept):
                    raise OSError("Moonraker returned an invalid WebSocket handshake")
                self.connection.sendall(response_head)
                response_started = True
                self._tunnel_websocket(upstream)
            except (OSError, ValueError, UnicodeError):
                if not response_started and not self.wfile.closed:
                    self.close_connection = True
                    self.send_error(502, "Native Moonraker WebSocket route is unavailable")
                else:
                    self.close_connection = True
            finally:
                if upstream is not None:
                    try:
                        upstream.shutdown(socket.SHUT_RDWR)
                    except OSError:
                        pass
                    upstream.close()

        def _relay_until_close(self, upstream):
            while True:
                chunk = upstream.recv(65536)
                if not chunk:
                    self.close_connection = True
                    return
                self.connection.sendall(chunk)

        def _tunnel_websocket(self, upstream):
            self.connection.settimeout(PROXY_IO_TIMEOUT)
            upstream.settimeout(PROXY_IO_TIMEOUT)
            peers = (self.connection, upstream)
            try:
                while True:
                    readable, _writable, exceptional = select.select(
                        peers, (), peers, None)
                    if exceptional:
                        return
                    for source in readable:
                        target = upstream if source is self.connection else self.connection
                        try:
                            data = source.recv(65536)
                        except OSError:
                            return
                        if not data:
                            return
                        target.sendall(data)
            finally:
                self.close_connection = True

        def _serve(self, head_only):
            parsed = urllib.parse.urlsplit(self.path)
            try:
                decoded = urllib.parse.unquote(parsed.path, errors="strict")
            except (UnicodeError, ValueError):
                self.send_error(400)
                return
            if decoded == "/healthz":
                healthy = moonraker_http_ready()
                payload = json.dumps({
                    "status": "ok", "feature": "mainsail", "version": version,
                    "package_sha256": package_digest,
                }, sort_keys=True, separators=(",", ":")).encode("ascii")
                self.send_response(200 if healthy else 503)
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
                    if info.st_size > MAX_INDEX_BYTES:
                        raise MainsailError("Mainsail entry document exceeds its limit")
                    with open(target, "rb") as stream:
                        page = stream.read(MAX_INDEX_BYTES + 1)
                    if len(page) > MAX_INDEX_BYTES:
                        raise MainsailError("Mainsail entry document exceeds its limit")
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
            except (OSError, MainsailError):
                if not self.wfile.closed:
                    self.send_error(503)

    return MainsailHandler


def moonraker_http_ready():
    """Return true only when native Moonraker and Klipper objects answer safely."""
    try:
        for path in ("/server/info", "/printer/info", "/printer/objects/list"):
            connection = http.client.HTTPConnection(
                MOONRAKER_HOST, MOONRAKER_PORT, timeout=2.0)
            try:
                connection.request("GET", path, headers={"Connection": "close"})
                response = connection.getresponse()
                if response.status != 200:
                    return False
                payload = json.loads(response.read(2 * 1024 * 1024).decode("utf-8"))
            finally:
                connection.close()
            result = payload.get("result") if isinstance(payload, dict) else None
            if not isinstance(result, dict):
                return False
            if path == "/server/info" and not result.get("klippy_connected"):
                return False
            if path == "/printer/info" and result.get("state") != "ready":
                return False
            if path == "/printer/objects/list":
                objects = result.get("objects")
                if not isinstance(objects, list) or not any(
                        item.startswith("gcode_macro ") for item in objects
                        if isinstance(item, str)):
                    return False
        return True
    except (OSError, ValueError, UnicodeError, http.client.HTTPException,
            AttributeError):
        return False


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
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    args = parser.parse_args(argv)
    if args.host not in ("0.0.0.0", "127.0.0.1") or not 1 <= args.port <= 65535:
        raise SystemExit("Unsafe listener address or port")
    try:
        serve(args.feature_root, args.host, args.port)
    except (OSError, ValueError, MainsailError) as error:
        print("Mainsail static server failed: {}".format(error), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
