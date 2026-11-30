import importlib.util
import contextlib
import hashlib
import io
import json
import os
import pathlib
import builtins
import subprocess
import sys
import shutil
import tempfile
import types
import unittest
from unittest import mock

SCRIPT = pathlib.Path(__file__).parents[1] / "scripts/integrity/stock-baseline.py"
spec = importlib.util.spec_from_file_location("stock_baseline", SCRIPT)
sb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sb)


class Fixture:
    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        (self.root / "rom/.stock-first-test-readonly").parent.mkdir(parents=True)
        (self.root / "rom/.stock-first-test-readonly").write_text("readonly")
        for root in sb.ROOTS:
            path = self.root / "rom" / root.lstrip("/")
            if root == "/etc/rc.local":
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("stock rc\n")
            else:
                path.mkdir(parents=True, exist_ok=True)
                (path / "stock-file").write_text("stock firmware\n")
        for name, value in (("openwrt_release", "release"),
                            ("openwrt_version", "version"),
                            ("os-release", "os")):
            p = self.root / "rom/etc" / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(value)
        self.template = "TEMPLATE_A"
        template = self.root / "rom/usr/share/klipper/config" / self.template
        template.mkdir(parents=True)
        self.stock_printer = (
            "[printer]\nmax_velocity: 300\n\n[input_shaper]\n"
            "shaper_type_x = mzv\nshaper_freq_x = 40\n"
            "shaper_type_y = mzv\nshaper_freq_y = 40\n"
        )
        for name in sb.SUPPORT_NAMES:
            (template / name).write_text("stock " + name + "\n")
        (template / "printer.cfg").write_text(self.stock_printer)
        for root in sb.ROOTS:
            source = self.root / "rom" / root.lstrip("/")
            dest = self.root / root.lstrip("/")
            dest.parent.mkdir(parents=True, exist_ok=True)
            if source.is_dir():
                shutil.copytree(source, dest, dirs_exist_ok=True)
            else:
                shutil.copy2(source, dest)
        config = self.root / sb.CONFIG_ROOT.lstrip("/")
        config.mkdir(parents=True)
        for name in sb.SUPPORT_NAMES:
            shutil_path = config / name
            shutil_path.write_text("stock " + name + "\n")
        (config / "printer.cfg").write_text(self.active_printer())
        self.config = config

    def active_printer(self, extras=""):
        return (
            "[printer]\nmax_velocity: 300\n\n[input_shaper]\n"
            "#shaper_type_x = mzv\n#shaper_freq_x = 40\n"
            "#shaper_type_y = mzv\n#shaper_freq_y = 40\n\n"
            "#*# <---------------------- SAVE_CONFIG ---------------------->\n"
            "#*# [auto_addr]\n#*# mb_addr_table_uniids = redacted\n"
            "#*# [input_shaper]\n#*# shaper_type_x = mzv\n"
            "#*# shaper_freq_x = 40\n#*# shaper_type_y = mzv\n"
            "#*# shaper_freq_y = 40\n#*# [box]\n#*# cut_pos_x = 10\n" + extras
        )

    def close(self):
        self.tmp.cleanup()


class StockBaselineTests(unittest.TestCase):
    def setUp(self):
        self.fx = Fixture()

    def tearDown(self):
        self.fx.close()

    def candidate(self):
        return sb.candidate(str(self.fx.root))

    def test_clean_stock_and_expected_calibration(self):
        baseline, inventory, approvals = self.candidate()
        self.assertEqual(baseline["schema"], 3)
        self.assertEqual(baseline["identity"]["rom_template"], self.fx.template)
        self.assertGreater(len(baseline["firmware"]), 6)
        self.assertIn(sb.CONFIG_ROOT, inventory)
        self.assertEqual(approvals["calibration_fields"]["input_shaper"],
                         sorted(sb.CALIBRATION["input_shaper"]))

    def test_unmodified_stock_configuration(self):
        (self.fx.config / "printer.cfg").write_text(self.fx.stock_printer)
        baseline, _, approvals = self.candidate()
        self.assertEqual(approvals["calibration_fields"], {})
        self.assertEqual(len(baseline["configuration"]), len(sb.CONFIG_NAMES))

    def test_missing_and_ambiguous_template_fail_closed(self):
        (self.fx.root / "rom/usr/share/klipper/config/TEMPLATE_A/gcode_macro.cfg").unlink()
        with self.assertRaises(RuntimeError):
            self.candidate()
        other = self.fx.root / "rom/usr/share/klipper/config/TEMPLATE_B"
        other.mkdir()
        for name in sb.SUPPORT_NAMES:
            (other / name).write_text("stock " + name + "\n")
        with self.assertRaises(RuntimeError):
            self.candidate()

    def test_modified_rom_and_stock_macro_fail_closed(self):
        (self.fx.root / "rom/usr/share/klipper/klippy/stock-file").write_text("changed")
        with self.assertRaises(RuntimeError):
            self.candidate()
        (self.fx.root / "rom/usr/share/klipper/config/TEMPLATE_A/gcode_macro.cfg").write_text("changed")
        with self.assertRaises(RuntimeError):
            self.candidate()

    def test_unexpected_live_firmware_file_and_symlink_fail(self):
        extra = self.fx.root / "usr/share/moonraker/unexpected.py"
        extra.write_text("unexpected")
        with self.assertRaises(RuntimeError):
            self.candidate()
        extra.unlink()
        link = self.fx.root / "usr/share/moonraker/unexpected-link"
        try:
            link.symlink_to("moonraker.conf")
        except OSError:
            self.skipTest("symlinks unavailable")
        with self.assertRaises(RuntimeError):
            self.candidate()

    def test_missing_and_modified_active_firmware_are_detected(self):
        active = self.fx.root / "usr/share/klipper/klippy/stock-file"
        active.write_text("modified live firmware")
        with self.assertRaises(RuntimeError):
            self.candidate()
        active.write_text("stock firmware\n")
        active.unlink()
        with self.assertRaises(RuntimeError):
            self.candidate()

    def test_unexpected_files_and_symlinks_are_inventoried(self):
        (self.fx.config / "extra.bin").write_text("extra")
        _, inv, _ = self.candidate()
        self.assertIn(sb.CONFIG_ROOT + "/extra.bin", inv)
        (self.fx.config / "extra.bin").unlink()
        try:
            (self.fx.config / "link.cfg").symlink_to("printer.cfg")
        except OSError:
            self.skipTest("symlinks unavailable")
        with self.assertRaises(RuntimeError):
            self.candidate()

    def test_unauthorized_include_and_movement_changes_fail(self):
        for changed in ("[include other.cfg]\n", "max_velocity: 301\n"):
            (self.fx.config / "printer.cfg").write_text(self.fx.active_printer().replace(
                "[printer]\nmax_velocity: 300\n", "[printer]\nmax_velocity: 300\n" + changed))
            with self.assertRaises(RuntimeError):
                self.candidate()

    def test_unexpected_save_config_sections_fields_malformed_duplicates_fail(self):
        for suffix in ("#*# [other]\n#*# x = y\n",
                       "#*# [box]\n#*# x = 1\n",
                       "#*# [box]\n#*# cut_pos_x = 1\n#*# cut_pos_x = 2\n",
                       "#*# [box]\n#*# cut_pos_x\n"):
            (self.fx.config / "printer.cfg").write_text(self.fx.active_printer(suffix))
            with self.assertRaises(RuntimeError):
                self.candidate()

    def test_native_backups_are_explicitly_approval_bound(self):
        (self.fx.config / "printer-20261130.cfg").write_text("unreviewed contents")
        _, _, approvals = self.candidate()
        self.assertEqual(approvals["backup_count"], 1)
        self.assertEqual(len(approvals["backup_hashes_digest"]), 64)

    def test_native_backup_requires_its_own_digest_approval(self):
        (self.fx.config / "printer-20261130.cfg").write_text("review these bytes")
        baseline, inventory, approvals = self.candidate()
        candidate_dir = self.fx.root / "candidate-with-backup"
        sb.write_candidate(str(candidate_dir), baseline, inventory, approvals)
        args = type("Args", (), {
            "candidate": str(candidate_dir), "output": str(self.fx.root / "no-backup-approval"),
            "approve_candidate": approvals["candidate_digest"],
            "approve_identity": approvals["firmware_identity_digest"],
            "approve_configs": approvals["configuration_hashes_digest"],
            "approve_backups": "", "system_root": str(self.fx.root),
        })()
        with self.assertRaises(RuntimeError):
            sb.cmd_finalize(args)
        args.approve_backups = approvals["backup_hashes_digest"]
        sb.cmd_finalize(args)

    def test_explicit_approval_and_revalidation_flow(self):
        baseline, inventory, approvals = self.candidate()
        candidate_dir = self.fx.root / "candidate"
        sb.write_candidate(str(candidate_dir), baseline, inventory, approvals)
        output = self.fx.root / "approved"
        args = type("Args", (), {
            "candidate": str(candidate_dir), "output": str(output),
            "approve_candidate": approvals["candidate_digest"],
            "approve_identity": approvals["firmware_identity_digest"],
            "approve_configs": approvals["configuration_hashes_digest"],
            "approve_backups": "", "system_root": str(self.fx.root),
        })()
        sb.cmd_finalize(args)
        self.assertTrue((output / "stock-baseline-v3.json").is_file())
        args.output = str(self.fx.root / "changed-output")
        (self.fx.config / "box.cfg").write_text("changed after approval")
        with self.assertRaises(RuntimeError):
            sb.cmd_finalize(args)

    def test_native_moonraker_backup_validation(self):
        cfg = self.fx.root / "moonraker.conf"
        backup = self.fx.root / ".moonraker.conf.bkp"
        cfg.write_text("[server]\nhost: 127.0.0.1\n")
        backup.write_text("[server]\nhost = 127.0.0.1\n")
        os.chmod(cfg, 0o600)
        os.chmod(backup, 0o600)
        old_cfg, old_backup = sb.checker.NATIVE_CONFIG, sb.checker.NATIVE_BACKUP
        try:
            sb.checker.NATIVE_CONFIG = str(cfg)
            sb.checker.NATIVE_BACKUP = str(backup)
            firmware = {str(cfg): sb.checker.metadata(str(cfg))}
            self.assertTrue(sb.checker.valid_native_backup(str(backup), firmware))
            backup.write_text("[server]\nhost = changed\n")
            self.assertFalse(sb.checker.valid_native_backup(str(backup), firmware))
        finally:
            sb.checker.NATIVE_CONFIG, sb.checker.NATIVE_BACKUP = old_cfg, old_backup

    def test_candidate_tampering_and_live_state_change_are_rejected(self):
        baseline, inventory, approvals = self.candidate()
        baseline["firmware"][next(iter(baseline["firmware"]))]["mode"] ^= 1
        self.assertNotEqual(sb.bundle_digest(baseline, inventory),
                            approvals["candidate_digest"])
        (self.fx.config / "gcode_macro.cfg").write_text("changed after approval")
        with self.assertRaises(RuntimeError):
            sb.candidate(str(self.fx.root))

    def test_atomic_publication_and_overwrite_prevention(self):
        baseline, inventory, approvals = self.candidate()
        out = self.fx.root / "published"
        sb.atomic_publish(str(out), baseline, inventory, approvals, None)
        self.assertTrue((out / "stock-baseline-v3.json.sha256").is_file())
        for name in ("stock-baseline-v3.json", "stock-baseline-v3.json.sha256",
                     "stock-config-inventory-v3.json",
                     "stock-config-inventory-v3.json.sha256"):
            sb.checker.secure_reference(str(out / name))
        with self.assertRaises(RuntimeError):
            sb.atomic_publish(str(out), baseline, inventory, approvals, None)

    def test_interrupted_publication_leaves_no_partial_destination(self):
        baseline, inventory, approvals = self.candidate()
        out = self.fx.root / "interrupted"
        real_open = builtins.open
        def fail_inventory(path, *args, **kwargs):
            if str(path).endswith("stock-config-inventory-v3.json"):
                raise OSError("synthetic interrupted write")
            return real_open(path, *args, **kwargs)
        with mock.patch("builtins.open", side_effect=fail_inventory):
            with self.assertRaises(OSError):
                sb.atomic_publish(str(out), baseline, inventory, approvals, None)
        self.assertFalse(out.exists())
        self.assertFalse(list(self.fx.root.glob(".stock-baseline-*")))

    def test_v31_schema_compatibility_and_nonzero_failure(self):
        baseline, inventory, _ = self.candidate()
        self.assertEqual(set(baseline), {"schema", "created_utc", "firmware",
                         "configuration", "identity", "build_fingerprint"})
        self.assertEqual(baseline["build_fingerprint"],
                         sb.digest_object(baseline["identity"]))
        self.assertEqual(set(baseline["configuration"]),
                         {sb.CONFIG_ROOT + "/" + n for n in sb.CONFIG_NAMES})
        expected = dict(inventory)
        actual = dict(inventory)
        removed = next(path for path in actual if path != sb.CONFIG_ROOT)
        del actual[removed]
        added = sb.CONFIG_ROOT + "/unexpected"
        actual[added] = {"type": "file", "mode": 0o644, "uid": 0,
                         "gid": 0, "sha256": "0" * 64}
        issues, counts = [], sb.Counter()
        sb.checker.compare(expected, actual, "CONFIG_INVENTORY", issues, counts)
        for path in sorted(set(actual) - set(expected)):
            issues.append(("ADDED", "CONFIG_INVENTORY", path))
        self.assertIn(("MISSING", "CONFIG_INVENTORY", removed), issues)
        self.assertIn(("ADDED", "CONFIG_INVENTORY", added), issues)

        # Exercise the committed V3.1 checker against generated references by
        # translating its fixed printer paths into this isolated fixture.
        ref_dir = self.fx.root / "v31-reference"
        ref_dir.mkdir()
        documents = {
            "baseline.json": baseline,
            "inventory.json": inventory,
        }
        paths = {}
        for name, value in documents.items():
            path = ref_dir / name
            data = json.dumps(value, sort_keys=True, indent=2).encode() + b"\n"
            path.write_bytes(data)
            checksum = pathlib.Path(str(path) + ".sha256")
            checksum.write_text(hashlib.sha256(data).hexdigest() + "\n")
            paths[name] = (str(path), str(checksum))

        original_os = sb.checker.os
        original_metadata = sb.checker.metadata
        original_digest = sb.checker.digest
        original_argv = sys.argv
        def mapped(path):
            if path == "/rom" or path.startswith("/rom/"):
                return str(self.fx.root / path.lstrip("/"))
            if path == sb.CONFIG_ROOT or path.startswith(sb.CONFIG_ROOT + "/"):
                return str(self.fx.root / path.lstrip("/"))
            if any(path == root or path.startswith(root + "/") for root in sb.ROOTS):
                return str(self.fx.root / path.lstrip("/"))
            return path
        class PathProxy:
            def __getattr__(self, name):
                member = getattr(os.path, name)
                if name == "lexists":
                    return lambda path: member(mapped(path))
                return member
        class OSProxy:
            path = PathProxy()
            def __getattr__(self, name):
                member = getattr(os, name)
                if name == "statvfs":
                    return lambda path: types.SimpleNamespace(f_flag=os.ST_RDONLY)
                if name in ("lstat", "listdir", "readlink"):
                    return lambda path, *a, **kw: member(mapped(path), *a, **kw)
                return member
        try:
            sb.checker.os = OSProxy()
            sb.checker.metadata = lambda path: original_metadata(mapped(path))
            sb.checker.digest = lambda path: original_digest(mapped(path))
            sys.argv = ["checker", *paths["baseline.json"], *paths["inventory.json"]]
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(sb.checker.main(), 0)
            (self.fx.config / "new.cfg").write_text("unexpected executable config")
            sys.argv = ["checker", *paths["baseline.json"], *paths["inventory.json"]]
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(sb.checker.main(), 2)
        finally:
            sb.checker.os = original_os
            sb.checker.metadata = original_metadata
            sb.checker.digest = original_digest
            sys.argv = original_argv
        with self.assertRaises(RuntimeError):
            sb.rom_is_readonly(str(self.fx.root) + "-missing")
        result = subprocess.run([
            sys.executable, str(SCRIPT), "candidate", "--output",
            str(self.fx.root / "cli-failure"),
        ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
        self.assertEqual(result.returncode, 1)

    def test_fixture_without_readonly_evidence_fails(self):
        marker = self.fx.root / "rom/.stock-first-test-readonly"
        marker.unlink()
        with self.assertRaises(RuntimeError):
            sb.rom_is_readonly(str(self.fx.root))


if __name__ == "__main__":
    unittest.main()
