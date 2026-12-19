"""Exercise core-only publication without touching optional feature trees."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


core = load("scripts/stock-first-bootstrap.py", "scoped_core_fixture")
components = load("scripts/stock-first-core-components.py", "scoped_components_fixture")


@unittest.skipUnless(os.name == "posix" and os.geteuid() == 0, "root-owned Linux fixture")
class ScopedCoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.udisk = Path(self.tmp.name)
        self.app, self.source = self.udisk / "helper", self.udisk / "source"
        self.app.mkdir(mode=0o700)
        self.source.mkdir(mode=0o700)
        settings = {
            "SOURCE_COMPONENTS": {"scripts/a.py": "scripts/a.py",
                                  "scripts/b.py": "scripts/b.py",
                                  "scripts/c.py": "scripts/c.py"},
            "APPROVED_DIR": "references/approved-v3", "REFERENCE_FILES": ("base",),
            "CANDIDATE_DIR": "review-candidate", "CANDIDATE_FILES": ("candidate",),
            "verify_retained_recovery": lambda *_: True, "run_checker": lambda *_a, **_k: 0,
        }
        for name, value in settings.items():
            patch = mock.patch.object(core, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        def put(root, relative, data, mode):
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            core.write_exclusive(str(path), data, mode)
        for name in ("a", "b"):
            put(self.app, "scripts/" + name + ".py", b"old = 1\n", 0o700)
        for name in ("a", "b", "c"):
            put(self.source, "scripts/" + name + ".py", b"new = 2\n", 0o600)
        for path in ("references/approved-v3/base", "review-candidate/candidate"):
            put(self.app, path, b"reference", 0o600)
        put(self.app, "features/example/owned", b"payload", 0o600)
        put(self.app, "features/example/unregistered", b"preserve", 0o600)
        paths = ("scripts/a.py", "scripts/b.py", "references/approved-v3/base",
                 "review-candidate/candidate")
        self.prior = {"schema": 1, "transaction_state": "committed", "features": {
            core.CORE_FEATURE_ID: {"version": "0.3.81-dev", "transaction_state": "committed",
                                   "owned_paths": [core._registry_entry(str(self.app), p)
                                                   for p in paths]},
            "example": {"version": "1", "transaction_state": "disabled",
                        "owned_paths": [core._registry_entry(str(self.app), "features/example/owned")]}}}
        core.write_exclusive(str(self.app / core.REGISTRY_NAME), core.canonical(self.prior))
        self.hashes = {p: hashlib.sha256((self.source / p).read_bytes()).hexdigest()
                       for p in core.SOURCE_COMPONENTS}
        self.prepared = components.prepare(core, str(self.app), str(self.source),
                                           self.prior, self.hashes)

    def publish(self, hook=None):
        replacement, old, new, changed = self.prepared
        components.publish(core, str(self.udisk), str(self.app), str(self.source), self.prior,
                           replacement, old, new, changed, set(), lambda *_: True,
                           hook=hook, recovery_key="a" * 64, build_fingerprint="b" * 64)

    def interrupted(self):
        def stop(phase):
            if phase == "registry-published":
                raise RuntimeError("power loss")
        with mock.patch.object(components, "recover", side_effect=RuntimeError("power loss")):
            with self.assertRaisesRegex(RuntimeError, "power loss"):
                self.publish(stop)

    def test_scoped_publication_preserves_optional_files(self):
        payload = self.app / "features/example/owned"
        inode = payload.stat().st_ino
        self.publish()
        self.assertEqual(payload.stat().st_ino, inode)
        self.assertEqual((payload.parent / "unregistered").read_bytes(), b"preserve")
        registry = json.loads((self.app / core.REGISTRY_NAME).read_bytes())
        self.assertEqual(registry["features"]["example"], self.prior["features"]["example"])
        self.assertEqual((self.app / "scripts/c.py").read_bytes(), b"new = 2\n")
        self.assertFalse((self.udisk / core.CORE_UPDATE_JOURNAL).exists())

    def test_sparse_modular_sources_require_owned_unchanged_files_and_stable_staging(self):
        source_a = self.source / "scripts/a.py"
        source_a.unlink()
        hashes = dict(self.hashes)
        hashes["scripts/a.py"] = hashlib.sha256((self.app / "scripts/a.py").read_bytes()).hexdigest()
        identity = hashlib.sha256(core.canonical(sorted(hashes.items()))).hexdigest()
        paths, _size, revalidate, _hashes = core._modular_core_sources(
            str(self.source), str(self.app), hashes, identity)
        self.assertEqual(paths["scripts/a.py"], str(self.app / "scripts/a.py"))
        self.assertEqual(paths["scripts/b.py"], str(self.source / "scripts/b.py"))
        revalidate()
        (self.source / "scripts/b.py").write_bytes(b"changed after verification")
        with self.assertRaisesRegex(RuntimeError, "changed during preflight"):
            revalidate()
        with self.assertRaisesRegex(RuntimeError, "inventory differs"):
            core._modular_core_sources(str(self.source), str(self.app), hashes, "0" * 64)

    def test_legacy_full_tree_is_bound_to_the_same_component_digest(self):
        identity = hashlib.sha256(core.canonical(sorted(self.hashes.items()))).hexdigest()
        paths, _size, revalidate, hashes = core._modular_core_sources(
            str(self.source), str(self.app), None, identity)
        self.assertEqual(hashes, self.hashes)
        self.assertEqual(set(paths), set(self.hashes))
        revalidate()
        with self.assertRaisesRegex(RuntimeError, "inventory differs"):
            core._modular_core_sources(str(self.source), str(self.app), None, "0" * 64)

    def test_recovery_can_resume_after_its_own_interruption(self):
        self.interrupted()
        def stop(phase):
            if phase == "component-restored":
                raise RuntimeError("interrupted recovery")
        with self.assertRaisesRegex(RuntimeError, "interrupted recovery"):
            components.recover(core, str(self.udisk), str(self.app), hook=stop)
        self.assertTrue(components.recover(core, str(self.udisk), str(self.app)))
        self.assertEqual(json.loads((self.app / core.REGISTRY_NAME).read_bytes()), self.prior)
        self.assertEqual((self.app / "scripts/a.py").read_bytes(), b"old = 1\n")
        self.assertFalse((self.app / "scripts/c.py").exists())

    def test_recovery_refuses_unrelated_core_changes(self):
        self.interrupted()
        core_path = self.app / "scripts/a.py"
        core_path.write_bytes(b"unexpected = 3\n")
        with self.assertRaisesRegex(RuntimeError, "outside the transaction"):
            components.recover(core, str(self.udisk), str(self.app))
        self.assertEqual(core_path.read_bytes(), b"unexpected = 3\n")
        self.assertTrue((self.udisk / core.CORE_UPDATE_JOURNAL).exists())

    def test_equal_bytes_do_not_adopt_an_unowned_destination(self):
        destination = self.app / "scripts/c.py"
        core.write_exclusive(str(destination), b"new = 2\n", 0o700)
        with self.assertRaisesRegex(RuntimeError, "unowned core destination"):
            self.publish()
        self.assertEqual(destination.read_bytes(), b"new = 2\n")
        self.assertFalse((self.udisk / core.CORE_UPDATE_JOURNAL).exists())

    def test_transaction_evidence_rejects_changed_files_and_snapshots(self):
        evidence = {}
        components.verify_core(core, str(self.app), self.prior, evidence=evidence)
        with mock.patch.object(components, "_read", wraps=components._read) as read:
            components.verify_core(core, str(self.app), self.prior, evidence=evidence)
            read.assert_not_called()
        (self.app / "scripts/a.py").write_bytes(b"unexpected = 3\n")
        with self.assertRaisesRegex(RuntimeError, "owned core component changed"):
            components.verify_core(core, str(self.app), self.prior, evidence=evidence)

        source = self.udisk / "snapshot"
        core.write_exclusive(str(source), b"verified")
        stamps = {}
        data = components._read(core, str(source), 0o600, stamps=stamps)
        snapshots = {str(source): (0o600, hashlib.sha256(data).hexdigest(),
                                   stamps[str(source)])}
        source.write_bytes(b"changed")
        with self.assertRaisesRegex(RuntimeError, "snapshot changed"):
            components._move_snapshot(core, str(source), str(self.udisk / "target"),
                                      0o600, hashlib.sha256(data).hexdigest(),
                                      evidence=snapshots)
        self.assertTrue(source.exists())

    def test_prepared_snapshot_change_blocks_publication(self):
        def tamper(phase):
            if phase == "journal-published":
                stage = next(path for path in self.udisk.glob(".stock-first-core-*") if path.is_dir())
                (stage / "new-0000").write_bytes(b"changed after staging")
        with self.assertRaisesRegex(RuntimeError, "snapshot changed"):
            self.publish(tamper)
        self.assertEqual((self.app / "scripts/a.py").read_bytes(), b"old = 1\n")

    def test_captured_previous_bytes_require_unchanged_live_identity(self):
        evidence = {}
        plan = components.prepare(core, str(self.app), str(self.source), self.prior,
                                  self.hashes, evidence=evidence)
        self.assertIn("scripts/a.py", evidence["previous_bytes"])
        (self.app / "scripts/a.py").write_bytes(b"changed = 3\n")
        with self.assertRaisesRegex(RuntimeError, "changed before staging"):
            components.publish(core, str(self.udisk), str(self.app), str(self.source), self.prior,
                               *plan, set(), lambda *_: True, recovery_key="a" * 64,
                               build_fingerprint="b" * 64, core_evidence=evidence)
        self.assertEqual((self.app / "scripts/a.py").read_bytes(), b"changed = 3\n")

    def test_publication_syncs_component_directories_before_registry(self):
        events = []
        sync = core._sync_directory
        def record(path):
            events.append(("sync", str(path)))
            sync(path)
        def phase(name):
            events.append((name, None))
        with mock.patch.object(core, "_sync_directory", side_effect=record):
            self.publish(phase)
        registry = events.index(("registry-published", None))
        components_done = max(i for i, event in enumerate(events[:registry])
                              if event[0] == "component-published")
        self.assertIn(("sync", str(self.app / "scripts")),
                      events[components_done:registry])


if __name__ == "__main__":
    unittest.main()
