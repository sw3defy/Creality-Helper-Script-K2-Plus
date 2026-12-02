import importlib.util
import io
import pathlib
import tarfile
import tempfile
import unittest


SPEC = importlib.util.spec_from_file_location(
    "probe_armv7", pathlib.Path(__file__).resolve().parents[1] / "probe_armv7.py")
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)


class RuntimeArchiveTests(unittest.TestCase):
    def setUp(self):
        private = tempfile.TemporaryDirectory()
        self.addCleanup(private.cleanup)
        root = pathlib.Path(private.name)
        self.payload = root / "runtime.tar.gz"
        self.output = root / "output"
        self.output.mkdir()

    def make_archive(self, entries):
        with tarfile.open(self.payload, "w:gz") as archive:
            for name, link in entries:
                member = tarfile.TarInfo(name)
                if link is None:
                    member.size = 4
                    member.mode = 0o777
                    archive.addfile(member, io.BytesIO(b"data"))
                else:
                    member.type = tarfile.SYMTYPE
                    member.linkname = link
                    archive.addfile(member)

    def test_internal_alias_resolves_and_file_mode_is_private(self):
        self.make_archive([("python/bin/python3.11", None),
                           ("python/bin/python3", "python3.11")])
        probe.extract_runtime(self.payload, self.output)
        alias = self.output / "python/bin/python3"
        self.assertTrue(alias.is_symlink())
        self.assertEqual(alias.read_bytes(), b"data")
        self.assertEqual(alias.resolve().stat().st_mode & 0o777, 0o700)

    def test_unsafe_archives_are_rejected_before_extraction(self):
        examples = [
            [("python/../../outside", None)],
            [("python/bin/link", "../../../outside")],
            [("python/bin/link", "/outside")],
            [("python/link", "bin"), ("python/link/file", None)],
            [("python/file", None), ("python/file", None)],
        ]
        for entries in examples:
            with self.subTest(entries=entries):
                self.make_archive(entries)
                with self.assertRaises(ValueError):
                    probe.extract_runtime(self.payload, self.output)
                self.assertEqual(list(self.output.iterdir()), [])

    def test_rejects_archive_digest_mismatch(self):
        self.make_archive([("python/bin/python3.11", None)])
        with self.assertRaisesRegex(ValueError, "Digest mismatch"):
            probe.verify_digest(self.payload, "0" * 64)

    def test_probe_excludes_package_bootstrap_and_optional_assets(self):
        executable = "python/bin/python3.11"
        stdlib = "python/lib/python3.11/sqlite3/__init__.py"
        package = "python/lib/python3.11/site-packages/example.pth"
        assets = "python/share/terminfo/example"
        self.make_archive([(name, None) for name in (executable, stdlib, package, assets)])
        probe.extract_runtime(self.payload, self.output, probe_only=True)
        self.assertTrue((self.output / executable).is_file())
        self.assertTrue((self.output / stdlib).is_file())
        self.assertFalse((self.output / package).exists())
        self.assertFalse((self.output / assets).exists())
