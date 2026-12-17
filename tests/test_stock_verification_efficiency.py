"""Focused coverage for descriptor identity and bounded hash reads."""
import hashlib
import importlib.util
import os
from pathlib import Path
import tempfile
import types
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "verification_efficiency_checker", ROOT / "scripts/integrity/stock-integrity-check.py")
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


class VerificationEfficiencyTests(unittest.TestCase):
    def test_identity_matches_all_original_fields_and_partial_fallback(self):
        fields = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
                  "st_size", "st_mtime_ns", "st_ctime_ns")
        for info in (os.stat(ROOT), types.SimpleNamespace(st_dev=1, st_mode=2)):
            self.assertEqual(checker._stat_identity(info),
                             tuple(getattr(info, field, None) for field in fields))
            self.assertEqual(checker._stat_object_identity(info),
                             tuple(getattr(info, field, None) for field in fields[:5]))

    def test_native_classification_keeps_exact_root_and_suffix_rules(self):
        for path, expected in (
            ("/usr/share/klipper/klippy/a.py", True),
            ("/usr/share/moonraker/lib.so.2.1", True),
            ("/usr/share/moonraker/config.cfg", False),
            ("/usr/share/moonraker-other/a.py", False),
            ("/usr/share/klipper/klippy", False),
            ("/etc/nginx/a.js", False),
        ):
            with self.subTest(path=path):
                self.assertEqual(checker._native_code_path(path), expected)

    @unittest.skipUnless(os.name == "posix" and checker._descriptor_walk_supported(),
                         "requires descriptor traversal")
    def test_hash_reads_to_eof_with_bounded_buffers(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            contents = (b"", b"a", b"b" * 4097, b"c" * (1048576 + 17))
            for index, data in enumerate(contents):
                (root / str(index)).write_bytes(data)
            entries = {}
            with mock.patch.object(checker.os, "read", wraps=os.read) as read:
                checker.collect(str(root), entries)
            sizes = [call.args[1] for call in read.call_args_list]
            self.assertIn(4096, sizes)
            self.assertIn(4097, sizes)
            self.assertIn(1048576, sizes)
            self.assertTrue(all(0 < size <= 1048576 for size in sizes))
            for index, data in enumerate(contents):
                self.assertEqual(entries[str(root / str(index))]["sha256"],
                                 hashlib.sha256(data).hexdigest())

    @unittest.skipUnless(os.name == "posix" and checker._descriptor_walk_supported(),
                         "requires descriptor traversal")
    def test_change_during_hash_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "file"
            path.write_bytes(b"before")
            original_read = os.read
            changed = False

            def read_and_change(fd, size):
                nonlocal changed
                chunk = original_read(fd, size)
                if not changed and chunk:
                    changed = True
                    with path.open("ab") as stream:
                        stream.write(b"after")
                return chunk

            with mock.patch.object(checker.os, "read", side_effect=read_and_change):
                with self.assertRaisesRegex(RuntimeError, "changed while hashing"):
                    checker.collect(temporary, {})
            self.assertTrue(changed)


if __name__ == "__main__":
    unittest.main()
