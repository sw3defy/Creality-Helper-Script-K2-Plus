import http.server
import importlib.util
import json
import pathlib
import threading
import unittest
import urllib.error
import urllib.request


ROOT = pathlib.Path(__file__).parent.parent
SPEC = importlib.util.spec_from_file_location(
    "stock_first_camera_gateway", ROOT / "features/camera/gateway.py")
gateway_module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gateway_module)


class Response:
    def __init__(self, status, body):
        self.status = status
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def getcode(self):
        return self.status

    def read(self, length=-1):
        return self.body if length < 0 else self.body[:length]


class FakeOpener:
    def __init__(self, *, user_status=200, user=b'{"result":{"username":"fixture"}}',
                 answer_status=201, answer=b"v=0\r\no=- fixture\r\n"):
        self.user_status = user_status
        self.user = user
        self.answer_status = answer_status
        self.answer = answer
        self.calls = []

    def __call__(self, request, timeout):
        self.calls.append((request, timeout))
        if request.full_url.endswith("/access/user"):
            return Response(self.user_status, self.user)
        if request.full_url == "http://127.0.0.1:1984/api/webrtc?src=k2plus":
            return Response(self.answer_status, self.answer)
        raise AssertionError(request.full_url)


class TrustOpener(FakeOpener):
    def __init__(self, *, clients=("192.0.2.0/24",), force_logins=False,
                 username="_TRUSTED_USER_"):
        super().__init__(user=json.dumps({"result": {"username": username}}).encode())
        self.clients = clients
        self.force_logins = force_logins

    def __call__(self, request, timeout):
        if request.full_url.endswith("/server/config"):
            self.calls.append((request, timeout))
            payload = {"result": {"config": {"authorization": {
                "trusted_clients": list(self.clients),
                "force_logins": self.force_logins}}}}
            return Response(200, json.dumps(payload).encode())
        if request.full_url == "http://127.0.0.1:1984/api/frame.jpeg?src=k2plus":
            self.calls.append((request, timeout))
            return Response(200, b"\xff\xd8synthetic-jpeg\xff\xd9")
        return super().__call__(request, timeout)


class CameraGatewayTests(unittest.TestCase):
    def make_gateway(self, opener=None):
        self.opener = opener or FakeOpener()
        return gateway_module.CameraGateway("192.0.2.10", opener=self.opener)

    def test_go2rtc_config_reuses_verified_native_loopback_camera_source(self):
        config = gateway_module.make_go2rtc_config("192.0.2.10").decode("ascii")
        self.assertIn("listen: 127.0.0.1:1984", config)
        self.assertIn("    - /api/ws", config)
        self.assertIn("    - /api/webrtc", config)
        self.assertIn("    - /api/frame.jpeg", config)
        self.assertNotIn("    - /api\n", config)
        self.assertIn("    - mjpeg", config)
        self.assertIn(
            'webrtc:http://127.0.0.1:8000/call/webrtc_local#format=creality',
            config)
        self.assertNotIn("192.0.2.10:8000", config)

        template = (ROOT / "features/camera/go2rtc.yaml.template").read_text(
            encoding="ascii")
        template_config = "\n".join(
            line for line in template.splitlines()
            if not line.startswith("#")) + "\n"
        self.assertEqual(template_config, config)

    def test_only_loopback_native_and_go2rtc_upstreams_are_accepted(self):
        for kwargs in (
            {"moonraker": "http://printer:7125"},
            {"moonraker": "http://127.0.0.1:7126"},
            {"go2rtc": "http://192.0.2.10:1984"},
            {"go2rtc": "https://127.0.0.1:1984"},
        ):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                gateway_module.CameraGateway("192.0.2.10", **kwargs)

    def test_installed_camera_identity_schema_matches_package_builder(self):
        owner_id, host = gateway_module.validate_camera_settings({
            "schema": 1,
            "owner_id": "a7e690be-9c46-46d3-a909-9b41f7380e93",
            "printer_host": "192.0.2.10",
        })
        self.assertEqual(owner_id, "a7e690be-9c46-46d3-a909-9b41f7380e93")
        self.assertEqual(host, "192.0.2.10")
        for invalid in (
                {"schema": 1, "printer_host": "192.0.2.10"},
                {"schema": 1, "owner_id": "bad", "printer_host": "192.0.2.10"},
                {"schema": True, "owner_id": "a7e690be-9c46-46d3-a909-9b41f7380e93",
                 "printer_host": "192.0.2.10"},
        ):
            with self.subTest(invalid=invalid), self.assertRaises(gateway_module.GatewayError):
                gateway_module.validate_camera_settings(invalid)

    def test_missing_invalid_or_ambiguous_credentials_do_not_forward(self):
        gateway = self.make_gateway()
        for headers in ({}, {"Authorization": "Bearer bad token"},
                        {"Authorization": "Bearer valid", "X-Api-Key": "also-valid"}):
            with self.subTest(headers=headers), self.assertRaises(gateway_module.GatewayError):
                gateway.exchange_whep(headers, b"v=0\r\n")
        self.assertEqual(len(self.opener.calls), 0)

    def test_native_rejection_does_not_forward_to_camera(self):
        gateway = self.make_gateway(FakeOpener(user_status=401,
                                               user=b'{"error":{"code":401}}'))
        with self.assertRaisesRegex(gateway_module.GatewayError, "authorization rejected"):
            gateway.exchange_whep({"Authorization": "Bearer expired"}, b"v=0\r\n")
        self.assertEqual(len(self.opener.calls), 1)

    def test_valid_native_bearer_is_not_forwarded_and_offer_is_sent_once(self):
        gateway = self.make_gateway()
        status, answer = gateway.exchange_whep(
            {"Authorization": "Bearer native-session-token"}, b"v=0\r\n")
        self.assertEqual(status, 201)
        self.assertTrue(answer.startswith(b"v="))
        self.assertEqual(len(self.opener.calls), 2)
        auth_request, _ = self.opener.calls[0]
        offer_request, _ = self.opener.calls[1]
        self.assertEqual(auth_request.full_url, "http://127.0.0.1:7125/access/user")
        self.assertEqual(auth_request.get_header("Authorization"), "Bearer native-session-token")
        self.assertEqual(offer_request.full_url, "http://127.0.0.1:1984/api/webrtc?src=k2plus")
        self.assertIsNone(offer_request.get_header("Authorization"))
        self.assertEqual(offer_request.data, b"v=0\r\n")

    def test_official_route_accepts_native_user_auth_outside_trusted_network(self):
        opener = TrustOpener(clients=("192.0.2.0/24",))
        gateway = self.make_gateway(opener)
        headers = {
            "Authorization": "Bearer native-session-token",
            "Origin": "http://192.0.2.10:4408",
            "X-StockFirst-Client-IP": "198.51.100.7",
        }
        status, answer = gateway.exchange_whep_for_client(
            headers, "127.0.0.1", b"v=0\r\n")
        self.assertEqual(status, 201)
        self.assertTrue(answer.startswith(b"v="))
        upstream = [request for request, _timeout in opener.calls
                    if request.full_url ==
                    "http://127.0.0.1:1984/api/webrtc?src=k2plus"]
        self.assertEqual(len(upstream), 1)
        self.assertEqual(upstream[0].data, b"v=0\r\n")
        self.assertIsNone(upstream[0].get_header("Authorization"))
        self.assertNotIn("native-session-token", repr(opener.calls[-1][0].headers))
        with self.assertRaisesRegex(gateway_module.GatewayError,
                                    "camera origin rejected"):
            gateway.exchange_whep_for_client(
                {**headers, "Origin": "http://evil.invalid"},
                "127.0.0.1", b"v=0\r\n")
        with self.assertRaisesRegex(gateway_module.GatewayError,
                                    "client identity is unavailable"):
            gateway.exchange_whep_for_client(
                {"Authorization": "Bearer native-session-token",
                 "Origin": "http://192.0.2.10:4408"},
                "127.0.0.1", b"v=0\r\n")
        self.assertEqual(len(upstream), 1)

    def test_api_key_uses_native_validation(self):
        gateway = self.make_gateway()
        gateway.exchange_whep({"X-Api-Key": "native-key"}, b"v=0\r\n")
        self.assertEqual(self.opener.calls[0][0].get_header("X-api-key"), "native-key")

    def test_native_trusted_client_policy_uses_actual_ip_ranges_and_fails_closed(self):
        opener = TrustOpener(clients=("192.0.2.0/24", "printer.lan"))
        gateway = self.make_gateway(opener)
        self.assertTrue(gateway.trusted_client("192.0.2.44"))
        self.assertFalse(gateway.trusted_client("198.51.100.4"))
        self.assertFalse(gateway.trusted_client("invalid"))
        forced = self.make_gateway(TrustOpener(force_logins=True))
        self.assertFalse(forced.trusted_client("192.0.2.44"))
        untrusted_local = self.make_gateway(TrustOpener(username="fixture-user"))
        self.assertFalse(untrusted_local.trusted_client("192.0.2.44"))

    def test_authenticated_camera_session_is_short_lived_ip_bound_and_revocable(self):
        gateway = self.make_gateway()
        token = gateway.create_camera_session(
            {"kind": "bearer", "value": "native-session-token"}, "192.0.2.4")
        self.assertTrue(gateway.camera_session_valid(token, "192.0.2.4"))
        self.assertFalse(gateway.camera_session_valid(token, "192.0.2.5"))
        self.assertNotIn("native-session-token", repr(gateway._camera_sessions))
        self.assertTrue(gateway.revoke_camera_session(token, "192.0.2.4"))
        self.assertFalse(gateway.camera_session_valid(token, "192.0.2.4"))

    def test_untrusted_or_spoofed_identity_cannot_authorize_camera_request(self):
        gateway = self.make_gateway(TrustOpener(clients=("192.0.2.0/24",)))
        headers = {"X-StockFirst-Client-IP": "198.51.100.8",
                   "Origin": "http://192.0.2.10:4409"}
        with self.assertRaises(gateway_module.GatewayError):
            gateway.authorize_camera_request(
                headers, "127.0.0.1", require_origin=True)
        with self.assertRaises(gateway_module.GatewayError):
            gateway.authorize_camera_request(
                {"X-StockFirst-Client-IP": "192.0.2.8",
                 "Origin": "http://evil.invalid"},
                "127.0.0.1", require_origin=True)

    def test_only_fixed_camera_snapshot_route_is_proxied(self):
        gateway = self.make_gateway(TrustOpener())
        server = http.server.ThreadingHTTPServer(
            ("127.0.0.1", 0), gateway_module.make_handler(gateway))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join, 2)
        self.addCleanup(server.shutdown)
        base = "http://127.0.0.1:{}".format(server.server_port)

        def request(path, client_ip="192.0.2.7"):
            req = urllib.request.Request(base + path, headers={
                "Host": "192.0.2.10:4409",
                "X-StockFirst-Client-IP": client_ip,
            })
            try:
                return urllib.request.urlopen(req, timeout=2)
            except urllib.error.HTTPError as error:
                return error

        image = request("/go2rtc/api/frame.jpeg?src=k2plus")
        self.assertEqual(image.status, 200)
        self.assertEqual(image.headers.get_content_type(), "image/jpeg")
        self.assertEqual(image.read(), b"\xff\xd8synthetic-jpeg\xff\xd9")
        image.close()
        self.assertEqual(request("/go2rtc/api/frame.jpeg?src=other").code, 404)
        self.assertEqual(request("/api/config").code, 404)
        self.assertEqual(request("/go2rtc/api/frame.jpeg?src=k2plus",
                                 client_ip="198.51.100.10").code, 401)

    def test_invalid_sdp_and_invalid_native_identity_do_not_create_stream(self):
        opener = FakeOpener(user=b'{"result":{"username":null}}')
        gateway = self.make_gateway(opener)
        with self.assertRaises(gateway_module.GatewayError):
            gateway.exchange_whep({"Authorization": "Bearer token"}, b"")
        with self.assertRaises(gateway_module.GatewayError):
            gateway.exchange_whep({"Authorization": "Bearer token"}, b"v=0\r\n")
        self.assertEqual(len(opener.calls), 1)

    def test_upstream_error_and_malformed_answer_are_not_reported_as_success(self):
        for opener in (FakeOpener(answer_status=503), FakeOpener(answer=b"not-sdp")):
            gateway = self.make_gateway(opener)
            with self.subTest(opener=opener), self.assertRaises(gateway_module.GatewayError):
                gateway.exchange_whep({"Authorization": "Bearer token"}, b"v=0\r\n")

    def test_handler_enforces_host_origin_content_type_and_fixed_routes(self):
        gateway = self.make_gateway(TrustOpener())
        handler = gateway_module.make_handler(gateway)
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join, 2)
        self.addCleanup(server.shutdown)
        base = "http://127.0.0.1:{}".format(server.server_port)

        def request(path, *, method="GET", origin=None, content_type=None, body=None,
                    client_ip="192.0.2.7", authorization=None):
            headers = {"Host": "192.0.2.10:4409"}
            headers["X-StockFirst-Client-IP"] = client_ip
            if origin is not None:
                headers["Origin"] = origin
            if content_type:
                headers["Content-Type"] = content_type
            if authorization:
                headers["Authorization"] = authorization
            req = urllib.request.Request(base + path, data=body, headers=headers,
                                         method=method)
            try:
                return urllib.request.urlopen(req, timeout=2).status
            except urllib.error.HTTPError as error:
                status = error.code
                error.read()
                error.close()
                return status

        self.assertEqual(request("/"), 200)
        self.assertEqual(request("/unknown"), 404)
        # The legacy custom-viewer WHEP endpoint remains credential-gated.
        self.assertEqual(request("/webrtc", method="POST", origin="http://192.0.2.10:4409",
                                 content_type="application/sdp", body=b"v=0\r\n"), 401)
        # Official frontends use go2rtc's fixed WHEP URL. Native trusted-client
        # authorization permits it without creating a Moonraker user account.
        response = request("/go2rtc/api/webrtc?src=k2plus", method="POST",
                           origin="http://192.0.2.10:4409",
                           content_type="application/sdp", body=b"v=0\r\n")
        self.assertEqual(response, 201)
        self.assertEqual(request("/go2rtc/api/webrtc?src=other", method="POST",
                                 origin="http://192.0.2.10:4409",
                                 content_type="application/sdp", body=b"v=0\r\n"), 404)
        self.assertEqual(request("/go2rtc/api/webrtc?src=k2plus", method="POST",
                                 origin="http://192.0.2.10:4409",
                                 content_type="application/sdp", body=b"v=0\r\n",
                                 client_ip="198.51.100.9"), 401)
        forwarded = [call for call in self.opener.calls
                     if call[0].full_url ==
                     "http://127.0.0.1:1984/api/webrtc?src=k2plus"]
        self.assertEqual(len(forwarded), 1)
        self.assertEqual(forwarded[0][0].data, b"v=0\r\n")

    def test_legacy_snapshot_session_rejects_unknown_tokens(self):
        gateway = self.make_gateway()
        self.assertIsNone(gateway.read_snapshot("missing-session"))
        self.assertFalse(gateway.snapshot_session_valid("missing-session"))


if __name__ == "__main__":
    unittest.main()
