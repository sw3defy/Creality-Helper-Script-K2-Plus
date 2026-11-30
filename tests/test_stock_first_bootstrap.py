import importlib.util
import io
import json
import os
import pathlib
import subprocess
import tarfile
import re
import shutil
import sys
import tempfile
import unittest
from unittest import mock

TESTS = pathlib.Path(__file__).parent
sys.path.insert(0, str(TESTS))
import test_stock_baseline

BOOTSTRAP_SCRIPT = TESTS.parent / "scripts/stock-first-bootstrap.py"
spec = importlib.util.spec_from_file_location("stock_first_bootstrap", BOOTSTRAP_SCRIPT)
bootstrap = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bootstrap)


class StockFirstBootstrapTests(unittest.TestCase):
    def setUp(self):
        self.fx = test_stock_baseline.Fixture()
        self.udisk = self.fx.root / "udisk"
        self.udisk.mkdir(mode=0o700)
        os.chmod(self.udisk, 0o700)
        self.install = self.udisk / bootstrap.APP_NAME

    def tearDown(self):
        self.fx.close()

    @staticmethod
    def approve(review):
        digests = re.findall(r"(?:Candidate|Identity|Configuration|Backup) digest: ([0-9a-f]{64})", review)
        if len(digests) != 4:
            raise AssertionError("Expected four exact approval digests")
        return "APPROVE " + " ".join(digests)

    def install_first(self, staged_checker=None):
        with test_stock_baseline.contextlib.redirect_stdout(
                test_stock_baseline.io.StringIO()):
            return bootstrap.bootstrap(
                str(TESTS.parent), str(self.udisk), approval_provider=self.approve,
                system_root=str(self.fx.root),
                staged_checker=staged_checker or (lambda _stage: 0),
            )

    def run_real_staged_checker(self, stage):
        app_root = os.path.dirname(os.path.dirname(stage))
        generator = bootstrap._import_baseline(app_root)
        checker = generator.checker
        original_os = checker.os
        original_metadata = checker.metadata
        original_digest = checker.digest

        def mapped(path):
            if path == "/rom" or path.startswith("/rom/"):
                return str(self.fx.root / path.lstrip("/"))
            if path == checker.CONFIG_ROOT or path.startswith(checker.CONFIG_ROOT + "/"):
                return str(self.fx.root / path.lstrip("/"))
            if any(path == root or path.startswith(root + "/") for root in checker.ROOTS):
                return str(self.fx.root / path.lstrip("/"))
            return path

        class PathProxy:
            def __getattr__(self, name):
                member = getattr(os.path, name)
                if name == "lexists":
                    return lambda path: member(mapped(path))
                if name == "realpath":
                    return lambda path: member(mapped(path))
                return member

        class OSProxy:
            path = PathProxy()

            def __getattr__(self, name):
                member = getattr(os, name)
                if name == "statvfs":
                    return lambda _path: test_stock_baseline.types.SimpleNamespace(
                        f_flag=os.ST_RDONLY)
                if name in ("lstat", "listdir", "readlink"):
                    return lambda path, *args, **kwargs: member(
                        mapped(path), *args, **kwargs)
                return member

        try:
            checker.os = OSProxy()
            checker.metadata = lambda path: original_metadata(mapped(path))
            checker.digest = lambda path: original_digest(mapped(path))
            generator.validate_staged_bundle(stage)
        finally:
            checker.os = original_os
            checker.metadata = original_metadata
            checker.digest = original_digest

    def test_initial_install_is_private_registered_and_atomic(self):
        checked = []
        install = self.install_first(
            lambda stage: (checked.append(stage), self.run_real_staged_checker(stage))[0]
        )
        self.assertEqual(install, str(self.install))
        self.assertEqual(len(checked), 1)
        self.assertEqual(os.stat(install).st_mode & 0o777, 0o700)
        registry = bootstrap.validate_registry(
            str(self.install / bootstrap.REGISTRY_NAME), str(self.install)
        )
        core = registry["features"]["stock-first-core"]
        self.assertEqual(core["transaction_state"], "committed")
        owned = {entry["path"] for entry in core["owned_paths"]}
        self.assertIn("scripts/integrity/stock-integrity-check.py", owned)
        self.assertTrue(all(not path.startswith(("usr/", "etc/")) for path in owned))
        self.assertFalse(list(self.udisk.glob(".stock-first-install-*")))

    def test_repeated_startup_reuses_approved_baseline(self):
        self.install_first()
        baseline = (self.install / bootstrap.APPROVED_DIR /
                    bootstrap.REFERENCE_FILES[0]).read_bytes()
        calls = []
        result = bootstrap.bootstrap(
            str(TESTS.parent), str(self.udisk), system_root=str(self.fx.root),
            startup_checker=lambda _path: calls.append("checker") or 0,
        )
        self.assertEqual(result, str(self.install))
        self.assertEqual(calls, ["checker"])
        self.assertEqual((self.install / bootstrap.APPROVED_DIR /
                          bootstrap.REFERENCE_FILES[0]).read_bytes(), baseline)

    def test_failed_approval_leaves_no_install_or_candidate(self):
        with self.assertRaisesRegex(RuntimeError, "approval did not match"):
            bootstrap.bootstrap(
                str(TESTS.parent), str(self.udisk), approval_provider=lambda _review: "no",
                system_root=str(self.fx.root), staged_checker=lambda _stage: 0,
            )
        self.assertFalse(self.install.exists())
        self.assertFalse(list(self.udisk.glob(".stock-first-install-*")))

    def test_symlinked_udisks_destination_is_rejected(self):
        link = self.fx.root / "udisk-link"
        link.symlink_to(self.udisk, target_is_directory=True)
        with self.assertRaisesRegex(RuntimeError, "Symlinked UDISK path"):
            bootstrap.bootstrap(
                str(TESTS.parent), str(link), approval_provider=lambda _review: "",
                system_root=str(self.fx.root), staged_checker=lambda _stage: 0,
            )

    def test_private_review_names_backups_without_printing_contents(self):
        backup = self.fx.config / "printer-20261130_123456.cfg"
        backup.write_text("PRIVATE-CALIBRATION-CONTENT")
        reviews = []
        with test_stock_baseline.contextlib.redirect_stdout(
                test_stock_baseline.io.StringIO()):
            with self.assertRaises(RuntimeError):
                bootstrap.bootstrap(
                    str(TESTS.parent), str(self.udisk),
                    approval_provider=lambda review: reviews.append(review) or "reject",
                    system_root=str(self.fx.root), staged_checker=lambda _stage: 0,
                )
        self.assertIn("review-candidate", reviews[0])
        self.assertIn("printer-20261130_123456.cfg", reviews[0])
        self.assertNotIn("PRIVATE-CALIBRATION-CONTENT", reviews[0])

    def test_staged_integrity_failure_blocks_first_install(self):
        with self.assertRaisesRegex(RuntimeError, "checker rejected"):
            self.install_first(lambda _stage: (_ for _ in ()).throw(
                RuntimeError("checker rejected invalid baseline")))
        self.assertFalse(self.install.exists())
        self.assertFalse(list(self.udisk.glob(".stock-first-install-*")))

    def test_startup_integrity_failure_blocks_features(self):
        self.install_first()
        with self.assertRaisesRegex(RuntimeError, "Integrity guard failed"):
            bootstrap.bootstrap(
                str(TESTS.parent), str(self.udisk), system_root=str(self.fx.root),
                startup_checker=lambda _path: 2,
            )

    def test_registry_tampering_is_rejected(self):
        self.install_first()
        target = self.install / "bin/stock-first-menu.sh"
        target.write_text(target.read_text() + "# tamper\n")
        with self.assertRaisesRegex(RuntimeError, "hash differs"):
            bootstrap.bootstrap(
                str(TESTS.parent), str(self.udisk), system_root=str(self.fx.root),
                startup_checker=lambda _path: 0,
            )

    def test_invalid_approved_baseline_is_rejected(self):
        self.install_first()
        baseline = self.install / bootstrap.APPROVED_DIR / bootstrap.REFERENCE_FILES[0]
        baseline.write_text('{"schema": 3, "firmware": {}}\n')
        with self.assertRaisesRegex(RuntimeError, "hash differs"):
            bootstrap.bootstrap(
                str(TESTS.parent), str(self.udisk), system_root=str(self.fx.root),
                startup_checker=lambda _path: 0,
            )

    def test_registry_rejects_unauthorized_paths_and_stock_locations(self):
        registry = {
            "schema": 1, "transaction_state": "committed",
            "features": {"demo": {"version": "1", "transaction_state": "committed",
                "owned_paths": [{"path": "../etc/rc.local", "sha256": "0" * 64,
                                 "mode": 0o600, "uid": 0, "gid": 0}]}},
        }
        with self.assertRaisesRegex(RuntimeError, "outside the dedicated install"):
            bootstrap.validate_registry_data(registry, str(self.install))

    def test_registry_rejects_symlink_components(self):
        self.install.mkdir(mode=0o700)
        alias = self.install / "alias"
        alias.symlink_to("/etc", target_is_directory=True)
        registry = {
            "schema": 1, "transaction_state": "committed",
            "features": {"demo": {"version": "1", "transaction_state": "committed",
                "owned_paths": [{"path": "alias/passwd", "sha256": "0" * 64,
                                 "mode": 0o600, "uid": 0, "gid": 0}]}},
        }
        with self.assertRaisesRegex(RuntimeError, "Symlinked UDISK path"):
            bootstrap.validate_registry_data(registry, str(self.install))
        registry["features"]["demo"]["owned_paths"][0]["path"] = "/etc/rc.local"
        with self.assertRaisesRegex(RuntimeError, "outside the dedicated install"):
            bootstrap.validate_registry_data(registry, str(self.install))

    def test_duplicate_registry_json_is_rejected(self):
        self.install_first()
        path = self.install / bootstrap.REGISTRY_NAME
        data = path.read_bytes()
        path.write_bytes(data.rstrip()[:-1] + b', "schema": 1}\n')
        with self.assertRaisesRegex(RuntimeError, "Duplicate JSON key"):
            bootstrap.validate_registry(str(path), str(self.install))

    def test_registry_update_requires_exact_authorization_and_is_atomic(self):
        self.install_first()
        path = self.install / bootstrap.REGISTRY_NAME
        current = bootstrap.validate_registry(str(path), str(self.install))
        replacement = json.loads(json.dumps(current))
        replacement["features"]["stock-first-core"]["version"] = "0.1.1-dev"
        digest = bootstrap.registry_digest(replacement)
        before = path.read_bytes()
        with self.assertRaisesRegex(RuntimeError, "approval digest"):
            bootstrap.atomic_registry_update(str(path), str(self.install), replacement, "0" * 64)
        self.assertEqual(path.read_bytes(), before)
        with mock.patch.object(bootstrap.os, "replace", side_effect=OSError("interrupted")):
            with self.assertRaisesRegex(OSError, "interrupted"):
                bootstrap.atomic_registry_update(str(path), str(self.install), replacement, digest)
        self.assertEqual(path.read_bytes(), before)
        self.assertFalse(list(self.install.glob(".registry-*")))
        bootstrap.atomic_registry_update(str(path), str(self.install), replacement, digest)
        updated = bootstrap.validate_registry(str(path), str(self.install))
        self.assertEqual(updated["features"]["stock-first-core"]["version"], "0.1.1-dev")

    def test_interrupted_install_does_not_publish_partial_app(self):
        original_import = bootstrap._import_baseline

        def interrupted_import(stage):
            generator = original_import(stage)
            original_rename = generator._rename_noreplace

            def interrupted_rename(source, destination):
                if destination == str(self.install):
                    raise OSError("synthetic interrupted install publication")
                return original_rename(source, destination)

            generator._rename_noreplace = interrupted_rename
            return generator

        with mock.patch.object(bootstrap, "_import_baseline", side_effect=interrupted_import):
            with self.assertRaisesRegex(OSError, "interrupted install publication"):
                self.install_first()
        self.assertFalse(self.install.exists())
        self.assertFalse(list(self.udisk.glob(".stock-first-install-*")))

    def test_integrity_guard_blocks_pre_and_post_failures(self):
        operations = []
        calls = iter((2, 0))
        with self.assertRaisesRegex(RuntimeError, "Pre-operation"):
            bootstrap.guarded_operation(lambda: next(calls), lambda: operations.append(1))
        self.assertEqual(operations, [])
        calls = iter((0, 2))
        with self.assertRaisesRegex(RuntimeError, "Post-operation"):
            bootstrap.guarded_operation(lambda: next(calls), lambda: operations.append(2))
        self.assertEqual(operations, [2])

    def test_development_menu_preserves_legacy_labels_and_public_stub(self):
        menu = (TESTS.parent / "scripts/stock-first-menu.sh").read_text()
        for number in range(1, 30):
            self.assertIn(str(number) + ")", menu)
        public = (TESTS.parent / "helper.sh").read_text()
        self.assertIn("Installation is temporarily suspended", public)
        self.assertTrue((TESTS.parent / "development-install.sh").is_file())
        for path in (TESTS.parent / "development-install.sh",
                     TESTS.parent / "scripts/stock-first-menu.sh",
                     TESTS.parent / "scripts/stock-first-start.sh"):
            syntax = subprocess.run(["sh", "-n", str(path)],
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                    check=False, text=True)
            self.assertEqual(syntax.returncode, 0, syntax.stderr)

    def test_git_archive_or_staged_blobs_enforce_lf_and_shell_syntax(self):
        repository = str(TESTS.parent)
        git = shutil.which("git")
        if git is None:
            paths = [
                "development-install.sh", "helper.sh",
                "scripts/integrity/stock-baseline.py",
                "scripts/integrity/stock-integrity-check.py",
                "scripts/stock-first-bootstrap.py", "scripts/stock-first-menu.sh",
                "scripts/stock-first-start.sh", "tests/test_stock_baseline.py",
                "tests/test_stock_first_bootstrap.py",
            ]
            blobs = {path: (pathlib.Path(repository) / path).read_bytes()
                     for path in paths}
        else:
            tracked = subprocess.run(
                [git, "ls-files", "-z", "--", "*.sh", "*.py"],
                cwd=repository, stdout=subprocess.PIPE, check=True,
            ).stdout.decode().split("\0")
            paths = [path for path in tracked if path]
            status = subprocess.run(
                [git, "status", "--porcelain", "--untracked-files=no"],
                cwd=repository, stdout=subprocess.PIPE, check=True,
            ).stdout
            if not status:
                archive = subprocess.run(
                    [git, "archive", "--format=tar", "HEAD"], cwd=repository,
                    stdout=subprocess.PIPE, check=True,
                ).stdout
                with tarfile.open(fileobj=io.BytesIO(archive), mode="r:") as tar:
                    blobs = {path: tar.extractfile(path).read() for path in paths}
            else:
                blobs = {
                    path: subprocess.run(
                        [git, "show", ":" + path], cwd=repository,
                        stdout=subprocess.PIPE, check=True,
                    ).stdout
                    for path in paths
                }
        for path, data in blobs.items():
            self.assertNotIn(b"\r\n", data, path)
        with tempfile.TemporaryDirectory() as temp_dir:
            for path in paths:
                if not path.endswith(".sh"):
                    continue
                shell_path = pathlib.Path(temp_dir) / pathlib.Path(path).name
                shell_path.write_bytes(blobs[path])
                syntax = subprocess.run(
                    ["sh", "-n", str(shell_path)], stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE, check=False, text=True,
                )
                self.assertEqual(syntax.returncode, 0, path + ": " + syntax.stderr)


if __name__ == "__main__":
    unittest.main()
