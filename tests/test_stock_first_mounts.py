import importlib.util
import hashlib
import os
import pathlib
import subprocess
import sys
import tempfile
import textwrap
import shutil
import unittest
from unittest import mock


MODULE = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "stock-first-mounts.py"
SPEC = importlib.util.spec_from_file_location("stock_first_mounts", MODULE)
mounts = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mounts)


class BindMountTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="stock-first-mount-")
        self.root = pathlib.Path(self.temp.name)
        self.source = self.root / "source"
        self.target = self.root / "target"
        self.full = self.root / "full"
        self.source.mkdir()
        self.target.mkdir()
        self.full.mkdir()
        self.current = ""
        self.calls = []

    def tearDown(self):
        self.temp.cleanup()

    def mountinfo(self):
        return self.current

    def stat_fn(self, path):
        if self.current and os.path.normpath(path) == str(self.target):
            if "/wrong " in self.current:
                return os.stat(self.root / "wrong-source")
            return os.stat(self.source)
        return os.stat(path)

    def runner(self, command, **_kwargs):
        self.calls.append(command)
        if command[0] == "mount":
            options = "ro" if "remount,bind,ro" in command else "rw"
            self.current = "26 23 0:23 /{} {} {} - ext4 /dev/test {}\n".format(
                self.source.name, self.target, options, options)
        elif command[0] == "umount":
            self.current = ""
        return subprocess.CompletedProcess(command, 0, "", "")

    def test_mountinfo_decodes_exact_target(self):
        text = "26 23 0:23 /root /tmp/a\\040b rw - ext4 /dev/test rw\n"
        records = mounts.mount_targets(text, "/tmp/a b")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["root"], "/root")
        self.assertEqual(records[0]["target"], "/tmp/a b")

    @unittest.skipUnless(os.name == "posix", "bind path semantics require POSIX")
    def test_unavailable_bind_path_error_identifies_exact_component(self):
        missing = self.root / "missing-component"
        with self.assertRaises(mounts.MountError) as raised:
            mounts._validate_path(str(missing))
        self.assertIn(str(missing), str(raised.exception))

    @unittest.skipUnless(os.name == "posix", "bind path semantics require POSIX")
    def test_ensure_creates_and_verifies_exact_bind(self):
        record = mounts.ensure_bind(
            str(self.source), str(self.target), runner=self.runner,
            mountinfo_reader=self.mountinfo, stat_fn=self.stat_fn)
        self.assertEqual(record["target"], str(self.target))
        self.assertEqual(self.calls, [
            ["mount", "-o", "bind", str(self.source), str(self.target)],
            ["mount", "-o", "remount,bind,ro", str(self.source), str(self.target)],
        ])

    @unittest.skipUnless(os.name == "posix", "bind path semantics require POSIX")
    def test_verified_bind_is_idempotent(self):
        self.current = "26 23 0:23 /source {} ro - ext4 /dev/test ro\n".format(
            self.target)
        mounts.ensure_bind(str(self.source), str(self.target), runner=self.runner,
                           mountinfo_reader=self.mountinfo, stat_fn=self.stat_fn)
        self.assertEqual(self.calls, [])

    @unittest.skipUnless(os.name == "posix", "bind path semantics require POSIX")
    def test_unknown_stacked_mount_fails_closed(self):
        self.current = (
            "26 23 0:23 /source {} rw - ext4 /dev/test rw\n"
            "27 26 0:23 /other {} rw - ext4 /dev/test rw\n".format(
                self.target, self.target))
        with self.assertRaises(mounts.MountError):
            mounts.verify_bind(str(self.source), str(self.target),
                               mountinfo_reader=self.mountinfo,
                               stat_fn=self.stat_fn)

    @unittest.skipUnless(os.name == "posix", "bind path semantics require POSIX")
    def test_wrong_bind_source_is_never_unmounted(self):
        (self.root / "wrong-source").mkdir()
        self.current = "26 23 0:23 /wrong {} rw - ext4 /dev/test rw\n".format(
            self.target)
        with self.assertRaises(mounts.MountError):
            mounts.remove_bind(str(self.source), str(self.target), runner=self.runner,
                               mountinfo_reader=self.mountinfo, stat_fn=self.stat_fn)
        self.assertEqual(self.calls, [])

    @unittest.skipUnless(os.name == "posix", "bind path semantics require POSIX")
    def test_remove_unmounts_only_verified_bind(self):
        self.current = "26 23 0:23 /source {} ro - ext4 /dev/test ro\n".format(
            self.target)
        removed = mounts.remove_bind(
            str(self.source), str(self.target), runner=self.runner,
            mountinfo_reader=self.mountinfo, stat_fn=self.stat_fn)
        self.assertTrue(removed)
        self.assertEqual(self.calls, [["umount", str(self.target)]])

    def test_fluidd_view_mountpoint_is_created_with_exact_owner_marker(self):
        view = self.root / "native-view"
        digest = hashlib.sha256(b"full-fluidd").hexdigest()
        mounts._prepare_fluidd_view(str(view), digest)
        self.assertEqual(view.stat().st_mode & 0o777, 0o700)
        marker = view / ".stock-first-fluidd-route-owner"
        self.assertEqual(marker.stat().st_mode & 0o777, 0o600)
        self.assertEqual(marker.read_bytes(), mounts._fluidd_view_marker(digest))
        self.assertTrue(mounts._remove_fluidd_view_marker(str(view), digest))
        self.assertFalse(view.exists())

    def test_fluidd_view_does_not_adopt_or_remove_unknown_mountpoint(self):
        view = self.root / "native-view"
        view.mkdir(mode=0o700)
        digest = hashlib.sha256(b"full-fluidd").hexdigest()
        with self.assertRaises(mounts.MountError):
            mounts._prepare_fluidd_view(str(view), digest)
        self.assertTrue(view.is_dir())
        self.assertEqual(list(view.iterdir()), [])
        with self.assertRaises(mounts.MountError):
            mounts._remove_fluidd_view_marker(str(view), digest)

    def test_fluidd_view_cleanup_preserves_unknown_content(self):
        view = self.root / "native-view"
        digest = hashlib.sha256(b"full-fluidd").hexdigest()
        mounts._prepare_fluidd_view(str(view), digest)
        (view / "unowned.txt").write_text("preserve")
        with self.assertRaisesRegex(mounts.MountError, "Unknown content"):
            mounts._remove_fluidd_view_marker(str(view), digest)
        self.assertEqual((view / "unowned.txt").read_text(), "preserve")

    def test_interrupted_fluidd_activation_recovery_removes_only_owned_view(self):
        view = self.root / "native-view"
        digest = hashlib.sha256(b"full-fluidd").hexdigest()
        native_digest = mounts.tree_digest(str(self.source))
        mounts._prepare_fluidd_view(str(view), digest)
        restored = mounts.restore_fluidd(
            str(self.source), str(view), str(self.full), str(self.target),
            native_digest, digest, mountinfo_reader=lambda: "")
        self.assertFalse(restored)
        self.assertFalse(view.exists())

    def test_native_fluidd_recovery_does_not_require_missing_temporary_source(self):
        native_digest = mounts.tree_digest(str(self.source))
        shutil.rmtree(self.full)
        restored = mounts.restore_fluidd(
            str(self.source), str(self.root / "missing-view"), str(self.full),
            str(self.target), native_digest, hashlib.sha256(b"full-fluidd").hexdigest(),
            mountinfo_reader=lambda: "")
        self.assertFalse(restored)
        self.assertFalse(self.full.exists())

    def test_interrupted_fluidd_recovery_preserves_unknown_view_content(self):
        view = self.root / "native-view"
        digest = hashlib.sha256(b"full-fluidd").hexdigest()
        native_digest = mounts.tree_digest(str(self.source))
        mounts._prepare_fluidd_view(str(view), digest)
        unknown = view / "unowned.txt"
        unknown.write_text("preserve")
        with self.assertRaisesRegex(mounts.MountError, "Unknown content"):
            mounts.restore_fluidd(
                str(self.source), str(view), str(self.full), str(self.target),
                native_digest, digest, mountinfo_reader=lambda: "")
        self.assertEqual(unknown.read_text(), "preserve")

    @unittest.skipUnless(os.name == "posix", "symlink test requires POSIX privileges")
    def test_symlink_path_is_rejected(self):
        link = self.root / "link"
        link.symlink_to(self.source, target_is_directory=True)
        with self.assertRaises(mounts.MountError):
            mounts.ensure_bind(str(link), str(self.target), runner=self.runner,
                               mountinfo_reader=self.mountinfo, stat_fn=self.stat_fn)
        self.assertEqual(self.calls, [])

    @unittest.skipUnless(os.name == "posix", "public staging requires POSIX metadata")
    def test_public_tree_is_derived_atomic_readable_and_digest_removed(self):
        identity = hashlib.sha256(str(os.getpid()).encode()).hexdigest()
        destination = mounts.public_tree_path(identity)
        if os.path.lexists(destination):
            self.skipTest("the exact public staging fixture path is already occupied")
        assets = {
            "index.html": b"<html><head></head><body>official</body></html>",
            "assets/app.js": b"official-app",
        }
        original = dict(assets)
        extra_files = {
            "__stock_first__/camera-dashboard-activation.js": b"dashboard-activation",
        }
        digest = mounts.publish_public_tree(
            assets, destination, "__stock_first__/auth.js", b"bridge-source",
            additional_files=extra_files)
        self.assertEqual(mounts.public_tree_digest(
            assets, "__stock_first__/auth.js", b"bridge-source",
            uid=os.geteuid(), gid=os.getegid(),
            additional_files=extra_files), digest)
        self.assertEqual(mounts.public_tree_path(identity), destination)
        self.assertEqual(assets, original)
        self.assertEqual(mounts.tree_digest(destination), digest)
        self.assertEqual(mounts.publish_public_tree(
            assets, destination, "__stock_first__/auth.js", b"bridge-source",
            expected_digest=digest, additional_files=extra_files), digest)
        index = pathlib.Path(destination, "index.html").read_bytes()
        self.assertIn(b"<script src=\"/__stock_first__/auth.js\"></script>", index)
        self.assertIn(b"<script src=\"/__stock_first__/camera-dashboard-activation.js\"></script>", index)
        self.assertIn(b"official-app", pathlib.Path(destination, "assets/app.js").read_bytes())
        self.assertEqual(pathlib.Path(destination, "__stock_first__/auth.js").read_bytes(),
                         b"bridge-source")
        self.assertEqual(pathlib.Path(
            destination, "__stock_first__/camera-dashboard-activation.js").read_bytes(),
            b"dashboard-activation")
        self.assertTrue(mounts.remove_public_tree(destination, digest))
        self.assertFalse(os.path.lexists(destination))

    def test_public_tree_extra_script_rejects_non_helper_paths_and_collisions(self):
        assets = {"index.html": b"<head></head>"}
        for additional_files in (
                {"/etc/stock-first.js": b"x"},
                {"__stock_first__/auth.js": b"collision"},
                {"__stock_first__/../escape.js": b"x"},
                {"__stock_first__/bad\"><script.js": b"x"},
                {"__stock_first__/bad.js": "not-bytes"}):
            with self.subTest(additional_files=additional_files):
                with self.assertRaises(mounts.MountError):
                    mounts.public_tree_digest(
                        assets, "__stock_first__/auth.js", b"bridge",
                        additional_files=additional_files)

    @unittest.skipUnless(os.name == "posix", "public staging requires POSIX metadata")
    def test_public_tree_tamper_is_preserved(self):
        identity = hashlib.sha256(str(os.getpid() + 1).encode()).hexdigest()
        destination = mounts.public_tree_path(identity)
        if os.path.lexists(destination):
            self.skipTest("the exact public staging fixture path is already occupied")
        digest = mounts.publish_public_tree(
            {"index.html": b"<head></head>"}, destination,
            "__stock_first__/auth.js", b"bridge-source")
        pathlib.Path(destination, "index.html").write_bytes(b"altered")
        try:
            with self.assertRaises(mounts.MountError):
                mounts.remove_public_tree(destination, digest)
        finally:
            shutil.rmtree(destination)

    @unittest.skipUnless(os.name == "posix", "real bind test requires Linux")
    def test_real_mount_lifecycle_in_private_mount_namespace(self):
        unshare = shutil.which("unshare")
        mount = shutil.which("mount")
        if not unshare or not mount:
            self.skipTest("Linux mount utilities are unavailable")
        base = pathlib.Path(tempfile.mkdtemp(prefix="stock-first-fluidd-mount-",
                                             dir="/tmp"))
        try:
            native = base / "native"
            view = base / "native-view"
            full = base / "full-fluidd"
            target = base / "served"
            for path in (native, full, target):
                path.mkdir(mode=0o755)
            (native / "index.html").write_bytes(b"native-fluidd")
            (target / "index.html").write_bytes(b"native-fluidd")
            (full / "index.html").write_bytes(b"full-fluidd")
            native_digest = mounts.tree_digest(str(native))
            full_digest = mounts.tree_digest(str(full))
            module_path = str(MODULE)
            script = textwrap.dedent("""
                import importlib.util, pathlib, sys
                import functools, http.server, threading, urllib.request
                spec = importlib.util.spec_from_file_location('mounts', sys.argv[1])
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                native, view, full, target = sys.argv[2:6]
                native_hash, full_hash = sys.argv[6:8]
                args = (native, view, full, target, native_hash, full_hash)
                assert module.activate_fluidd(*args)
                assert pathlib.Path(target, 'index.html').read_bytes() == b'full-fluidd'
                assert pathlib.Path(view, 'index.html').read_bytes() == b'native-fluidd'
                assert module.fluidd_mount_active(view, full, target)
                handler = functools.partial(http.server.SimpleHTTPRequestHandler,
                                            directory=target)
                server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
                thread = threading.Thread(target=server.serve_forever, daemon=True)
                thread.start()
                response = urllib.request.urlopen(
                    'http://127.0.0.1:{}/'.format(server.server_port), timeout=2)
                assert response.status == 200
                assert b'full-fluidd' in response.read()
                try:
                    pathlib.Path(target, 'index.html').write_bytes(b'changed')
                    raise AssertionError('read-only public route accepted a write')
                except OSError:
                    pass
                server.shutdown()
                server.server_close()
                assert module.activate_fluidd(*args)  # idempotent restart
                # An exact owned route is restored even if the add-on tree is
                # later altered; native files remain available for review.
                pathlib.Path(full, 'index.html').write_bytes(b'tampered-full-fluidd')
                assert module.restore_fluidd(*args)
                assert pathlib.Path(target, 'index.html').read_bytes() == b'native-fluidd'
                assert not module.mount_targets(module._read_mountinfo(), view)
                assert not pathlib.Path(view).exists()
                # Recovery after interruption between the two mount steps.
                module._prepare_fluidd_view(view, full_hash)
                module.ensure_bind(native, view)
                assert module.restore_fluidd(*args)
                assert pathlib.Path(target, 'index.html').read_bytes() == b'native-fluidd'
                assert not pathlib.Path(view).exists()
                # A pre-existing foreign mount must block activation untouched.
                foreign = pathlib.Path(target).parent / 'foreign'
                foreign.mkdir()
                (foreign / 'index.html').write_bytes(b'foreign')
                module.ensure_bind(str(foreign), target)
                try:
                    module.activate_fluidd(*args)
                    raise AssertionError('foreign mount was accepted')
                except module.MountError:
                    pass
                assert module.verify_bind(str(foreign), target)
                module.remove_bind(str(foreign), target)
            """)
            result = subprocess.run(
                [unshare, "--mount", "--propagation", "private", sys.executable,
                 "-c", script, module_path, str(native), str(view), str(full),
                 str(target), native_digest, full_digest],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=20)
            if result.returncode and ("Operation not permitted" in result.stderr or
                                      "unshare failed" in result.stderr):
                self.skipTest("isolated mount namespace is unavailable: " + result.stderr.strip())
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual((target / "index.html").read_bytes(), b"native-fluidd")
            self.assertEqual((native / "index.html").read_bytes(), b"native-fluidd")
        finally:
            shutil.rmtree(base)


if __name__ == "__main__":
    unittest.main()
