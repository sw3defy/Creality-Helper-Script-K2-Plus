import configparser
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


companions = load("companions_v81", "scripts/stock-first-companions.py")
fetch = load("wheel_fetch_v81", "tools/companion-build/fetch_wheels.py")


class CompanionCredentialTests(unittest.TestCase):
    def test_credentials_stay_in_private_state_not_process_arguments(self):
        key = "a" * 32  # Synthetic credential.
        for feature in companions.SPECS:
            plan = companions.launch_plan(feature, "/owned/" + feature, "/state/" + feature)
            state = companions.credential_state(feature, plan["state_files"], key)
            name = "config/octoeverywhere.conf" if feature == "octoeverywhere" else "Mobileraker.conf"
            section = "moonraker" if feature == "octoeverywhere" else "printer K2 Plus"
            parsed = configparser.ConfigParser(interpolation=None)
            parsed.read_string(state[name])
            self.assertEqual(parsed.get(section, "moonraker_api_key"), key)
            self.assertNotIn(key, str(plan["argv"]))
            self.assertNotIn(key, str(plan["state_files"]))
            cleared = companions.credential_state(feature, state, None)
            self.assertNotIn(key, cleared[name])
            with self.assertRaises(ValueError):
                companions.credential_state(feature, state, "unsafe\nvalue")

    def test_readiness_uses_only_readonly_native_query_and_fails_closed(self):
        calls = []

        def request(path, headers, timeout):
            calls.append((path, headers, timeout))
            return 200, json.dumps({"result": {"status": {"webhooks": {"state": "ready"}}}}).encode()

        self.assertTrue(companions.check_native_readiness(request, "a" * 32))
        self.assertEqual(calls, [("/printer/objects/query?webhooks", {"X-Api-Key": "a" * 32}, 3.0)])
        self.assertFalse(companions.check_native_readiness(lambda *args: (401, b"private")))
        self.assertFalse(companions.check_native_readiness(lambda *args: (200, b"not-json")))
        self.assertFalse(companions.check_native_readiness(lambda *args: (200, b"x" * 65537)))
        self.assertFalse(companions.check_native_readiness(request, "bad\nkey"))
        self.assertEqual(len(calls), 1)

    def test_wheel_fetch_rejects_bad_identity_and_existing_destination(self):
        with self.assertRaises(ValueError):
            fetch.wheel_bytes("../escape.whl", "a" * 64)
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                fetch.fetch(ROOT / "tools/companion-build/mobileraker-lock.json", temp)
