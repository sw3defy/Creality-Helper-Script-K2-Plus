import hashlib
import contextlib
import importlib.util
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import unittest
import zipfile
from types import SimpleNamespace
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]


def load_module(relative, name):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


backup = load_module("scripts/stock-first-config-backup.py", "test_config_backup")
baseline = load_module("scripts/integrity/stock-baseline.py", "test_backup_baseline")
menu = load_module("scripts/stock-first-menu.py", "test_backup_menu")


@unittest.skipUnless(sys.platform.startswith("linux") and os.geteuid() == 0,
                     "Private backup ownership requires Linux root fixtures")
class ConfigBackupTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="config-backup-test-")
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.udisk = root / "udisk"
        self.source = root / "config"
        self.udisk.mkdir(mode=0o700)
        self.source.mkdir(mode=0o700)
        (self.source / "nested").mkdir()
        (self.source / "printer.cfg").write_bytes(b"native configuration\n")
        (self.source / "nested" / "secret.cfg").write_bytes(b"private value\n")

    def create(self, **kwargs):
        return Path(backup.create_backup(str(self.udisk), str(self.source),
                                         baseline._rename_noreplace, **kwargs))

    def test_verified_private_archive_preserves_source_and_prior_backups(self):
        original = (self.source / "printer.cfg").read_bytes()
        first = self.create()
        second = self.create()
        self.assertNotEqual(first, second)
        self.assertEqual(stat.S_IMODE(first.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(first.parent.stat().st_mode), 0o700)
        self.assertEqual((self.source / "printer.cfg").read_bytes(), original)
        with zipfile.ZipFile(first) as archive:
            manifest = json.loads(archive.read("manifest.json"))
            self.assertEqual(manifest["schema"], 1)
            self.assertEqual(archive.read("config/printer.cfg"), original)
            self.assertEqual(archive.read("config/nested/secret.cfg"), b"private value\n")
            self.assertEqual(manifest["entries"]["printer.cfg"]["sha256"],
                             hashlib.sha256(original).hexdigest())
        self.assertTrue(second.is_file())

    def test_links_and_special_files_fail_closed(self):
        target = self.source / "link"
        target.symlink_to(self.source / "printer.cfg")
        with self.assertRaises(RuntimeError):
            self.create()
        target.unlink()
        os.link(self.source / "printer.cfg", target)
        with self.assertRaises(RuntimeError):
            self.create()
        target.unlink()
        os.mkfifo(target)
        with self.assertRaises(RuntimeError):
            self.create()

    def test_source_change_aborts_without_publishing(self):
        def mutate(done, _total, _bytes, _size):
            if done == 1:
                (self.source / "new.cfg").write_bytes(b"changed")

        with self.assertRaises(RuntimeError):
            self.create(progress=mutate)
        self.assertEqual(list((self.udisk / backup.BACKUP_DIRECTORY).iterdir()), [])

    def test_unsafe_destination_and_linked_root_are_rejected(self):
        destination = self.udisk / backup.BACKUP_DIRECTORY
        destination.mkdir(mode=0o755)
        destination.chmod(0o755)
        with self.assertRaises(RuntimeError):
            self.create()
        destination.rmdir()
        destination.symlink_to(self.source, target_is_directory=True)
        with self.assertRaises(OSError):
            self.create()
        self.assertEqual(sorted(p.name for p in self.source.iterdir()),
                         ["nested", "printer.cfg"])

    def test_publication_failure_preserves_existing_data(self):
        existing = self.create()
        original = existing.read_bytes()

        def fail(_source, _destination):
            raise FileExistsError("simulated collision")

        with self.assertRaises(FileExistsError):
            backup.create_backup(str(self.udisk), str(self.source), fail)
        self.assertEqual(existing.read_bytes(), original)
        self.assertEqual(list(existing.parent.iterdir()), [existing])

    def test_menu_gates_backup_and_dispatches_only_after_confirmation(self):
        ui = mock.Mock()
        core = mock.Mock()
        core.REGISTRY_NAME = "ownership-registry.json"
        core.operation_lock.return_value = contextlib.nullcontext()
        core.load_json_unique.return_value = {"features": {}}
        manager = mock.Mock(journal_path=str(self.udisk / "no-journal"))
        recovery = SimpleNamespace(RecoveryManager=mock.Mock(return_value=manager),
                                   evaluate_static_uninstall_status=mock.Mock())
        writer = SimpleNamespace(create_backup=mock.Mock(return_value="/private/backup.zip"))
        renamer = SimpleNamespace(_rename_noreplace=mock.Mock())
        ui.confirm.return_value = False
        menu._config_backup_action(ui, str(self.udisk / "helper"), core)
        core.operation_lock.assert_not_called()
        ui.confirm.return_value = True
        recovery.evaluate_static_uninstall_status.return_value = (False, "Printer busy.")
        with mock.patch.object(menu, "_verified_core_component",
                               side_effect=[writer, recovery, renamer]):
            menu._config_backup_action(ui, str(self.udisk / "helper"), core)
        writer.create_backup.assert_not_called()
        recovery.evaluate_static_uninstall_status.return_value = (True, "Ready.")
        with mock.patch.object(menu, "_verified_core_component",
                               side_effect=[writer, recovery, renamer]):
            menu._config_backup_action(ui, str(self.udisk / "helper"), core)
        writer.create_backup.assert_called_once()
        manager._require_no_owned_exchange.assert_called()


if __name__ == "__main__":
    unittest.main()
