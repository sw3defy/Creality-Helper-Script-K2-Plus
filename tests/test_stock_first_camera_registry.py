import importlib.util
import pathlib
import unittest


ROOT = pathlib.Path(__file__).parent.parent
SPEC = importlib.util.spec_from_file_location(
    "stock_first_camera_registry", ROOT / "features/camera/webcam_registry.py")
registry_module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(registry_module)

OWNER_ID = "a7e690be-9c46-46d3-a909-9b41f7380e93"


class FixtureRegistry(registry_module.MoonrakerWebcamRegistry):
    def __init__(self, *, trusted=True, records=(), fail_after_post=False):
        super().__init__()
        self.trusted = trusted
        self.records = [dict(item) for item in records]
        self.fail_after_post = fail_after_post
        self.calls = []
        self.next_uid = "2e7d31ec-2ba4-46bb-9b8a-0f5318a6e9a1"

    def _request(self, method, path, body=None):
        self.calls.append((method, path, body))
        if path == "/access/user":
            return {"username": "_TRUSTED_USER_" if self.trusted else "fixture-user"}
        if path == "/server/webcams/list":
            return {"webcams": [dict(item) for item in self.records]}
        if path == "/server/webcams/item":
            uid = body.get("uid")
            if uid:
                matches = [item for item in self.records if item.get("uid") == uid]
                if len(matches) != 1:
                    raise AssertionError("fixture update UID is ambiguous")
                matches[0].update(body)
                record = dict(matches[0])
            else:
                record = dict(body)
                record.update({"uid": self.next_uid, "source": "database"})
                self.records.append(record)
            if self.fail_after_post:
                self.fail_after_post = False
                raise registry_module.WebcamRegistryError("fixture lost response")
            return {"webcam": record}
        if path.startswith("/server/webcams/item?"):
            uid = path.split("uid=", 1)[1]
            deleted = [item for item in self.records if item.get("uid") == uid]
            self.records = [item for item in self.records if item.get("uid") != uid]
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
            registry.preflight_install()
        self.assertEqual(registry.calls, [("GET", "/access/user", None)])

    def test_install_preflight_rejects_reserved_name_without_mutation(self):
        registry = FixtureRegistry(records=({"name": registry_module.OWNER_NAME},))
        with self.assertRaises(registry_module.WebcamRegistryError):
            registry.preflight_install()
        self.assertEqual(registry.calls, [
            ("GET", "/access/user", None),
            ("GET", "/server/webcams/list", None)])

    def test_creates_one_exact_entry_and_reuses_it(self):
        existing = {"name": "owner camera", "uid": "untouched"}
        registry = FixtureRegistry(records=(existing,))
        saved = registry.ensure_present(OWNER_ID, "printer.local")
        self.assertEqual(saved["uid"], registry.next_uid)
        self.assertEqual(saved["entry"]["service"], "iframe")
        self.assertEqual(saved["entry"]["snapshot_url"], "")
        self.assertEqual(registry.records[0], existing)
        self.assertEqual(sum(call[0] == "POST" for call in registry.calls), 1)
        self.assertEqual(registry.ensure_present(OWNER_ID, "printer.local"), saved)
        self.assertEqual(sum(call[0] == "POST" for call in registry.calls), 1)

    def test_new_entry_can_remain_disabled_until_service_health(self):
        registry = FixtureRegistry()
        saved = registry.ensure_present(OWNER_ID, "printer.local", enabled=False)
        self.assertFalse(saved["entry"]["enabled"])
        self.assertFalse(registry.records[0]["enabled"])
        self.assertFalse(registry.ensure_present(
            OWNER_ID, "printer.local", enabled=False)["entry"]["enabled"])
        enabled = registry.ensure_present(OWNER_ID, "printer.local", enabled=True)
        self.assertTrue(enabled["entry"]["enabled"])
        self.assertTrue(registry.records[0]["enabled"])

    def test_name_collision_is_preserved(self):
        registry = FixtureRegistry(records=({"name": "Stock First Camera",
                                             "uid": "user-owned"},))
        with self.assertRaises(registry_module.WebcamRegistryError):
            registry.ensure_present(OWNER_ID, "192.0.2.10")
        self.assertEqual(registry.records[0]["uid"], "user-owned")
        self.assertFalse(any(call[0] == "POST" for call in registry.calls))

    def test_reconciles_a_lost_post_response_by_unique_marker(self):
        registry = FixtureRegistry(fail_after_post=True)
        saved = registry.ensure_present(OWNER_ID, "192.0.2.10")
        self.assertEqual(saved["uid"], registry.next_uid)
        self.assertEqual(sum(call[0] == "POST" for call in registry.calls), 1)

    def test_remove_deletes_only_exact_owned_uid(self):
        untouched = {"name": "other", "uid": "other-uid", "source": "database"}
        registry = FixtureRegistry(records=(untouched,))
        saved = registry.ensure_present(OWNER_ID, "192.0.2.10")
        self.assertTrue(registry.remove_owned(OWNER_ID, saved))
        self.assertEqual(registry.records, [untouched])
        delete_calls = [call for call in registry.calls if call[0] == "DELETE"]
        self.assertEqual(len(delete_calls), 1)
        self.assertIn(saved["uid"], delete_calls[0][1])

    def test_modified_owned_row_is_preserved(self):
        registry = FixtureRegistry()
        saved = registry.ensure_present(OWNER_ID, "192.0.2.10")
        registry.records[0]["stream_url"] = "http://user-changed.invalid/"
        before = list(registry.records)
        with self.assertRaises(registry_module.WebcamRegistryError):
            registry.remove_owned(OWNER_ID, saved)
        self.assertEqual(registry.records, before)
        self.assertFalse(any(call[0] == "DELETE" for call in registry.calls))

    def test_extra_owned_row_field_is_preserved(self):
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

    def test_enabled_state_changes_only_the_owned_row(self):
        untouched = {"name": "unrelated", "uid": "user-uid", "source": "database"}
        registry = FixtureRegistry(records=(untouched,))
        saved = registry.ensure_present(OWNER_ID, "192.0.2.10")
        disabled = registry.set_enabled(OWNER_ID, saved, False)
        self.assertFalse(disabled["entry"]["enabled"])
        self.assertFalse(next(item for item in registry.records
                              if item.get("uid") == disabled["uid"])["enabled"])
        enabled = registry.ensure_present(OWNER_ID, "192.0.2.10")
        self.assertTrue(enabled["entry"]["enabled"])
        self.assertEqual(registry.records[0], untouched)

    def test_remove_by_owner_recovers_record_before_uid_publication(self):
        registry = FixtureRegistry()
        saved = registry.ensure_present(OWNER_ID, "192.0.2.10")
        self.assertTrue(registry.remove_by_owner(OWNER_ID, "192.0.2.10"))
        self.assertEqual(registry.records, [])
        self.assertTrue(registry.remove_by_owner(OWNER_ID, "192.0.2.10"))

    def test_remove_by_owner_preserves_changed_record(self):
        registry = FixtureRegistry()
        saved = registry.ensure_present(OWNER_ID, "192.0.2.10")
        registry.records[0]["stream_url"] = "http://user-changed.invalid/"
        with self.assertRaises(registry_module.WebcamRegistryError):
            registry.remove_by_owner(OWNER_ID, "192.0.2.10")
        self.assertEqual(len(registry.records), 1)


if __name__ == "__main__":
    unittest.main()
