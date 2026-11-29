"""Disposable EXDEV and file-level publication fixture. No mounts or printer paths."""
import errno
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import urllib.request
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from moonraker_transaction import atomic_replace, snapshot, sync_directory
import web_ui_release
from fluidd_publication_prototype import Publication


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

    def test_fluidd_entrypoints_refuse_before_storage_service_or_network(self):
        script = Path(web_ui_release.__file__).with_name("fluidd.sh")
        for rom_present in (False, True):
            with self.subTest(rom_present=rom_present):
                rom = self.base / "rom/usr/share/fluidd"
                if rom_present:
                    rom.mkdir(parents=True)
                shell = self.base / "fluidd.sh"
                shell.write_bytes(script.read_bytes().replace(b"\r\n", b"\n")
                                  .replace(b"/mnt/UDISK/helper-script", os.fsencode(self.base))
                                  .replace(b"/rom/usr/share/fluidd", os.fsencode(rom)))
                source = self.base / "scripts"
                source.mkdir(exist_ok=True)
                (source / "system.sh").write_text("echo unexpected-system-access >&2; exit 92\n")
                for action in ("install", "remove", "restore"):
                    result = subprocess.run(["sh", str(shell), action], capture_output=True, text=True)
                    self.assertEqual(result.returncode, 1)
                    self.assertIn("Fluidd option 2 is blocked", result.stderr)
                    self.assertNotIn("unexpected-system-access", result.stderr)
                with patch.object(sys, "argv", ["web_ui_release.py", "fluidd"]), \
                     patch.object(web_ui_release, "Path", side_effect=AssertionError("storage access")), \
                     patch.object(urllib.request, "urlopen", side_effect=AssertionError("network access")):
                    with self.assertRaisesRegex(RuntimeError, "Fluidd option 2 is blocked"):
                        web_ui_release.main()

    def test_restartable_prototype_after_interruption_and_publication(self):
        def session():
            return Publication(self.served, self.base / "journal", self.new_asset.name,
                               b"new asset", self.new_index)
        transaction = session()
        stamp = transaction.prepare()
        def stop():
            raise InterruptedError("before index")
        with self.assertRaises(InterruptedError):
            transaction.publish(stamp, stop)
        session().rollback()
        self.assertEqual(self.index.read_bytes(), self.old_index)
        self.assertEqual(self.new_asset.stat().st_mode & 0o777, 0o644)
        # Use the same prepared state to simulate the publisher completing the
        # already validated index swap, then reconstruct recovery from disk.
        atomic_replace(self.index, self.new_index, expected=stamp)
        session().rollback()
        self.assertEqual(self.index.read_bytes(), self.old_index)
        self.assertEqual(self.new_asset.read_bytes(), b"new asset")

    def test_prototype_refuses_tampered_history_and_independent_edits(self):
        transaction = Publication(self.served, self.base / "journal", self.new_asset.name,
                                  b"new asset", self.new_index)
        transaction.publish(transaction.prepare())
        self.index.write_bytes(b"independent index")
        with self.assertRaisesRegex(RuntimeError, "Independent index edit"):
            transaction.rollback()
        self.assertEqual(self.index.read_bytes(), b"independent index")
        self.index.write_bytes(self.new_index)
        transaction.backup.write_bytes(b"tampered")
        with self.assertRaisesRegex(RuntimeError, "backup fingerprint mismatch"):
            transaction.rollback()
        self.assertEqual(self.index.read_bytes(), self.new_index)

    def test_same_mount_lower_backed_directory_rename(self):
        unshare = shutil.which("unshare")
        mount = shutil.which("mount")
        if not unshare or not mount:
            self.skipTest("fixed image lacks unshare or mount")
        lower, upper, work, merged = (self.base / name for name in ("lower", "upper", "work", "merged"))
        for path in (lower, upper, work, merged):
            path.mkdir()
        stock = lower / "fluidd-assets"
        stock.mkdir()
        (stock / "index.html").write_bytes(self.old_index)
        probe = """
import errno
import os
import sys
from pathlib import Path
merged = Path(sys.argv[1])
source = merged / "fluidd-assets"
assert source.stat().st_dev == merged.stat().st_dev
try:
    source.rename(merged / "renamed-assets")
except OSError as error:
    assert error.errno == errno.EXDEV, error
else:
    raise AssertionError("Expected EXDEV from a lower-backed directory")
assert (source / "index.html").is_file()
"""
        result = subprocess.run(
            [unshare, "--user", "--map-root-user", "--mount", "--propagation", "private",
             "sh", "-c",
             '\"$1\" -t overlay overlay -o \"$2\" \"$3\" || exit 77; exec \"$4\" -c \"$5\" \"$3\"',
             "overlay-probe", mount, f"lowerdir={lower},upperdir={upper},workdir={work},redirect_dir=off",
             str(merged), sys.executable, probe],
            text=True, capture_output=True, timeout=15,
        )
        if result.returncode == 77 or result.stderr.startswith("unshare:"):
            self.skipTest("unprivileged overlay unavailable: " + result.stderr.strip())
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((stock / "index.html").read_bytes(), self.old_index)


if __name__ == "__main__":
    unittest.main(verbosity=2)
