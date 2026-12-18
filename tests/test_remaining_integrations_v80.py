import hashlib
import importlib.util
import io
from pathlib import Path
import tarfile
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


helix = load("desktop_plan", "tools/helixscreen_remote_plan.py")
bundle = load("bundle_materializer", "tools/materialize_companion_bundle.py")


class RemainingIntegrationTests(unittest.TestCase):
    def test_desktop_extract_is_bounded_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "desktop.zip"
            target = root / "desktop"
            with zipfile.ZipFile(archive, "w") as out:
                out.writestr("bin/helix-screen", b"fixture")
                out.writestr("../outside", b"unsafe")
            digest = hashlib.sha256(archive.read_bytes()).hexdigest()
            with self.assertRaises(ValueError):
                helix.install_archive(archive, target, digest)
            self.assertFalse(target.exists())
            with zipfile.ZipFile(archive, "w") as out:
                out.writestr("bin/helix-screen", b"fixture")
            digest = hashlib.sha256(archive.read_bytes()).hexdigest()
            helix.install_archive(archive, target, digest)
            self.assertEqual((target / "bin/helix-screen").read_bytes(), b"fixture")
            with self.assertRaises(ValueError):
                helix.install_archive(archive, target, digest)

    def test_companion_archives_reject_escaping_paths_and_links(self):
        raw = io.BytesIO()
        with tarfile.open(fileobj=raw, mode="w:gz") as out:
            entry = tarfile.TarInfo("python/bin/escape")
            entry.type = tarfile.SYMTYPE
            entry.linkname = "../../../outside"
            out.addfile(entry)
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                bundle.unpack_tar(raw.getvalue(), Path(temp) / "runtime", "python", True)
            wheel = io.BytesIO()
            with zipfile.ZipFile(wheel, "w") as out:
                out.writestr("../outside", b"unsafe")
            with self.assertRaises(ValueError):
                bundle.unpack_wheel(wheel.getvalue(), Path(temp) / "site")

    def test_companion_configuration_is_separate_and_non_native(self):
        plan = bundle.companions.launch_plan("octoeverywhere", "/owned/app", "/owned/state")
        self.assertTrue(plan["config"]["IsCompanion"])
        self.assertTrue(plan["config"]["DisableMoonrakerConfigFileWrites"])
        self.assertIn("config/octoeverywhere.conf", plan["state_files"])
        self.assertNotIn("/printer", str(plan["state_files"]))
        with self.assertRaises(ValueError):
            bundle.companions.launch_plan("mobileraker", "/owned/app", "/owned/app/state")


if __name__ == "__main__":
    unittest.main()
