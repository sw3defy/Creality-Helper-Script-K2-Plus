"""Focused checks for transactional staging and reused feature inventories."""

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


core = load("performance_core", "scripts/stock-first-bootstrap.py")
recovery = load("performance_recovery", "scripts/stock-first-recovery.py")
package = load("performance_package", "scripts/stock-first-companion-package.py")
companions = load("performance_companions", "scripts/stock-first-companions.py")


@unittest.skipUnless(sys.platform.startswith("linux") and os.geteuid() == 0,
                     "requires Linux root-owned synthetic storage")
class PerformanceStagingTests(unittest.TestCase):
    def test_prepared_tree_is_verified_and_changed_content_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            stage = root / ".stock-first-companion-fixture"
            tree = stage / "tree"
            parent = root / "destination"
            tree.mkdir(parents=True, mode=0o700)
            stage.chmod(0o700)
            parent.mkdir(mode=0o700)
            source = tree / "runtime/bin/python3.11"
            source.parent.mkdir(parents=True, mode=0o700)
            source.write_bytes(b"fixture")
            source.chmod(0o700)
            files = {"features/mobileraker/runtime/bin/python3.11": (
                source, hashlib.sha256(b"fixture").hexdigest(), 0o700)}
            entries, stamps, mount = recovery._stage_companion_tree(
                files, stage, root, "mobileraker", parent, core)
            self.assertEqual(len(entries), 1)
            self.assertEqual(mount, core._update_mount_identity(parent))
            published = parent / "published"
            tree.rename(published)
            self.assertEqual(stamps[next(iter(files))],
                             recovery._payload_stamp((published / "runtime/bin/python3.11").stat()))
            (published / "runtime/bin/python3.11").write_bytes(b"changed")
            self.assertNotEqual(stamps[next(iter(files))],
                                recovery._payload_stamp((published / "runtime/bin/python3.11").stat()))

    def test_prepared_tree_rejects_unowned_files_and_bad_digest(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            stage = root / ".stock-first-companion-fixture"
            tree = stage / "tree"
            parent = root / "destination"
            tree.mkdir(parents=True, mode=0o700)
            stage.chmod(0o700)
            parent.mkdir(mode=0o700)
            source = tree / "server.py"
            source.write_bytes(b"fixture")
            source.chmod(0o600)
            files = {"features/mobileraker/server.py": (source, "0" * 64, 0o600)}
            with self.assertRaises(recovery.RecoveryError):
                recovery._stage_companion_tree(files, stage, root, "mobileraker", parent, core)
            files[next(iter(files))] = (source, hashlib.sha256(b"fixture").hexdigest(), 0o600)
            (tree / "unowned").write_bytes(b"unexpected")
            with self.assertRaises(recovery.RecoveryError):
                recovery._stage_companion_tree(files, stage, root, "mobileraker", parent, core)

    def test_feature_snapshot_matches_independent_tree_identity(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            feature = root / "features/mobileraker/runtime"
            feature.mkdir(parents=True, mode=0o700)
            for path in (root, root / "features", root / "features/mobileraker", feature):
                path.chmod(0o700)
            source = feature / "file"
            source.write_bytes(b"fixture")
            source.chmod(0o600)
            relative = "features/mobileraker/runtime/file"
            registry = {"features": {"mobileraker": {"owned_paths": [
                {"path": relative, "sha256": hashlib.sha256(b"fixture").hexdigest()}]}}}
            snapshot = {}
            core._update_tree_metadata_identity(str(root), snapshot=snapshot)
            tree, metadata = core._feature_snapshot_from_install(str(root), registry, snapshot)
            self.assertEqual(tree, core._feature_tree_digest(
                str(root / "features"), verified_file_digests={
                    "mobileraker/runtime/file": hashlib.sha256(b"fixture").hexdigest()}))
            self.assertEqual(metadata, core._update_tree_metadata_identity(str(root / "features")))


    def test_startup_handoff_requires_live_lock_and_matching_registry(self):
        from unittest import mock
        service = load("performance_service", "scripts/stock-first-feature-service.py")
        with tempfile.TemporaryDirectory() as temp, service.feature_profile("mobileraker"):
            root = Path(temp)
            ticket_path = str(root / "startup.json")
            registry = {"features": {"mobileraker": {"version": "fixture"}}}
            evidence = {"mount": core._update_mount_identity(str(root)),
                        "stamps": {"features/mobileraker/server.py": (1,) * 9}}
            with mock.patch.object(service, "_startup_evidence_path", return_value=ticket_path):
                with core.operation_lock(str(root)):
                    ticket = service._publish_startup_evidence(core, "mobileraker", registry, evidence)
                    self.assertIsNotNone(ticket)
                    self.assertEqual(service._startup_evidence(core, str(root / "app"), registry)[0],
                                     evidence["stamps"])
                    self.assertIsNone(service._startup_evidence(core, str(root / "app"), {}))
                self.assertIsNone(service._startup_evidence(core, str(root / "app"), registry))
                service._remove_startup_evidence(ticket)
                self.assertFalse(Path(ticket_path).exists())

    def test_unchanged_companion_package_matches_only_pinned_inputs(self):
        feature = "mobileraker"
        source = lambda name: (ROOT / "tools/companion-build/mobileraker-lock.json"
                               if name.endswith("-lock.json") else ROOT / name)
        lock = json.loads(source("scripts/companion-mobileraker-lock.json").read_text())
        manifest, identity = companions.package_identity(feature, lock)
        manifest.update(version="1.0.0", package_sha256=identity)
        manifest_bytes = json.dumps(manifest, sort_keys=True).encode() + b"\n"
        runner = source("scripts/stock-first-companion-runner.py").read_bytes()
        entries = [{"path": "features/" + feature + "/" + name,
                    "sha256": hashlib.sha256(data).hexdigest()}
                   for name, data in (("manifest.json", manifest_bytes), ("server.py", runner))]
        registry = {"features": {feature: {"version": "1.0.0", "owned_paths": entries}}}
        self.assertTrue(package.installed_package_matches(feature, registry, companions, source))
        entries[1]["sha256"] = "0" * 64
        self.assertFalse(package.installed_package_matches(feature, registry, companions, source))

    def test_runtime_reuse_checks_manifest_and_file_content(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            app = root / "app"
            app.mkdir(mode=0o700)
            feature = "octoeverywhere"
            lock = json.loads((ROOT / "tools/companion-build/octoeverywhere-lock.json").read_text())
            manifest, identity = companions.package_identity(feature, lock)
            manifest.update(version="1.0.0", package_sha256=identity)
            files = {"manifest.json": json.dumps(manifest, sort_keys=True).encode() + b"\n",
                     "runtime/bin/python3.11": b"interpreter",
                     "runtime/lib/python3.11/os.py": b"stdlib",
                     "runtime/lib/python3.11/site-packages/other.py": b"not shared"}
            entries = []
            for name, data in files.items():
                relative = "features/" + feature + "/" + name
                path = app / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
                path.chmod(0o700 if name == "runtime/bin/python3.11" else 0o600)
                entries.append({"path": relative, "sha256": hashlib.sha256(data).hexdigest(),
                                "mode": path.stat().st_mode & 0o777, "uid": 0, "gid": 0})
            registry = {"features": {feature: {"owned_paths": entries}}}
            path = app / core.REGISTRY_NAME
            path.write_text(json.dumps(registry))
            path.chmod(0o600)
            source = lambda _name: ROOT / "tools/companion-build/octoeverywhere-lock.json"
            dest = root / "new"
            dest.mkdir()
            result = package._reuse_runtime("mobileraker", app, dest, registry, companions, core, source)
            self.assertEqual(set(result), {"bin/python3.11", "lib/python3.11/os.py"})
            (app / ("features/" + feature + "/runtime/lib/python3.11/os.py")).write_bytes(b"tampered")
            with self.assertRaises(ValueError):
                package._reuse_runtime("mobileraker", app, root / "other", registry, companions, core, source)

    def test_staged_registry_rejects_changes_after_hashing(self):
        from unittest import mock
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            root.chmod(0o700)
            target = root / "owned.py"
            target.write_bytes(b"original")
            target.chmod(0o600)
            stamps = {}
            entry = core._registry_entry(str(root), "owned.py", verified_stamps=stamps)
            registry = {"features": {"stock-first-core": {"owned_paths": [entry]}}}
            path = root / core.REGISTRY_NAME
            path.write_bytes(core.canonical(registry))
            path.chmod(0o600)
            with mock.patch.object(core, "validate_registry_data"), mock.patch.object(
                    core, "validate_install_layout"):
                self.assertTrue(core._verify_staged_update_tree(
                    str(root), verified_registry=registry, verified_stamps=stamps))
                target.write_bytes(b"modified")
                with self.assertRaisesRegex(RuntimeError, "changed after verification"):
                    core._verify_staged_update_tree(
                        str(root), verified_registry=registry, verified_stamps=stamps)
