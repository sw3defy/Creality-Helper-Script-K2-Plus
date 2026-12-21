"""Focused owned-checkout cleanup and interruption checks using a local Git fixture."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import types
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]


def module(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


@unittest.skipUnless(os.name == "posix" and hasattr(os, "geteuid") and os.geteuid() == 0,
                     "owned Git cleanup requires Linux root")
class DirectUninstallTest(unittest.TestCase):
    def test_owned_checkout_cleanup_resumes_and_preserves_unknown_files(self):
        core = module("cleanup_core", "scripts/stock-first-bootstrap.py")
        updates = module("cleanup_git", "scripts/stock-first-git-updates.py")
        library = module("cleanup_library", "scripts/stock-first-modular.py")
        direct = module("cleanup_direct", "scripts/stock-first-direct.py")
        cleanup = module("cleanup_test", "scripts/stock-first-direct-uninstall.py")
        mapping = {"scripts/stock-first-bootstrap.py": "bin/stock-first-bootstrap.py",
                   "scripts/example.py": "scripts/example.py"}
        core.SOURCE_COMPONENTS = mapping
        core.APP_VERSION = "0.3.93-dev"
        core.RECOVERY_STORE = "approved-recovery-v96"
        core.RECOVERY_SUPPORT = ()
        core.DIRECT_RECOVERY_PROTOCOL = 1
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            remote = base / "remote"
            remote.mkdir()

            def git(*args):
                return subprocess.check_output(["git", "-C", str(remote), *args],
                                               stderr=subprocess.DEVNULL).decode().strip()

            git("init", "-q")
            git("config", "user.name", "Fixture")
            git("config", "user.email", "fixture@example.invalid")
            git("config", "uploadpack.allowFilter", "true")
            git("config", "uploadpack.allowAnySHA1InWant", "true")
            (remote / "scripts").mkdir()
            (remote / "scripts/stock-first-bootstrap.py").write_text(
                "APP_VERSION = '0.3.93-dev'\nSOURCE_COMPONENTS = {!r}\n"
                "RECOVERY_STORE = 'approved-recovery-v96'\nRECOVERY_SUPPORT = ()\n"
                "DIRECT_RECOVERY_PROTOCOL = 1\n".format(mapping))
            (remote / "scripts/example.py").write_text("value = 1\n")
            manifest = {"schema": 1, "component": "core", "version": core.APP_VERSION,
                        "minimum_core": None, "requires": [], "files": {
                            p: hashlib.sha256((remote / p).read_bytes()).hexdigest() for p in mapping},
                        "archive": "core-0.3.93-dev.zip", "archive_sha256": "a" * 64, "archive_size": 1}
            (remote / "manifests/releases").mkdir(parents=True)
            (remote / "manifests/releases/core.json").write_text(json.dumps(manifest))
            git("add", ".")
            git("commit", "-qm", "fixture")
            commit = git("rev-parse", "HEAD")
            state = base / cleanup.STATE
            store = direct.DirectStore(core, updates, str(state),
                                       {"git": "/usr/bin/git", "exec_path": git("--exec-path")})
            store.transport.url, store.transport.protocol = remote.as_uri(), "file"
            with store.lock(initialize=True):
                store.activate("core", {"commit": commit, "manifest": manifest}, library, migrate=True)
                # Retained revisions and Git reflogs must also be recognized after rollback.
                (remote / "scripts/example.py").write_text("value = 2\n")
                newer = dict(manifest, files=dict(manifest["files"]))
                newer["files"]["scripts/example.py"] = hashlib.sha256(b"value = 2\n").hexdigest()
                (remote / "manifests/releases/core.json").write_text(json.dumps(newer))
                git("add", ".")
                git("commit", "-qm", "second fixture")
                store.activate("core", {"commit": git("rev-parse", "HEAD"), "manifest": newer}, library)
                store.rollback("core")
            app = base / cleanup.APP
            app.mkdir(mode=0o700)
            with mock.patch.object(core, "_import_baseline", return_value=types.SimpleNamespace(
                    _rename_noreplace=os.rename)):
                cleanup.prepare(core, store, library, str(base), b"fixture cleanup script\n",
                                "stock-reference/fixture", "a" * 64)
            app.rmdir()  # The stock uninstall has completed.
            lock = base / ".stock-first-helper.lock"
            lock.touch(mode=0o600)
            backup = base / "user-backup"
            backup.write_text("preserve")
            unknown = state / "unexpected"
            unknown.write_text("preserve")
            with self.assertRaisesRegex(ValueError, "changed after confirmation"):
                cleanup.finish(str(base), native_gate=lambda *_: None)
            self.assertEqual(unknown.read_text(), "preserve")
            unknown.unlink()

            def interrupt(_path):
                raise RuntimeError("interrupted")

            with self.assertRaisesRegex(RuntimeError, "interrupted"):
                cleanup.finish(str(base), native_gate=lambda *_: None, fault=interrupt)
            cleanup.finish(str(base), native_gate=lambda *_: None)
            self.assertFalse(state.exists())
            self.assertFalse((base / cleanup.CLEANUP).exists())
            self.assertEqual(backup.read_text(), "preserve")
            with store.lock(initialize=True):
                self.assertEqual(store.receipt()["components"], {})
            self.assertEqual(backup.read_text(), "preserve")
