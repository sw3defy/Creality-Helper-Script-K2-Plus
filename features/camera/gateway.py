#!/usr/bin/env python3
"""Same-origin camera viewer and narrowly scoped authenticated WHEP gateway.

The gateway exposes only a static viewer and one fixed go2rtc WHEP source.
It never proxies go2rtc's general API or accepts a caller-selected source.
Every WHEP offer is authorized against native Moonraker before one upstream
request is made; ambiguous upstream failures are returned without retry.
"""

import argparse
import hashlib
import http.client
import http.server
import http.cookies
import json
import os
import pathlib
import re
import secrets
import signal
import socket
import stat
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request


DEFAULT_BIND = "0.0.0.0"
DEFAULT_PORT = 4410
DEFAULT_MOONRAKER = "http://127.0.0.1:7125"
DEFAULT_GO2RTC = "http://127.0.0.1:1984"
WHEP_SOURCE = "k2plus"
MAX_SDP_BYTES = 128 * 1024
MAX_ANSWER_BYTES = 128 * 1024
HOST_RE = re.compile(r"^[A-Za-z0-9.-]{1,253}$")
TOKEN_RE = re.compile(r"^[A-Za-z0-9._~-]{1,8192}$")
API_KEY_RE = re.compile(r"^[A-Za-z0-9._~-]{1,256}$")
CAMERA_SESSION_RE = re.compile(r"^[A-Za-z0-9_-]{43}$")
CAMERA_SESSION_TTL = 120.0
SNAPSHOT_MAX_BYTES = 1024 * 1024
SNAPSHOT_MAX_AGE = 15.0
CAMERA_VERSION = "1.9.15"
GO2RTC_SHA256 = "cbffe4075a004e2015fd9d7e324800ab7968b52f49e9ce803361879d5e246028"
CAMERA_FILES = frozenset((
    "camera.json", "gateway.py", "go2rtc.yaml", "go2rtc_linux_arm",
    "server.py", "viewer.css", "viewer.html", "viewer.js"))


class GatewayError(RuntimeError):
    """A camera request could not be served safely."""


class CameraGateway:
    """Implements authorization and one fixed WHEP exchange."""

    def __init__(self, printer_host, *, moonraker=DEFAULT_MOONRAKER,
                 go2rtc=DEFAULT_GO2RTC, timeout=8.0, opener=None):
        if (not isinstance(printer_host, str) or not HOST_RE.fullmatch(printer_host) or
                printer_host.startswith(".") or printer_host.endswith(".") or
                ".." in printer_host):
            raise ValueError("printer host is invalid")
        self.printer_host = printer_host.lower()
        self.moonraker = self._validate_loopback(moonraker, 7125)
        self.go2rtc = self._validate_loopback(go2rtc, 1984)
        self.timeout = float(timeout)
        self.opener = opener or urllib.request.urlopen
        self._session_lock = threading.Lock()
        self._sessions = {}
        self._snapshot_lock = threading.Lock()
        self._snapshot = None
        self._snapshot_at = 0.0

    @staticmethod
    def _validate_loopback(base, port):
        parsed = urllib.parse.urlsplit(base)
        if (parsed.scheme != "http" or parsed.hostname not in ("127.0.0.1", "::1") or
                parsed.port != port or parsed.path not in ("", "/") or
                parsed.query or parsed.fragment or parsed.username or parsed.password):
            raise ValueError("upstream endpoint must use its loopback port")
        return base.rstrip("/")

    def origin(self):
        return "http://{}:{}".format(self.printer_host, DEFAULT_PORT)

    def _request(self, url, method, headers, body=None):
        request = urllib.request.Request(url, data=body, headers=headers,
                                         method=method)
        try:
            return self.opener(request, timeout=self.timeout)
        except (OSError, urllib.error.URLError, TimeoutError, http.client.HTTPException) as exc:
            raise GatewayError("upstream service is unavailable") from exc

    def authorize(self, headers):
        """Ask native Moonraker to validate the current user's credential."""
        bearer = headers.get("Authorization", "")
        api_key = headers.get("X-Api-Key", "")
        if bearer and api_key:
            raise GatewayError("provide one native credential")
        if bearer.startswith("Bearer "):
            credential = bearer[7:]
            if not TOKEN_RE.fullmatch(credential):
                raise GatewayError("native authorization is required")
            auth_header = {"Authorization": "Bearer " + credential}
        elif api_key and API_KEY_RE.fullmatch(api_key):
            auth_header = {"X-Api-Key": api_key}
        else:
            raise GatewayError("native authorization is required")
        try:
            with self._request(self.moonraker + "/access/user", "GET",
                               {"Accept": "application/json", **auth_header}) as response:
                if response.getcode() != 200:
                    raise GatewayError("native authorization rejected the request")
                raw = response.read(64 * 1024 + 1)
        except GatewayError:
            raise
        if len(raw) > 64 * 1024:
            raise GatewayError("native authorization response exceeded its limit")
        try:
            import json
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeError, ValueError) as exc:
            raise GatewayError("native authorization response was invalid") from exc
        result = payload.get("result") if isinstance(payload, dict) else None
        if (not isinstance(result, dict) or
                not isinstance(result.get("username"), str) or
                not result.get("username")):
            raise GatewayError("native authorization did not identify a user")
        return auth_header

    def exchange_whep(self, auth_headers, sdp):
        """Validate the credential and forward one SDP offer to fixed go2rtc."""
        if not isinstance(sdp, bytes) or not sdp or len(sdp) > MAX_SDP_BYTES:
            raise GatewayError("SDP offer is empty or too large")
        self.authorize(auth_headers)
        # No caller-controlled path, query, headers or source. No retries.
        url = self.go2rtc + "/api/webrtc?src=" + WHEP_SOURCE
        try:
            with self._request(url, "POST", {
                    "Accept": "application/sdp",
                    "Content-Type": "application/sdp",
                    "Connection": "close"}, sdp) as response:
                status = response.getcode()
                answer = response.read(MAX_ANSWER_BYTES + 1)
        except GatewayError:
            raise
        if status not in (200, 201) or len(answer) > MAX_ANSWER_BYTES:
            raise GatewayError("camera signaling was rejected")
        if not answer.startswith(b"v="):
            raise GatewayError("camera signaling returned an invalid answer")
        return status, answer

    def create_snapshot_session(self):
        token = secrets.token_urlsafe(32)
        now = time.monotonic()
        with self._session_lock:
            self._sessions = {key: expiry for key, expiry in self._sessions.items()
                              if expiry > now}
            if len(self._sessions) >= 128:
                oldest = min(self._sessions, key=self._sessions.get)
                del self._sessions[oldest]
            self._sessions[token] = now + CAMERA_SESSION_TTL
        return token

    def refresh_snapshot_session(self, token):
        if not isinstance(token, str) or not CAMERA_SESSION_RE.fullmatch(token):
            return False
        now = time.monotonic()
        with self._session_lock:
            expiry = self._sessions.get(token)
            if expiry is None or expiry <= now:
                self._sessions.pop(token, None)
                return False
            self._sessions[token] = now + CAMERA_SESSION_TTL
            return True

    def snapshot_session_valid(self, token):
        if not isinstance(token, str) or not CAMERA_SESSION_RE.fullmatch(token):
            return False
        now = time.monotonic()
        with self._session_lock:
            expiry = self._sessions.get(token)
            if expiry is None or expiry <= now:
                self._sessions.pop(token, None)
                return False
            return True

    @staticmethod
    def session_from_headers(headers, cookie_name):
        jar = http.cookies.SimpleCookie()
        try:
            jar.load(headers.get("Cookie", ""))
        except http.cookies.CookieError:
            return None
        morsel = jar.get(cookie_name)
        return morsel.value if morsel is not None else None

    def store_snapshot(self, token, body):
        if (not self.refresh_snapshot_session(token) or
                not isinstance(body, bytes) or len(body) < 4 or
                len(body) > SNAPSHOT_MAX_BYTES or
                not body.startswith(b"\xff\xd8") or not body.endswith(b"\xff\xd9")):
            raise GatewayError("camera snapshot was rejected")
        with self._snapshot_lock:
            self._snapshot = body
            self._snapshot_at = time.monotonic()

    def read_snapshot(self, token):
        if not self.snapshot_session_valid(token):
            return None
        with self._snapshot_lock:
            if (self._snapshot is None or
                    time.monotonic() - self._snapshot_at > SNAPSHOT_MAX_AGE):
                return None
            return self._snapshot


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def make_go2rtc_config(printer_host):
    # Validate the configured printer identity, but use the native loopback
    # camera relay exactly as in the proven legacy go2rtc configuration.
    CameraGateway(printer_host)
    return ("api:\n"
            "  listen: 127.0.0.1:1984\n"
            "webrtc:\n"
            "  listen: :8555\n"
            "streams:\n"
            "  k2plus: \"webrtc:http://127.0.0.1:8000/call/webrtc_local#format=creality\"\n"
            ).encode("ascii")


def validate_camera_settings(settings):
    """Validate the independently owned runtime identity without side effects."""
    owner_id = settings.get("owner_id") if isinstance(settings, dict) else None
    printer_host = settings.get("printer_host") if isinstance(settings, dict) else None
    if (not isinstance(settings, dict) or
            set(settings) != {"schema", "owner_id", "printer_host"} or
            type(settings.get("schema")) is not int or settings["schema"] != 1 or
            not isinstance(owner_id, str) or
            not re.fullmatch(
                r"[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}",
                owner_id) or
            not isinstance(printer_host, str)):
        raise GatewayError("camera settings are invalid")
    try:
        normalized_host = CameraGateway(printer_host).printer_host
    except ValueError as error:
        raise GatewayError("camera settings are invalid") from error
    return owner_id, normalized_host


def load_distribution(feature_root):
    """Verify the complete installed tree before loading or starting it."""
    root = os.path.abspath(feature_root)
    info = os.lstat(root)
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_gid != 0 or \
            stat.S_IMODE(info.st_mode) != 0o700:
        raise GatewayError("camera feature root metadata is unsafe")
    manifest_path = os.path.join(root, "manifest.json")
    manifest_info = os.lstat(manifest_path)
    if (not stat.S_ISREG(manifest_info.st_mode) or manifest_info.st_uid != 0 or
            manifest_info.st_gid != 0 or stat.S_IMODE(manifest_info.st_mode) != 0o600 or
            manifest_info.st_nlink != 1 or manifest_info.st_size > 64 * 1024):
        raise GatewayError("camera manifest metadata is unsafe")
    with open(manifest_path, "r", encoding="utf-8") as stream:
        manifest = json.load(stream)
    if (not isinstance(manifest, dict) or set(manifest) != {
            "schema", "version", "package_sha256", "binary_sha256", "files"} or
            manifest["schema"] != 1 or manifest["version"] != CAMERA_VERSION or
            manifest["package_sha256"] != GO2RTC_SHA256 or
            manifest["binary_sha256"] != GO2RTC_SHA256 or
            not isinstance(manifest["files"], dict) or
            set(manifest["files"]) != CAMERA_FILES):
        raise GatewayError("camera manifest structure is invalid")
    files = {}
    for name, digest in manifest["files"].items():
        if (not isinstance(name, str) or name not in CAMERA_FILES or
                not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest)):
            raise GatewayError("camera manifest entry is invalid")
        path = os.path.join(root, name)
        current = os.lstat(path)
        expected_mode = 0o700 if name == "go2rtc_linux_arm" else 0o600
        if (not stat.S_ISREG(current.st_mode) or current.st_uid != 0 or
                current.st_gid != 0 or stat.S_IMODE(current.st_mode) != expected_mode or
                current.st_nlink != 1 or sha256_file(path) != digest):
            raise GatewayError("camera component failed integrity verification")
        files[name] = path
    if sha256_file(files["go2rtc_linux_arm"]) != GO2RTC_SHA256:
        raise GatewayError("official go2rtc binary digest does not match its pin")
    settings_path = files["camera.json"]
    with open(settings_path, "r", encoding="utf-8") as stream:
        settings = json.load(stream)
    _owner_id, printer_host = validate_camera_settings(settings)
    expected_config = make_go2rtc_config(printer_host)
    with open(files["go2rtc.yaml"], "rb") as stream:
        if stream.read(8192) != expected_config:
            raise GatewayError("camera source config is not the fixed native source")
    return root, manifest, files, settings


def make_handler(gateway, viewer_dir=None, *, health_payload=None,
                 relay_alive=None):
    """Create an HTTP handler with exact routes and same-origin checks."""
    assets = pathlib.Path(viewer_dir or pathlib.Path(__file__).parent).resolve()

    class Handler(http.server.BaseHTTPRequestHandler):
        server_version = "StockFirstCamera/1"
        sys_version = ""

        def log_message(self, _format, *_args):
            # Requests can carry native credentials. Do not log paths/headers.
            return

        def _send(self, status, body, content_type, extra=None):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            host = self.headers.get("Host", "").split(":", 1)[0].lower()
            if HOST_RE.fullmatch(host) and host == gateway.printer_host:
                self.send_header("Content-Security-Policy",
                    "default-src 'self'; connect-src 'self'; media-src 'self' blob:; "
                    "img-src 'self' data: blob:; script-src 'self'; style-src 'self'; "
                    "frame-ancestors 'self' http://{}:4408 http://{}:4409".format(host, host))
            for key, value in (extra or {}).items():
                self.send_header(key, value)
            self.end_headers()
            if body:
                self.wfile.write(body)

        def _valid_host(self):
            host = self.headers.get("Host", "")
            match = re.fullmatch(r"([A-Za-z0-9.-]{1,253}):4410", host)
            return bool(match and match.group(1).lower() == gateway.printer_host)

        def do_GET(self):
            if self.path == "/healthz":
                host = self.headers.get("Host", "").split(":", 1)[0].lower()
                if host not in ("127.0.0.1", "localhost"):
                    return self._send(421, b"invalid host", "text/plain; charset=utf-8")
                if not health_payload or not relay_alive or not relay_alive():
                    return self._send(503, b"camera service unavailable", "text/plain; charset=utf-8")
                body = json.dumps(health_payload, sort_keys=True,
                                  separators=(",", ":")).encode("ascii")
                return self._send(200, body, "application/json")
            if not self._valid_host():
                return self._send(421, b"invalid host", "text/plain; charset=utf-8")
            path = urllib.parse.urlsplit(self.path)
            if path.path == "/snapshot.jpg" and not path.query and not path.fragment:
                session = gateway.session_from_headers(
                    self.headers, "stock_first_camera_snapshot")
                body = gateway.read_snapshot(session)
                if body is None:
                    return self._send(401 if not gateway.snapshot_session_valid(session)
                                       else 503,
                                       b"camera snapshot unavailable",
                                       "text/plain; charset=utf-8")
                return self._send(200, body, "image/jpeg")
            allowed = {"/": "viewer.html", "/viewer.js": "viewer.js",
                       "/viewer.css": "viewer.css"}
            if path.query or path.fragment or path.path not in allowed:
                return self._send(404, b"not found", "text/plain; charset=utf-8")
            file_name = allowed[path.path]
            try:
                body = (assets / file_name).read_bytes()
            except OSError:
                return self._send(503, b"camera viewer unavailable", "text/plain; charset=utf-8")
            content_type = ("text/html; charset=utf-8" if file_name.endswith("html") else
                            "text/javascript; charset=utf-8" if file_name.endswith("js") else
                            "text/css; charset=utf-8")
            self._send(200, body, content_type)

        def do_POST(self):
            if not self._valid_host():
                return self._send(421, b"invalid host", "text/plain; charset=utf-8")
            origin = self.headers.get("Origin", "")
            if origin != gateway.origin():
                return self._send(403, b"origin rejected", "text/plain; charset=utf-8")
            if self.path == "/snapshot-frame":
                if self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower() != "image/jpeg":
                    return self._send(415, b"JPEG required", "text/plain; charset=utf-8")
                session = self.headers.get("X-StockFirst-Camera-Session", "")
                try:
                    length = int(self.headers.get("Content-Length", "-1"))
                except ValueError:
                    length = -1
                if length < 4 or length > SNAPSHOT_MAX_BYTES:
                    return self._send(413, b"snapshot rejected", "text/plain; charset=utf-8")
                body = self.rfile.read(length)
                if len(body) != length:
                    return self._send(400, b"incomplete snapshot", "text/plain; charset=utf-8")
                try:
                    gateway.authorize(self.headers)
                    gateway.store_snapshot(session, body)
                except GatewayError:
                    return self._send(401, b"snapshot authorization rejected",
                                      "text/plain; charset=utf-8")
                cookie = ("stock_first_camera_snapshot={}; Max-Age={}; Path=/snapshot.jpg; "
                          "HttpOnly; SameSite=Strict".format(session,
                                                             int(CAMERA_SESSION_TTL)))
                return self._send(204, b"", "text/plain; charset=utf-8",
                                  {"Set-Cookie": cookie})
            if self.path != "/webrtc":
                return self._send(404, b"not found", "text/plain; charset=utf-8")
            if self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower() != "application/sdp":
                return self._send(415, b"SDP required", "text/plain; charset=utf-8")
            try:
                length = int(self.headers.get("Content-Length", "-1"))
            except ValueError:
                length = -1
            if length < 1 or length > MAX_SDP_BYTES:
                return self._send(413, b"SDP offer rejected", "text/plain; charset=utf-8")
            sdp = self.rfile.read(length)
            if len(sdp) != length:
                return self._send(400, b"incomplete SDP offer", "text/plain; charset=utf-8")
            try:
                status, answer = gateway.exchange_whep(self.headers, sdp)
            except GatewayError as exc:
                # Expose only fixed safe error strings, never credential details.
                message = str(exc)
                status = 401 if message in ("native authorization is required",
                                             "native authorization rejected the request",
                                             "native authorization did not identify a user") else 502
                return self._send(status, message.encode("ascii"), "text/plain; charset=utf-8")
            session = gateway.create_snapshot_session()
            cookie = ("stock_first_camera_snapshot={}; Max-Age={}; Path=/snapshot.jpg; "
                      "HttpOnly; SameSite=Strict".format(session,
                                                         int(CAMERA_SESSION_TTL)))
            self._send(status, answer, "application/sdp", {
                "Set-Cookie": cookie,
                "X-StockFirst-Camera-Session": session,
            })

        do_PUT = do_DELETE = do_OPTIONS = do_POST

    return Handler


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--feature-root", required=True)
    parser.add_argument("--host", "--bind", dest="bind", default=DEFAULT_BIND)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    args = parser.parse_args(argv)
    if args.port != DEFAULT_PORT:
        parser.error("camera gateway uses its registered port 4410")
    try:
        root, manifest, files, settings = load_distribution(args.feature_root)
        gateway = CameraGateway(settings["printer_host"])
        relay = subprocess.Popen(
            [files["go2rtc_linux_arm"], "-config", files["go2rtc.yaml"]],
            cwd=root, stdin=subprocess.DEVNULL, close_fds=True,
            env={"PATH": "/usr/bin:/bin", "HOME": root,
                 "GODEBUG": "netdns=go"})
    except Exception:
        return 2
    ready = False
    deadline = time.monotonic() + 20.0
    while time.monotonic() < deadline and relay.poll() is None:
        try:
            with socket.create_connection(("127.0.0.1", 1984), timeout=0.25):
                ready = True
                break
        except OSError:
            time.sleep(0.25)
    if not ready:
        if relay.poll() is None:
            relay.terminate()
            try:
                relay.wait(timeout=3)
            except subprocess.TimeoutExpired:
                relay.kill()
                relay.wait()
        return 3
    payload = {"status": "ok", "feature": "camera",
               "version": CAMERA_VERSION,
               "package_sha256": manifest["package_sha256"]}
    server = http.server.ThreadingHTTPServer(
        (args.bind, args.port), make_handler(
            gateway, root, health_payload=payload,
            relay_alive=lambda: relay.poll() is None))
    stopping = threading.Event()
    for signum in (signal.SIGTERM, signal.SIGINT):
        signal.signal(signum, lambda _signum, _frame: stopping.set())
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        while not stopping.wait(0.25):
            if relay.poll() is not None:
                server.shutdown()
                return 4
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)
        if relay.poll() is None:
            relay.terminate()
            try:
                relay.wait(timeout=3)
            except subprocess.TimeoutExpired:
                relay.kill()
                relay.wait()
    return 0


if __name__ == "__main__":
    main()
