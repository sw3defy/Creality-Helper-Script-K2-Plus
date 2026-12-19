#!/usr/bin/env python3
"""Standalone passive timelapse. No native writes or machine commands."""

import argparse
import asyncio
import http.client
import ipaddress
import json
import os
import re
import signal
import stat
import tempfile
import threading
import time
import shutil
import subprocess
from collections import deque
from urllib.parse import unquote, urlsplit, parse_qs
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from component import (CaptureState, DEFAULTS, FFMPEG, MAX_JPEG, MAX_RENDER, MIN_FREE,
                       SESSION, Timelapse, _directory, _read_private, _sync_dir, _write_new)

ROOT = "/mnt/UDISK/stock-first-timelapse-standalone-data"
PORT = 4411
VERSION = "2.1.0"
LIMITS = {"cycle": (5, 3600), "fps": (1, 60), "storage_mib": (1024, 8192)}
DEFAULT = dict(DEFAULTS, enabled=True, autorender=True, storage_mib=2048)
VIDEO = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 _.-]{0,100}\.(?:mp4|zip)$")
TOKEN = re.compile(r"^[A-Za-z0-9._~-]{16,8192}$")
MAX_BODY = 8192
ENCODER_UNAVAILABLE = "H.264 encoding is unavailable; captured frames were preserved."


def h264_available():
    """Check the installed encoder without installing or starting anything else."""
    if not os.path.isfile(FFMPEG) or not os.access(FFMPEG, os.X_OK):
        return False
    try:
        result = subprocess.run(
            [FFMPEG, "-hide_banner", "-encoders"], stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=5,
            env={"PATH": "/usr/bin:/bin"}, check=False)
        return result.returncode == 0 and bool(re.search(
            rb"(?m)^\s*V\S*\s+libx264(?:\s|$)", result.stdout))
    except (OSError, subprocess.SubprocessError):
        return False


def settings_update(current, changes):
    editable = {"enabled", "autorender", "saveframes", "hyperlapse_cycle",
                "output_framerate", "storage_mib"}
    if not isinstance(changes, dict) or not set(changes) <= editable:
        raise ValueError("Unsupported setting")
    result = dict(current)
    for key, value in changes.items():
        if key in ("enabled", "autorender", "saveframes"):
            if type(value) is not bool:
                raise ValueError("Expected a boolean")
        elif type(value) is not int or not (1 <= value <= {
                "hyperlapse_cycle": 3600, "output_framerate": 60,
                "storage_mib": 8192}[key]) or (key == "storage_mib" and value < 1024):
            raise ValueError("Setting outside supported range")
        result[key] = value
    return result


def native_get(path, headers=None):
    # Only callers below choose fixed native GET paths. Never follow redirects.
    conn = http.client.HTTPConnection("127.0.0.1", 7125, timeout=3)
    try:
        conn.request("GET", path, headers=headers or {})
        response = conn.getresponse()
        raw = response.read(1024 * 1024 + 1)
        if response.status != 200 or len(raw) > 1024 * 1024:
            raise ValueError("Native response unavailable")
        result = json.loads(raw.decode("utf-8"))
        if not isinstance(result, dict) or not isinstance(result.get("result"), dict):
            raise ValueError("Invalid native response")
        return result["result"]
    finally:
        conn.close()


def authorized(peer, headers, get=native_get):
    """Authorize the actual TCP peer or a native credential, never proxy headers."""
    try:
        address = ipaddress.ip_address(peer)
        if address.is_unspecified or address.is_multicast:
            return False
        bearer, key = headers.get("Authorization", ""), headers.get("X-Api-Key", "")
        if bearer and key:
            return False
        if bearer or key:
            if bearer:
                if not bearer.startswith("Bearer ") or not TOKEN.fullmatch(bearer[7:]):
                    return False
                auth = {"Authorization": bearer}
            else:
                if not TOKEN.fullmatch(key):
                    return False
                auth = {"X-Api-Key": key}
            username = get("/access/user", auth).get("username")
            return isinstance(username, str) and bool(username) and username != "_TRUSTED_USER_"
        if get("/access/user").get("username") != "_TRUSTED_USER_":
            return False
        config = get("/server/config").get("config", {}).get("authorization", {})
        if config.get("force_logins", False) is not False:
            return False
        clients = config.get("trusted_clients")
        if not isinstance(clients, list):
            return False
        for item in clients:
            try:
                if isinstance(item, str) and address in ipaddress.ip_network(item, strict=False):
                    return True
            except ValueError:
                continue
        return False
    except (OSError, ValueError, TypeError, AttributeError, http.client.HTTPException):
        return False


def valid_origin(host, origin, local_address, port):
    # A literal local address prevents DNS rebinding and spoofed proxy origins.
    try:
        address = str(ipaddress.IPv4Address(local_address))
    except ValueError:
        return False
    authority = "{}:{}".format(address, port)
    return host == authority and origin == "http://" + authority


def frontend_origin(host, origin, local_address, port):
    try:
        address = str(ipaddress.IPv4Address(local_address))
    except ValueError:
        return False
    return (host == "{}:{}".format(address, port) and origin in
            ("http://{}:4408".format(address), "http://{}:4409".format(address)))


def _save_settings(root, settings):
    path = os.path.join(root, "settings.json")
    if os.path.lexists(path):
        _read_private(path, MAX_BODY)
    fd, temporary = tempfile.mkstemp(prefix=".settings-", dir=root)
    try:
        with os.fdopen(fd, "wb") as stream:
            stored = {key: settings[key] for key in ("enabled", "autorender", "saveframes",
                      "hyperlapse_cycle", "output_framerate", "storage_mib")}
            stream.write(json.dumps(stored, sort_keys=True).encode("utf-8"))
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        _sync_dir(root)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def storage_bytes(root):
    """Count only the private, bounded data tree; reject unknown objects."""
    total, count = 0, 0
    pending = [root]
    while pending:
        directory = pending.pop()
        with os.scandir(directory) as entries:
            for entry in entries:
                info = entry.stat(follow_symlinks=False)
                count += 1
                if count > 50000 or info.st_uid != os.geteuid() or info.st_mode & 0o077:
                    raise ValueError("Unsafe or oversized timelapse data tree")
                if stat.S_ISDIR(info.st_mode):
                    pending.append(entry.path)
                elif stat.S_ISREG(info.st_mode) and info.st_nlink == 1:
                    total += info.st_size
                else:
                    raise ValueError("Unsafe timelapse data entry")
    return total


class Store(Timelapse):
    """Reuse the passive frame and bounded FFmpeg operations without a loader."""

    def __init__(self, root=ROOT, encoder_available=False):
        self.root = _directory(root)
        marker = os.path.join(root, ".stock-first-timelapse")
        identity = b"stock-first-timelapse-standalone-v2\n"
        if os.path.lexists(marker):
            if _read_private(marker, 128) != identity:
                raise ValueError("Unrecognized timelapse data identity")
        elif os.listdir(root):
            raise ValueError("Refusing to adopt existing timelapse data")
        else:
            _write_new(marker, identity)
        self.frames = _directory(os.path.join(root, "frames"))
        self.videos = _directory(os.path.join(root, "videos"))
        self.settings = dict(DEFAULT)
        path = os.path.join(root, "settings.json")
        if os.path.lexists(path):
            self.settings = settings_update(self.settings, json.loads(_read_private(path, MAX_BODY)))
        self.lock = threading.Lock()
        self.state = CaptureState()
        self.render_task = None
        self.error = ""
        self.encoder_available = encoder_available
        self.usage = storage_bytes(root)
        self.rendering = False
        self.export_pending = False
        self.last = {"framecount": 0, "lastframefile": ""}
        self.last_session = None
        self.events = deque(maxlen=128)
        self.sequence = 0

    def _notify(self, event):
        with self.lock:
            self.sequence += 1
            self.events.append((self.sequence, dict(event)))

    def configure(self, changes):
        with self.lock:
            current = dict(self.settings)
            updated = settings_update(current, changes)
            _save_settings(self.root, updated)
            self.settings = updated
            if not updated["enabled"]:
                self.state = CaptureState()
            return dict(updated)

    def _room(self, extra):
        import shutil
        reserved = MAX_RENDER if self.rendering else 0
        return (self.usage + reserved + extra <= self.settings["storage_mib"] * 1024 * 1024
                and shutil.disk_usage(self.root).free >= MIN_FREE + extra)

    def _save_files(self, session):
        folder, names = self._frame_files(session)
        size = sum(os.stat(os.path.join(folder, name), follow_symlinks=False).st_size
                   for name in names) + len(names) * 256
        if size >= MAX_RENDER or not self._room(size):
            raise ValueError("Storage limit prevents frame export")
        result = super()._save_files(session)
        self.usage = storage_bytes(self.root)
        return result

    async def render_session(self, session):
        if not isinstance(session, str) or not SESSION.fullmatch(session) or self.rendering:
            raise ValueError("Render is unavailable")
        if not self.encoder_available:
            raise ValueError(ENCODER_UNAVAILABLE)
        self.usage = storage_bytes(self.root)
        if not self._room(MAX_RENDER):
            raise ValueError("Storage limit or free space prevents rendering")
        self.rendering = True
        try:
            await self._render(session)
        finally:
            self.rendering = False
            self.usage = storage_bytes(self.root)

    async def monitor(self):
        loop = asyncio.get_running_loop()
        while True:
            try:
                if not self.settings["enabled"]:
                    self.state = CaptureState()
                else:
                    data = await loop.run_in_executor(None, native_get,
                        "/printer/objects/query?print_stats=state,filename")
                    stats = data.get("status", {}).get("print_stats", {})
                    events = self.state.observe(stats.get("state"), stats.get("filename"), True,
                                                loop.time(), self.settings["hyperlapse_cycle"])
                    for action, session in events:
                        if action == "frame":
                            if self.state.count == 0:
                                self.last = {"framecount": 0, "lastframefile": ""}
                                self.last_session = None
                            if not self._room(MAX_JPEG):
                                raise ValueError("Storage limit reached")
                            name = await loop.run_in_executor(None, self._capture, session,
                                                              self.state.count + 1)
                            self.state.captured()
                            self.usage += os.stat(os.path.join(self.frames, session, name)).st_size
                            self.last = {"framecount": self.state.count,
                                         "lastframefile": session + "/" + name}
                            self._notify({"action": "newframe", "status": "success",
                                          "frame": self.state.count,
                                          "framefile": self.last["lastframefile"]})
                        elif action == "complete" and self.state.count and not self.rendering:
                            self.last_session = session
                            if self.settings["saveframes"]:
                                await self._save(session)
                            if self.settings["autorender"]:
                                self.render_task = asyncio.create_task(self._render_report(session))
                    if self.error.startswith("Capture paused"):
                        self.error = ""
            except asyncio.CancelledError:
                raise
            except (OSError, ValueError, TypeError, AttributeError, http.client.HTTPException):
                self.state = CaptureState()
                self.error = "Capture paused after a status, storage or camera error."
            await asyncio.sleep(2)

    async def _render_report(self, session):
        try:
            await self.render_session(session)
        except asyncio.CancelledError:
            raise
        except (OSError, ValueError, TypeError, asyncio.TimeoutError):
            self.error = ("Rendering failed; captured frames were preserved."
                          if self.encoder_available else ENCODER_UNAVAILABLE)
            self._notify({"action": "render", "status": "error", "msg": self.error})

    def videos_list(self):
        result = []
        for name in sorted(os.listdir(self.videos)):
            if VIDEO.fullmatch(name):
                path = os.path.join(self.videos, name)
                info = os.lstat(path)
                if (stat.S_ISREG(info.st_mode) and info.st_uid == os.geteuid()
                        and info.st_nlink == 1 and not info.st_mode & 0o077):
                    result.append(name)
        return result

    def file_path(self, path):
        if not isinstance(path, str) or not path.startswith("timelapse/"):
            raise ValueError("Invalid timelapse path")
        name = path[len("timelapse/"):]
        if not VIDEO.fullmatch(name) or name in (".", ".."):
            raise ValueError("Invalid timelapse filename")
        target = os.path.join(self.videos, name)
        info = os.lstat(target)
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or
                info.st_uid != os.geteuid() or info.st_mode & 0o077):
            raise ValueError("Unsafe timelapse file")
        return target, info

    def frame(self, name):
        parts = name.split("/")
        if len(parts) == 1:
            current = self.last.get("lastframefile", "").split("/")
            if len(current) != 2:
                raise ValueError("No current frame")
            parts.insert(0, current[0])
        if (len(parts) != 2 or not SESSION.fullmatch(parts[0]) or
                not re.fullmatch(r"frame[0-9]{6}\.jpg", parts[1])):
            raise ValueError("Invalid frame")
        folder = os.path.join(self.frames, parts[0])
        info = os.lstat(folder)
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid() or info.st_mode & 0o077:
            raise ValueError("Unsafe frame directory")
        data = _read_private(os.path.join(folder, parts[1]), MAX_JPEG)
        if not data.startswith(b"\xff\xd8") or not data.endswith(b"\xff\xd9"):
            raise ValueError("Incomplete frame")
        return data

    def directory(self):
        disk = shutil.disk_usage(self.videos)
        files = []
        for name in self.videos_list():
            _, info = self.file_path("timelapse/" + name)
            files.append({"filename": name, "size": info.st_size,
                          "modified": info.st_mtime, "permissions": "rw"})
        return {"files": files, "dirs": [], "disk_usage": {
            "total": disk.total, "used": disk.used, "free": disk.free},
            "root_info": {"name": "timelapse", "permissions": "rw"}}

    def rpc(self, method, params):
        if not isinstance(params, dict):
            raise ValueError("Invalid parameters")
        if method == "machine.timelapse.get_settings" and not params:
            blocked = (set(DEFAULTS) - {"enabled", "autorender", "saveframes",
                "hyperlapse_cycle", "output_framerate"}) | {"modeOptions", "parkposOptions"}
            return dict(self.settings, blockedsettings=sorted(blocked),
                        snapshoturl="/go2rtc/api/frame.jpeg?src=k2plus")
        if method == "machine.timelapse.post_settings":
            self.configure(params)
            return self.rpc("machine.timelapse.get_settings", {})
        if method == "machine.timelapse.lastframeinfo" and not params:
            return dict(self.last)
        if method == "server.files.get_directory" and params.get("path") == "timelapse":
            return self.directory()
        if method == "server.files.delete_file" and set(params) == {"path"}:
            with self.lock:
                target, _ = self.file_path(params["path"])
                os.unlink(target)
                _sync_dir(self.videos)
                self.usage = storage_bytes(self.root)
            return {"action": "delete_file", "item": {"path": params["path"], "root": "timelapse"}}
        if method == "server.files.move" and set(params) == {"source", "dest"}:
            with self.lock:
                source, _ = self.file_path(params["source"])
                dest = params["dest"]
                if not isinstance(dest, str) or not dest.startswith("timelapse/"):
                    raise ValueError("Invalid destination")
                name = dest[len("timelapse/"):]
                if not VIDEO.fullmatch(name) or os.path.lexists(os.path.join(self.videos, name)):
                    raise ValueError("Invalid or occupied destination")
                os.rename(source, os.path.join(self.videos, name))
                _sync_dir(self.videos)
            return {"action": "move_file", "item": {"path": dest, "root": "timelapse"}}
        raise ValueError("Unsupported timelapse operation")

    def export(self, method):
        if method == "machine.timelapse.render" and not self.encoder_available:
            raise ValueError(ENCODER_UNAVAILABLE)
        # Native state is read again for each user-requested export. No G-code is sent.
        stats = native_get("/printer/objects/query?print_stats=state,filename")
        if stats.get("status", {}).get("print_stats", {}).get("state") != "complete":
            raise ValueError("Export requires a completed print")
        session = self.last_session
        if not session or not SESSION.fullmatch(session):
            raise ValueError("No completed capture is available")
        with self.lock:
            if self.export_pending:
                raise ValueError("An export is already running")
            self.export_pending = True
        async def run():
            try:
                if method == "machine.timelapse.render":
                    return await self.render_session(session)
                return await self._save(session)
            finally:
                with self.lock:
                    self.export_pending = False
        future = asyncio.run_coroutine_threadsafe(run(), self.loop)
        if method == "machine.timelapse.render":
            def finished(done):
                try:
                    done.result()
                except Exception:
                    self._notify({"action": "render", "status": "error", "msg": "Rendering failed"})
            future.add_done_callback(finished)
            return {"action": "render", "status": "started", "framecount": self.last["framecount"]}
        return future.result(timeout=120)


PAGE = """<!doctype html><meta charset="utf-8"><title>Stock First Timelapse</title>
<h1>Stock First Timelapse</h1><p>Automatic capture is enabled by default for new installations.</p>
<label>Native credential <select id="kind"><option value="key">API key</option>
<option value="bearer">Bearer token</option></select></label>
<input id="credential" type="password" autocomplete="off" placeholder="Optional">
<button id="refresh">Refresh</button><p id="status"></p>
<form id="settings"><label><input id="enabled" type="checkbox"> Enable capture</label>
<label><input id="autorender" type="checkbox"> Render video automatically</label>
<label>Interval (s) <input id="cycle" type="number" min="5" max="3600"></label>
<label>FPS <input id="fps" type="number" min="1" max="60"></label>
<label>Storage (MiB) <input id="storage_mib" type="number" min="1024" max="8192"></label>
<button>Save</button></form><h2>Videos</h2><ul id="videos"></ul>
<video id="player" controls width="640"></video>
<script>
const el = id => document.getElementById(id);
function headers() {
  const value = el('credential').value;
  return value ? (el('kind').value === 'key' ? {'X-Api-Key': value} :
                  {'Authorization': 'Bearer ' + value}) : {};
}
async function request(path, options = {}) {
  const response = await fetch(path, {...options, headers: {...headers(), ...(options.headers || {})}});
  if (!response.ok) throw Error('Request rejected (' + response.status + ')');
  return response;
}
async function refresh() {
  try {
    const data = await (await request('/api/status')).json();
    el('status').textContent = [data.error || (data.rendering ? 'Rendering' : 'Ready'),
                               data.encoder_notice].filter(Boolean).join(' — ');
    el('enabled').checked = data.settings.enabled;
    el('autorender').checked = data.settings.autorender;
    for (const [field, key] of [['cycle','hyperlapse_cycle'],['fps','output_framerate'],
                              ['storage_mib','storage_mib']]) el(field).value = data.settings[key];
    el('videos').replaceChildren();
    for (const name of data.videos) {
      const li = document.createElement('li'), button = document.createElement('button');
      button.textContent = 'Play ' + name;
      button.onclick = async () => {
        try {
          if (!el('credential').value) el('player').src = '/video/' + name;
          else el('player').src = URL.createObjectURL(await (await request('/video/' + name)).blob());
        } catch (e) { el('status').textContent = e.message; }
      };
      const download = document.createElement('button'); download.textContent = 'Download';
      download.onclick = async () => {
        try {
          const url = URL.createObjectURL(await (await request('/video/' + name)).blob());
          const a = document.createElement('a'); a.href = url; a.download = name; a.click();
          setTimeout(() => URL.revokeObjectURL(url), 1000);
        } catch (e) { el('status').textContent = e.message; }
      };
      li.append(button, download); el('videos').append(li);
    }
  } catch (e) { el('status').textContent = e.message; }
}
el('refresh').onclick = refresh;
el('settings').onsubmit = async event => {
  event.preventDefault();
  try {
    await request('/api/settings', {method:'POST', headers:{'Content-Type':'application/json'},
      body:JSON.stringify({enabled:el('enabled').checked, autorender:el('autorender').checked,
        hyperlapse_cycle:Number(el('cycle').value),
        output_framerate:Number(el('fps').value), storage_mib:Number(el('storage_mib').value)})});
    await refresh();
  } catch (e) { el('status').textContent = e.message; }
};
refresh();
</script>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_args):
        pass

    def reply(self, status, data, content_type="application/json"):
        if not isinstance(data, bytes):
            data = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.cors_headers()
        self.end_headers()
        self.wfile.write(data)

    def cors_headers(self):
        origin = self.headers.get("Origin", "")
        if frontend_origin(self.headers.get("Host", ""), origin,
                           self.connection.getsockname()[0], self.server.server_port):
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")

    def _allowed(self, write=False):
        local = self.connection.getsockname()[0]
        host = self.headers.get("Host", "")
        if not valid_origin(host, "http://" + host, local, self.server.server_port):
            return False
        origin = self.headers.get("Origin", "")
        if not origin and self.headers.get("Sec-Fetch-Site", "same-origin") not in (
                "same-origin", "none"):
            return False
        if origin and not (valid_origin(host, origin, local, self.server.server_port) or
                           frontend_origin(host, origin, local, self.server.server_port)):
            return False
        if write and (not origin or self.headers.get("Sec-Fetch-Site", "same-origin")
                      not in ("same-origin", "same-site")):
            return False
        return authorized(self.client_address[0], self.headers)

    def do_OPTIONS(self):
        if not frontend_origin(self.headers.get("Host", ""), self.headers.get("Origin", ""),
                               self.connection.getsockname()[0], self.server.server_port):
            return self.reply(403, {"error": "Origin rejected"})
        requested = {part.strip().lower() for part in self.headers.get(
            "Access-Control-Request-Headers", "").split(",") if part.strip()}
        if (self.headers.get("Access-Control-Request-Method") not in ("GET", "POST") or
                not requested <= {"authorization", "x-api-key", "content-type"}):
            return self.reply(403, {"error": "Preflight rejected"})
        self.send_response(204)
        self.cors_headers()
        self.send_header("Access-Control-Allow-Methods", "GET, POST")
        self.send_header("Access-Control-Allow-Headers", "Authorization, X-Api-Key, Content-Type")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        if self.path == "/healthz" and self.client_address[0] == "127.0.0.1":
            return self.reply(200, {"status": "ok", "feature": "timelapse-standalone",
                                   "version": VERSION, "package_sha256": self.server.package})
        host = self.headers.get("Host", "")
        if self.path == "/" and valid_origin(host, "http://" + host,
                self.connection.getsockname()[0], self.server.server_port):
            return self.reply(200, PAGE.encode("utf-8"), "text/html; charset=utf-8")
        if not self._allowed():
            return self.reply(403, {"error": "Native authorization required"})
        parsed = urlsplit(self.path)
        if parsed.path == "/api/capabilities":
            return self.reply(200, {"feature": "timelapse-standalone", "version": VERSION})
        if parsed.path == "/api/events":
            try:
                since = int(parse_qs(parsed.query).get("since", ["0"])[0])
            except ValueError:
                return self.reply(400, {"error": "Invalid sequence"})
            with self.server.store.lock:
                events = ([] if since < 0 else
                          [event for seq, event in self.server.store.events if seq > since])
                sequence = self.server.store.sequence
            return self.reply(200, {"sequence": sequence, "events": events})
        if parsed.path.startswith("/api/frame/"):
            try:
                return self.reply(200, self.server.store.frame(
                    unquote(parsed.path[len("/api/frame/"):])), "image/jpeg")
            except (OSError, ValueError):
                return self.reply(404, {"error": "Frame unavailable"})
        if self.path == "/api/status":
            store = self.server.store
            return self.reply(200, {"settings": dict(store.settings),
                                    "videos": store.videos_list(),
                                    "rendering": store.rendering, "error": store.error,
                                    "encoder_available": store.encoder_available,
                                    "encoder_notice": "" if store.encoder_available else ENCODER_UNAVAILABLE})
        name = (unquote(parsed.path[len("/api/file/"):]) if parsed.path.startswith("/api/file/")
                else unquote(parsed.path[len("/video/"):]) if parsed.path.startswith("/video/") else "")
        if VIDEO.fullmatch(name):
            return self.video(name)
        self.reply(404, {"error": "Not found"})

    def video(self, name):
        try:
            path, _ = self.server.store.file_path("timelapse/" + name)
            fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
        except (OSError, ValueError):
            return self.reply(404, {"error": "Video unavailable"})
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(stream.fileno())
            if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                    or info.st_uid != os.geteuid() or info.st_mode & 0o077
                    or not 8 < info.st_size < MAX_RENDER):
                return self.reply(404, {"error": "Video unavailable"})
            start, end = 0, info.st_size - 1
            requested = self.headers.get("Range")
            if requested:
                match = re.fullmatch(r"bytes=(\d+)-(\d*)", requested)
                if not match:
                    return self.reply(416, {"error": "Invalid range"})
                start = int(match[1])
                end = min(int(match[2]) if match[2] else end, end)
                if not 0 <= start <= end < info.st_size:
                    return self.reply(416, {"error": "Invalid range"})
            self.send_response(206 if requested else 200)
            self.send_header("Content-Type", "video/mp4" if name.endswith(".mp4") else "application/zip")
            self.send_header("Content-Length", str(end - start + 1))
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Cache-Control", "no-store")
            self.cors_headers()
            if requested:
                self.send_header("Content-Range", "bytes {}-{}/{}".format(start, end, info.st_size))
            self.end_headers()
            stream.seek(start)
            remaining = end - start + 1
            while remaining:
                chunk = stream.read(min(65536, remaining))
                if not chunk:
                    break
                self.wfile.write(chunk)
                remaining -= len(chunk)

    def do_POST(self):
        if self.path not in ("/api/settings", "/api/rpc") or not self._allowed(write=True):
            return self.reply(403, {"error": "Request rejected"})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if (not 0 < size <= MAX_BODY or
                    self.headers.get("Content-Type", "").split(";")[0] != "application/json"):
                raise ValueError("Invalid request")
            changes = json.loads(self.rfile.read(size).decode("utf-8"))
            if self.path == "/api/settings":
                result = self.server.store.configure(changes)
            else:
                if not isinstance(changes, dict) or set(changes) != {"method", "params"}:
                    raise ValueError("Invalid request")
                method, params = changes["method"], changes["params"]
                if method in ("machine.timelapse.render", "machine.timelapse.saveframes") and not params:
                    result = self.server.store.export(method)
                else:
                    result = self.server.store.rpc(method, params)
            self.reply(200, {"result": result} if self.path == "/api/rpc" else result)
        except ValueError as error:
            if str(error) == ENCODER_UNAVAILABLE:
                self.reply(409, {"error": ENCODER_UNAVAILABLE})
            else:
                self.reply(400, {"error": "Invalid settings"})
        except (OSError, UnicodeError, TimeoutError, http.client.HTTPException):
            self.reply(400, {"error": "Invalid settings"})


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, *args, **kwargs):
        self.slots = threading.BoundedSemaphore(8)
        super().__init__(*args, **kwargs)

    def process_request(self, request, client_address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            request.settimeout(10)
            super().process_request(request, client_address)
        except BaseException:
            self.slots.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.slots.release()


async def serve(host, port, feature_root):
    os.umask(0o077)
    with open(os.path.join(feature_root, "manifest.json"), "rb") as stream:
        manifest = json.loads(stream.read(8192))
    if manifest.get("version") != VERSION or not re.fullmatch(r"[0-9a-f]{64}",
                                                               manifest.get("package_sha256", "")):
        raise ValueError("Invalid feature manifest")
    store = Store(encoder_available=h264_available())
    server = Server((host, port), Handler)
    server.store, server.package = store, manifest["package_sha256"]
    loop = asyncio.get_running_loop()
    store.loop = loop
    stopped = asyncio.Event()
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, stopped.set)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    monitor = asyncio.create_task(store.monitor())
    try:
        await stopped.wait()
    finally:
        monitor.cancel()
        if store.render_task:
            store.render_task.cancel()
        await asyncio.gather(monitor, *([store.render_task] if store.render_task else []),
                             return_exceptions=True)
        server.shutdown()
        server.server_close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--feature-root", required=True)
    parser.add_argument("--host", required=True)
    parser.add_argument("--port", type=int, required=True)
    args = parser.parse_args()
    if (args.host != "0.0.0.0" or args.port != PORT or
            args.feature_root != os.path.dirname(os.path.abspath(__file__))):
        parser.error("Unexpected service identity")
    asyncio.run(serve(args.host, args.port, args.feature_root))


if __name__ == "__main__":
    main()
