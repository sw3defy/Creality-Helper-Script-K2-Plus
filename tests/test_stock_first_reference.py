import importlib.util
import pathlib
import tempfile
import unittest

ROOT = pathlib.Path(__file__).parent.parent
SPEC = importlib.util.spec_from_file_location(
    "stock_first_reference", ROOT / "scripts/stock-first-reference.py")
reference = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(reference)


class ReferenceLibraryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.temp.name)
        self.rom = self.root / "rom"
        self.active = self.root / "active"
        self.library = self.root / "udisk" / "stock-reference"
        (self.rom / "etc").mkdir(parents=True)
        (self.rom / "usr/share/klipper").mkdir(parents=True)
        (self.active / "etc").mkdir(parents=True)
        (self.active / "usr/share/moonraker").mkdir(parents=True)
        (self.rom / "etc/os-release").write_text("ID=creality\n")
        (self.rom / "usr/share/klipper/native.py").write_text("native\n")
        (self.rom / "usr/share/klipper/macros.cfg").write_text(
            "[gcode_macro _NATIVE_INTERNAL]\n\ngcode:\n  RESPOND MSG=native\n")
        (self.active / "etc/rc.local").write_text("#!/bin/sh\n")
        (self.active / "usr/share/moonraker/native.conf").write_text("native\n")
        (self.active / "usr/share/klipper").mkdir(parents=True)
        (self.active / "usr/share/klipper/macros.cfg").write_text(
            "[gcode_macro _NATIVE_INTERNAL]\n\ngcode:\n  RESPOND MSG=native\n")
        self.identity = {"architecture": "armv7l", "firmware_build": "verified-fixture"}

    def tearDown(self):
        self.temp.cleanup()

    def capture(self, **kwargs):
        return reference.capture_reference(
            str(self.library), str(self.rom), str(self.active),
            ("etc", "usr/share/klipper"), ("etc", "usr/share"),
            self.identity, **kwargs)

    def test_create_verify_and_reuse_immutable_reference(self):
        first = self.capture()
        self.assertTrue(first["created"])
        (self.rom / "etc/os-release").write_text("changed\n")
        again = self.capture()
        self.assertFalse(again["created"])
        self.assertEqual(first["manifest"]["manifest_sha256"],
                         again["manifest"]["manifest_sha256"])
        self.assertEqual("ID=creality\n", (pathlib.Path(first["path"]) /
                                           "original-rom/etc/os-release").read_text())

    def test_preexisting_active_modification_is_separate_from_rom(self):
        (self.rom / "etc/rc.local").write_text("# vendor baseline\n")
        active_file = self.active / "etc/rc.local"
        active_file.write_text("# pre-existing owner change\n")
        result = self.capture()
        reference_root = pathlib.Path(result["path"])
        self.assertEqual("ID=creality\n", (reference_root /
                         "original-rom/etc/os-release").read_text())
        self.assertEqual("# pre-existing owner change\n", (reference_root /
                         "working-snapshot/etc/rc.local").read_text())
        self.assertIn({"difference": "content_changed", "path": "etc/rc.local"},
                      result["manifest"]["rom_working_differences"])

    def test_native_macro_source_is_retained_in_both_independent_trees(self):
        result = self.capture()
        reference_root = pathlib.Path(result["path"])
        expected = "[gcode_macro _NATIVE_INTERNAL]\n\ngcode:\n  RESPOND MSG=native\n"
        self.assertEqual(expected, (reference_root /
                         "original-rom/usr/share/klipper/macros.cfg").read_text())
        self.assertEqual(expected, (reference_root /
                         "working-snapshot/usr/share/klipper/macros.cfg").read_text())

    def test_symlinks_and_permission_metadata_are_preserved_and_verified(self):
        link = self.rom / "etc/os-release-link"
        link.symlink_to("os-release")
        result = self.capture()
        reference_root = pathlib.Path(result["path"])
        copied_link = reference_root / "original-rom/etc/os-release-link"
        self.assertTrue(copied_link.is_symlink())
        self.assertEqual("os-release", copied_link.readlink().as_posix())
        copied_file = reference_root / "original-rom/etc/os-release"
        copied_file.chmod(0o600)
        with self.assertRaisesRegex(reference.ReferenceError, "permissions"):
            reference.validate_reference(result["path"])

    def test_interrupted_publication_reuses_valid_published_reference(self):
        result = self.capture()
        key = result["manifest"]["firmware_identity_sha256"]
        journal = {"identity_sha256": key, "schema": reference.SCHEMA,
                   "stage": ".reference-stage-0123456789abcdef0123456789abcdef",
                   "state": "copying"}
        journal["sha256"] = reference._digest(reference._canonical(journal))
        (self.library / (".capture-" + key + ".json")).write_bytes(
            reference._canonical(journal) + b"\n")
        reused = self.capture()
        self.assertFalse(reused["created"])
        self.assertFalse((self.library / (".capture-" + key + ".json")).exists())
        self.assertEqual(result["manifest"]["manifest_sha256"],
                         reused["manifest"]["manifest_sha256"])

    def test_interrupted_journal_write_removes_only_reserved_temporary_path(self):
        self.library.mkdir(parents=True, mode=0o700)
        key = reference.identity_key(self.identity)
        temporary = self.library / (".capture-" + key + ".json.tmp")
        temporary.write_bytes(b"partial journal")
        result = self.capture()
        self.assertTrue(result["created"])
        self.assertFalse(temporary.exists())

    def test_firmware_identity_change_creates_separate_reference(self):
        first = self.capture()
        self.identity["firmware_build"] = "different-build"
        second = self.capture()
        self.assertNotEqual(first["path"], second["path"])
        self.assertEqual(4, len(list(self.library.iterdir())))

    def test_insufficient_storage_does_not_publish(self):
        with self.assertRaisesRegex(reference.ReferenceError, "Insufficient space"):
            self.capture(free_bytes=0)
        self.assertEqual({".capture.lock"}, {path.name for path in self.library.iterdir()})

    def test_invalid_paths_and_virtual_filesystems_fail_closed(self):
        for path in ("../etc", "/etc", "proc", "dev/null", "run/file"):
            with self.subTest(path=path), self.assertRaises(reference.ReferenceError):
                reference._safe_relative(path)

    def test_unverified_database_copy_method_blocks_capture(self):
        (self.active / "etc/native.sqlite3").write_bytes(b"database")
        with self.assertRaisesRegex(reference.ReferenceError, "consistent backup"):
            self.capture()
        self.assertEqual({".capture.lock"}, {path.name for path in self.library.iterdir()})

    def test_native_database_uses_verified_backup_callback_not_live_file_copy(self):
        database = self.active / "mnt/UDISK/printer_data/database"
        database.mkdir(parents=True)
        (database / "data.mdb").write_bytes(b"live database bytes")

        def consistent_backup(source, _logical, destination):
            pathlib.Path(destination).write_bytes(
                b"consistent snapshot:" + (pathlib.Path(source) / "data.mdb").read_bytes())
            return destination

        result = reference.capture_reference(
            str(self.library), str(self.rom), str(self.active),
            ("etc", "usr/share/klipper"),
            ("etc", "usr/share/moonraker", "mnt/UDISK/printer_data/config"),
            self.identity, database_paths=("mnt/UDISK/printer_data/database",),
            database_backup=consistent_backup)
        snapshot = pathlib.Path(result["path"]) / "working-snapshot"
        self.assertFalse((snapshot / "mnt/UDISK/printer_data/database/data.mdb").exists())
        self.assertTrue((snapshot / "mnt/UDISK/printer_data/database.lmdb.tar").is_file())
        self.assertEqual(0o600, (snapshot / "mnt/UDISK/printer_data/database.lmdb.tar").stat().st_mode & 0o777)

    def test_corruption_and_overwrite_are_rejected(self):
        result = self.capture()
        target = pathlib.Path(result["path"]) / "original-rom/etc/os-release"
        target.write_text("tampered\n")
        with self.assertRaisesRegex(reference.ReferenceError, "copy verification"):
            self.capture()

    def test_external_export_is_verified_and_never_overwritten(self):
        result = self.capture()
        export = self.root / "external-copy"
        copied = reference.export_reference(result["path"], str(export))
        self.assertEqual(result["manifest"]["manifest_sha256"],
                         copied["manifest_sha256"])
        with self.assertRaisesRegex(reference.ReferenceError, "already exists"):
            reference.export_reference(result["path"], str(export))

    def test_chronological_history_chain_detects_tampering(self):
        result = self.capture()
        reference.append_history(str(self.library), "integrity_verification",
                                result["manifest"]["firmware_identity_sha256"],
                                {"result": "verified"})
        history = self.library / "history.jsonl"
        records = [line for line in history.read_text().splitlines() if line]
        self.assertEqual(3, len(records))
        records[-1] = records[-1].replace("verified", "failed")
        history.write_text("\n".join(records) + "\n")
        with self.assertRaisesRegex(reference.ReferenceError, "history chain"):
            reference.append_history(str(self.library), "recovery",
                                     result["manifest"]["firmware_identity_sha256"])

    def test_interrupted_copy_is_recovered_from_exact_transaction_journal(self):
        self.library.mkdir(parents=True, mode=0o700)
        key = reference.identity_key(self.identity)
        stage_name = ".reference-stage-0123456789abcdef0123456789abcdef"
        stage = self.library / stage_name
        stage.mkdir(mode=0o700)
        (stage / "partial").write_bytes(b"incomplete")
        journal = {"identity_sha256": key, "schema": reference.SCHEMA,
                   "stage": stage_name, "state": "copying"}
        journal["sha256"] = reference._digest(reference._canonical(journal))
        (self.library / (".capture-" + key + ".json")).write_bytes(
            reference._canonical(journal) + b"\n")
        result = self.capture()
        self.assertTrue(result["created"])
        self.assertFalse(stage.exists())
        self.assertFalse((self.library / (".capture-" + key + ".json")).exists())


if __name__ == "__main__":
    unittest.main()
