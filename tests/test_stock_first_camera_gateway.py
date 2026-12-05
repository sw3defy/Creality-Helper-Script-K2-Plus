import http.server
import importlib.util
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


class CameraGatewayTests(unittest.TestCase):
    def make_gateway(self, opener=None):
        self.opener = opener or FakeOpener()
        return gateway_module.CameraGateway("192.0.2.10", opener=self.opener)

    def test_go2rtc_config_reuses_verified_native_loopback_camera_source(self):
        config = gateway_module.make_go2rtc_config("192.0.2.10").decode("ascii")
        self.assertIn("listen: 127.0.0.1:1984", config)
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

    def test_api_key_uses_native_validation(self):
        gateway = self.make_gateway()
        gateway.exchange_whep({"X-Api-Key": "native-key"}, b"v=0\r\n")
        self.assertEqual(self.opener.calls[0][0].get_header("X-api-key"), "native-key")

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
        gateway = self.make_gateway()
        handler = gateway_module.make_handler(gateway)
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join, 2)
        self.addCleanup(server.shutdown)
        base = "http://127.0.0.1:{}".format(server.server_port)

        def request(path, *, method="GET", origin=None, content_type=None, body=None):
            headers = {"Host": "192.0.2.10:4410"}
            if origin is not None:
                headers["Origin"] = origin
            if content_type:
                headers["Content-Type"] = content_type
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
        self.assertEqual(request("/webrtc", method="POST", origin="http://192.0.2.10:4408",
                                 content_type="application/sdp", body=b"v=0\r\n"), 403)
        self.assertEqual(request("/webrtc", method="POST", origin=gateway.origin(),
                                 content_type="text/plain", body=b"v=0\r\n"), 415)
        self.assertEqual(len(self.opener.calls), 0)

    def test_snapshot_is_native_authorized_session_bound_and_fresh(self):
        gateway = self.make_gateway()
        session = gateway.create_snapshot_session()
        handler = gateway_module.make_handler(gateway)
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join, 2)
        self.addCleanup(server.shutdown)
        base = "http://127.0.0.1:{}".format(server.server_port)
        jpeg = b"\xff\xd8synthetic-jpeg\xff\xd9"

        def send(path, *, method="GET", headers=None, body=None):
            request_headers = {"Host": "192.0.2.10:4410"}
            request_headers.update(headers or {})
            request = urllib.request.Request(base + path, data=body,
                headers=request_headers, method=method)
            try:
                return urllib.request.urlopen(request, timeout=2)
            except urllib.error.HTTPError as error:
                return error

        unauthorized = send("/snapshot-frame", method="POST",
            headers={"Origin": gateway.origin(), "Content-Type": "image/jpeg",
                     "X-StockFirst-Camera-Session": session}, body=jpeg)
        self.assertEqual(unauthorized.code, 401)
        unauthorized.close()

        posted = send("/snapshot-frame", method="POST", headers={
            "Origin": gateway.origin(), "Content-Type": "image/jpeg",
            "Authorization": "Bearer native-session-token",
            "X-StockFirst-Camera-Session": session}, body=jpeg)
        self.assertEqual(posted.status, 204)
        set_cookie = posted.headers.get("Set-Cookie", "")
        self.assertIn("HttpOnly", set_cookie)
        self.assertIn("SameSite=Strict", set_cookie)
        self.assertIn("Path=/snapshot.jpg", set_cookie)
        posted.close()

        cookie = "stock_first_camera_snapshot=" + session
        snapshot = send("/snapshot.jpg", headers={"Cookie": cookie})
        self.assertEqual(snapshot.status, 200)
        self.assertEqual(snapshot.headers.get_content_type(), "image/jpeg")
        self.assertEqual(snapshot.read(), jpeg)
        snapshot.close()

        gateway._snapshot_at -= gateway_module.SNAPSHOT_MAX_AGE + 1
        stale = send("/snapshot.jpg", headers={"Cookie": cookie})
        self.assertEqual(stale.code, 503)
        stale.close()

        no_session = send("/snapshot.jpg")
        self.assertEqual(no_session.code, 401)
        no_session.close()


if __name__ == "__main__":
    unittest.main()
