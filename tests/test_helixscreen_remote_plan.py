import contextlib
import hashlib
import io
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
import helixscreen_remote_plan as helix
from helixscreen_remote_plan import main, moonraker_endpoint


class RemotePlanTests(unittest.TestCase):
    def test_native_port_for_bare_hosts(self):
        self.assertEqual(moonraker_endpoint("192.0.2.10"), "ws://192.0.2.10:7125")
        self.assertEqual(moonraker_endpoint("Printer.Example"), "ws://printer.example:7125")

    def test_ipv6_authority(self):
        for host in ("2001:db8::1", "[2001:db8::1]"):
            self.assertEqual(moonraker_endpoint(host), "ws://[2001:db8::1]:7125")

    def test_rejects_credentials_urls_ports_and_shell_input(self):
        for host in ("", " user", "user@printer", "ws://printer", "printer:7125",
                     "printer/path", "printer?token=abc", "printer;echo", "-option",
                     "999.999.999.999", "[192.0.2.10]", "fe80::1%eth0"):
            with self.subTest(host=host), self.assertRaises(ValueError):
                moonraker_endpoint(host)

    def test_prints_plan_without_launching(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(main(["printer.example"]), 0)
        self.assertEqual(output.getvalue().strip(),
                         "helix-screen --moonraker ws://printer.example:7125")

    def test_pinned_download_rejects_truncation_and_accepts_exact_content(self):
        data = b"synthetic desktop archive"
        with tempfile.TemporaryDirectory() as directory, \
                mock.patch.object(helix, "DESKTOP_SIZE", len(data)), \
                mock.patch.object(helix, "DESKTOP_SHA256", hashlib.sha256(data).hexdigest()), \
                mock.patch.object(helix.urllib.request, "build_opener") as opener:
            path = pathlib.Path(directory) / "archive"
            opener.return_value.open.return_value = io.BytesIO(data)
            helix.download_archive(path)
            self.assertEqual(path.read_bytes(), data)
            opener.return_value.open.return_value = io.BytesIO(data[:-1])
            with self.assertRaisesRegex(ValueError, "pinned release"):
                helix.download_archive(path.with_name("truncated"))


if __name__ == "__main__":
    unittest.main()
