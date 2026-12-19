import importlib.util
import os
import pathlib
import socket
import sys
import tarfile
import tempfile
import threading
import unittest
from unittest import mock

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
        progress = []
        first = self.capture(progress=progress.append)
        self.assertTrue(first["created"])
        self.assertEqual([
            "Scanning native files and checking space for the stock reference...",
            "Checking source file contents before copying...",
            "Copying the original ROM snapshot...",
            "Copying selected active native files...",
            "Verifying copied files and rescanning the native sources...",
            "Preparing and verifying the final stock reference...",
        ], progress)
        (self.rom / "etc/os-release").write_text("changed\n")
        progress.clear()
        again = self.capture(progress=progress.append)
        self.assertEqual([], progress)
        self.assertFalse(again["created"])
        self.assertEqual(first["manifest"]["manifest_sha256"],
                         again["manifest"]["manifest_sha256"])
        self.assertEqual("ID=creality\n", (pathlib.Path(first["path"]) /
                                           "original-rom/etc/os-release").read_text())

    def test_manifest_identity_check_is_fast_and_not_a_content_audit(self):
        result = self.capture()
        manifest_only = reference.validate_reference_manifest(result["path"])
        self.assertEqual(manifest_only["manifest_sha256"],
                         result["manifest"]["manifest_sha256"])
        captured = pathlib.Path(result["path"]) / "original-rom/etc/os-release"
        captured.write_text("tampered\n")
        # Routine identity binding deliberately does not claim a full tree audit;
        # explicit integrity validation still detects content changes.
        self.assertEqual(reference.validate_reference_manifest(result["path"])
                         ["manifest_sha256"], result["manifest"]["manifest_sha256"])
        with self.assertRaisesRegex(reference.ReferenceError, "failed source-copy"):
            reference.validate_reference(result["path"])

    def test_manifest_cache_revalidates_live_bytes_and_metadata(self):
        result = self.capture()
        root = pathlib.Path(result["path"])
        manifest = root / "manifest.json"
        cache = {}
        with mock.patch.object(reference, "_canonical", wraps=reference._canonical) as canonical:
            first = reference.validate_reference_manifest(str(root), cache=cache)
            self.assertIs(reference.validate_reference_manifest(str(root), cache=cache), first)
            self.assertEqual(canonical.call_count, 1)
            with manifest.open("ab") as stream:
                stream.write(b"\n")
            self.assertEqual(reference.validate_reference_manifest(str(root), cache=cache), first)
            self.assertEqual(canonical.call_count, 2)
        manifest.chmod(0o644)
        with self.assertRaisesRegex(reference.ReferenceError, "metadata is invalid"):
            reference.validate_reference_manifest(str(root), cache=cache)

    def test_transaction_manifest_reuse_requires_unchanged_mount_and_file(self):
        root = pathlib.Path(self.capture()["path"])
        cache = {}
        first = reference.validate_reference_manifest(str(root), cache, "mount-a")
        with mock.patch.object(reference.os, "fdopen", side_effect=AssertionError("unexpected read")):
            self.assertIs(reference.validate_reference_manifest(str(root), cache, "mount-a"), first)
        with mock.patch.object(reference.os, "fdopen", wraps=reference.os.fdopen) as opened:
            reference.validate_reference_manifest(str(root), cache, "mount-b")
            self.assertEqual(opened.call_count, 1)
        manifest = root / "manifest.json"
        manifest.write_bytes(b"{}")
        with self.assertRaises(reference.ReferenceError):
            reference.validate_reference_manifest(str(root), cache, "mount-b")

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

    def test_selected_hard_links_remain_linked_and_are_manifested(self):
        os_link = self.rom / "etc/os-release-alias"
        os.link(self.rom / "etc/os-release", os_link)
        result = self.capture()
        root = pathlib.Path(result["path"]) / "original-rom"
        original = root / "etc/os-release"
        alias = root / "etc/os-release-alias"
        self.assertEqual(original.stat().st_ino, alias.stat().st_ino)
        record = next(item for item in result["manifest"]["rom_entries"]
                      if item["path"] == "etc/os-release-alias")
        self.assertEqual("hardlink", record["kind"])
        self.assertEqual("etc/os-release", record["target"])

    def test_directory_membership_change_during_capture_is_rejected(self):
        original = reference._copy_tree
        calls = 0

        def mutate_after_copy(*args, **kwargs):
            nonlocal calls
            result = original(*args, **kwargs)
            calls += 1
            if calls == 1:
                (self.rom / "etc/late-file").write_text("changed during capture\n")
            return result

        with mock.patch.object(reference, "_copy_tree", side_effect=mutate_after_copy):
            with self.assertRaisesRegex(reference.ReferenceError, "changed during reference capture"):
                self.capture()
        self.assertFalse(any(path.name.startswith(".reference-stage-")
                             for path in self.library.iterdir()))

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

    def test_rom_capture_excludes_only_the_udisks_mountpoint_and_records_it(self):
        (self.rom / "mnt/UDISK").mkdir(parents=True)
        (self.rom / "mnt/UDISK/lower-layer-marker").write_text("exclude\n")
        (self.rom / "mnt/vendor-readme").write_text("retain\n")
        result = reference.capture_reference(
            str(self.library), str(self.rom), str(self.active),
            ("etc", "mnt", "usr/share/klipper"), ("etc", "usr/share"),
            self.identity, rom_exclusions=("mnt/UDISK",))
        snapshot = pathlib.Path(result["path"]) / "original-rom"
        self.assertEqual("retain\n", (snapshot / "mnt/vendor-readme").read_text())
        self.assertFalse((snapshot / "mnt/UDISK").exists())
        self.assertEqual(["mnt/UDISK"],
                         result["manifest"]["capture_scope"]["rom_exclusions"])
        self.assertFalse(any(entry["path"].startswith("mnt/UDISK/")
                             for entry in result["manifest"]["rom_entries"]))

    def test_rom_exclusion_cannot_be_broadened(self):
        for excluded in (("mnt",), ("mnt/UDISK/other",), ("etc",)):
            with self.subTest(excluded=excluded), self.assertRaisesRegex(
                    reference.ReferenceError, "allowlist"):
                reference._walk(str(self.rom), ("etc",), excluded)

    def test_unexpected_nested_mount_boundary_fails_closed(self):
        nested_file = str(self.rom / "usr/share/klipper/native.py")
        def fake_mount_id(path, _entries=None):
            return "nested-mount" if os.fspath(path) == nested_file else "source-mount"

        with mock.patch.object(reference, "_mount_id", side_effect=fake_mount_id):
            with self.assertRaisesRegex(reference.ReferenceError, "mount boundary"):
                reference._walk(str(self.rom), ("usr/share/klipper",))

    def test_overlay_lower_file_device_difference_is_not_a_mount_boundary(self):
        nested_file = str(self.rom / "usr/share/klipper/native.py")
        original_lstat = os.lstat

        def fake_lstat(path, *args, **kwargs):
            info = original_lstat(path, *args, **kwargs)
            if os.fspath(path) == nested_file:
                values = list(info)
                values[2] += 1
                return os.stat_result(values)
            return info

        with mock.patch.object(reference, "_mount_id", return_value="source-mount"):
            with mock.patch.object(reference.os, "lstat", side_effect=fake_lstat):
                _root, entries = reference._walk(
                    str(self.rom), ("usr/share/klipper",))
        self.assertIn("usr/share/klipper/native.py", entries)

    def test_capture_excludes_and_records_stable_runtime_sockets(self):
        socket_path = self.active / "etc/native-control.sock"
        listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            listener.bind(str(socket_path))
            result = self.capture()
        finally:
            listener.close()
        snapshot = pathlib.Path(result["path"]) / "working-snapshot"
        self.assertFalse((snapshot / "etc/native-control.sock").exists())
        self.assertEqual(["etc/native-control.sock"], result["manifest"][
            "capture_scope"]["working_runtime_socket_exclusions"])

    def test_source_state_ignores_metadata_only_for_socket_parent_directory(self):
        socket_dir = self.active / "etc/runtime-sockets"
        socket_dir.mkdir()
        config = self.active / "etc/native.conf"
        config.write_text("stable\n")
        socket_path = socket_dir / "native.sock"
        listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            listener.bind(str(socket_path))
            entries = {"etc": str(self.active / "etc"),
                       "etc/runtime-sockets": str(socket_dir),
                       "etc/native.conf": str(config)}
            before = reference._source_state(
                str(self.active), entries,
                reference._socket_parent_directories(("etc/runtime-sockets/native.sock",)))
            old = os.stat(socket_dir)
            os.utime(socket_dir, ns=(old.st_atime_ns, old.st_mtime_ns + 2_000_000_000))
            after = reference._source_state(
                str(self.active), entries,
                reference._socket_parent_directories(("etc/runtime-sockets/native.sock",)))
            self.assertEqual(before, after)
            config.write_text("changed\n")
            changed = reference._source_state(
                str(self.active), entries,
                reference._socket_parent_directories(("etc/runtime-sockets/native.sock",)))
            self.assertNotEqual(after, changed)
        finally:
            listener.close()

    def test_only_known_volatile_files_may_change_during_working_snapshot(self):
        path = "mnt/UDISK/creality/userdata/box/material_box_info.json"
        before = {path: ("file", 0, 0, 0o600, 20, 1, "before")}
        after = {path: ("file", 0, 0, 0o600, 24, 2, "after")}
        self.assertEqual([path], reference._validated_working_volatile_changes(
            before, after))

        changed_mode = {path: ("file", 0, 0, 0o644, 24, 2, "after")}
        with self.assertRaisesRegex(reference.ReferenceError, "source paths changed"):
            reference._validated_working_volatile_changes(before, changed_mode)

        unexpected = {"etc/native.conf": ("file", 0, 0, 0o600, 8, 2, "changed")}
        with self.assertRaisesRegex(reference.ReferenceError, "source paths changed"):
            reference._validated_working_volatile_changes(
                {"etc/native.conf": ("file", 0, 0, 0o600, 8, 1, "old")},
                unexpected)

        dated_pipe = "mnt/UDISK/creality/gui/config/pipe-20261202.json"
        self.assertEqual([dated_pipe], reference._validated_working_volatile_changes(
            {dated_pipe: ("file", 0, 0, 0o600, 8, 1, "old")},
            {dated_pipe: ("file", 0, 0, 0o600, 8, 2, "new")}))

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

    def test_lmdb_archive_discards_transient_lock_file(self):
        source = self.root / "database"
        source.mkdir()
        destination = self.root / "snapshot.tar"

        class FakeEnvironment:
            def copy(self, target, compact=False):
                pathlib.Path(target, "data.mdb").write_bytes(b"database bytes")
                pathlib.Path(target, "lock.mdb").write_bytes(b"transient lock")

            def close(self):
                pass

        fake_lmdb = type("FakeLMDB", (), {
            "open": staticmethod(lambda *_args, **_kwargs: FakeEnvironment())})
        with mock.patch.dict(sys.modules, {"lmdb": fake_lmdb}):
            reference._lmdb_consistent_archive(
                str(source), "mnt/UDISK/printer_data/database", str(destination))
        with tarfile.open(destination, "r") as archive:
            self.assertEqual(["data.mdb"], archive.getnames())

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

    def test_latest_history_append_verifies_once_under_lock(self):
        library = self.root / "library"
        library.mkdir(mode=0o700)
        identity = "a" * 64
        reference.append_history(str(library), "stock_capture", identity)
        with mock.patch.object(reference, "validate_history",
                               side_effect=AssertionError("duplicate chain scan")):
            record = reference.append_latest_history(str(library), "core_update")
        self.assertEqual(record["firmware_identity_sha256"], identity)
        self.assertEqual(len(reference.validate_history(str(library))), 2)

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

    def test_chained_history_serializes_concurrent_operation_events(self):
        result = self.capture()
        failures = []

        def append(index):
            try:
                reference.append_latest_history(
                    str(self.library), "operation_failure", {"attempt": index})
            except Exception as error:
                failures.append(error)

        workers = [threading.Thread(target=append, args=(index,))
                   for index in range(12)]
        for worker in workers:
            worker.start()
        for worker in workers:
            worker.join(timeout=3)
        self.assertFalse(any(worker.is_alive() for worker in workers))
        self.assertEqual([], failures)
        records = reference.validate_history(str(self.library))
        self.assertEqual(14, len(records))
        self.assertEqual(12, sum(item["event"] == "operation_failure"
                                 for item in records))

    def test_operation_history_keeps_failure_and_recovery_order(self):
        self.capture()
        events = (("recovery", {"state": "started"}),
                  ("operation_failure", {"operation": "revert-to-stock"}),
                  ("recovery", {"state": "started"}),
                  ("recovery", {"state": "verified"}))
        for event, details in events:
            reference.append_latest_history(str(self.library), event, details)
        records = reference.validate_history(str(self.library))
        self.assertEqual(["recovery", "operation_failure", "recovery", "recovery"],
                         [item["event"] for item in records[-4:]])
        self.assertEqual(["started", None, "started", "verified"],
                         [item["details"].get("state") for item in records[-4:]])

    def test_history_rejects_hard_linked_log_file(self):
        result = self.capture()
        history = self.library / "history.jsonl"
        external = self.root / "linked-history.jsonl"
        os.link(history, external)
        with self.assertRaisesRegex(reference.ReferenceError, "private regular file"):
            reference.append_history(
                str(self.library), "recovery",
                result["manifest"]["firmware_identity_sha256"], {})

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
