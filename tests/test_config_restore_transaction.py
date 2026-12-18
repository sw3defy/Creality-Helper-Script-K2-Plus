import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


backup = load("transaction_backup", "scripts/stock-first-config-backup.py")
restore = load("transaction_restore", "scripts/stock-first-config-restore.py")
core = load("transaction_core", "scripts/stock-first-bootstrap.py")
baseline = load("transaction_baseline", "scripts/integrity/stock-baseline.py")


def sha(data):
    return hashlib.sha256(data).hexdigest()


@unittest.skipUnless(sys.platform.startswith("linux") and os.geteuid() == 0,
                     "Restore transactions require Linux root fixtures")
class RestoreTransactionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="restore-transaction-")
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.udisk, self.config = root / "udisk", root / "config"
        self.udisk.mkdir(mode=0o700)
        self.config.mkdir(mode=0o700)
        self.names = ("interface.json", "display.json")
        for name in self.names:
            (self.config / name).write_bytes(b"old\n")
        self.archive = Path(backup.create_backup(str(self.udisk), str(self.config),
                                                  baseline._rename_noreplace))
        for name in self.names:
            (self.config / name).write_bytes(b"current\n")
        _, digest = restore.inspect_backup(backup, str(self.udisk), self.archive.name)
        self.review = Path(restore.prepare_review(backup, str(self.udisk), str(self.config),
                           self.archive.name, digest, self.names, baseline._rename_noreplace))
        self.build = "a" * 64
        self.policy = frozenset((self.build, n, sha(b"current\n"), sha(b"old\n"))
                                for n in self.names)
        self.journal = self.udisk / restore.RESTORE_JOURNAL
        self.build_guard = mock.patch.object(core, "verify_config_restore_build", return_value=self.build)
        self.build_guard.start()
        self.addCleanup(self.build_guard.stop)

    def apply(self, confirm=lambda _: True, idle=lambda: True, hook=None):
        return restore.apply_review(backup, core, str(self.udisk), str(self.config),
                                    self.review.name, sha(self.review.read_bytes()),
                                    self.build, idle, confirm, hook, reference_root=str(self.udisk))

    def recover(self, hook=None):
        with core.operation_lock(str(self.udisk), allow_config_restore_recovery=True):
            restore.recover_transaction(backup, str(self.udisk), str(self.config),
                                        self.build, lambda: True, hook,
                                        verify_build=lambda: core.verify_config_restore_build(
                                            str(self.udisk), self.build))

    def crash(self, action):
        pid = os.fork()
        if pid == 0:
            try:
                action()
            finally:
                os._exit(99)
        _, status = os.waitpid(pid, 0)
        self.assertEqual(os.waitstatus_to_exitcode(status), 42)

    def test_default_and_protected_targets_are_locked(self):
        with self.assertRaisesRegex(RuntimeError, "not been approved"):
            self.apply()
        self.assertFalse(self.journal.exists())
        with mock.patch.object(restore, "APPROVED_NATIVE_RESTORES", self.policy | {
                (self.build, "printer.cfg", sha(b"a"), sha(b"b")),
                (self.build, "../interface.json", sha(b"a"), sha(b"b")),
                (self.build, "cfs.json", sha(b"a"), sha(b"b"))}):
            for name in ("printer.cfg", "../interface.json", "cfs.json"):
                self.assertFalse(restore._approved(self.build, name, sha(b"a"), sha(b"b")))

    def test_approval_and_idle_are_required_and_files_are_preserved(self):
        with mock.patch.object(restore, "APPROVED_NATIVE_RESTORES", self.policy):
            self.assertFalse(self.apply(confirm=lambda _: False))
            self.assertFalse(self.apply(idle=lambda: False))
            self.assertFalse(self.journal.exists())
            self.assertTrue(self.apply())
        for name in self.names:
            self.assertEqual((self.config / name).read_bytes(), b"old\n")
        self.assertFalse(self.journal.exists())
        self.assertTrue(self.archive.exists())
        self.assertTrue(self.review.exists())

    def test_crash_and_interrupted_rollback_are_restartable(self):
        def stop_after(phase, count):
            seen = 0
            def hook(actual):
                nonlocal seen
                if actual == phase:
                    seen += 1
                    if seen == count:
                        os._exit(42)
            return hook
        with mock.patch.object(restore, "APPROVED_NATIVE_RESTORES", self.policy):
            self.crash(lambda: self.apply(hook=stop_after("published", 2)))
            self.assertTrue(self.journal.exists())
            with self.assertRaisesRegex(RuntimeError, "independent recovery"):
                with core.operation_lock(str(self.udisk)):
                    pass
            self.crash(lambda: self.recover(stop_after("rollback-published", 1)))
            self.assertTrue(self.journal.exists())
            self.recover()
        self.assertFalse(self.journal.exists())
        for name in self.names:
            self.assertEqual((self.config / name).read_bytes(), b"current\n")

    def test_unrelated_change_blocks_rollback_and_keeps_journal(self):
        def crash_hook(phase):
            if phase == "published":
                os._exit(42)
        with mock.patch.object(restore, "APPROVED_NATIVE_RESTORES", self.policy):
            self.crash(lambda: self.apply(hook=crash_hook))
            (self.config / self.names[1]).write_bytes(b"unrelated\n")
            with self.assertRaisesRegex(RuntimeError, "unrelated change"):
                self.recover()
        self.assertTrue(self.journal.exists())
        self.assertEqual((self.config / self.names[1]).read_bytes(), b"unrelated\n")

    def test_private_diff_and_changed_review(self):
        import zipfile
        with zipfile.ZipFile(self.review) as archive:
            diff = archive.read("diff/0000")
            self.assertIn(b"-current", diff)
            self.assertIn(b"+old", diff)
            self.assertEqual(json.loads(archive.read("manifest.json"))["schema"], 2)
        with mock.patch.object(restore, "APPROVED_NATIVE_RESTORES", self.policy):
            with self.assertRaisesRegex(RuntimeError, "review changed"):
                restore.apply_review(backup, core, str(self.udisk), str(self.config),
                                     self.review.name, "0" * 64, self.build,
                                     lambda: True, lambda _: True, reference_root=str(self.udisk))
        self.assertFalse(self.journal.exists())

    def test_changed_live_build_blocks_apply_and_recovery(self):
        with mock.patch.object(restore, "APPROVED_NATIVE_RESTORES", self.policy):
            with mock.patch.object(core, "verify_config_restore_build",
                                   side_effect=RuntimeError("live build changed")):
                with self.assertRaisesRegex(RuntimeError, "live build changed"):
                    self.apply()
            self.assertFalse(self.journal.exists())
            self.assertEqual((self.config / self.names[0]).read_bytes(), b"current\n")
            def crash_hook(phase):
                if phase == "published":
                    os._exit(42)
            self.crash(lambda: self.apply(hook=crash_hook))
            with mock.patch.object(core, "verify_config_restore_build",
                                   side_effect=RuntimeError("live build changed")):
                with self.assertRaisesRegex(RuntimeError, "live build changed"):
                    self.recover()
            self.assertTrue(self.journal.exists())
            self.recover()


class RestoreBuildGuardTests(unittest.TestCase):
    def test_live_build_and_native_version_must_match(self):
        generator = mock.Mock()
        generator.SUPPORT_NAMES = ()
        generator.identity_snapshot.return_value = {"architecture": "armv7l"}
        generator.template_matches.return_value = "F008_test"
        generator.digest_object.return_value = "a" * 64
        approved = {"build_fingerprint": "a" * 64}
        detected = {"firmware_consistent": True, "firmware": "1.1.8.0",
                    "firmware_detection_status": "CROSS_CHECKED"}
        with mock.patch.object(core, "load_approved_identity", return_value=approved), \
             mock.patch.object(core, "_import_baseline", return_value=generator), \
             mock.patch.object(core, "detect_device_identity", return_value=detected), \
             mock.patch.object(core, "_verified_supported_environment") as supported:
            self.assertEqual(core.verify_config_restore_build("root", "a" * 64), "a" * 64)
            supported.assert_called_once()
            with self.assertRaisesRegex(RuntimeError, "approved build"):
                core.verify_config_restore_build("root", "b" * 64)
            generator.digest_object.return_value = "b" * 64
            with self.assertRaisesRegex(RuntimeError, "live firmware build"):
                core.verify_config_restore_build("root", "a" * 64)
            generator.digest_object.return_value = "a" * 64
            detected["firmware_consistent"] = False
            with self.assertRaisesRegex(RuntimeError, "native firmware version"):
                core.verify_config_restore_build("root", "a" * 64)
            detected["firmware_consistent"] = True
            detected["firmware_detection_status"] = "VERIFIED_BUILD_FALLBACK"
            with self.assertRaisesRegex(RuntimeError, "native firmware version"):
                core.verify_config_restore_build("root", "a" * 64)


if __name__ == "__main__":
    unittest.main()
