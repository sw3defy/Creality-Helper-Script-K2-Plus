import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import tarfile
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


package = load("companion_package_v82", "scripts/stock-first-companion-package.py")
companions = load("companions_v82", "scripts/stock-first-companions.py")
service = load("companion_service_v82", "scripts/stock-first-feature-service.py")
core = load("companion_core_v82", "scripts/stock-first-bootstrap.py")
recovery = load("companion_recovery_v82", "scripts/stock-first-recovery.py")


class CompanionLifecycleTests(unittest.TestCase):
    def test_pins_and_service_resources_agree(self):
        for feature in companions.SPECS:
            lock = json.loads((ROOT / "tools/companion-build" / (feature + "-lock.json")).read_text())
            self.assertEqual(companions.package_identity(feature, lock)[1], companions.PACKAGE_SHA256[feature])
            with service.feature_profile(feature):
                self.assertEqual(service.EXPECTED_PACKAGE_SHA256, companions.PACKAGE_SHA256[feature])
                self.assertEqual(set(service.procd_resource_paths(True)), set(core.PROCD_FEATURE_RESOURCES[feature]))
            self.assertEqual(recovery.frontend_recovery_port(feature, {}), 7125)

    def test_archive_members_cannot_escape_or_link(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "bad.tar.gz"
            with tarfile.open(archive, "w:gz") as tar:
                member = tarfile.TarInfo("python/../escape")
                member.size = 1
                tar.addfile(member, io.BytesIO(b"x"))
            with self.assertRaises(ValueError):
                package.unpack_tar(archive, root / "out", "python", runtime=True)
            wheel = root / "bad.whl"
            with zipfile.ZipFile(wheel, "w") as archive:
                archive.writestr("../escape", "x")
            with self.assertRaises(ValueError):
                package.unpack_wheel(wheel, root / "site")
            self.assertFalse((root / "escape").exists())

    @unittest.skipUnless(hasattr(os, "geteuid") and os.geteuid() == 0, "requires POSIX root ownership")
    def test_streamed_transaction_payload_is_bound_to_stage_and_digest(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            stage = root / ".stock-first-companion-test"
            stage.mkdir(mode=0o700)
            source = stage / "payload"
            source.write_bytes(b"fixture")
            source.chmod(0o600)
            digest = hashlib.sha256(b"fixture").hexdigest()
            destination = root / "copied"
            self.assertEqual(recovery._copy_companion_payload(
                source, stage, root, "mobileraker", destination, digest, 0o600), 7)
            self.assertEqual(destination.read_bytes(), b"fixture")
            with self.assertRaises(recovery.RecoveryError):
                recovery._copy_companion_payload(source, stage, root, "mobileraker",
                                                 root / "bad", "0" * 64, 0o600)
            with self.assertRaises(recovery.RecoveryError):
                recovery._companion_payload_stat(destination, stage, root, "mobileraker")

    @unittest.skipUnless(hasattr(os, "geteuid") and os.geteuid() == 0, "requires POSIX root ownership")
    def test_private_state_is_separate_and_preserved(self):
        with tempfile.TemporaryDirectory() as temp:
            state = Path(temp) / "private" / "octoeverywhere"
            key = "a" * 32
            package.create_private_state(state, "octoeverywhere", companions, key)
            self.assertEqual(package.private_state(state, "octoeverywhere", companions), key)
            with self.assertRaises(ValueError):
                package.create_private_state(state, "octoeverywhere", companions, "b" * 32)
            self.assertEqual(package.private_state(state, "octoeverywhere", companions), key)
