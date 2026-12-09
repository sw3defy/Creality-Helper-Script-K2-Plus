import importlib.util
import pathlib
import unittest


ROOT = pathlib.Path(__file__).parent.parent
SPEC = importlib.util.spec_from_file_location(
    "stock_first_camera_registry", ROOT / "features/camera/webcam_registry.py")
registry_module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(registry_module)

OWNER_ID = "a7e690be-9c46-46d3-a909-9b41f7380e93"
NATIVE_KEYS = {
    "name", "location", "service", "target_fps", "stream_url",
    "snapshot_url", "flip_horizontal", "flip_vertical", "rotation", "source",
}


class FixtureRegistry(registry_module.MoonrakerWebcamRegistry):
    """Match Creality's native WebcamManager normalization and name identity."""

    def __init__(self, *, trusted=True, records=(), fail_after_post=False):
        super().__init__()
        self.trusted = trusted
        self.records = [dict(item) for item in records]
        self.fail_after_post = fail_after_post
        self.calls = []

    def _request(self, method, path, body=None):
        self.calls.append((method, path, body))
        if path == "/access/user":
            return {"username": "_TRUSTED_USER_" if self.trusted else "fixture-user"}
        if path == "/server/webcams/list":
            return {"webcams": [dict(item) for item in self.records]}
        if path == "/server/webcams/item" and method == "POST":
            # Native from_web_request/as_dict drops unsupported upstream keys.
            record = {key: value for key, value in body.items()
                      if key in NATIVE_KEYS - {"source"}}
            record["source"] = "database"
            self.records = [item for item in self.records
                            if item.get("name") != record["name"]]
            self.records.append(record)
            if self.fail_after_post:
                self.fail_after_post = False
                raise registry_module.WebcamRegistryError("fixture lost response")
            return {"webcam": dict(record)}
        if path.startswith("/server/webcams/item?") and method == "DELETE":
            from urllib.parse import parse_qs, urlsplit
            name = parse_qs(urlsplit(path).query).get("name", [None])[0]
            deleted = [item for item in self.records if item.get("name") == name]
            self.records = [item for item in self.records if item.get("name") != name]
            return {"webcam": deleted[0] if deleted else {}}
        raise AssertionError((method, path))


class CameraRegistryTests(unittest.TestCase):
    def test_refuses_non_loopback_moonraker_endpoint(self):
        for endpoint in ("http://printer:7125", "http://127.0.0.1:7126",
                         "https://127.0.0.1:7125"):
            with self.subTest(endpoint=endpoint):
                with self.assertRaises(registry_module.WebcamRegistryError):
                    registry_module.MoonrakerWebcamRegistry(endpoint)

    def test_refuses_untrusted_local_client_before_any_write(self):
        registry = FixtureRegistry(trusted=False)
        with self.assertRaises(registry_module.WebcamRegistryError):
            registry.ensure_present(OWNER_ID, "192.0.2.10")
        self.assertEqual(registry.calls, [("GET", "/access/user", None)])

    def test_install_preflight_fails_closed_before_any_native_write(self):
        registry = FixtureRegistry(trusted=False)
        with self.assertRaises(registry_module.WebcamRegistryError):
            registry.preflight_install(OWNER_ID)
        self.assertEqual(registry.calls, [("GET", "/access/user", None)])

    def test_install_preflight_rejects_reserved_name_without_mutation(self):
        registry = FixtureRegistry(records=({"name": registry_module.OWNER_NAME},))
        with self.assertRaises(registry_module.WebcamRegistryError):
            registry.preflight_install(OWNER_ID)
        self.assertEqual(registry.calls, [
            ("GET", "/access/user", None),
            ("GET", "/server/webcams/list", None)])

    def test_creates_native_supported_entry_and_reuses_it(self):
        existing = {"name": "owner camera", "source": "database"}
        registry = FixtureRegistry(records=(existing,))
        saved = registry.ensure_present(OWNER_ID, "printer.local")
        self.assertEqual(saved["owner_id"], OWNER_ID)
        self.assertEqual(saved["name"], registry_module.OWNER_NAME)
        self.assertEqual(set(registry.records[1]), NATIVE_KEYS)
        self.assertEqual(registry.records[1]["service"], "webrtc-go2rtc")
        self.assertEqual(registry.records[1]["stream_url"],
                         "/go2rtc/api/webrtc?src=k2plus")
        self.assertEqual(registry.records[1]["snapshot_url"],
                         "/go2rtc/api/frame.jpeg?src=k2plus")
        self.assertEqual(registry.records[0], existing)
        self.assertEqual(sum(call[0] == "POST" for call in registry.calls), 1)
        self.assertEqual(registry.ensure_present(OWNER_ID, "printer.local"), saved)
        self.assertEqual(sum(call[0] == "POST" for call in registry.calls), 1)

    def test_reconciles_lost_post_response_using_native_normalized_row(self):
        registry = FixtureRegistry(fail_after_post=True)
        saved = registry.ensure_present(OWNER_ID, "192.0.2.10")
        self.assertEqual(saved["entry"]["stream_url"],
                         "/go2rtc/api/webrtc?src=k2plus")
        self.assertEqual(sum(call[0] == "POST" for call in registry.calls), 1)

    def test_migrates_exact_registered_legacy_row_without_touching_other_cameras(self):
        legacy = registry_module.camera_entry_variants(
            OWNER_ID, "192.0.2.10")[2]
        native_legacy = dict(legacy, source="database")
        unrelated = {"name": "owner camera", "source": "database"}
        registry = FixtureRegistry(records=(unrelated, native_legacy))
        saved = registry.ensure_present(
            OWNER_ID, "192.0.2.10", expected_prior={
                "owner_id": OWNER_ID, "name": registry_module.OWNER_NAME,
                "entry": legacy})
        self.assertEqual(saved["entry"]["snapshot_url"],
                         "/go2rtc/api/frame.jpeg?src=k2plus")
        self.assertEqual(registry.records[0], unrelated)
        self.assertEqual(registry.records[1]["snapshot_url"],
                         "/go2rtc/api/frame.jpeg?src=k2plus")
        self.assertEqual(sum(call[0] == "DELETE" for call in registry.calls), 1)
        self.assertEqual(sum(call[0] == "POST" for call in registry.calls), 1)

    def test_migrates_registered_legacy_mainsail_port_row(self):
        prior = registry_module.camera_entry_variants(
            OWNER_ID, "192.0.2.10")[2]
        actual = registry_module.camera_entry_variants(
            OWNER_ID, "192.0.2.10")[4]
        unrelated = {"name": "owner camera", "source": "database"}
        registry = FixtureRegistry(records=(unrelated, dict(actual, source="database")))
        saved = registry.ensure_present(
            OWNER_ID, "192.0.2.10", expected_prior={
                "owner_id": OWNER_ID, "name": registry_module.OWNER_NAME,
                "entry": prior})
        self.assertEqual(saved["entry"]["service"], "webrtc-go2rtc")
        self.assertEqual(registry.records[0], unrelated)
        self.assertEqual(registry.records[1]["stream_url"],
                         "/go2rtc/api/webrtc?src=k2plus")
        self.assertEqual(sum(call[0] == "DELETE" for call in registry.calls), 1)
        self.assertEqual(sum(call[0] == "POST" for call in registry.calls), 1)

    def test_migrates_exact_registered_missing_api_path(self):
        prior = registry_module.camera_entry_variants(
            OWNER_ID, "192.0.2.10")[-1]
        actual = dict(prior, source="database")
        unrelated = {"name": "owner camera", "source": "database"}
        registry = FixtureRegistry(records=(unrelated, actual))
        saved = registry.ensure_present(
            OWNER_ID, "192.0.2.10", expected_prior={
                "owner_id": OWNER_ID, "name": registry_module.OWNER_NAME,
                "entry": prior})
        self.assertEqual(saved["entry"]["stream_url"],
                         "/go2rtc/api/webrtc?src=k2plus")
        self.assertEqual(registry.records[0], unrelated)
        self.assertEqual(registry.records[1]["stream_url"],
                         "/go2rtc/api/webrtc?src=k2plus")
        self.assertEqual(sum(call[0] == "DELETE" for call in registry.calls), 1)
        self.assertEqual(sum(call[0] == "POST" for call in registry.calls), 1)

    def test_removes_only_registered_legacy_mainsail_port_row(self):
        prior = registry_module.camera_entry_variants(
            OWNER_ID, "192.0.2.10")[2]
        actual = registry_module.camera_entry_variants(
            OWNER_ID, "192.0.2.10")[4]
        unrelated = {"name": "owner camera", "source": "database"}
        registry = FixtureRegistry(records=(unrelated, dict(actual, source="database")))
        saved = {"owner_id": OWNER_ID, "name": registry_module.OWNER_NAME,
                 "entry": prior}
        self.assertTrue(registry.remove_owned(OWNER_ID, saved))
        self.assertEqual(registry.records, [unrelated])
        self.assertEqual(sum(call[0] == "DELETE" for call in registry.calls), 1)

    def test_does_not_remove_unregistered_alternate_port_row(self):
        prior = registry_module.camera_entry_variants(
            OWNER_ID, "192.0.2.10")[2]
        changed = dict(prior,
                       stream_url="http://192.0.2.10:4408/",
                       snapshot_url="http://192.0.2.10:4408/snapshot.jpg")
        registry = FixtureRegistry(records=(dict(changed, source="database"),))
        saved = {"owner_id": OWNER_ID, "name": registry_module.OWNER_NAME,
                 "entry": prior}
        with self.assertRaises(registry_module.WebcamRegistryError):
            registry.remove_owned(OWNER_ID, saved)
        self.assertEqual(registry.records[0]["stream_url"], changed["stream_url"])
        self.assertFalse(any(call[0] == "DELETE" for call in registry.calls))

    def test_remove_deletes_only_exact_owned_name_and_row(self):
        untouched = {"name": "other", "source": "database"}
        registry = FixtureRegistry(records=(untouched,))
        saved = registry.ensure_present(OWNER_ID, "192.0.2.10")
        self.assertTrue(registry.remove_owned(OWNER_ID, saved))
        self.assertEqual(registry.records, [untouched])
        deletes = [call for call in registry.calls if call[0] == "DELETE"]
        self.assertEqual(len(deletes), 1)
        self.assertIn("name=Stock+First+Camera", deletes[0][1])

    def test_modified_owned_row_is_preserved(self):
        registry = FixtureRegistry()
        saved = registry.ensure_present(OWNER_ID, "192.0.2.10")
        registry.records[0]["stream_url"] = "http://user-changed.invalid/"
        before = list(registry.records)
        with self.assertRaises(registry_module.WebcamRegistryError):
            registry.remove_owned(OWNER_ID, saved)
        self.assertEqual(registry.records, before)
        self.assertFalse(any(call[0] == "DELETE" for call in registry.calls))

    def test_extra_native_row_field_is_preserved(self):
        registry = FixtureRegistry()
        saved = registry.ensure_present(OWNER_ID, "192.0.2.10")
        registry.records[0]["unrecognized_field"] = "preserve-me"
        before = [dict(item) for item in registry.records]
        with self.assertRaises(registry_module.WebcamRegistryError):
            registry.remove_owned(OWNER_ID, saved)
        self.assertEqual(registry.records, before)
        self.assertFalse(any(call[0] == "DELETE" for call in registry.calls))

    def test_tampered_saved_entry_is_rejected(self):
        registry = FixtureRegistry()
        saved = registry.ensure_present(OWNER_ID, "192.0.2.10")
        saved["entry"]["stream_url"] = "http://changed.invalid/"
        before = [dict(item) for item in registry.records]
        with self.assertRaises(registry_module.WebcamRegistryError):
            registry.remove_owned(OWNER_ID, saved)
        self.assertEqual(registry.records, before)
        self.assertFalse(any(call[0] == "DELETE" for call in registry.calls))

    def test_remove_refuses_identity_mismatch(self):
        registry = FixtureRegistry()
        saved = registry.ensure_present(OWNER_ID, "192.0.2.10")
        with self.assertRaises(registry_module.WebcamRegistryError):
            registry.remove_owned("f24b0385-72b6-4571-83f4-4aeb35b93c4c", saved)
        self.assertEqual(len(registry.records), 1)

    def test_remove_by_owner_recovers_native_row_after_lost_registry_publish(self):
        registry = FixtureRegistry()
        registry.ensure_present(OWNER_ID, "192.0.2.10")
        self.assertTrue(registry.remove_by_owner(OWNER_ID, "192.0.2.10"))
        self.assertEqual(registry.records, [])
        self.assertTrue(registry.remove_by_owner(OWNER_ID, "192.0.2.10"))

    def test_legacy_journal_removes_only_the_exact_old_fixed_name_entry(self):
        registry = FixtureRegistry()
        expected = registry_module.camera_entry(OWNER_ID, "192.0.2.10")
        registry.records.append(dict(expected, source="database"))
        self.assertTrue(registry.remove_legacy_pending(OWNER_ID, "192.0.2.10"))
        self.assertEqual(registry.records, [])

    def test_legacy_journal_preserves_changed_entry(self):
        registry = FixtureRegistry(records=({
            "name": registry_module.OWNER_NAME, "source": "database",
            "stream_url": "http://different.invalid:4410/"},))
        with self.assertRaises(registry_module.WebcamRegistryError):
            registry.remove_legacy_pending(OWNER_ID, "192.0.2.10")
        self.assertEqual(len(registry.records), 1)


if __name__ == "__main__":
    unittest.main()
