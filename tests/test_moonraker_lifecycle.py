#!/usr/bin/env python3
"""Option 1 integration tests on disposable Linux files with mocked services."""
import contextlib
import errno
import io
import json
import os
import subprocess
import stat
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import moonraker_activation as activation
import moonraker_install as install
import moonraker_lifecycle as lifecycle
import moonraker_remove_entry as removal
from moonraker_journal import prepare_backup
from moonraker_ownership import load
from moonraker_service_guard import firmware_guard


class Interrupted(BaseException):
    pass


class ServiceGuard(unittest.TestCase):
    def test_canonical_procd_native_updater_and_queue_guards(self):
        import moonraker_service_guard as guards

        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        service = root / "moonraker"
        service.touch()
        link = root / "S56moonraker"
        link.symlink_to(service)
        process = root / "123"
        process.mkdir()
        cmdline = process / "cmdline"
        cmdline.write_bytes(b"python\0/usr/share/moonraker/moonraker.py\0-c\0"
                            + guards.CONFIG.encode() + b"\0")
        components = []
        queue = []
        responses = {
            "/server/info": {"klippy_connected": True, "klippy_state": "ready",
                             "warnings": [], "failed_components": [], "components": components},
            "/printer/objects/query?print_stats": {"status": {"print_stats": {"state": "standby"}}},
            "/server/job_queue/status": {"queued_jobs": queue},
        }
        self.enterContext(patch.multiple(guards, SERVICE=service, STARTUP_LINK=link,
                                         PROC=root, api=responses.__getitem__))
        procd = self.enterContext(patch.object(guards.subprocess, "check_output"))
        procd.return_value = b'{"moonraker":{"instances":{"instance1":{"running":true,"pid":123}}}}'
        self.assertEqual(guards.guard(), "123")
        components.append("update_manager")
        with self.assertRaisesRegex(RuntimeError, "core protection"):
            guards.guard()
        components.clear()
        queue.append("pending")
        with self.assertRaisesRegex(RuntimeError, "empty queue"):
            guards.guard()
        queue.clear()
        procd.return_value = procd.return_value.replace(b"123", b"999")
        with self.assertRaisesRegex(RuntimeError, "procd instance"):
            guards.guard()
        cmdline.write_bytes(b"python\0/usr/share/moonraker/moonraker.py\0-c")
        with self.assertRaisesRegex(RuntimeError, "Unexpected active configuration"):
            guards.guard()


class StoragePreflight(unittest.TestCase):
    def setUp(self):
        self.mount = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.backups = self.mount / "helper-backups"
        self.registry = self.mount / "helper-script/.installed"
        self.registry.parent.mkdir()
        st_dev = self.mount.stat().st_dev
        self.device = SimpleNamespace(st_mode=stat.S_IFBLK, st_rdev=st_dev)
        numbers = f"{os.major(st_dev)}:{os.minor(st_dev)}"
        self.mountinfo = f"1 0 {numbers} / {self.mount} rw - ext4 /dev/fixture rw\n"
        original_stat = Path.stat
        def device_stat(path, *args, **kwargs):
            return self.device if str(path) == "/dev/by-name/UDISK" else original_stat(path, *args, **kwargs)
        self.enterContext(patch.object(Path, "stat", device_stat))
        self.enterContext(patch.object(Path, "read_text", lambda *_: self.mountinfo))
        self.stats = SimpleNamespace(f_flag=0, f_bavail=1024, f_frsize=4096)
        self.enterContext(patch.object(lifecycle.os, "statvfs", lambda _: self.stats))

    def test_rejects_missing_readonly_duplicate_and_wrong_device(self):
        original = self.mountinfo
        for entry in ("", original.replace("ext4", "tmpfs"), original + original,
                      original.replace(" rw", " ro"),
                      original + f"2 1 0:1 / {self.registry.parent} rw - ext4 /dev/other rw\n"):
            self.mountinfo = entry
            with self.assertRaises(RuntimeError):
                lifecycle.storage_preflight(self.backups, self.registry, create=True)
            self.assertFalse(self.backups.exists())
        self.mountinfo = original
        self.device.st_rdev = os.makedev(255, 255)
        with self.assertRaisesRegex(RuntimeError, "device does not match"):
            lifecycle.storage_preflight(self.backups, self.registry, create=True)
        self.assertFalse(self.backups.exists())

    def test_storage_capacity_and_durable_creation(self):
        self.stats.f_bavail = 0
        with self.assertRaisesRegex(RuntimeError, "available"):
            lifecycle.storage_preflight(self.backups, self.registry, create=True)
        self.assertFalse(self.backups.exists())
        self.stats.f_bavail = 1024
        with patch.object(lifecycle, "sync_directory") as sync:
            lifecycle.storage_preflight(self.backups, self.registry, create=True)
            sync.assert_called_once_with(self.mount)
            sync.reset_mock()
            lifecycle.storage_preflight(self.backups, self.registry)
            sync.assert_not_called()
        self.assertEqual(self.backups.stat().st_mode & 0o777, 0o700)

    def test_rejects_symlink_before_creating_backup_root(self):
        self.registry.parent.rmdir()
        self.registry.parent.symlink_to(self.mount)
        with self.assertRaisesRegex(RuntimeError, "symbolic link"):
            lifecycle.storage_preflight(self.backups, self.registry, create=True)
        self.assertFalse(self.backups.exists())


class Lifecycle(unittest.TestCase):
    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        self.base = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        self.root = self.base / "backups"
        self.root.mkdir()
        self.registry = self.base / ".installed"
        self.config = self.base / "moonraker.conf"
        self.module = self.base / "preprocess_cancellation.py"
        self.service = self.base / "moonraker"
        self.original = b"[file_manager]\nenable_object_processing: False\n"
        self.config.write_bytes(self.original)
        self.module.write_bytes(b"original")
        self.config.chmod(0o640)
        self.module.chmod(0o644)
        self.service.write_bytes(b"canonical service")
        self.protected_files = {}
        for name in ("go2rtc.yaml", "nginx.conf", "camera_watchdog.py", "box.cfg",
                     "gcode_macro.cfg", "printer.cfg", "user-moonraker.conf", "S56moonraker"):
            path = self.base / name
            data = ("protected fixture for " + name).encode()
            path.write_bytes(data)
            self.protected_files[path] = data
        self.protected = self.base / "go2rtc.yaml"
        self.components = []
        self.settings = {}
        self.processing = False
        self.restarts = []
        self.fail = []
        self.verified = stack.enter_context(patch.object(install, "functional_verify"))
        for module in (install, removal):
            stack.enter_context(patch.multiple(
                module, ROOT=self.root, REGISTRY=self.registry, CONFIG=self.config,
                MODULE=self.module, SERVICE=self.service, api=self.api, guard=lambda: None,
                firmware_guard=lambda: None, recover_service=self.restart,
                storage_preflight=lambda *args, **kwargs: None,
            ))
        stack.enter_context(patch.object(install, "prepare_module",
                                         lambda data: {b"original": b"corrected", b"corrected": b"corrected"}[data]))

    def tearDown(self):
        for path, data in self.protected_files.items():
            self.assertEqual(path.read_bytes(), data)
        self.assertEqual(self.service.read_bytes(), b"canonical service")

    def api(self, route):
        return {
            "/server/info": {"warnings": [], "components": self.components},
            "/server/config": {"config": {"file_manager": {"enable_object_processing": self.processing}}},
            "/printer/gcode/help": dict.fromkeys(("EXCLUDE_OBJECT_DEFINE", "EXCLUDE_OBJECT_START", "EXCLUDE_OBJECT_END")),
            "/printer/objects/query?configfile": {"status": {"configfile": {"settings": self.settings}}},
        }[route]

    def restart(self, state, service):
        self.assertEqual(service, self.service.read_bytes())
        self.restarts.append(state)
        if self.fail:
            failure = self.fail.pop(0)
            if failure is not None:
                raise failure
        self.processing = state

    def installed(self):
        return lifecycle.MARKER in lifecycle.registry_bytes(self.registry).splitlines()

    def originals(self):
        self.assertEqual(self.config.read_bytes(), self.original)
        self.assertEqual(self.module.read_bytes(), b"original")

    def test_fresh(self):
        before = [(p.stat().st_mode, p.stat().st_uid, p.stat().st_gid) for p in (self.config, self.module)]
        self.verified.side_effect = lambda: self.assertFalse(self.installed())
        install.install()
        self.assertTrue(self.installed())
        self.assertEqual(load(self.root)[0]["kind"], "owned")
        self.assertEqual(before, [(p.stat().st_mode, p.stat().st_uid, p.stat().st_gid) for p in (self.config, self.module)])

    def test_backup_enospc_refuses_before_publication(self):
        with patch("moonraker_journal.durable_write", side_effect=OSError(errno.ENOSPC, "disk full")):
            with self.assertRaises(OSError) as failure:
                install.install()
        self.assertEqual(failure.exception.errno, errno.ENOSPC)
        self.originals()
        self.assertFalse(self.installed())
        self.assertEqual(self.restarts, [])
        self.assertFalse(list(self.root.glob("*/PENDING")))

    def test_replace_failure_does_not_restart_before_service_action(self):
        with patch.object(activation, "atomic_replace", side_effect=OSError(errno.EXDEV, "rename refused")):
            with self.assertRaises(OSError) as failure:
                install.install()
        self.assertEqual(failure.exception.errno, errno.EXDEV)
        self.originals()
        self.assertFalse(self.installed())
        self.assertEqual(self.restarts, [])
        self.assertEqual(len(list(self.root.glob("*/ROLLED_BACK"))), 1)

    def test_adopt_and_remove(self):
        self.config.write_bytes(install.prepare_config(self.original))
        self.module.write_bytes(b"corrected")
        self.processing = True
        install.install()
        self.assertTrue(self.installed())
        self.assertEqual(load(self.root)[0], {"kind": "adopted"})
        removal.remove()
        self.assertFalse(self.installed())
        self.assertEqual(self.module.read_bytes(), b"corrected")
        install.install()
        self.assertTrue(self.installed())
        self.assertEqual(self.restarts, [])

    def test_repeated_install_and_registry_preservation(self):
        self.registry.write_bytes(b"fluidd\r\n")
        install.install()
        install.install()
        self.assertEqual(self.registry.read_bytes(), b"fluidd\r\nmoonraker_extensions\n")
        self.assertEqual(self.restarts, [True])
        removal.remove()
        self.assertEqual(self.registry.read_bytes(), b"fluidd\r\n")

    def test_mixed_installation_requires_dependency_order_and_preserves_other_features(self):
        stable = b"mainsail\r\ncamera_support\r\nlocal_component\r\n"
        self.registry.write_bytes(stable + b"kamp\nmoonraker_timelapse\n")
        install.install()
        install.install()
        self.assertEqual(self.restarts, [True])
        with self.assertRaisesRegex(RuntimeError, "Remove KAMP"):
            removal.remove()
        self.registry.write_bytes(stable + b"moonraker_timelapse\nmoonraker_extensions\n")
        with self.assertRaisesRegex(RuntimeError, "Remove Moonraker Timelapse"):
            removal.remove()
        # Simulate completed dependency removal and keep the runtime guard
        # independent of the stale registry state.
        self.registry.write_bytes(stable + b"moonraker_extensions\n")
        self.components.append("timelapse")
        with self.assertRaisesRegex(RuntimeError, "active Moonraker Timelapse"):
            removal.remove()
        self.components.clear()
        removal.remove()
        self.assertEqual(self.registry.read_bytes(), stable)
        self.originals()
        self.assertEqual(self.restarts, [True, False])

    def test_owned_removal_repeated_and_reinstall(self):
        for _ in range(2):
            install.install()
            _, journal = load(self.root)
            backup = (journal / "0.original").read_bytes()
            removal.remove()
            removal.remove()
            self.originals()
            self.assertFalse(self.installed())
            self.assertEqual(self.config.stat().st_mode & 0o777, 0o640)
            self.assertEqual((journal / "0.original").read_bytes(), backup)
            self.assertTrue((journal / "RETIRED-ownership.json").is_file())
        self.assertEqual(self.restarts, [True, False, True, False])

    def test_pending_install(self):
        self.fail = [Interrupted()]
        with self.assertRaises(Interrupted):
            install.install()
        self.assertFalse(self.installed())
        install.install()
        self.assertTrue(self.installed())
        self.assertEqual(self.restarts, [True, False, True])
        self.assertEqual(len(list(self.root.glob("*/ROLLED_BACK"))), 1)

    def test_pending_removal(self):
        install.install()
        self.fail = [Interrupted()]
        with self.assertRaises(Interrupted):
            removal.remove()
        self.assertTrue(self.installed())
        removal.remove()
        self.originals()
        self.assertFalse(self.installed())
        self.assertEqual(self.restarts, [True, False, True, False])

    def test_unhealthy_pending_install_is_classified_without_writes_or_restart(self):
        self.fail = [Interrupted()]
        with self.assertRaises(Interrupted):
            install.install()
        existing = {path: path.read_bytes() for path in (self.config, self.module)}
        with patch.object(install, "guard", side_effect=OSError("API unavailable")):
            with self.assertRaisesRegex(RuntimeError, r"verified offline rollback inputs \(2/2"):
                install.install()
            self.config.write_bytes(b"independent edit")
            with self.assertRaisesRegex(RuntimeError, "manual review: Independent modification"):
                install.install()
        self.assertEqual(self.config.read_bytes(), b"independent edit")
        self.assertEqual(self.module.read_bytes(), existing[self.module])
        self.assertFalse(self.installed())
        self.assertEqual(self.restarts, [True])
        self.assertEqual(len(list(self.root.glob("*/PENDING"))), 1)

    def test_unhealthy_pending_removal_does_not_bypass_dependency_guard(self):
        install.install()
        self.fail = [Interrupted()]
        with self.assertRaises(Interrupted):
            removal.remove()
        existing = {p: p.read_bytes() for p in (self.config, self.module, self.registry)}
        with patch.object(removal, "guard", side_effect=OSError("API unavailable")):
            with self.assertRaisesRegex(RuntimeError, "Pending remove has verified offline rollback inputs"):
                removal.remove()
        self.assertEqual(existing, {p: p.read_bytes() for p in existing})
        self.components.append("timelapse")
        with self.assertRaisesRegex(RuntimeError, "Remove active Moonraker Timelapse"):
            removal.remove()
        self.assertEqual(existing, {p: p.read_bytes() for p in existing})
        self.assertEqual(self.restarts, [True, False])

    def test_commit_before_registration(self):
        with patch.object(install, "register", side_effect=Interrupted()):
            with self.assertRaises(Interrupted):
                install.install()
        self.assertFalse(self.installed())
        install.install()
        self.assertTrue(self.installed())
        self.assertEqual(self.restarts, [True])

    def test_commit_fsync_failure_requires_retry_before_registration(self):
        from moonraker_journal import sync_directory

        def fail_after_commit(path):
            if (path / "COMMITTED").exists():
                raise OSError("journal sync failed")
            sync_directory(path)

        with patch("moonraker_journal.sync_directory", side_effect=fail_after_commit):
            with self.assertRaisesRegex(OSError, "journal sync failed"):
                install.install()
        self.assertFalse(self.installed())
        self.assertFalse((self.root / "moonraker-ownership.json").exists())
        with patch.object(lifecycle, "sync_directory", side_effect=OSError("still cannot sync")):
            with self.assertRaisesRegex(OSError, "still cannot sync"):
                install.install()
        self.assertFalse(self.installed())
        install.install()
        self.assertTrue(self.installed())
        self.assertEqual(self.restarts, [True])

    def test_registration_before_marker(self):
        with patch.object(install, "set_installed", side_effect=Interrupted()):
            with self.assertRaises(Interrupted):
                install.install()
        self.assertFalse(self.installed())
        self.assertEqual(load(self.root)[0]["kind"], "owned")
        install.install()
        self.assertTrue(self.installed())
        self.assertEqual(self.restarts, [True])

    def test_removal_commit_before_registry_change(self):
        install.install()
        with patch.object(removal, "finish_removal", side_effect=Interrupted()):
            with self.assertRaises(Interrupted):
                removal.remove()
        self.assertTrue(self.installed())
        removal.remove()
        self.assertFalse(self.installed())
        self.assertEqual(self.restarts, [True, False])

    def test_removal_marker_before_retirement(self):
        install.install()
        with patch.object(lifecycle, "retire_owned", side_effect=Interrupted()):
            with self.assertRaises(Interrupted):
                removal.remove()
        self.assertFalse(self.installed())
        removal.remove()
        install.install()
        self.assertTrue(self.installed())

    def test_failed_initial_restart_rolls_back(self):
        self.fail = [RuntimeError("restart failed")]
        with self.assertRaisesRegex(RuntimeError, "restart failed"):
            install.install()
        self.originals()
        self.assertFalse(self.installed())
        self.assertEqual(self.restarts, [True, False])

    def test_failed_removal_restart_rolls_back(self):
        install.install()
        self.fail = [RuntimeError("restart failed")]
        with self.assertRaisesRegex(RuntimeError, "restart failed"):
            removal.remove()
        self.assertTrue(self.installed())
        self.assertEqual(self.module.read_bytes(), b"corrected")
        self.assertEqual(self.restarts, [True, False, True])

    def test_failed_functional_verification_rolls_back(self):
        self.verified.side_effect = RuntimeError("metadata failed")
        with self.assertRaisesRegex(RuntimeError, "metadata failed"):
            install.install()
        self.originals()
        self.assertFalse(self.installed())

    def test_failed_preflight_does_not_restart(self):
        with patch.object(install, "guard", side_effect=[None, None, RuntimeError("Printer is busy")]):
            with self.assertRaisesRegex(RuntimeError, "Printer is busy"):
                install.install()
        self.originals()
        self.assertFalse(self.installed())
        self.assertEqual(self.restarts, [])

    def test_failed_rollback_restart_retains_recoverable_journal(self):
        self.fail = [RuntimeError("restart failed"), RuntimeError("rollback restart failed")]
        with self.assertRaisesRegex(RuntimeError, "rollback restart failed"):
            install.install()
        self.originals()
        self.assertFalse(self.installed())
        self.assertEqual(len(list(self.root.glob("*/PENDING"))), 1)
        install.install()
        self.assertTrue(self.installed())

    def test_tampered_original(self):
        install.install()
        (load(self.root)[1] / "0.original").write_bytes(b"tampered")
        with self.assertRaisesRegex(RuntimeError, "fingerprint"):
            removal.remove()
        self.assertTrue(self.installed())

    def test_tampered_retirement(self):
        install.install()
        journal = load(self.root)[1]
        removal.remove()
        link = journal / "retirement.json"
        record = json.loads(link.read_text())
        record["manifest"] = "bad"
        link.write_text(json.dumps(record))
        with self.assertRaisesRegex(RuntimeError, "manifest changed"):
            install.install()
        self.originals()

    def test_retirement_retry_syncs_destination_before_root(self):
        import moonraker_ownership
        install.install()
        journal = load(self.root)[1]
        real_sync = moonraker_ownership.sync_directory

        def fail_after_archive(path):
            if (journal / "RETIRED-ownership.json").exists():
                raise OSError("retirement directory sync failed")
            real_sync(path)

        with patch.object(moonraker_ownership, "sync_directory", side_effect=fail_after_archive):
            with self.assertRaisesRegex(OSError, "retirement directory sync failed"):
                removal.remove()
        self.originals()
        with patch.object(lifecycle, "sync_directory", wraps=real_sync) as sync:
            removal.remove()
        order = [entry.args[0] for entry in sync.call_args_list]
        self.assertLess(order.index(journal), order.index(self.root))
        self.assertEqual(self.restarts, [True, False])

    def test_conflicting_history_is_refused_before_any_history_sync(self):
        install.install()
        journal = load(self.root)[1]
        removal.remove()
        conflict = self.root / "moonraker-bad"
        conflict.mkdir()
        (conflict / "COMMITTED").touch()
        for name in ("ROLLED_BACK", "RETIRED-ownership.json"):
            with self.subTest(name=name):
                link = conflict / name
                link.symlink_to(conflict / "absent")
                with patch.object(lifecycle, "sync_directory") as sync:
                    with self.assertRaisesRegex(RuntimeError, "Conflicting journal|Unexpected retirement link"):
                        install.install()
                    sync.assert_not_called()
                link.unlink()
        self.assertTrue((journal / "RETIRED-ownership.json").exists())
        self.assertFalse(self.installed())

    def test_pending_rollback_syncs_all_parents_even_when_one_fails(self):
        import moonraker_recovery
        other = self.base / "another"
        other.mkdir()
        file = other / "config"
        file.write_bytes(b"previous")
        journal = prepare_backup(self.root, [(self.config, b"candidate"), (file, b"new")])
        self.config.write_bytes(b"candidate")
        file.write_bytes(b"new")
        visited = []

        def sync(path):
            visited.append(path)
            if path == self.base:
                raise OSError("injected failure")

        with patch.object(moonraker_recovery, "sync_directory", side_effect=sync):
            with self.assertRaisesRegex(RuntimeError, "Could not sync restored file directories"):
                moonraker_recovery.recover_pending(journal, [self.config, file], self.verified)
        self.assertEqual(set(visited), {self.base, other})
        self.verified.assert_not_called()
        self.assertTrue((journal / "PENDING").is_file())
        self.assertEqual(file.read_bytes(), b"previous")
        self.assertEqual(self.config.read_bytes(), self.original)

    def test_unknown_pending_and_committed(self):
        for state in ("PENDING", "COMMITTED"):
            with self.subTest(state=state):
                journal = self.root / "moonraker-unknown"
                journal.mkdir()
                marker = journal / state
                marker.touch()
                for operation in (install.install, removal.remove):
                    with self.assertRaisesRegex(RuntimeError, "Unrecognized"):
                        operation()
                marker.unlink()
                journal.rmdir()
        self.originals()

    def test_unauthorized_pending_path(self):
        journal = prepare_backup(self.root, [(self.protected, b"changed")],
                                 lifecycle.intent_for("install", False, self.service.read_bytes()))
        with self.assertRaisesRegex(RuntimeError, "paths or manifest"):
            install.install()
        self.assertTrue((journal / "PENDING").is_file())

    def test_user_modified_file(self):
        install.install()
        self.config.write_bytes(self.config.read_bytes() + b"# user change\n")
        with self.assertRaisesRegex(RuntimeError, "File fingerprint changed"):
            removal.remove()
        self.assertTrue(self.installed())
        self.assertTrue(self.config.read_bytes().endswith(b"# user change\n"))

    def test_dependency_markers_and_runtime(self):
        install.install()
        before = self.registry.read_bytes()
        for name in (b"kamp", b"moonraker_timelapse"):
            self.registry.write_bytes(before + name + b"\n")
            with self.assertRaisesRegex(RuntimeError, "Remove"):
                removal.remove()
        self.registry.write_bytes(before)
        self.components.append("timelapse")
        with self.assertRaisesRegex(RuntimeError, "active Moonraker Timelapse"):
            removal.remove()
        self.components.clear()
        self.settings["gcode_macro SMART_PARK"] = {}
        with self.assertRaisesRegex(RuntimeError, "active KAMP"):
            removal.remove()
        self.assertTrue(self.installed())

    def test_lock_contention(self):
        with lifecycle.locked(self.root):
            for operation in (install.install, removal.remove):
                with self.assertRaisesRegex(RuntimeError, "Another Moonraker operation"):
                    operation()
        self.originals()

    def test_unknown_firmware(self):
        with patch("moonraker_service_guard.subprocess.check_output",
                   side_effect=["CR0CN240110C10\n", "0.0.0.0\n"]):
            with self.assertRaisesRegex(RuntimeError, "firmware version"):
                firmware_guard()

    def test_ambiguous_marker_refused(self):
        self.registry.write_bytes(b"moonraker_extensions\n")
        for operation in (install.install, removal.remove):
            with self.assertRaisesRegex(RuntimeError, "no matching ownership"):
                operation()
        self.originals()

    def test_interrupted_partial_write_with_independent_edit(self):
        actual = activation.atomic_replace
        def interrupt(path, data, **kwargs):
            actual(path, data, **kwargs)
            raise Interrupted()
        with patch.object(activation, "atomic_replace", side_effect=interrupt):
            with self.assertRaises(Interrupted):
                install.install()
        self.config.write_bytes(b"independent edit")
        with self.assertRaisesRegex(RuntimeError, "Independent modification"):
            install.install()
        self.assertEqual(self.config.read_bytes(), b"independent edit")
        self.assertFalse(self.installed())

    def test_plan_does_not_overwrite_edit_before_backup(self):
        actual = install.activate
        def edit_then_activate(*args):
            self.config.write_bytes(self.original + b"# independent edit\n")
            return actual(*args)
        with patch.object(install, "activate", side_effect=edit_then_activate):
            with self.assertRaisesRegex(RuntimeError, "Source changed after planning"):
                install.install()
        self.assertTrue(self.config.read_bytes().endswith(b"# independent edit\n"))
        self.assertEqual(self.restarts, [])

    def test_edit_between_file_replacements_is_preserved(self):
        actual = activation.atomic_replace
        def edit_other_file(path, data, **kwargs):
            actual(path, data, **kwargs)
            self.config.write_bytes(self.original + b"# independent edit\n")
        with patch.object(activation, "atomic_replace", side_effect=edit_other_file):
            with self.assertRaisesRegex(RuntimeError, "Independent modification"):
                install.install()
        self.assertTrue(self.config.read_bytes().endswith(b"# independent edit\n"))
        self.assertFalse(self.installed())
        self.assertEqual(self.restarts, [])
        self.assertEqual(len(list(self.root.glob("*/PENDING"))), 1)

    def test_registry_edit_during_staging_is_preserved(self):
        self.registry.write_bytes(b"fluidd\n")
        def external_update(_fd):
            self.registry.write_bytes(b"fluidd\nnew_component\n")
        with patch("moonraker_transaction.os.fsync", side_effect=external_update):
            with self.assertRaisesRegex(RuntimeError, "File changed before replacement"):
                lifecycle.set_installed(self.registry, True)
        self.assertEqual(self.registry.read_bytes(), b"fluidd\nnew_component\n")

    def test_bad_retirement_link_leaves_registry(self):
        install.install()
        journal = load(self.root)[1]
        with patch.object(removal, "finish_removal", side_effect=Interrupted()):
            with self.assertRaises(Interrupted):
                removal.remove()
        (journal / "retirement.json").write_text("{}")
        with self.assertRaisesRegex(RuntimeError, "Retirement link changed"):
            removal.remove()
        self.assertTrue(self.installed())

    def test_duplicate_journal_intent_refused(self):
        self.fail = [Interrupted()]
        with self.assertRaises(Interrupted):
            install.install()
        intent = next(self.root.glob("*/intent.json"))
        intent.write_text(intent.read_text().replace('{"action":', '{"action":"remove","action":', 1))
        with self.assertRaisesRegex(RuntimeError, "Duplicate key"):
            install.install()
        self.assertFalse(self.installed())
        self.assertEqual(self.restarts, [True])

    def test_incomplete_preparation_never_restarts_or_writes_live_files(self):
        with patch("moonraker_journal.atomic_replace", side_effect=Interrupted()):
            with self.assertRaises(Interrupted):
                install.install()
        self.originals()
        self.assertFalse(self.installed())
        self.assertEqual(self.restarts, [])
        incomplete = next(self.root.glob("moonraker-*"))
        self.assertFalse((incomplete / "PENDING").exists())
        install.install()
        self.assertTrue(self.installed())
        self.assertTrue((incomplete / "manifest.json").is_file())

    def test_truncated_pending_marker_refused(self):
        self.fail = [Interrupted()]
        with self.assertRaises(Interrupted):
            install.install()
        marker = next(self.root.glob("*/PENDING"))
        marker.write_bytes(b"")
        with self.assertRaisesRegex(RuntimeError, "Unrecognized Moonraker journal"):
            install.install()
        self.assertFalse(self.installed())
        self.assertEqual(self.restarts, [True])

    def test_changed_manifest_during_restart_stays_pending(self):
        def tamper():
            manifest = next(self.root.glob("*/manifest.json"))
            records = json.loads(manifest.read_text())
            records[0]["mode"] = 0o600
            manifest.write_text(json.dumps(records))
        self.verified.side_effect = tamper
        with self.assertRaisesRegex(RuntimeError, "Manifest changed before rollback"):
            install.install()
        self.assertFalse(self.installed())
        self.assertEqual(self.restarts, [True])
        self.assertEqual(len(list(self.root.glob("*/PENDING"))), 1)

    def test_lock_symlink_rejected(self):
        (self.root / ".moonraker.lock").symlink_to(self.protected)
        with self.assertRaises(OSError):
            install.install()
        self.originals()

    def test_malformed_backup_schema_in_retired_history_refused(self):
        install.install()
        journal = load(self.root)[1]
        removal.remove()
        from moonraker_journal import verify_backup
        path = journal / "manifest.json"
        records = json.loads(path.read_text())
        records[0]["mode"] = True
        path.write_text(json.dumps(records))
        with self.assertRaisesRegex(RuntimeError, "Unexpected backup record"):
            verify_backup(journal)
        with self.assertRaisesRegex(RuntimeError, "Retired manifest changed"):
            install.install()

    def test_verify_adopted_only_preserves_state(self):
        self.config.write_bytes(install.prepare_config(self.original))
        self.module.write_bytes(b"corrected")
        self.processing = True
        install.install()
        before = {path: (path.read_bytes(), path.stat().st_mtime_ns)
                  for path in [self.config, self.module, self.registry, *self.root.iterdir()]}
        install.verify_adopted()
        self.assertEqual(before, {path: (path.read_bytes(), path.stat().st_mtime_ns) for path in before})
        self.assertEqual(self.restarts, [])
        self.registry.write_bytes(b"")
        with self.assertRaisesRegex(RuntimeError, "Expected exactly one"):
            install.verify_adopted()
        self.assertEqual(self.registry.read_bytes(), b"")


class MenuEntrypoint(unittest.TestCase):
    def test_whole_tree_bootstrap_refuses_before_external_commands(self):
        source = Path(install.__file__).resolve().parents[1] / "install-maintenance.sh"
        result = subprocess.run(["sh", str(source)], env={"PATH": "/nonexistent"},
                                executable="/bin/sh", text=True, capture_output=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Whole-tree maintenance installation is blocked", result.stderr)

    def test_installer_checks_module_closure_before_promotion(self):
        source = Path(install.__file__).resolve().parents[1]
        plan = (source / "docs/moonraker-option-1-final-safety-review.md").read_text(encoding="utf-8")
        allowlist = plan.split("```text\n", 1)[1].split("```", 1)[0].split()
        with tempfile.TemporaryDirectory() as directory:
            stage = Path(directory)
            (stage / "scripts").mkdir()
            for name in [*allowlist, "scripts/system.sh", "install-maintenance.sh"]:
                path = Path(name)
                self.assertFalse(path.is_absolute())
                self.assertNotIn("..", path.parts)
                self.assertNotEqual(path, Path("scripts/camera.sh"))
                (stage / path).write_bytes((source / path).read_bytes().replace(b"\r\n", b"\n"))
            command = ["sh", str(stage / "install-maintenance.sh"), "--check-option1", str(stage)]
            subprocess.run(command, check=True, capture_output=True)
            (stage / "scripts/moonraker_lifecycle.py").unlink()
            failure = subprocess.run(command, text=True, capture_output=True)
            self.assertNotEqual(failure.returncode, 0)
            self.assertIn("moonraker_lifecycle", failure.stderr)

    def test_cancel_and_failure_status(self):
        shell = Path(install.__file__).with_name("moonraker.sh").read_bytes().replace(b"\r\n", b"\n")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            entry = root / "moonraker.sh"
            entry.write_bytes(shell)
            (root / "python3").symlink_to(sys.executable)
            env = dict(os.environ, PATH=f"{root}:{os.environ['PATH']}")
            for action, module in (("install", "moonraker_install.py"),
                                   ("remove", "moonraker_remove_entry.py")):
                (root / module).write_text("import sys\nprint(__file__)\nsys.exit(17)\n")
                with self.subTest(action=action):
                    def run(answer):
                        return subprocess.run(["sh", str(entry), action], input=answer,
                                              env=env, text=True, capture_output=True)
                    failure = run("y\n")
                    self.assertEqual(failure.returncode, 17)
                    self.assertIn(str(root / module), failure.stdout)
                    self.assertEqual(run("").returncode, 2)
                    cancelled = run("n\n")
                    self.assertEqual(cancelled.returncode, 0)
                    self.assertNotIn(module, cancelled.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
