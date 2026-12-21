"""Focused tests for transaction-bound stock evidence and menu presentation."""

import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import stat
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]


def load(relative, name):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


checker = load("scripts/integrity/stock-integrity-check.py", "scoped_checker")
menu = load("scripts/stock-first-menu.py", "scoped_menu")
bootstrap = load("scripts/stock-first-bootstrap.py", "scoped_bootstrap")


class ScopedArchitectureTests(unittest.TestCase):
    @unittest.skipUnless(os.name == "posix", "Linux mount identity fixture")
    def test_immutable_fluidd_view_requires_same_readonly_rom_and_no_submounts(self):
        mounts = load("scripts/stock-first-mounts.py", "immutable_fixture_mounts")
        root = "/mnt/UDISK/.stock-first-fluidd-native-view"
        table = ("2 1 0:1 / /rom ro - squashfs /dev/root ro\n"
                 "3 1 0:1 /usr/share/fluidd " + root + " ro - squashfs /dev/root ro\n")
        directory = SimpleNamespace(st_mode=stat.S_IFDIR | 0o755, st_dev=1, st_ino=2)
        with mock.patch.object(checker.os.path, "realpath", side_effect=lambda p: p), \
             mock.patch.object(checker.os, "statvfs", return_value=SimpleNamespace(f_flag=os.ST_RDONLY)), \
             mock.patch.object(checker.os, "lstat", return_value=directory):
            self.assertIsNotNone(checker._immutable_fluidd_view_identity(root, mounts, table))
            self.assertIsNone(checker._immutable_fluidd_view_identity(
                root, mounts, table.replace("squashfs", "ext4")))
            nested = "4 3 0:2 / " + root + "/assets ro - tmpfs tmpfs ro\n"
            self.assertIsNone(checker._immutable_fluidd_view_identity(root, mounts, table + nested))
            with mock.patch.object(checker.os, "lstat", side_effect=[directory,
                    SimpleNamespace(st_mode=stat.S_IFDIR | 0o755, st_dev=1, st_ino=3)]):
                self.assertIsNone(checker._immutable_fluidd_view_identity(root, mounts, table))

    @unittest.skipUnless(os.name == "posix", "selectable pipe fixture")
    def test_menu_refresh_shows_observations_and_prioritizes_entered_input(self):
        ui_module = load("scripts/stock-first-ui.py", "refresh_fixture_ui")
        read_fd, write_fd = os.pipe()
        with os.fdopen(read_fd, "r") as stream:
            try:
                output = io.StringIO()
                ui = ui_module.TerminalUI(output=output, input_stream=stream, color=False)
                ui.interactive = True
                ui.menu_refresh = lambda: ({"state": "STANDBY", "cfs": {"status": "CONNECTED"}}, {})
                ui._refresh_menu_while_waiting()
                self.assertIn("STANDBY", output.getvalue())
                self.assertIn("Disable All Add-ons (Stock Mode)", output.getvalue())
                self.assertIn("Uninstall Helper Script and Restore Stock", output.getvalue())
                os.write(write_fd, b"0\n")
                ui.menu_refresh = mock.Mock()
                ui._refresh_menu_while_waiting()
                ui.menu_refresh.assert_not_called()
            finally:
                os.close(write_fd)

    @unittest.skipUnless(os.name == "posix" and os.geteuid() == 0,
                         "requires root-owned Linux fixture")
    def test_core_clone_is_independent_and_falls_back_when_unsupported(self):
        import errno
        import fcntl
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source, target = root / "source", root / "target"
            source.write_bytes(b"verified core")
            source.chmod(0o700)
            snapshot = {}
            bootstrap._update_tree_metadata_identity(str(root), snapshot=snapshot)
            entry = next(item for item in snapshot["records"] if item["path"] == "source")
            def clone(destination, _request, origin):
                os.write(destination, os.read(origin, 1024))
            with mock.patch.object(fcntl, "ioctl", side_effect=clone):
                self.assertTrue(bootstrap._clone_unchanged_core_file(
                    str(source), str(target), entry))
            self.assertNotEqual(source.stat().st_ino, target.stat().st_ino)
            target.unlink()
            with mock.patch.object(fcntl, "ioctl", side_effect=OSError(errno.EOPNOTSUPP, "unsupported")):
                self.assertFalse(bootstrap._clone_unchanged_core_file(
                    str(source), str(target), entry))
            self.assertFalse(target.exists())
            source.write_bytes(b"changed")
            with self.assertRaisesRegex(RuntimeError, "changed before cloning"):
                bootstrap._clone_unchanged_core_file(str(source), str(target), entry)

    @unittest.skipUnless(os.name == "posix" and os.geteuid() == 0,
                         "requires root-owned Linux fixture")
    def test_locked_snapshot_revalidation_detects_files_and_new_entries(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            root.chmod(0o700)
            sub = root / "scripts"
            sub.mkdir(mode=0o700)
            file = sub / "owned.py"
            file.write_bytes(b"original")
            file.chmod(0o600)
            snapshot = {}
            bootstrap._update_tree_metadata_identity(str(root), snapshot=snapshot)
            self.assertTrue(bootstrap._revalidate_update_snapshot(str(root), snapshot))
            file.write_bytes(b"modified")
            self.assertFalse(bootstrap._revalidate_update_snapshot(str(root), snapshot))
            snapshot = {}
            bootstrap._update_tree_metadata_identity(str(root), snapshot=snapshot)
            (sub / "unexpected").write_bytes(b"new")
            self.assertFalse(bootstrap._revalidate_update_snapshot(str(root), snapshot))

    @unittest.skipUnless(os.name == "posix" and os.geteuid() == 0, "root-owned package fixture")
    def test_incoming_identity_detects_replacement_and_rejects_unsafe_paths(self):
        with tempfile.TemporaryDirectory() as temporary, mock.patch.object(
                bootstrap, "SOURCE_COMPONENTS", {"scripts/example.py": "scripts/example.py"}):
            root = Path(temporary)
            (root / "scripts").mkdir(mode=0o700)
            path = root / "scripts" / "example.py"
            path.write_bytes(b"first")
            path.chmod(0o600)
            before = bootstrap._source_component_identity(str(root))
            self.assertEqual(before, bootstrap._source_component_identity(str(root)))
            path.write_bytes(b"other")
            self.assertNotEqual(before, bootstrap._source_component_identity(str(root)))
            path.unlink()
            path.symlink_to(root / "missing")
            with self.assertRaises(RuntimeError):
                bootstrap._source_component_identity(str(root))
            with mock.patch.object(bootstrap, "SOURCE_COMPONENTS", {"../escape": "escape"}):
                with self.assertRaisesRegex(RuntimeError, "path is unsafe"):
                    bootstrap._source_component_identity(str(root))

    def test_fast_menu_does_not_load_the_operation_engine_on_exit(self):
        ui = mock.Mock()
        ui_module = mock.Mock()
        ui_module.FEATURES = {3: "Fluidd", 26: "Installed features"}
        ui_module.TerminalUI.return_value = ui
        def first_prompt(_info, _statuses, *, on_prompt):
            presentation.assert_not_called()
            on_prompt()
            return 0
        ui.menu.side_effect = first_prompt
        with mock.patch.object(menu, "load_installed", return_value=ui_module) as load_ui, \
             mock.patch.object(menu, "_presentation_registry", return_value={
                 "features": {"stock-first-core": {"version": "test"}}}) as presentation, \
             mock.patch("threading.Thread"), \
             mock.patch.object(menu, "_presentation_statuses", return_value={}):
            self.assertEqual(menu.run_fast("/fixture"), 0)
        self.assertEqual(load_ui.call_count, 1)
        self.assertEqual(ui.menu.call_args.args[0]["state"], "PENDING")

    def test_deferred_site_initialization_precedes_operation_engine(self):
        import site
        events = []
        with mock.patch.object(menu.sys, "flags", mock.Mock(no_site=1)), \
             mock.patch.object(site, "main", side_effect=lambda: events.append("site")), \
             mock.patch.object(menu, "load_installed", side_effect=lambda *_: events.append("engine")):
            menu._load_operation_engine("/fixture")
        self.assertEqual(events, ["site", "engine"])

    def test_submenu_cancel_never_loads_the_engine_and_stale_choice_is_rejected(self):
        ui = mock.Mock()
        ui.menu.side_effect = [3, 0]
        ui._read.return_value = "cancel"
        ui_module = mock.Mock()
        ui_module.FEATURES = {3: "Fluidd", 26: "Installed features"}
        ui_module.TerminalUI.return_value = ui
        registry = {"features": {"stock-first-core": {"version": "test"},
                                 "fluidd": {"transaction_state": "active"}}}
        with mock.patch.object(menu, "load_installed", return_value=ui_module) as load_ui, \
             mock.patch.object(menu, "_presentation_registry", return_value=registry), \
             mock.patch.object(menu, "_presentation_statuses", return_value={}):
            self.assertEqual(menu.run_fast("/fixture", bootstrap_module=mock.Mock()), 0)
        self.assertEqual(load_ui.call_count, 1)
        with self.assertRaisesRegex(RuntimeError, "state changed"):
            menu._choose_frontend_action(ui, "fluidd", "disabled", ("active", "disable"))

    def test_menu_observations_do_not_delay_first_prompt_or_load_for_listing(self):
        ui, ui_module, engine = mock.Mock(), mock.Mock(), mock.Mock()
        ui._read.return_value = "1"
        ui_module.FEATURES = {3: "Fluidd", 26: "Installed features"}
        ui_module.TerminalUI.return_value = ui
        engine.detect_menu_runtime.return_value = {
            "state": "standby", "cfs": {"status": "CONNECTED"}, "source": "LIVE_MOONRAKER"}
        engine.detect_device_identity.return_value = {"firmware": "fixture"}
        registry = {"features": {"stock-first-core": {"version": "test"}}}
        seen = []

        def menu_prompt(info, _statuses, *, on_prompt):
            seen.append(dict(info))
            on_prompt()
            return 26 if len(seen) == 1 else 0

        ui.menu.side_effect = menu_prompt
        with mock.patch.object(menu, "load_installed", return_value=ui_module), \
             mock.patch.object(menu, "_presentation_registry", return_value=registry), \
             mock.patch.object(menu, "_presentation_statuses", return_value={}), \
             mock.patch.object(menu, "_latest_integrity_record", return_value={}), \
             mock.patch("threading.Thread") as thread:
            thread.return_value.start.side_effect = lambda: thread.call_args.kwargs["target"]()
            self.assertEqual(menu.run_fast("/fixture", bootstrap_module=engine), 0)
        self.assertEqual(seen[0]["state"], "PENDING")
        self.assertEqual(seen[1]["state"], "standby")
        self.assertEqual(seen[1]["runtime_metadata_source"], "LAST_OBSERVED_MOONRAKER")
        thread.assert_called_once()

    def test_refresh_during_observation_runs_one_followup_without_blocking_prompt(self):
        entered, release, completed = (threading.Event() for _ in range(3))
        ui, ui_module, engine = mock.Mock(), mock.Mock(), mock.Mock()
        ui_module.FEATURES = {3: "Fluidd"}
        ui_module.TerminalUI.return_value = ui
        registry = {"features": {"stock-first-core": {"version": "test"}}}
        calls = []

        def runtime(**_kwargs):
            calls.append(1)
            if len(calls) == 1:
                entered.set()
                self.assertTrue(release.wait(5))
            return {"state": "STANDBY", "cfs": {"status": "CONNECTED"},
                    "source": "LIVE_MOONRAKER"}

        def prompt(_info, _statuses, *, on_prompt):
            on_prompt()
            if not release.is_set():
                self.assertTrue(entered.wait(5))
                return -1
            return 0

        def history(*_args):
            if len(calls) == 2:
                completed.set()
            return {}

        engine.detect_menu_runtime.side_effect = runtime
        engine.detect_ip_address.return_value = "192.0.2.1"
        engine.load_approved_identity.side_effect = RuntimeError("no reference")
        engine.detect_device_identity.return_value = {"firmware": "test"}
        prompt_count = []

        def prompts(*args, **kwargs):
            if prompt_count:
                release.set()
                self.assertTrue(completed.wait(5))
            prompt_count.append(1)
            return prompt(*args, **kwargs)

        ui.menu.side_effect = prompts
        with mock.patch.object(menu, "load_installed", return_value=ui_module), \
             mock.patch.object(menu, "_presentation_registry", return_value=registry), \
             mock.patch.object(menu, "_presentation_statuses", return_value={}), \
             mock.patch.object(menu, "_latest_integrity_record", side_effect=history):
            self.assertEqual(menu.run_fast("/fixture", bootstrap_module=engine), 0)
        self.assertEqual(len(calls), 2)
        engine.detect_device_identity.assert_called_with(None)

    def test_calibration_review_never_enables_native_execution(self):
        ui = mock.Mock()
        ui._read.side_effect = ["1", "0"]
        with mock.patch.object(menu, "_native_calibration_source_digest",
                               side_effect=lambda path: menu._K2_PUBLIC_CALIBRATION_FILES[path]):
            menu._calibration_menu_action(ui, "/fixture", mock.Mock())
        self.assertTrue(any("before a wrapper" in str(call) for call in ui.line.call_args_list))
        ui.confirm.assert_not_called()
        ui.status.assert_called()

    def test_scoped_rom_uses_approved_reference_and_live_extended_scope(self):
        firmware = {"/usr/share/klipper/klippy/a.py": {"sha256": "approved"}}
        with mock.patch.object(checker, "readonly_rom_identity", return_value=(1, 2)), \
             mock.patch.object(checker, "collect") as collect:
            result = checker.collect_scoped_rom_reference(firmware)
        self.assertEqual(result, firmware)
        self.assertEqual(collect.call_args.args[0], "/rom/etc/nginx")
        with mock.patch.object(checker, "readonly_rom_identity", side_effect=[(1, 2), (1, 3)]), \
             mock.patch.object(checker, "collect"):
            with self.assertRaisesRegex(RuntimeError, "ROM mount changed"):
                checker.collect_scoped_rom_reference(firmware)
        with mock.patch.object(checker, "readonly_rom_identity", return_value=None), \
             mock.patch.object(checker, "collect_rom_reference", return_value={"full": True}) as full:
            self.assertEqual(checker.collect_scoped_rom_reference(firmware), {"full": True})
            full.assert_called_once()

    def test_scoped_rom_reuses_only_the_same_readonly_mount(self):
        cache = {}
        firmware = {"/usr/share/klipper/klippy/a.py": {"sha256": "approved"}}

        def collect(_root, entries, _prefix):
            entries["/etc/nginx/nginx.conf"] = {"sha256": "rom"}

        with mock.patch.object(checker, "readonly_rom_identity", return_value=(1, 2)) as identity, \
             mock.patch.object(checker, "collect", side_effect=collect) as scan:
            first = checker.collect_scoped_rom_reference(firmware, cache)
            self.assertEqual(checker.collect_scoped_rom_reference(firmware, cache), first)
            self.assertEqual(scan.call_count, 1)
            identity.return_value = (1, 3)
            self.assertEqual(checker.collect_scoped_rom_reference(firmware, cache), first)
            self.assertEqual(scan.call_count, 2)

    def test_native_static_scope_excludes_configuration_and_services(self):
        root = "/usr/share/moonraker/"
        for path in ("component.py", "lib.so.2", "web/app.js", "web/font.woff2"):
            self.assertTrue(checker._native_code_path(root + path))
        for path in ("moonraker.conf", "database.db", "settings.json", "lib.so.conf"):
            self.assertFalse(checker._native_code_path(root + path))
        self.assertFalse(checker._native_code_path("/etc/init.d/native.py"))

    def test_baseline_parse_is_reused_only_after_live_digest_verification(self):
        with tempfile.TemporaryDirectory() as temporary, \
             mock.patch.object(checker, "secure_reference"), \
             mock.patch.object(checker, "validate_reference_metadata") as validate:
            path = Path(temporary) / "baseline.json"
            checksum = Path(temporary) / "baseline.sha256"
            path.write_bytes(b'{"fixture":1}')
            checksum.write_text(hashlib.sha256(path.read_bytes()).hexdigest())
            cache = {}
            first = checker.approved_baseline(str(path), str(checksum), cache)
            self.assertIs(checker.approved_baseline(str(path), str(checksum), cache), first)
            validate.assert_called_once()
            path.write_bytes(b'{"fixture":2}')
            with self.assertRaisesRegex(RuntimeError, "checksum mismatch"):
                checker.approved_baseline(str(path), str(checksum), cache)

    @unittest.skipUnless(os.name == "posix", "descriptor-based Linux fixture")
    def test_reference_reuse_requires_unchanged_files_and_mount(self):
        with tempfile.TemporaryDirectory() as temporary, \
             mock.patch.object(checker, "secure_reference"), \
             mock.patch.object(checker, "validate_reference_metadata"):
            path = Path(temporary) / "baseline.json"
            checksum = Path(temporary) / "baseline.sha256"
            path.write_bytes(b'{"fixture":1}')
            checksum.write_text(hashlib.sha256(path.read_bytes()).hexdigest())
            cache = {}
            first = checker.approved_baseline(str(path), str(checksum), cache, (1, 2))
            with mock.patch.object(checker.os, "read", wraps=os.read) as read:
                self.assertIs(checker.approved_baseline(str(path), str(checksum), cache, (1, 2)), first)
                read.assert_not_called()
                checker.approved_baseline(str(path), str(checksum), cache, (1, 3))
                self.assertGreater(read.call_count, 0)
            path.write_bytes(b'{"fixture":2}')
            with self.assertRaisesRegex(RuntimeError, "checksum mismatch"):
                checker.approved_baseline(str(path), str(checksum), cache, (1, 3))

    @unittest.skipUnless(os.name == "posix", "descriptor-based Linux fixture")
    def test_presentation_reuses_only_verified_unchanged_files_on_same_mount(self):
        mounts = load("scripts/stock-first-mounts.py", "scoped_mounts")
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "assets").mkdir()
            file = root / "assets" / "app.js"
            file.write_bytes(b"first")
            expected = mounts.tree_digest(str(root))
            cache = {}
            verify = lambda mount: checker._presentation_tree_digest(
                str(root), expected, mounts, cache, mount)
            self.assertEqual(verify((1, 2)), expected)
            with mock.patch.object(checker.os, "read", wraps=os.read) as read:
                self.assertEqual(verify((1, 2)), expected)
                read.assert_not_called()
                self.assertEqual(verify((1, 3)), expected)
                self.assertGreater(read.call_count, 0)
            file.write_bytes(b"other")
            self.assertNotEqual(verify((1, 3)), expected)
            self.assertNotIn(str(root), cache)
            file.write_bytes(b"first")
            self.assertEqual(verify((1, 3)), expected)
            (root / "extra").write_bytes(b"unexpected")
            self.assertNotEqual(verify((1, 3)), expected)
            (root / "extra").unlink()
            (root / "link").symlink_to(file)
            with self.assertRaisesRegex(RuntimeError, "Links and special"):
                verify((1, 3))

    def test_inventory_live_bytes_are_checked_before_parse_reuse(self):
        with tempfile.TemporaryDirectory() as temporary, \
             mock.patch.object(checker, "secure_reference"), \
             mock.patch.object(checker, "CONFIG_ROOT", temporary):
            path = Path(temporary) / "inventory.json"
            checksum = Path(temporary) / "inventory.sha256"
            entries = {temporary: {"type": "directory", "mode": 0o700, "uid": 0, "gid": 0}}
            path.write_text(json.dumps(entries))
            checksum.write_text(hashlib.sha256(path.read_bytes()).hexdigest())
            cache = {}
            first = checker.approved_inventory(str(path), str(checksum), cache)
            self.assertIs(checker.approved_inventory(str(path), str(checksum), cache), first)
            path.write_text("{}")
            with self.assertRaisesRegex(RuntimeError, "checksum mismatch"):
                checker.approved_inventory(str(path), str(checksum), cache)

    @unittest.skipUnless(os.name == "posix", "descriptor-based Linux fixture")
    def test_reuse_requires_same_open_file_and_never_caches_configuration(self):
        with tempfile.TemporaryDirectory() as temporary, mock.patch.object(
                checker, "_native_code_path", side_effect=lambda p: p.endswith(".py")):
            root = Path(temporary)
            code, config = root / "code.py", root / "printer.cfg"
            code.write_bytes(b"first")
            config.write_bytes(b"config")
            rom = {}
            checker.collect(str(root), rom)
            cache = {}
            first = checker._transaction_code_evidence(cache, rom, (1, 2))
            checker.collect(str(root), {}, code_evidence=first)
            cache.update(identity=(1, 2), files=first["next"])
            self.assertIn(str(code), cache["files"])
            self.assertNotIn(str(config), cache["files"])
            second = checker._transaction_code_evidence(cache, rom, (1, 2))
            checker.collect(str(root), {}, code_evidence=second)
            self.assertEqual(second["reused"], 1)
            code.write_bytes(b"other")
            third = checker._transaction_code_evidence(cache, rom, (1, 2))
            actual = {}
            checker.collect(str(root), actual, code_evidence=third)
            self.assertEqual(third["reused"], 0)
            self.assertEqual(actual[str(code)]["sha256"], hashlib.sha256(b"other").hexdigest())
            self.assertNotIn(str(code), third["next"])
            self.assertEqual(checker._transaction_code_evidence(cache, rom, (1, 3))["previous"], {})
            self.assertIsNone(checker._transaction_code_evidence(cache, rom, None))

            # Core-only transactions also reuse unchanged configuration identities,
            # but a live change must still be hashed and included in the inventory.
            first = checker._transaction_code_evidence({}, rom, (1, 2))
            first["scope"] = "core"
            checker.collect(str(root), {}, code_evidence=first)
            cache = {"identity": (1, 2), "files": first["next"]}
            self.assertIn(str(config), cache["files"])
            config.write_bytes(b"changed")
            second = checker._transaction_code_evidence(cache, rom, (1, 2))
            second["scope"] = "core"
            actual = {}
            checker.collect(str(root), actual, code_evidence=second)
            self.assertEqual(second["reused"], 1)
            self.assertEqual(actual[str(config)]["sha256"], hashlib.sha256(b"changed").hexdigest())

    @unittest.skipUnless(os.name == "posix" and os.geteuid() == 0, "root-owned menu fixture")
    def test_menu_metadata_rejects_pending_journal_and_symlinks(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "install"
            root.mkdir(mode=0o700)
            registry = root / "ownership-registry.json"
            registry.write_text(json.dumps({"schema": 1, "transaction_state": "committed", "features": {}}))
            registry.chmod(0o600)
            self.assertEqual(menu._presentation_registry(str(root))["schema"], 1)
            journal = root.parent / ".stock-first-core-update-transaction.json"
            journal.touch()
            with self.assertRaisesRegex(RuntimeError, "interrupted transaction"):
                menu._presentation_registry(str(root))
            journal.unlink()
            registry.rename(root / "other")
            registry.symlink_to(root / "other")
            with self.assertRaises(OSError):
                menu._presentation_registry(str(root))

    @unittest.skipUnless(os.name == "posix" and os.geteuid() == 0, "root-owned menu fixture")
    def test_menu_module_rejects_insecure_parent_before_execution(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "install"
            root.mkdir(mode=0o700)
            scripts = root / "scripts"
            scripts.mkdir(mode=0o700)
            module = scripts / "fixture.py"
            module.write_text("value = 1\n")
            module.chmod(0o700)
            scripts.chmod(0o777)
            with self.assertRaisesRegex(RuntimeError, "directory permissions"):
                menu.load_installed(str(module), "unsafe_fixture")


if __name__ == "__main__":
    unittest.main()
