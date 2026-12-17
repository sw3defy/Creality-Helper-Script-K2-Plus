"""Focused tests for transaction-scoped work reuse and menu output."""

import hashlib
import importlib.util
import io
import os
import pathlib
import shutil
import tempfile
import types
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]


def load(relative, name):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


core = load("scripts/stock-first-bootstrap.py", "critical_path_core")
ui_module = load("scripts/stock-first-ui.py", "critical_path_ui")


class CountingOutput(io.StringIO):
    def __init__(self):
        super().__init__()
        self.writes = 0
        self.flushes = 0

    def write(self, text):
        self.writes += 1
        return super().write(text)

    def flush(self):
        self.flushes += 1
        return super().flush()


class CriticalPathTests(unittest.TestCase):
    def test_menu_publishes_prompt_before_observations_and_input(self):
        output = CountingOutput()
        observed = []

        def observe():
            observed.append("prompt" if output.getvalue().endswith(
                "Select an option: ") else "missing")
            self.assertEqual((output.writes, output.flushes), (2, 2))
            self.assertIsNotNone(ui.last_menu_ready_at)

        def read():
            self.assertEqual(observed, ["prompt"])
            return "0"

        ui = ui_module.TerminalUI(output, io.StringIO(), input_fn=read, width=70)
        self.assertEqual(ui.menu({"version": "fixture"}, on_prompt=observe), 0)
        self.assertIn("05) Camera Support", output.getvalue())
        ui.line("after")
        self.assertEqual((output.writes, output.flushes), (3, 3))

    def test_menu_render_failure_does_not_leave_output_buffered(self):
        output = CountingOutput()
        ui = ui_module.TerminalUI(output, io.StringIO())
        with mock.patch.object(ui, "_render_menu", side_effect=ValueError("fixture")):
            with self.assertRaises(ValueError):
                ui.menu({})
        ui.line("visible")
        self.assertEqual(output.getvalue(), "visible\n")

    @unittest.skipUnless(os.name == "posix" and os.geteuid() == 0,
                         "requires root-owned Linux fixture")
    def test_install_snapshot_checks_layout_in_one_walk(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = pathlib.Path(temporary)
            (root / "bin").mkdir(mode=0o700)
            owned = root / "bin" / "a.py"
            owned.write_bytes(b"fixture")
            owned.chmod(0o600)
            registry = {"schema": 1, "transaction_state": "committed",
                        "features": {"stock-first-core": {
                            "version": core.APP_VERSION, "transaction_state": "committed",
                            "owned_paths": [{"path": "bin/a.py",
                                             "sha256": hashlib.sha256(b"fixture").hexdigest(),
                                             "mode": 0o600, "uid": 0, "gid": 0}]}}}
            reg = root / core.REGISTRY_NAME
            reg.write_bytes(core.canonical(registry))
            reg.chmod(0o600)
            with mock.patch.object(core.os, "walk", wraps=os.walk) as walk:
                actual, identity = core._verify_install_snapshot(str(root))
            self.assertEqual(walk.call_count, 1)
            self.assertEqual(actual, registry)
            self.assertEqual(identity, core._update_tree_metadata_identity(str(root)))
            (root / "unexpected").write_bytes(b"unowned")
            with self.assertRaises(RuntimeError):
                core._verify_install_snapshot(str(root))
            (root / "unexpected").unlink()
            owned.write_bytes(b"changed")
            with self.assertRaises(RuntimeError):
                core._verify_install_snapshot(str(root))

    @unittest.skipUnless(os.name == "posix" and os.geteuid() == 0,
                         "requires root-owned Linux fixture")
    def test_package_identity_includes_size_and_detects_changes(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = pathlib.Path(temporary)
            (root / "scripts").mkdir(mode=0o700)
            path = root / "scripts" / "one.py"
            path.write_bytes(b"first")
            path.chmod(0o600)
            with mock.patch.object(core, "SOURCE_COMPONENTS", {"scripts/one.py": "one"}):
                identity, size = core._source_component_identity(str(root), include_size=True)
                self.assertEqual(size, 5)
                self.assertEqual(identity, core._source_component_identity(str(root)))
                path.write_bytes(b"second")
                self.assertNotEqual(identity, core._source_component_identity(str(root)))

    @unittest.skipUnless(os.name == "posix" and os.geteuid() == 0,
                         "requires root-owned Linux fixture")
    def test_recovery_metadata_reuses_verified_source_without_rewalking(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = pathlib.Path(temporary)
            for relative in core.SOURCE_COMPONENTS:
                target = root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / relative, target)
                target.chmod(0o600)
            for directory, _dirs, _files in os.walk(root):
                os.chmod(directory, 0o700)
            identity = core._source_component_identity(str(root))
            _digest, hashes = core._source_package_digest(str(root), return_records=True)
            with mock.patch.object(core, "reject_symlink_components",
                                   wraps=core.reject_symlink_components) as strict:
                expected = core._validate_recovery_package(str(root), source_digests=hashes)
            with mock.patch.object(core, "reject_symlink_components",
                                   wraps=core.reject_symlink_components) as scoped:
                actual = core._validate_recovery_package(
                    str(root), source_digests=hashes, source_metadata_verified=True)
            self.assertEqual(actual, expected)
            self.assertLess(scoped.call_count, strict.call_count)
            self.assertEqual(core._source_component_identity(str(root)), identity)
            with self.assertRaises(RuntimeError):
                core._validate_recovery_package(str(root), source_metadata_verified=True)

    def test_syntax_check_does_not_read_non_code_components(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = pathlib.Path(temporary)
            (root / "one.py").write_text("value = 1\n")
            (root / "two.sh").write_text("exit 0\n")
            components = {"one.py": "one", "two.sh": "two", "absent.json": "three"}
            with mock.patch.object(core, "SOURCE_COMPONENTS", components):
                core._verify_source_syntax(str(root))

    def test_concurrent_health_uses_one_bootstrap_and_separate_profiles(self):
        features = {}
        for feature in ("fluidd", "mainsail", "camera"):
            features[feature] = {"transaction_state": "active", "service_resources": [
                {"path": "/etc/init.d/stock-first-" + feature}]}
        registry = {"features": features}
        loaded, checked = [], []
        token = object()

        def execute(service):
            service.SCOPED_POST_TRANSACTION_HEALTH = True
            service.configure_feature = lambda feature: setattr(service, "feature", feature)
            def load_bootstrap(_root):
                loaded.append(token)
                return token
            service._load_bootstrap_module = load_bootstrap
            def health(_root, bootstrap, **_kwargs):
                checked.append((service.feature, bootstrap))
                return True
            service.procd_health = health

        fake_util = types.SimpleNamespace(
            spec_from_file_location=lambda *_args: types.SimpleNamespace(
                loader=types.SimpleNamespace(exec_module=execute)),
            module_from_spec=lambda _spec: types.SimpleNamespace())
        mount = {"device": 1}
        with mock.patch.object(core, "importlib", types.SimpleNamespace(util=fake_util)), \
                mock.patch.object(core, "secure_file"), \
                mock.patch.object(core, "load_json_unique", return_value=registry), \
                mock.patch.object(core, "validate_registry_data"), \
                mock.patch.object(core, "_update_mount_identity", return_value=mount):
            core.manage_registered_addon_services(
                registry, "verify", install_root="/synthetic/stock-first-helper",
                verified_registry=registry, verified_mount_identity=mount)
        self.assertEqual(loaded, [token])
        self.assertEqual({name for name, value in checked if value is token},
                         {"fluidd", "mainsail", "camera"})


if __name__ == "__main__":
    unittest.main()
