import hashlib
import importlib.util
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import unittest
import zipfile


ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


backup = load("review_backup", "scripts/stock-first-config-backup.py")
restore = load("review_restore", "scripts/stock-first-config-restore.py")
baseline = load("review_baseline", "scripts/integrity/stock-baseline.py")


@unittest.skipUnless(sys.platform.startswith("linux") and os.geteuid() == 0,
                     "Private restore reviews require Linux root fixtures")
class RestoreReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="restore-review-test-")
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.udisk = root / "udisk"
        self.config = root / "config"
        self.udisk.mkdir(mode=0o700)
        self.config.mkdir(mode=0o700)
        (self.config / "printer.cfg").write_bytes(b"old\n")
        (self.config / "other.cfg").write_bytes(b"other\n")
        self.archive = Path(backup.create_backup(str(self.udisk), str(self.config),
                                                  baseline._rename_noreplace))
        (self.config / "printer.cfg").write_bytes(b"current\n")
        self.paths, self.digest = restore.inspect_backup(backup, str(self.udisk), self.archive.name)

    def prepare(self, selected, digest=None, rename=None):
        return Path(restore.prepare_review(backup, str(self.udisk), str(self.config),
                    self.archive.name, digest or self.digest, selected,
                    rename or baseline._rename_noreplace))

    def test_selective_private_review_keeps_originals(self):
        self.assertEqual(restore.list_backups(backup, str(self.udisk)), [self.archive.name])
        self.assertEqual(self.digest, hashlib.sha256(self.archive.read_bytes()).hexdigest())
        saved = self.archive.read_bytes()
        review = self.prepare(["printer.cfg"])
        self.assertEqual(stat.S_IMODE(review.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(review.parent.stat().st_mode), 0o700)
        with zipfile.ZipFile(review) as z:
            manifest = json.loads(z.read("manifest.json"))
            self.assertEqual([item["path"] for item in manifest["files"]], ["printer.cfg"])
            self.assertEqual(z.read("requested/0000"), b"old\n")
            self.assertEqual(z.read("previous/0000"), b"current\n")
        self.assertEqual((self.config / "printer.cfg").read_bytes(), b"current\n")
        self.assertEqual(self.archive.read_bytes(), saved)

    def test_rejects_changed_archive_and_unsafe_selections(self):
        for selected, digest in ((["../printer.cfg"], self.digest),
                                 (["printer.cfg", "printer.cfg"], self.digest),
                                 (["printer.cfg"], "0" * 64)):
            with self.assertRaises(RuntimeError):
                self.prepare(selected, digest)
        self.assertFalse((self.udisk / restore.REVIEW_DIRECTORY).exists())

    def test_rejects_symlink_and_does_not_publish_partial(self):
        target = self.config / "printer.cfg"
        target.unlink()
        target.symlink_to(self.config / "other.cfg")
        with self.assertRaises(OSError):
            self.prepare(["printer.cfg"])
        self.assertEqual(list((self.udisk / restore.REVIEW_DIRECTORY).iterdir()), [])

    def test_missing_current_file_can_be_reviewed_without_creating_it(self):
        (self.config / "printer.cfg").unlink()
        review = self.prepare(["printer.cfg"])
        with zipfile.ZipFile(review) as archive:
            manifest = json.loads(archive.read("manifest.json"))
            self.assertEqual(manifest["files"][0]["previous"]["kind"], "missing")
            self.assertEqual(archive.read("requested/0000"), b"old\n")
        self.assertFalse((self.config / "printer.cfg").exists())

    def test_failed_publication_preserves_previous_files(self):
        first = self.prepare(["printer.cfg"])
        original = first.read_bytes()
        def fail(_source, _destination):
            raise FileExistsError("collision")
        with self.assertRaises(FileExistsError):
            self.prepare(["other.cfg"], rename=fail)
        self.assertEqual(first.read_bytes(), original)
        self.assertEqual(list(first.parent.iterdir()), [first])

    def test_rejects_manifest_traversal_and_bad_content(self):
        with zipfile.ZipFile(self.archive) as z:
            entries = json.loads(z.read("manifest.json"))
            members = {n: z.read(n) for n in z.namelist()}
        entries["entries"]["../escape"] = entries["entries"].pop("printer.cfg")
        members["config/../escape"] = members.pop("config/printer.cfg")
        members["manifest.json"] = json.dumps(entries).encode()
        with zipfile.ZipFile(self.archive, "w", compression=zipfile.ZIP_STORED) as z:
            for name, data in members.items():
                z.writestr(name, data)
        with self.assertRaises(RuntimeError):
            restore.inspect_backup(backup, str(self.udisk), self.archive.name)

    def test_selected_content_must_match_manifest(self):
        with zipfile.ZipFile(self.archive) as z:
            members = {n: z.read(n) for n in z.namelist()}
        members["config/printer.cfg"] = b"bad\n"
        with zipfile.ZipFile(self.archive, "w", compression=zipfile.ZIP_STORED) as z:
            for name, data in members.items():
                z.writestr(name, data)
        _paths, digest = restore.inspect_backup(backup, str(self.udisk), self.archive.name)
        with self.assertRaisesRegex(RuntimeError, "content failed verification"):
            self.prepare(["printer.cfg"], digest=digest)
        self.assertEqual(list((self.udisk / restore.REVIEW_DIRECTORY).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
