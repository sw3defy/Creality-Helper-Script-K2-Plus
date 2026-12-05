import importlib.util
import pathlib
import tempfile
import unittest

ROOT = pathlib.Path(__file__).parent.parent
SPEC = importlib.util.spec_from_file_location(
    "stock_first_moonraker_audit", ROOT / "scripts/stock-first-moonraker-audit.py")
audit = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(audit)


class MoonrakerAuditTests(unittest.TestCase):
    def make_tree(self):
        temp_dir = tempfile.TemporaryDirectory()
        root = pathlib.Path(temp_dir.name)
        for absolute in (audit.STOCK_CONFIG, audit.ACTIVE_CONFIG,
                         audit.INIT_SCRIPT, audit.BOOT_LINK):
            path = root / absolute.lstrip("/")
            path.parent.mkdir(parents=True, exist_ok=True)
            if absolute != audit.BOOT_LINK:
                path.write_text("", encoding="utf-8")
        return temp_dir, root

    def test_reports_bounded_topology_without_config_contents_or_paths(self):
        temp_dir, root = self.make_tree()
        with temp_dir:
            (root / audit.STOCK_CONFIG.lstrip("/")).write_text(
                "[include /mnt/UDISK/printer_data/config/moonraker.conf]\n"
                "[authorization]\napi_key: private-value\n", encoding="utf-8")
            (root / audit.ACTIVE_CONFIG.lstrip("/")).write_text(
                "[include extras/private-local.cfg]\n", encoding="utf-8")
            (root / audit.INIT_SCRIPT.lstrip("/")).write_text(
                'CONF="/mnt/UDISK/printer_data/config/moonraker.conf"\n',
                encoding="utf-8")
            result = audit.inspect(str(root))
            text = "\n".join(audit.report(result))

        self.assertTrue(result["files"]["stock_config"])
        self.assertTrue(result["files"]["active_config"])
        self.assertEqual(result["init_config_reference"], "ACTIVE CONFIG")
        self.assertEqual(result["boot_link"], "MISSING")
        self.assertFalse(result["direct_recursive_include"])
        self.assertEqual(result["uninspected_include_count"], 1)
        self.assertNotIn("private-value", text)
        self.assertNotIn("extras/private-local.cfg", text)
        self.assertNotIn("/mnt/UDISK", text)
        self.assertIn("not followed", text)
        self.assertIn("does not validate config semantics", text)

    def test_detects_direct_recursive_include_without_following_files(self):
        temp_dir, root = self.make_tree()
        with temp_dir:
            (root / audit.STOCK_CONFIG.lstrip("/")).write_text(
                "[include /mnt/UDISK/printer_data/config/moonraker.conf]\n",
                encoding="utf-8")
            (root / audit.ACTIVE_CONFIG.lstrip("/")).write_text(
                "[include /usr/share/moonraker/moonraker.conf]\n",
                encoding="utf-8")

            result = audit.inspect(str(root))

        self.assertTrue(result["direct_recursive_include"])

    def test_symlinked_config_is_not_opened_as_regular_file(self):
        temp_dir, root = self.make_tree()
        with temp_dir:
            stock = root / audit.STOCK_CONFIG.lstrip("/")
            stock.write_text(
                "[include /mnt/UDISK/printer_data/config/moonraker.conf]\n",
                encoding="utf-8")
            active = root / audit.ACTIVE_CONFIG.lstrip("/")
            active.unlink()
            try:
                target = root / "unrelated.cfg"
                target.write_text(
                    "[include /usr/share/moonraker/moonraker.conf]\n",
                    encoding="utf-8")
                active.symlink_to(target)
            except OSError as error:
                self.skipTest("symlinks are unavailable: {}".format(error))
            result = audit.inspect(str(root))
        self.assertFalse(result["files"]["active_config"])
        self.assertFalse(result["direct_recursive_include"])


if __name__ == "__main__":
    unittest.main()
