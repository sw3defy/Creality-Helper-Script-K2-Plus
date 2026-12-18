import importlib.util
import io
import http.client
import json
import unittest
from pathlib import Path
from unittest.mock import patch


SPEC = importlib.util.spec_from_file_location(
    "stock_first_menu", Path(__file__).resolve().parents[1] / "scripts" / "stock-first-menu.py")
MENU = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MENU)


class AddonUpdateTests(unittest.TestCase):
    def test_stable_versions_only(self):
        self.assertEqual(MENU._stable_release_version("v2.19.0"), (2, 19, 0))
        for value in ("2.19", "v2.19.0-rc1", "01.2.3", "x", None, "1" * 100):
            self.assertIsNone(MENU._stable_release_version(value))

    def test_compare_only_installed_supported_addons(self):
        calls = []

        def fetch(repo):
            calls.append(repo)
            return {"fluidd-core/fluidd": "v1.39.0", "AlexxIT/go2rtc": "v1.9.14"}[repo]

        registry = {"features": {"fluidd": {"version": "1.38.1"},
                                 "camera": {"version": "1.9.15"},
                                 "stock-first-core": {"version": "0.3.67-dev"}}}
        result = dict(MENU._addon_update_results(registry, fetch))
        self.assertEqual(calls, ["fluidd-core/fluidd", "AlexxIT/go2rtc"])
        self.assertIn("Update available", result["Fluidd"])
        self.assertIn("Installed version is newer", result["go2rtc"])

    def test_unavailable_and_unknown_never_report_current(self):
        def failed(_):
            raise OSError("network unavailable")

        result = dict(MENU._addon_update_results(
            {"features": {"fluidd": {"version": "1.38.1"},
                          "mainsail": {"version": "unknown"}}}, failed))
        self.assertEqual(result["Fluidd"], "Release information unavailable")
        self.assertEqual(result["Mainsail"], "Installed version unknown")
        with patch.object(MENU, "_fetch_addon_release", side_effect=http.client.IncompleteRead(b"")):
            result = MENU._addon_update_results(
                {"features": {"fluidd": {"version": "1.38.1"}}}, MENU._fetch_addon_release)
        self.assertEqual(result[0][1], "Release information unavailable")

    def test_fixed_endpoint_and_release_validation(self):
        response = io.BytesIO(json.dumps(
            {"tag_name": "v1.38.1", "draft": False, "prerelease": False}).encode())
        with patch("urllib.request.build_opener") as build:
            build.return_value.open.return_value = response
            self.assertEqual(MENU._fetch_addon_release("fluidd-core/fluidd"), "v1.38.1")
            request = build.return_value.open.call_args.args[0]
            self.assertEqual(request.full_url,
                             "https://api.github.com/repos/fluidd-core/fluidd/releases/latest")
            self.assertIsNone(request.get_header("Authorization"))
        with self.assertRaises(ValueError):
            MENU._fetch_addon_release("other/repo")
        for release in ({"tag_name": "v1.2.3", "draft": True, "prerelease": False},
                        {"tag_name": "v1.2.3-rc1", "draft": False, "prerelease": True}):
            with patch("urllib.request.build_opener") as build:
                build.return_value.open.return_value = io.BytesIO(json.dumps(release).encode())
                with self.assertRaises(ValueError):
                    MENU._fetch_addon_release("fluidd-core/fluidd")

    def test_cancel_does_not_query(self):
        class UI:
            def confirm(self, _):
                return False

            def status(self, *_):
                pass

        with patch.object(MENU, "_addon_update_results") as check:
            MENU._check_addon_updates(UI(), {"features": {}})
            check.assert_not_called()


if __name__ == "__main__":
    unittest.main()
