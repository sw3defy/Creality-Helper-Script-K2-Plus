"""Disposable EXDEV and file-level publication fixture. No mounts or printer paths."""
import errno
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from moonraker_transaction import atomic_replace, snapshot, sync_directory


class FluiddFilesystemFixture(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        lower = self.base / "stock-fixture"
        lower.mkdir()
        self.stock = lower / "index.html"
        self.old_index = b'<script src="old.123.js"></script>\n<script>camera()</script>'
        self.new_index = b'<script src="new.456.js"></script>\n<script>camera()</script>'
        self.stock.write_bytes(self.old_index)
        self.served = self.base / "served"
        self.served.mkdir()
        self.index = self.served / "index.html"
        self.index.write_bytes(self.stock.read_bytes())
        self.index.chmod(0o640)
        self.old_asset = self.served / "old.123.js"
        self.old_asset.write_bytes(b"old asset")
        self.new_asset = self.served / "new.456.js"
        self.rollback = self.base / "rollback-index"
        self.rollback.write_bytes(self.old_index)

    def tearDown(self):
        self.assertEqual(self.stock.read_bytes(), self.old_index)
        self.assertEqual(self.old_asset.read_bytes(), b"old asset")

    def test_real_cross_device_directory_rename(self):
        other = Path("/dev/shm")
        if not other.is_dir() or other.stat().st_dev == self.base.stat().st_dev:
            self.skipTest("standalone fixture requires /dev/shm on a second filesystem")
        with tempfile.TemporaryDirectory(dir=other) as src:
            source = Path(src) / "release"
            source.mkdir()
            (source / "index.html").write_bytes(self.new_index)
            with self.assertRaises(OSError) as error:
                os.replace(source, self.served / "release")
            self.assertEqual(error.exception.errno, errno.EXDEV)
            self.assertEqual(self.index.read_bytes(), self.old_index)
            self.assertEqual((source / "index.html").read_bytes(), self.new_index)

    def test_asset_first_and_index_last_keep_previous_assets(self):
        atomic_replace(self.new_asset, b"new asset", create=True)
        self.assertEqual(self.index.read_bytes(), self.old_index)
        self.assertEqual(self.new_asset.read_bytes(), b"new asset")
        atomic_replace(self.index, self.new_index, expected=snapshot(self.index)[1])
        self.assertEqual(self.index.read_bytes(), self.new_index)
        self.assertEqual(self.index.stat().st_mode & 0o777, 0o640)
        atomic_replace(self.index, self.rollback.read_bytes(), expected=snapshot(self.index)[1])
        self.assertEqual(self.index.read_bytes(), self.old_index)
        self.assertEqual(self.new_asset.read_bytes(), b"new asset")

    def test_immutable_asset_collision_refused(self):
        self.new_asset.write_bytes(b"user asset")
        with self.assertRaises(FileExistsError):
            atomic_replace(self.new_asset, b"new asset", create=True)
        self.assertEqual(self.new_asset.read_bytes(), b"user asset")
        self.assertEqual(self.index.read_bytes(), self.old_index)

    def test_interrupted_before_index_allows_owned_asset_cleanup(self):
        atomic_replace(self.new_asset, b"new asset", create=True)
        self.assertEqual(self.index.read_bytes(), self.old_index)
        self.assertEqual(self.new_asset.read_bytes(), b"new asset")
        self.new_asset.unlink()
        sync_directory(self.served)
        self.assertFalse(self.new_asset.exists())
        self.assertEqual(self.index.read_bytes(), self.old_index)


if __name__ == "__main__":
    unittest.main(verbosity=2)
