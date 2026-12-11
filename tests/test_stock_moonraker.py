import importlib.util
import hashlib
import json
import os
import pathlib
import shutil
import tempfile
import tarfile
import types
import unittest
from unittest import mock


ROOT = pathlib.Path(__file__).parent.parent
SPEC = importlib.util.spec_from_file_location(
    "stock_moonraker", ROOT / "scripts/stock-moonraker.py")
moonraker = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(moonraker)


class StockMoonrakerAssessmentTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.temp.name)
        self.rom = self.root / "rom" / "usr" / "share" / "moonraker"
        self.active = self.root / "active" / "usr" / "share" / "moonraker"
        self.rom.mkdir(parents=True)
        self.active.mkdir(parents=True)
        (self.rom / "moonraker.py").write_bytes(b"native entrypoint\n")
        (self.rom / "moonraker.conf").write_bytes(b"native config\n")
        (self.rom / "components").mkdir()
        (self.rom / "components" / "core.py").write_bytes(b"native component\n")
        shutil.copytree(self.rom, self.active, dirs_exist_ok=True)
        self.healthy = {
            "moonraker_version": "?", "api_version_string": "1.0.5",
            "klippy_connected": True, "klippy_state": "ready",
            "failed_components": [],
            "components": sorted(moonraker.REQUIRED_COMPONENTS),
        }

    def tearDown(self):
        self.temp.cleanup()

    def assess(self, **overrides):
        options = {
            "reference_root": str(self.rom), "active_root": str(self.active),
            "reference_verified": True, "service_matches": True,
            "config_matches": True, "process_count": 1,
            "native_process": True, "api_info": self.healthy,
        }
        options.update(overrides)
        return moonraker.assess(**options)

    def test_lightweight_native_runtime_probe_checks_live_api_without_tree_audit(self):
        calls = []

        def reader():
            calls.append("api")
            return self.healthy

        self.assertTrue(moonraker.probe_native_runtime(
            timeout=1.0, api_info_reader=reader))
        self.assertEqual(calls, ["api"])

    def test_lightweight_native_runtime_probe_rejects_unready_or_failed_api(self):
        for update in (
                {"klippy_connected": False},
                {"klippy_state": "shutdown"},
                {"failed_components": ["authorization"]},
                {"components": []},
                {"components": None}):
            with self.subTest(update=update):
                info = dict(self.healthy)
                info.update(update)
                self.assertFalse(moonraker.probe_native_runtime(
                    api_info_reader=lambda: info))

    def test_lightweight_native_runtime_probe_rejects_unbounded_timeouts(self):
        for timeout in (True, 0, -1, 1.01, "1"):
            with self.subTest(timeout=timeout):
                self.assertFalse(moonraker.probe_native_runtime(
                    timeout=timeout, api_info_reader=lambda: self.healthy))

    def test_exact_native_source_and_runtime_is_original_stock(self):
        result = self.assess()
        self.assertEqual(result["classification"], moonraker.STOCK)
        self.assertEqual(result["moonraker_version"], "UNKNOWN")
        self.assertEqual(result["api_version"], "1.0.5")

    def test_additional_unknown_file_is_reported_but_never_removed(self):
        extra = self.active / "preserve-me.bak"
        extra.write_bytes(b"unowned user file")
        result = self.assess()
        self.assertEqual(result["classification"], moonraker.STOCK)
        self.assertEqual(result["extra_paths"], ["preserve-me.bak"])
        self.assertEqual(extra.read_bytes(), b"unowned user file")

    def test_missing_native_source_entry_is_damaged(self):
        (self.active / "moonraker.py").unlink()
        self.assertEqual(self.assess()["classification"], moonraker.DAMAGED)

    def test_changed_native_source_is_modified(self):
        (self.active / "components" / "core.py").write_bytes(b"changed\n")
        self.assertEqual(self.assess()["classification"], moonraker.MODIFIED)

    def test_service_or_user_configuration_change_is_modified(self):
        for field in ("service_matches", "config_matches"):
            with self.subTest(field=field):
                self.assertEqual(self.assess(**{field: False})["classification"],
                                 moonraker.MODIFIED)

    def test_known_third_party_requires_separate_verified_identity(self):
        (self.active / "moonraker.py").write_bytes(b"upstream candidate\n")
        self.assertEqual(self.assess()["classification"], moonraker.MODIFIED)
        self.assertEqual(self.assess(third_party_verified=True)["classification"],
                         moonraker.THIRD_PARTY)

    def test_exact_pinned_upstream_manifest_identifies_third_party(self):
        manifest_path = self.root / "upstream.json"
        original = json.loads((ROOT / "moonraker-candidate" /
                               "moonraker-v0.11.0-source-manifest.json").read_text())
        shutil.rmtree(self.active)
        self.active.mkdir(parents=True)
        files = {}
        for relative in original["files"]:
            source = self.root / "upstream" / relative
            source.parent.mkdir(parents=True, exist_ok=True)
            source.write_bytes(("source " + relative).encode())
            destination = self.active / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, destination)
            files[relative] = hashlib.sha256(source.read_bytes()).hexdigest()
        test_manifest = dict(original, files=files)
        manifest_path.write_text(json.dumps(test_manifest, sort_keys=True, indent=2) + "\n")
        with mock.patch.object(moonraker, "UPSTREAM_MANIFEST_SHA256",
                               hashlib.sha256(manifest_path.read_bytes()).hexdigest()):
            self.assertTrue(moonraker._matches_verified_upstream(
                str(self.active), str(manifest_path)))

    def test_upstream_fingerprint_rejects_unlisted_active_files(self):
        manifest_path = self.root / "upstream.json"
        original = json.loads((ROOT / "moonraker-candidate" /
                               "moonraker-v0.11.0-source-manifest.json").read_text())
        for relative in original["files"]:
            target = self.active / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(b"not an official source file")
        manifest_path.write_text(json.dumps(original, sort_keys=True, indent=2) + "\n")
        with mock.patch.object(moonraker, "UPSTREAM_MANIFEST_SHA256",
                               hashlib.sha256(manifest_path.read_bytes()).hexdigest()):
            self.assertFalse(moonraker._matches_verified_upstream(
                str(self.active), str(manifest_path)))

    def test_committed_fingerprint_matches_the_pinned_official_archive(self):
        archive = ROOT / "moonraker-candidate" / "moonraker-v0.11.0-upstream.tar.gz"
        sidecar = archive.with_suffix(archive.suffix + ".sha256")
        expected_archive = sidecar.read_text().split()[0]
        self.assertEqual(hashlib.sha256(archive.read_bytes()).hexdigest(),
                         expected_archive)
        manifest_path = ROOT / "moonraker-candidate" / "moonraker-v0.11.0-source-manifest.json"
        self.assertEqual(hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
                         moonraker.UPSTREAM_MANIFEST_SHA256)
        self.assertIsNotNone(moonraker._verified_upstream_manifest(str(manifest_path)))
        with tarfile.open(archive, "r:gz") as source:
            for name in moonraker._verified_upstream_manifest(
                    str(manifest_path))["files"]:
                member = source.getmember(name)
                self.assertEqual(hashlib.sha256(source.extractfile(member).read()).hexdigest(),
                                 moonraker._verified_upstream_manifest(
                                     str(manifest_path))["files"][name])

    def test_absent_installation_is_missing(self):
        shutil.rmtree(self.active)
        self.assertEqual(self.assess(active_root=str(self.active))["classification"],
                         moonraker.MISSING)

    def test_unverified_reference_or_incomplete_live_facts_fail_closed(self):
        self.assertEqual(self.assess(reference_verified=False)["classification"],
                         moonraker.UNKNOWN)
        self.assertEqual(self.assess(process_count=None)["classification"],
                         moonraker.UNKNOWN)
        self.assertEqual(self.assess(api_info=None)["classification"],
                         moonraker.UNKNOWN)

    def test_original_runtime_health_failure_is_damaged(self):
        unhealthy = dict(self.healthy, klippy_connected=False)
        self.assertEqual(self.assess(api_info=unhealthy)["classification"],
                         moonraker.DAMAGED)
        no_process = self.assess(process_count=0)
        self.assertEqual(no_process["classification"], moonraker.DAMAGED)

    def test_inventory_does_not_follow_symlink_directories(self):
        external = self.root / "external"
        external.mkdir()
        (external / "secret").write_bytes(b"outside")
        os.symlink(external, self.rom / "linked")
        entries = moonraker.inventory(str(self.rom))
        self.assertIn("linked", entries)
        self.assertNotIn("linked/secret", entries)

    def test_inventory_read_error_fails_unknown_instead_of_claiming_damage(self):
        with mock.patch.object(moonraker.os, "walk",
                               side_effect=PermissionError("fixture denied")):
            result = self.assess()
        self.assertEqual(result["classification"], moonraker.UNKNOWN)

    def test_installed_inspection_uses_verified_reference_and_writes_nothing(self):
        app_root = self.root / "app" / "stock-first-helper"
        reference_library = app_root.parent / "stock-reference"
        identity = "a" * 64
        original_rom = reference_library / identity / "original-rom"
        reference_source = original_rom / "usr" / "share" / "moonraker"
        reference_source.parent.mkdir(parents=True)
        shutil.copytree(self.rom, reference_source)
        (original_rom / "etc" / "init.d").mkdir(parents=True)
        (original_rom / "etc" / "init.d" / "moonraker").write_bytes(b"init")
        (app_root / "scripts").mkdir(parents=True)
        (app_root / "scripts" / "stock-first-reference.py").write_bytes(b"fixture")
        system_root = self.root / "system"
        active = system_root / "usr" / "share" / "moonraker"
        active.parent.mkdir(parents=True)
        shutil.copytree(self.rom, active)
        (system_root / "etc" / "init.d").mkdir(parents=True)
        (system_root / "etc" / "init.d" / "moonraker").write_bytes(b"init")
        approved = types.SimpleNamespace(
            validate_history=lambda _library: [
                {"firmware_identity_sha256": identity}],
            validate_reference=lambda _path: {"manifest_sha256": "0" * 64},
        )
        before = {p.relative_to(self.root).as_posix(): p.read_bytes()
                  for p in self.root.rglob("*") if p.is_file()}
        with mock.patch.object(moonraker, "_load_reference_module",
                               return_value=approved), \
             mock.patch.object(moonraker, "_native_process_facts",
                               return_value=(1, True)):
            result = moonraker.inspect_installed(
                str(app_root), system_root=str(system_root),
                proc_root=str(self.root / "proc"), api_info_reader=lambda: self.healthy)
        after = {p.relative_to(self.root).as_posix(): p.read_bytes()
                 for p in self.root.rglob("*") if p.is_file()}
        self.assertEqual(result["classification"], moonraker.STOCK)
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
