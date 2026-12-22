import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import types
import unittest
from unittest import mock

SPEC = importlib.util.spec_from_file_location(
    "uninstall_batch", Path(__file__).resolve().parents[1] / "tools/resume-stock-first-uninstall.py")
tool = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tool)


class BatchResumeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.app = self.root / "app"
        (self.app / "scripts").mkdir(parents=True)
        self.side = self.root / "batch.json"
        self.entries = []
        for name in ("scripts/a", "scripts/b", "ownership-registry.json",
                     "scripts/stock-first-recovery.py"):
            data = name.encode()
            (self.app / name).write_bytes(data)
            self.entries.append({"path": name, "sha256": hashlib.sha256(data).hexdigest()})
        self.journal = {"transaction": "a" * 32, "registry_digest": "b" * 64,
                        "checker_manifest_digest": "c" * 64, "entries": self.entries,
                        "registry_snapshot": {}, "phase": "unlinking", "cursor": 0}
        self.writes = []
        owner = self

        class Base:
            def __init__(self, app, ui, bootstrap_module):
                self.app_root = app

            def _write_journal(self, journal):
                owner.writes.append(copy.deepcopy(journal))

            def _resume_uninstall(self, journal, fault_hook=None):
                return True

            def _verify_checker_bundle(self, journal):
                return "verified"

            def _load_reference_module(self, path):
                pass

            def _verify_library_history(self):
                return True

            def state_probe(self):
                return {}

            def native_check(self):
                return True, ""

            def _run_checker_bundle(self, bundle):
                return 0

            def unlink(self, path):
                os.unlink(path)

        def verify(path, item):
            if hashlib.sha256(Path(path).read_bytes()).hexdigest() != item["sha256"]:
                raise ValueError("changed")

        def atomic(path, value):
            Path(path).write_text(json.dumps(value))

        self.recovery = types.SimpleNamespace(
            RecoveryManager=Base, _secure_dir=lambda *args: None,
            _secure_regular=verify, _write_atomic=atomic,
            evaluate_static_uninstall_status=lambda status: (True, ""))
        self.bootstrap = types.SimpleNamespace(
            REGISTRY_NAME="ownership-registry.json",
            feature_directories=lambda registry: set(),
            reject_symlink_components=lambda path: None,
            _sync_directory=lambda path: None)
        for patch in (mock.patch.object(tool, "APP", str(self.app)),
                      mock.patch.object(tool, "protected", lambda path, mode: Path(path).read_bytes())):
            patch.start()
            self.addCleanup(patch.stop)
        self.manager = tool.make_manager(self.recovery, self.bootstrap, None, "d" * 64,
                                         side=str(self.side))

    def test_checkpoints_are_bounded_and_transaction_bound(self):
        journal = self.journal
        self.manager._write_journal(journal)
        value = json.loads(self.side.read_text())
        self.assertEqual(tool.validate_batch(value, journal, "d" * 64), (0, 4))
        with self.assertRaises(ValueError):
            tool.validate_batch(value, journal, "e" * 64)
        for index in range(4):
            journal["phase"], journal["cursor"] = "unlinking", index
            self.manager._write_journal(journal)
            journal["phase"], journal["cursor"] = "removing", index + 1
            self.manager._write_journal(journal)
        self.assertEqual(len(self.writes), 2)
        self.assertFalse(self.side.exists())

    def test_interrupted_batch_reconciles_only_registered_files(self):
        self.manager._write_journal(self.journal)
        (self.app / "scripts/a").unlink()
        self.assertTrue(self.manager._resume_uninstall(self.journal))
        self.assertEqual((self.journal["phase"], self.journal["cursor"]), ("removing", 4))
        self.assertFalse(self.side.exists())
        self.assertFalse(any((self.app / entry["path"]).exists() for entry in self.entries))

    def test_unknown_or_changed_file_stops_before_removal(self):
        self.manager._write_journal(self.journal)
        unknown = self.app / "scripts/unknown"
        unknown.write_text("unowned")
        with self.assertRaises(ValueError):
            self.manager._resume_uninstall(self.journal)
        unknown.unlink()
        (self.app / "scripts/b").write_text("changed")
        with self.assertRaises(ValueError):
            self.manager._resume_uninstall(self.journal)
        self.assertTrue((self.app / "scripts/a").exists())
        self.assertTrue(self.side.exists())

    def test_missing_file_outside_batch_stops(self):
        value = tool.bind(self.journal, 0, 2, "d" * 64)
        self.side.write_text(json.dumps(value))
        (self.app / "ownership-registry.json").unlink()
        with self.assertRaises(ValueError):
            self.manager._resume_uninstall(self.journal)
        self.assertTrue((self.app / "scripts/a").exists())


if __name__ == "__main__":
    unittest.main()
