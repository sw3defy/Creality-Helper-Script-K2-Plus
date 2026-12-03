import importlib.util
import os
import pathlib
import subprocess
import tempfile
import unittest
from unittest import mock


MODULE = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "stock-first-mounts.py"
SPEC = importlib.util.spec_from_file_location("stock_first_mounts", MODULE)
mounts = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mounts)


class BindMountTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="stock-first-mount-")
        self.root = pathlib.Path(self.temp.name)
        self.source = self.root / "source"
        self.target = self.root / "target"
        self.source.mkdir()
        self.target.mkdir()
        self.current = ""
        self.calls = []

    def tearDown(self):
        self.temp.cleanup()

    def mountinfo(self):
        return self.current

    def stat_fn(self, path):
        if self.current and os.path.normpath(path) == str(self.target):
            if "/wrong " in self.current:
                return os.stat(self.root / "wrong-source")
            return os.stat(self.source)
        return os.stat(path)

    def runner(self, command, **_kwargs):
        self.calls.append(command)
        if command[0] == "mount":
            self.current = "26 23 0:23 /{} {} rw - ext4 /dev/test rw\n".format(
                self.source.name, self.target)
        elif command[0] == "umount":
            self.current = ""
        return subprocess.CompletedProcess(command, 0, "", "")

    def test_mountinfo_decodes_exact_target(self):
        text = "26 23 0:23 /root /tmp/a\\040b rw - ext4 /dev/test rw\n"
        records = mounts.mount_targets(text, "/tmp/a b")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["root"], "/root")
        self.assertEqual(records[0]["target"], "/tmp/a b")

    @unittest.skipUnless(os.name == "posix", "bind path semantics require POSIX")
    def test_ensure_creates_and_verifies_exact_bind(self):
        record = mounts.ensure_bind(
            str(self.source), str(self.target), runner=self.runner,
            mountinfo_reader=self.mountinfo, stat_fn=self.stat_fn)
        self.assertEqual(record["target"], str(self.target))
        self.assertEqual(self.calls, [["mount", "-o", "bind", str(self.source),
                                      str(self.target)]])

    @unittest.skipUnless(os.name == "posix", "bind path semantics require POSIX")
    def test_verified_bind_is_idempotent(self):
        self.current = "26 23 0:23 /source {} rw - ext4 /dev/test rw\n".format(
            self.target)
        mounts.ensure_bind(str(self.source), str(self.target), runner=self.runner,
                           mountinfo_reader=self.mountinfo, stat_fn=self.stat_fn)
        self.assertEqual(self.calls, [])

    @unittest.skipUnless(os.name == "posix", "bind path semantics require POSIX")
    def test_unknown_stacked_mount_fails_closed(self):
        self.current = (
            "26 23 0:23 /source {} rw - ext4 /dev/test rw\n"
            "27 26 0:23 /other {} rw - ext4 /dev/test rw\n".format(
                self.target, self.target))
        with self.assertRaises(mounts.MountError):
            mounts.verify_bind(str(self.source), str(self.target),
                               mountinfo_reader=self.mountinfo,
                               stat_fn=self.stat_fn)

    @unittest.skipUnless(os.name == "posix", "bind path semantics require POSIX")
    def test_wrong_bind_source_is_never_unmounted(self):
        (self.root / "wrong-source").mkdir()
        self.current = "26 23 0:23 /wrong {} rw - ext4 /dev/test rw\n".format(
            self.target)
        with self.assertRaises(mounts.MountError):
            mounts.remove_bind(str(self.source), str(self.target), runner=self.runner,
                               mountinfo_reader=self.mountinfo, stat_fn=self.stat_fn)
        self.assertEqual(self.calls, [])

    @unittest.skipUnless(os.name == "posix", "bind path semantics require POSIX")
    def test_remove_unmounts_only_verified_bind(self):
        self.current = "26 23 0:23 /source {} rw - ext4 /dev/test rw\n".format(
            self.target)
        removed = mounts.remove_bind(
            str(self.source), str(self.target), runner=self.runner,
            mountinfo_reader=self.mountinfo, stat_fn=self.stat_fn)
        self.assertTrue(removed)
        self.assertEqual(self.calls, [["umount", str(self.target)]])

    @unittest.skipUnless(os.name == "posix", "symlink test requires POSIX privileges")
    def test_symlink_path_is_rejected(self):
        link = self.root / "link"
        link.symlink_to(self.source, target_is_directory=True)
        with self.assertRaises(mounts.MountError):
            mounts.ensure_bind(str(link), str(self.target), runner=self.runner,
                               mountinfo_reader=self.mountinfo, stat_fn=self.stat_fn)
        self.assertEqual(self.calls, [])


if __name__ == "__main__":
    unittest.main()
