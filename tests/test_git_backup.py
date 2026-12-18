import importlib.util
import os
import pathlib
import shutil
import stat
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@unittest.skipUnless(os.name == "posix" and hasattr(os, "geteuid") and os.geteuid() == 0
                     and shutil.which("git"), "requires root Linux and Git")
class GitBackupTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="stock-first-git-test-")
        self.addCleanup(self.temp.cleanup)
        self.root = pathlib.Path(self.temp.name)
        self.source = self.root / "config"
        self.source.mkdir()
        (self.source / "printer.cfg").write_text("first\n")
        (self.source / "name ü.cfg").write_text("private fixture\n")
        self.git = load("git_backup_test", "scripts/stock-first-git-backup.py")
        self.backup = load("config_backup_test", "scripts/stock-first-config-backup.py")
        self.baseline = load("baseline_git_test", "scripts/integrity/stock-baseline.py")

    def snapshot(self):
        return pathlib.Path(self.git.create_git_backup(
            str(self.root), str(self.source), self.backup, self.baseline._rename_noreplace))

    def test_local_history_preserves_prior_snapshot_and_private_metadata(self):
        first = self.snapshot()
        old = (first / "history.bundle").read_bytes()
        (self.source / "printer.cfg").write_text("second\n")
        second = self.snapshot()
        self.assertEqual((first / "history.bundle").read_bytes(), old)
        self.assertEqual(stat.S_IMODE((second / "history.bundle").stat().st_mode), 0o600)
        repo = self.root / "verify.git"
        env = {"PATH": "/usr/bin:/bin", "HOME": str(self.root), "GIT_CONFIG_NOSYSTEM": "1",
               "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_ALLOW_PROTOCOL": "file"}
        subprocess.run(["git", "clone", "--bare", "--quiet", "--template=",
                        str(second / "history.bundle"), str(repo)], check=True, env=env)
        def show(revision):
            return subprocess.check_output(["git", "--git-dir", str(repo), "show", revision], env=env)
        self.assertEqual(show("config-history:config/printer.cfg"), b"second\n")
        self.assertEqual(show("config-history^:config/printer.cfg"), b"first\n")
        self.assertEqual(show("config-history:config/name ü.cfg"), b"private fixture\n")
        self.assertEqual((self.source / "printer.cfg").read_text(), "second\n")

    def test_corrupt_previous_bundle_blocks_without_overwriting(self):
        first = self.snapshot()
        bundle = first / "history.bundle"
        bundle.write_bytes(bundle.read_bytes() + b"corruption")
        with self.assertRaisesRegex(RuntimeError, "failed verification"):
            self.snapshot()
        self.assertEqual(sorted(p.name for p in first.parent.iterdir()), ["00000001"])

    def test_unsafe_bundle_permissions_block_new_snapshot(self):
        first = self.snapshot()
        (first / "history.bundle").chmod(0o644)
        with self.assertRaisesRegex(RuntimeError, "unsafe metadata"):
            self.snapshot()
        self.assertEqual(sorted(p.name for p in first.parent.iterdir()), ["00000001"])

    def test_symlink_source_is_rejected(self):
        (self.source / "link").symlink_to(self.source / "printer.cfg")
        with self.assertRaisesRegex(RuntimeError, "link or unsupported"):
            self.snapshot()
        self.assertEqual(list((self.root / self.git.DIRECTORY).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
