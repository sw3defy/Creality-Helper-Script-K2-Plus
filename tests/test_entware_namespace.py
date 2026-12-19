import ctypes
import errno
import importlib.util
import os
import pathlib
import stat
import sys
import tempfile
import unittest


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@unittest.skipUnless(sys.platform == "linux" and os.geteuid() == 0,
                     "requires root Linux mount namespaces")
class PrivateGitNamespaceTests(unittest.TestCase):
    def test_random_device_is_private_and_readonly(self):
        entware = load("entware_namespace_test", "scripts/stock-first-entware.py")
        with tempfile.TemporaryDirectory(prefix="stock-first-namespace-test-") as root:
            device = pathlib.Path(root) / "dev" / "urandom"
            device.parent.mkdir(mode=0o700)
            device.touch(mode=0o400, exist_ok=False)
            read_fd, write_fd = os.pipe()
            pid = os.fork()
            if pid == 0:
                os.close(read_fd)
                try:
                    libc = ctypes.CDLL(None, use_errno=True)
                    libc.unshare.argtypes = [ctypes.c_int]
                    libc.mount.argtypes = [ctypes.c_char_p, ctypes.c_char_p,
                                           ctypes.c_char_p, ctypes.c_ulong, ctypes.c_void_p]
                    entware._enter_git_sandbox(root, libc)
                    with open("/dev/urandom", "rb", buffering=0) as stream:
                        if len(stream.read(32)) != 32:
                            raise ValueError("Random device returned insufficient data")
                    os.write(write_fd, b"ok")
                except OSError as error:
                    os.write(write_fd, ("errno:" + str(error.errno)).encode())
                except Exception:
                    os.write(write_fd, b"failed")
                finally:
                    os._exit(0)
            os.close(write_fd)
            try:
                result = os.read(read_fd, 64)
            finally:
                os.close(read_fd)
                os.waitpid(pid, 0)
            if result in (b"errno:1", b"errno:13", b"errno:38"):
                self.skipTest("mount namespaces or bind mounts are unavailable")
            self.assertEqual(result, b"ok")
            self.assertTrue(stat.S_ISREG(device.lstat().st_mode))


class MenuMetadataTests(unittest.TestCase):
    def test_entware_and_backup_show_recorded_installation(self):
        menu = load("menu_entware_status_test", "scripts/stock-first-menu.py")
        ui = load("ui_entware_status_test", "scripts/stock-first-ui.py")
        registry = {"features": {"entware": {"transaction_state": "active"},
                                  "github-backup": {"transaction_state": "disabled"}}}
        statuses = menu._presentation_statuses(ui, registry, "/missing-recovery")
        self.assertEqual(statuses[14], "INSTALLED")
        self.assertEqual(statuses[17], "INSTALLED")
