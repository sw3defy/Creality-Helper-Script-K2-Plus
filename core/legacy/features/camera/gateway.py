#!/usr/bin/env python3
"""Same-origin camera viewer and narrowly scoped authenticated WHEP gateway.

The gateway exposes only a static viewer and one fixed go2rtc WHEP source.
It never proxies go2rtc's general API or accepts a caller-selected source.
Every WHEP offer is authorized against native Moonraker before one upstream
request is made; ambiguous upstream failures are returned without retry.
"""

import argparse
import base64
import hashlib
import http.client
import http.server
import http.cookies
import ipaddress
import json
import os
import pathlib
import re
import secrets
import select
import signal
import socket
import stat
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request


DEFAULT_BIND = "127.0.0.1"
DEFAULT_PORT = 4410
DEFAULT_MOONRAKER = "http://127.0.0.1:7125"
DEFAULT_GO2RTC = "http://127.0.0.1:1984"
WHEP_SOURCE = "k2plus"
MAX_SDP_BYTES = 128 * 1024
MAX_ANSWER_BYTES = 128 * 1024
MAX_WEBSOCKET_HEADER = 65536
PROXY_IO_TIMEOUT = 30.0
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
        self._camera_sessions = {}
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

    def _client_ip(self, headers, peer):
        """Use only loopback proxy peers and the ingress-overwritten client IP."""
        try:
            peer_ip = ipaddress.ip_address(peer.split("%", 1)[0])
            client_ip = ipaddress.ip_address(
                headers.get("X-StockFirst-Client-IP", "").strip())
        except ValueError as error:
            raise GatewayError("camera client identity is unavailable") from error
        if not peer_ip.is_loopback or client_ip.is_unspecified or client_ip.is_multicast:
            raise GatewayError("camera client identity is invalid")
        return client_ip

    def trusted_client(self, client_ip):
        """Match a real ingress peer against Moonraker's current IP trust list.

        The configuration is read through the documented read-only API from
        the native trusted local service. Domain entries are intentionally not
        guessed or resolved here; only native IP/CIDR entries can authorize.
        """
        try:
            ip = ipaddress.ip_address(str(client_ip))
        except ValueError:
            return False
        user = self._request(self.moonraker + "/access/user", "GET",
                             {"Accept": "application/json"})
        with user:
            if user.getcode() != 200:
                return False
            user_raw = user.read(64 * 1024 + 1)
        if len(user_raw) > 64 * 1024:
            return False
        try:
            user_payload = json.loads(user_raw.decode("utf-8"))
            username = user_payload["result"]["username"]
        except (UnicodeError, ValueError, TypeError, KeyError):
            return False
        if (not isinstance(user_payload, dict) or
                username != "_TRUSTED_USER_"):
            return False
        config = self._request(self.moonraker + "/server/config", "GET",
                               {"Accept": "application/json"})
        with config:
            if config.getcode() != 200:
                return False
            raw = config.read(1024 * 1024 + 1)
        if len(raw) > 1024 * 1024:
            return False
        try:
            payload = json.loads(raw.decode("utf-8"))
            auth = payload["result"]["config"]["authorization"]
            clients = auth["trusted_clients"]
            force_logins = auth.get("force_logins", False)
        except (UnicodeError, ValueError, TypeError, KeyError):
            return False
        if (not isinstance(clients, list) or type(force_logins) is not bool or
                force_logins):
            return False
        for item in clients:
            if not isinstance(item, str):
                continue
            try:
                network = ipaddress.ip_network(item, strict=False)
            except ValueError:
                continue
            if ip in network:
                return True
        return False

    def create_camera_session(self, credential, client_ip):
        """Validate a frontend credential with Moonraker, then retain no secret."""
        if not isinstance(credential, dict) or set(credential) != {"kind", "value"}:
            raise GatewayError("native authorization is required")
        kind, value = credential.get("kind"), credential.get("value")
        if kind == "bearer" and isinstance(value, str):
            headers = {"Authorization": "Bearer " + value}
        elif kind == "api-key" and isinstance(value, str):
            headers = {"X-Api-Key": value}
        else:
            raise GatewayError("native authorization is required")
        if kind == "bearer" and not TOKEN_RE.fullmatch(value):
            raise GatewayError("native authorization is required")
        if kind == "api-key" and not API_KEY_RE.fullmatch(value):
            raise GatewayError("native authorization is required")
        request = self._request(self.moonraker + "/access/user", "GET",
                                {"Accept": "application/json", **headers})
        with request:
            if request.getcode() != 200:
                raise GatewayError("native authorization rejected the request")
            raw = request.read(64 * 1024 + 1)
        if len(raw) > 64 * 1024:
            raise GatewayError("native authorization rejected the request")
        try:
            payload = json.loads(raw.decode("utf-8"))
            username = payload["result"]["username"]
        except (UnicodeError, ValueError, TypeError, KeyError):
            raise GatewayError("native authorization rejected the request")
        if not isinstance(username, str) or not username or username == "_TRUSTED_USER_":
            raise GatewayError("native authorization rejected the request")
        token = secrets.token_urlsafe(32)
        self._remember_session(token, str(client_ip), username)
        return token

    def _remember_session(self, token, client_ip, username):
        now = time.monotonic()
        with self._session_lock:
            self._camera_sessions = {
                key: value for key, value in self._camera_sessions.items()
                if value[0] > now}
            if len(self._camera_sessions) >= 128:
                oldest = min(self._camera_sessions,
                             key=lambda key: self._camera_sessions[key][0])
                del self._camera_sessions[oldest]
            self._camera_sessions[token] = (now + CAMERA_SESSION_TTL,
                                            str(client_ip), username)
        return token

    def camera_session_valid(self, token, client_ip):
        if not isinstance(token, str) or not CAMERA_SESSION_RE.fullmatch(token):
            return False
        now = time.monotonic()
        with self._session_lock:
            item = self._camera_sessions.get(token)
            if item is None or item[0] <= now:
                self._camera_sessions.pop(token, None)
                return False
            # Wrong-IP access must not invalidate the legitimate client's
            # session if a token is ever copied by an untrusted client.
            if item[1] != str(client_ip):
                return False
            self._camera_sessions[token] = (now + CAMERA_SESSION_TTL, item[1], item[2])
            return True

    def revoke_camera_session(self, token, client_ip):
        if not isinstance(token, str) or not CAMERA_SESSION_RE.fullmatch(token):
            return False
        with self._session_lock:
            item = self._camera_sessions.get(token)
            if item is None or item[1] != str(client_ip):
                return False
            del self._camera_sessions[token]
            return True

    def authorize_camera_request(self, headers, peer, *, require_origin=False):
        client_ip = self._client_ip(headers, peer)
        origin = headers.get("Origin", "")
        if require_origin and origin not in (
                "http://{}:4408".format(self.printer_host),
                "http://{}:4409".format(self.printer_host)):
            raise GatewayError("camera origin rejected")
        session = self.session_from_headers(headers, "stock_first_camera_session")
        if self.camera_session_valid(session, client_ip):
            return client_ip
        if self.trusted_client(client_ip):
            return client_ip
        raise GatewayError("native authorization is required")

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
        return self._forward_whep(sdp)

    def exchange_whep_for_client(self, headers, peer, sdp):
        """Authorize an official frontend request, then forward one fixed offer.

        The native client's actual IP is supplied only by the owned reverse
        proxy. It must match Moonraker's existing trusted-client policy, or the
        request must carry a valid short-lived camera session/native credential.
        """
        if not isinstance(sdp, bytes) or not sdp or len(sdp) > MAX_SDP_BYTES:
            raise GatewayError("SDP offer is empty or too large")
        client_ip = self._client_ip(headers, peer)
        origin = headers.get("Origin", "")
        if origin not in (
                "http://{}:4408".format(self.printer_host),
                "http://{}:4409".format(self.printer_host)):
            raise GatewayError("camera origin rejected")
        session = self.session_from_headers(headers, "stock_first_camera_session")
        if (self.camera_session_valid(session, client_ip) or
                self.trusted_client(client_ip)):
            return self._forward_whep(sdp)
        if not (headers.get("Authorization") or headers.get("X-Api-Key")):
            raise GatewayError("native authorization is required")
        self.authorize(headers)
        return self._forward_whep(sdp)

    def _forward_whep(self, sdp):
        """Send one bounded offer to the sole configured camera source."""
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
            "  allow_paths:\n"
            "    - /api/ws\n"
            "    - /api/webrtc\n"
            "    - /api/frame.jpeg\n"
            "app:\n"
            "  modules:\n"
            "    - api\n"
            "    - mjpeg\n"
            "    - ws\n"
            "    - webrtc\n"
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
            match = re.fullmatch(r"([A-Za-z0-9.-]{1,253}):(4408|4409|4410)", host)
            return bool(match and match.group(1).lower() == gateway.printer_host)

        def _valid_frontend_origin(self):
            host = self.headers.get("Host", "")
            origin = self.headers.get("Origin", "")
            match = re.fullmatch(r"([A-Za-z0-9.-]{1,253}):(4408|4409)", host)
            return bool(match and match.group(1).lower() == gateway.printer_host and
                        origin == "http://" + host)

        def _camera_error(self, error):
            message = str(error)
            status = 403 if message in ("camera origin rejected",
                                         "camera client identity is invalid") else 401
            return self._send(status, b"camera authorization rejected",
                              "text/plain; charset=utf-8")

        def _fixed_query(self, query, *, websocket=False):
            try:
                pairs = urllib.parse.parse_qsl(query, keep_blank_values=True,
                                               strict_parsing=True)
            except ValueError:
                return False
            allowed = {"src", "media"} if websocket else {"src"}
            values = {}
            for key, value in pairs:
                if key not in allowed or key in values:
                    return False
                values[key] = value
            if values.get("src") != "k2plus":
                return False
            return (not websocket or values.get("media", "video") in
                    ("video", "video+audio"))

        def _camera_snapshot(self, query):
            if (self.command != "GET" or
                    not self._fixed_query(query)):
                return self._send(404, b"not found", "text/plain; charset=utf-8")
            try:
                gateway.authorize_camera_request(
                    self.headers, self.client_address[0])
            except GatewayError as error:
                return self._camera_error(error)
            try:
                request = gateway._request(
                    gateway.go2rtc + "/api/frame.jpeg?src=k2plus", "GET",
                    {"Accept": "image/jpeg", "Connection": "close"})
                with request:
                    if request.getcode() != 200:
                        return self._send(503, b"camera snapshot unavailable",
                                          "text/plain; charset=utf-8")
                    body = request.read(SNAPSHOT_MAX_BYTES + 1)
            except GatewayError:
                return self._send(503, b"camera snapshot unavailable",
                                  "text/plain; charset=utf-8")
            if (len(body) > SNAPSHOT_MAX_BYTES or len(body) < 4 or
                    not body.startswith(b"\xff\xd8") or
                    not body.endswith(b"\xff\xd9")):
                return self._send(503, b"camera snapshot unavailable",
                                  "text/plain; charset=utf-8")
            return self._send(200, body, "image/jpeg")

        def _camera_websocket(self, query):
            if (self.command != "GET" or not self._fixed_query(query, websocket=True) or
                    not self._valid_frontend_origin()):
                return self.send_error(403, "Camera route rejected")
            try:
                gateway.authorize_camera_request(
                    self.headers, self.client_address[0], require_origin=True)
            except GatewayError as error:
                return self._camera_error(error)
            upgrade = self.headers.get("Upgrade", "").lower()
            connection_tokens = set(token.strip().lower() for token in
                                    self.headers.get("Connection", "").split(","))
            key = self.headers.get("Sec-WebSocket-Key", "")
            if (upgrade != "websocket" or "upgrade" not in connection_tokens or
                    self.headers.get("Sec-WebSocket-Version") != "13" or
                    not re.fullmatch(r"[A-Za-z0-9+/]{22}==", key)):
                return self.send_error(400, "Invalid WebSocket upgrade request")
            self._tunnel_go2rtc(query, key)

        def _tunnel_go2rtc(self, query, key):
            upstream = None
            response_started = False
            try:
                upstream = socket.create_connection(("127.0.0.1", 1984),
                                                   timeout=PROXY_IO_TIMEOUT)
                upstream.settimeout(PROXY_IO_TIMEOUT)
                host = self.headers.get("Host", "")
                origin = self.headers.get("Origin", "")
                request = (
                    "GET /api/ws?{} HTTP/1.1\r\n"
                    "Host: {}\r\nUpgrade: websocket\r\n"
                    "Connection: Upgrade\r\nSec-WebSocket-Key: {}\r\n"
                    "Sec-WebSocket-Version: 13\r\nOrigin: {}\r\n\r\n"
                ).format(query, host, key, origin)
                upstream.sendall(request.encode("latin-1"))
                response_head = bytearray()
                while not response_head.endswith(b"\r\n\r\n"):
                    chunk = upstream.recv(1)
                    if not chunk:
                        raise OSError("go2rtc closed the WebSocket handshake")
                    response_head.extend(chunk)
                    if len(response_head) > MAX_WEBSOCKET_HEADER:
                        raise OSError("go2rtc WebSocket headers exceed the limit")
                lines = response_head.decode("latin-1").split("\r\n")
                if not lines[0].startswith("HTTP/1.1 101 "):
                    self.connection.sendall(response_head)
                    response_started = True
                    return
                headers = {}
                for line in lines[1:]:
                    if ":" in line:
                        name, value = line.split(":", 1)
                        headers[name.strip().lower()] = value.strip()
                expected = base64.b64encode(hashlib.sha1(
                    (key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode("ascii")
                ).digest()).decode("ascii")
                if (headers.get("sec-websocket-accept") != expected or
                        headers.get("upgrade", "").lower() != "websocket" or
                        "upgrade" not in headers.get("connection", "").lower()):
                    raise OSError("go2rtc returned an invalid WebSocket handshake")
                self.connection.sendall(response_head)
                response_started = True
                sockets = [self.connection, upstream]
                while True:
                    readable, _writable, exceptional = select.select(
                        sockets, [], sockets, None)
                    if exceptional or not readable:
                        break
                    for source in readable:
                        data = source.recv(65536)
                        if not data:
                            return
                        destination = upstream if source is self.connection else self.connection
                        destination.sendall(data)
            except (OSError, ValueError, UnicodeError):
                if not response_started and not self.wfile.closed:
                    self.close_connection = True
                    self.send_error(502, "Camera signaling route is unavailable")
                else:
                    self.close_connection = True
            finally:
                if upstream is not None:
                    try:
                        upstream.shutdown(socket.SHUT_RDWR)
                    except OSError:
                        pass
                    upstream.close()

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
            if path.path == "/go2rtc/api/frame.jpeg":
                return self._camera_snapshot(path.query)
            if path.path == "/go2rtc/api/ws":
                return self._camera_websocket(path.query)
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
            if self.path == "/__stock_first__/camera-session":
                if not self._valid_frontend_origin():
                    return self._send(403, b"camera origin rejected",
                                      "text/plain; charset=utf-8")
                try:
                    client_ip = gateway._client_ip(
                        self.headers, self.client_address[0])
                    if self.command == "DELETE":
                        session = gateway.session_from_headers(
                            self.headers, "stock_first_camera_session")
                        gateway.revoke_camera_session(session, client_ip)
                        return self._send(204, b"", "text/plain; charset=utf-8", {
                            "Set-Cookie": ("stock_first_camera_session=; Max-Age=0; "
                                           "Path=/go2rtc/; HttpOnly; SameSite=Strict")})
                    if (self.command != "POST" or
                            self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
                            != "application/json"):
                        return self._send(405, b"method not allowed",
                                          "text/plain; charset=utf-8")
                    length = int(self.headers.get("Content-Length", "-1"))
                except (GatewayError, ValueError):
                    return self._send(403, b"camera authorization rejected",
                                      "text/plain; charset=utf-8")
                if length < 2 or length > 16 * 1024:
                    return self._send(413, b"credential request rejected",
                                      "text/plain; charset=utf-8")
                try:
                    payload = json.loads(self.rfile.read(length).decode("utf-8"))
                    if not isinstance(payload, dict) or set(payload) != {"credential"}:
                        raise ValueError("invalid credential request")
                    token = gateway.create_camera_session(
                        payload["credential"], client_ip)
                except (GatewayError, UnicodeError, ValueError):
                    return self._send(401, b"native authorization rejected",
                                      "text/plain; charset=utf-8")
                cookie = ("stock_first_camera_session={}; Max-Age={}; Path=/go2rtc/; "
                          "HttpOnly; SameSite=Strict".format(
                              token, int(CAMERA_SESSION_TTL)))
                return self._send(204, b"", "text/plain; charset=utf-8",
                                  {"Set-Cookie": cookie})
            if not self._valid_frontend_origin():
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
            parsed = urllib.parse.urlsplit(self.path)
            standard_route = parsed.path == "/go2rtc/api/webrtc"
            legacy_viewer_route = self.path == "/webrtc"
            if not standard_route and not legacy_viewer_route:
                return self._send(404, b"not found", "text/plain; charset=utf-8")
            if standard_route and not self._fixed_query(parsed.query):
                return self._send(404, b"not found", "text/plain; charset=utf-8")
            if standard_route and not self._valid_frontend_origin():
                return self._send(403, b"origin rejected", "text/plain; charset=utf-8")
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
                if standard_route:
                    status, answer = gateway.exchange_whep_for_client(
                        self.headers, self.client_address[0], sdp)
                else:
                    status, answer = gateway.exchange_whep(self.headers, sdp)
            except GatewayError as exc:
                if standard_route:
                    return self._camera_error(exc)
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
