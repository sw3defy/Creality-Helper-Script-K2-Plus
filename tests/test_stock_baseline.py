import importlib.util
import contextlib
import concurrent.futures
import hashlib
import io
import json
import os
import pathlib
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
                            ("openwrt_version", "version")):
            p = self.root / "rom/etc" / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(value)
        os_release = self.root / "rom/usr/lib/os-release"
        os_release.parent.mkdir(parents=True, exist_ok=True)
        os_release.write_text("os")
        (self.root / "rom/etc/os-release").symlink_to(
            "../usr/lib/os-release")
        self.template = "TEMPLATE_A"
        template = self.root / "rom/usr/share/klipper/config" / self.template
        template.mkdir(parents=True)
        self.stock_printer = (
            "[printer]\nmax_velocity: 300\n\n[input_shaper]\n"
            "shaper_type_x = mzv\nshaper_freq_x = 40\n"
            "shaper_type_y = mzv\nshaper_freq_y = 40\n"
            "\n[stepper_x]\nposition_min: -10\nposition_max: 359\n"
            "\n[bed_mesh]\nmesh_min: 5,5\nmesh_max: 345,345\n"
            "probe_count: 9,9\nmesh_pps: 2,2\n"
            "bicubic_tension: 0.2\nalgorithm: bicubic\n"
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
            "[stepper_x]\nposition_min: -10\nposition_max: 359\n"
            "\n[bed_mesh]\nmesh_min: 5,5\nmesh_max: 345,345\n"
            "probe_count: 9,9\nmesh_pps: 2,2\n"
            "bicubic_tension: 0.2\nalgorithm: bicubic\n\n"
            "#*# <---------------------- SAVE_CONFIG ---------------------->\n"
            "#*# DO NOT EDIT THIS BLOCK OR BELOW. The contents are auto-generated.\n"
            "#*#\n"
            "#*# [auto_addr]\n#*# mb_addr_table_uniids =\n"
            "#*# \t0xA5, 0x00, 0xA5, 0x00, 0xA5, 0x00, "
            "0xA5, 0x00, 0xA5, 0x00, 0xA5, 0x00\n"
            "#*# \t0x00\n#*# \t0x00\n#*# \t0x00\n#*#\n"
            "#*# [input_shaper]\n#*# shaper_type_x = mzv\n"
            "#*# shaper_freq_x = 40\n#*# shaper_type_y = mzv\n"
            "#*# shaper_freq_y = 40\n#*# [box]\n#*# cut_pos_x = 10\n" + extras
        )

    @staticmethod
    def bed_mesh_profile(x_count=9, y_count=9, mesh_min=(5, 5),
                         mesh_max=(345, 345), x_pps=2, y_pps=2,
                         algo="bicubic", tension="0.2", point="0.000000"):
        rows = "".join(
            "#*# \t  " + ", ".join([point] * x_count) + "\n"
            for _ in range(y_count))
        return (
            "#*# [bed_mesh default]\n#*# version = 1\n#*# points =\n" + rows +
            "#*# x_count = {0}\n#*# y_count = {1}\n"
            "#*# mesh_x_pps = {2}\n#*# mesh_y_pps = {3}\n"
            "#*# algo = {4}\n#*# tension = {5}\n"
            "#*# min_x = {6}\n#*# max_x = {7}\n"
            "#*# min_y = {8}\n#*# max_y = {9}\n".format(
                x_count, y_count, x_pps, y_pps, algo, tension,
                mesh_min[0], mesh_max[0], mesh_min[1], mesh_max[1]))

    def close(self):
        self.tmp.cleanup()


class StockBaselineTests(unittest.TestCase):
    def setUp(self):
        self.fx = Fixture()

    def tearDown(self):
        self.fx.close()

    def candidate(self):
        return sb.candidate(str(self.fx.root))

    def test_descriptor_inventory_matches_path_reference_without_following_links(self):
        root = self.fx.root / "rom/usr/share/klipper/klippy"
        nested = root / "nested"
        nested.mkdir()
        (nested / "extra.py").write_bytes(b"fixture payload\n")
        link = root / "nested-link"
        link.symlink_to("nested", target_is_directory=True)
        if not sb.checker._descriptor_walk_supported():
            self.skipTest("descriptor-relative no-follow APIs are unavailable")
        actual = {}
        reference = {}
        prefix = str(self.fx.root / "rom")
        original_lstat = sb.checker.os.lstat
        with mock.patch.object(sb.checker.os, "lstat", wraps=original_lstat) as fast_lstat:
            sb.checker.collect(str(root), actual, prefix)
        with mock.patch.object(sb.checker.os, "lstat", wraps=original_lstat) as path_lstat:
            sb.checker.collect_path_based(str(root), reference, prefix)
        self.assertEqual(actual, reference)
        self.assertLess(fast_lstat.call_count, path_lstat.call_count)
        self.assertEqual(actual["/usr/share/klipper/klippy/nested-link"]["type"],
                         "symlink")
        self.assertNotIn("/usr/share/klipper/klippy/nested-link/extra.py", actual)

    def test_descriptor_inventory_rejects_symlinked_scan_root_components(self):
        if not sb.checker._descriptor_walk_supported():
            self.skipTest("descriptor-relative no-follow APIs are unavailable")
        link = self.fx.root / "rom/usr/share/klipper/linked-parent"
        link.symlink_to(".", target_is_directory=True)
        with self.assertRaises(RuntimeError):
            sb.checker.collect(str(link / "klippy"), {}, str(self.fx.root / "rom"))

    def test_descriptor_inventory_fails_if_a_file_changes_while_hashing(self):
        if not sb.checker._descriptor_walk_supported():
            self.skipTest("descriptor-relative no-follow APIs are unavailable")
        root = self.fx.root / "rom/usr/share/klipper/klippy"
        target = root / "a-race"
        target.write_bytes(b"x" * (2 * 1024 * 1024))
        original_read = sb.checker.os.read
        changed = [False]

        def mutate_after_first_chunk(descriptor, size):
            data = original_read(descriptor, size)
            if not changed[0]:
                changed[0] = True
                target.write_bytes(b"changed")
            return data

        with mock.patch.object(sb.checker.os, "read",
                               side_effect=mutate_after_first_chunk):
            with self.assertRaisesRegex(RuntimeError, "changed while hashing"):
                sb.checker.collect(str(root), {}, str(self.fx.root / "rom"))

    def test_clean_stock_and_expected_calibration(self):
        baseline, inventory, approvals = self.candidate()
        self.assertEqual(baseline["schema"], 3)
        self.assertEqual(baseline["identity"]["rom_template"], self.fx.template)
        self.assertGreater(len(baseline["firmware"]), 6)
        self.assertIn(sb.CONFIG_ROOT, inventory)
        self.assertEqual(approvals["calibration_fields"]["input_shaper"],
                         sorted(sb.CALIBRATION["input_shaper"]))

    def test_device_specific_references_preserve_distinct_build_and_calibration(self):
        first, _inventory, first_approvals = self.candidate()
        second_fixture = Fixture()
        try:
            second_config = second_fixture.config / "printer.cfg"
            second_config.write_text(
                second_config.read_text().replace(
                    "#*# shaper_freq_x = 40", "#*# shaper_freq_x = 47").replace(
                    "#*# shaper_freq_y = 40", "#*# shaper_freq_y = 43"))
            alternate_runtime = types.SimpleNamespace(
                machine="aarch64", release=os.uname().release)
            with mock.patch.object(sb.os, "uname", return_value=alternate_runtime):
                second, _second_inventory, second_approvals = sb.candidate(
                    str(second_fixture.root))
        finally:
            second_fixture.close()
        self.assertNotEqual(first["build_fingerprint"], second["build_fingerprint"])
        self.assertNotEqual(first["configuration"], second["configuration"])
        self.assertEqual(first_approvals["calibration_fields"],
                         second_approvals["calibration_fields"])

    def test_native_os_release_symlink_is_accepted_and_hashed_by_content(self):
        link = self.fx.root / "rom/etc/os-release"
        destination = self.fx.root / "rom/usr/lib/os-release"
        self.assertTrue(link.is_symlink())
        self.assertEqual(os.readlink(link), "../usr/lib/os-release")
        baseline, _, _ = self.candidate()
        self.assertEqual(
            baseline["identity"]["build_files"]["/rom/etc/os-release"],
            hashlib.sha256(destination.read_bytes()).hexdigest(),
        )

    def test_existing_regular_os_release_schema3_shape_remains_compatible(self):
        link = self.fx.root / "rom/etc/os-release"
        link.unlink()
        link.write_text("legacy regular identity file")
        baseline, _, _ = self.candidate()
        self.assertIn("/rom/etc/os-release", baseline["identity"]["build_files"])

    def test_os_release_unexpected_target_and_broken_destination_fail(self):
        link = self.fx.root / "rom/etc/os-release"
        destination = self.fx.root / "rom/usr/lib/os-release"
        link.unlink()
        link.symlink_to("../../etc/passwd")
        with self.assertRaisesRegex(RuntimeError, "Unsupported firmware identity symlink target"):
            sb.identity_snapshot(str(self.fx.root))
        link.unlink()
        link.symlink_to("../usr/lib/os-release")
        content = destination.read_bytes()
        destination.unlink()
        with self.assertRaisesRegex(RuntimeError, "Invalid firmware identity symlink destination"):
            sb.identity_snapshot(str(self.fx.root))
        destination.write_bytes(content)

    def test_os_release_destination_cannot_escape_rom_or_use_symlinked_components(self):
        rom_usr = self.fx.root / "rom/usr"
        saved_usr = self.fx.root / "rom/usr-saved"
        outside = self.fx.root / "outside-usr"
        rom_usr.rename(saved_usr)
        (outside / "lib").mkdir(parents=True)
        (outside / "lib/os-release").write_text("outside")
        rom_usr.symlink_to(outside, target_is_directory=True)
        with self.assertRaisesRegex(RuntimeError, "Invalid firmware identity destination"):
            sb.identity_snapshot(str(self.fx.root))

        rom_usr.unlink()
        saved_usr.rename(rom_usr)
        lib = rom_usr / "lib"
        saved_lib = rom_usr / "lib-saved"
        lib.rename(saved_lib)
        lib.symlink_to(saved_lib, target_is_directory=True)
        with self.assertRaisesRegex(RuntimeError, "Invalid firmware identity destination"):
            sb.identity_snapshot(str(self.fx.root))

    def test_identity_validation_distinguishes_missing_files_and_insecure_parents(self):
        release = self.fx.root / "rom/etc/openwrt_release"
        content = release.read_bytes()
        release.unlink()
        with self.assertRaisesRegex(RuntimeError, "Missing firmware identity file"):
            sb.identity_snapshot(str(self.fx.root))
        release.write_bytes(content)

        lib = self.fx.root / "rom/usr/lib"
        os.chmod(lib, 0o777)
        with self.assertRaisesRegex(RuntimeError, "Invalid firmware identity destination directory"):
            sb.identity_snapshot(str(self.fx.root))

    def test_identity_generation_requires_readonly_rom_evidence(self):
        marker = self.fx.root / "rom/.stock-first-test-readonly"
        marker.unlink()
        with self.assertRaisesRegex(RuntimeError, "read-only marker missing"):
            sb.identity_snapshot(str(self.fx.root))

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
        with self.assertRaises(RuntimeError):
            self.candidate()
        (self.fx.config / "extra.bin").unlink()
        nested = self.fx.config / "nested"
        nested.mkdir()
        with self.assertRaises(RuntimeError):
            self.candidate()
        nested.rmdir()
        (self.fx.config / "printer-old.cfg").write_text("untrusted")
        with self.assertRaises(RuntimeError):
            self.candidate()
        (self.fx.config / "printer-old.cfg").unlink()
        (self.fx.config / "printer-20261340_999999.cfg").write_text("invalid timestamp")
        with self.assertRaises(RuntimeError):
            self.candidate()
        (self.fx.config / "printer-20261340_999999.cfg").unlink()
        try:
            (self.fx.config / "link.bin").symlink_to("printer.cfg")
        except OSError:
            self.skipTest("symlinks unavailable")
        with self.assertRaises(RuntimeError):
            self.candidate()

    def test_protected_configuration_requires_secure_regular_files(self):
        path = self.fx.config / "box.cfg"
        os.chmod(path, 0o666)
        with self.assertRaises(RuntimeError):
            self.candidate()
        os.chmod(path, 0o644)
        path.unlink()
        path.symlink_to("gcode_macro.cfg")
        with self.assertRaises(RuntimeError):
            self.candidate()

    def test_identity_snapshot_is_scoped_but_protected_files_stay_checked(self):
        root = str(self.fx.root)
        _, expected = sb.config_snapshot(root)
        (self.fx.config / "unrelated.dat").write_bytes(b"fixture")
        self.assertEqual(sb.protected_config_snapshot(root), expected)
        with self.assertRaises(RuntimeError):
            sb.config_snapshot(root)
        os.chmod(self.fx.config / "box.cfg", 0o666)
        with self.assertRaises(RuntimeError):
            sb.protected_config_snapshot(root)

    def test_unauthorized_include_and_movement_changes_fail(self):
        for changed in ("[include other.cfg]\n", "max_velocity: 301\n"):
            (self.fx.config / "printer.cfg").write_text(self.fx.active_printer().replace(
                "[printer]\nmax_velocity: 300\n", "[printer]\nmax_velocity: 300\n" + changed))
            with self.assertRaises(RuntimeError):
                self.candidate()

    def test_input_shaper_change_is_section_scoped_and_value_exact(self):
        cases = (
            self.fx.active_printer().replace(
                "#shaper_type_x = mzv", "#shaper_type_x = custom"),
            self.fx.active_printer().replace(
                "[input_shaper]", "[input_shaper]\n[input_shaper]", 1),
            self.fx.active_printer().replace(
                "[printer]\nmax_velocity: 300\n",
                "[printer]\n\nmax_velocity: 300\n", 1),
            self.fx.active_printer().replace(
                "#shaper_freq_y = 40", "#shaper_freq_y = 40  "),
        )
        for content in cases:
            (self.fx.config / "printer.cfg").write_text(content)
            with self.assertRaises(RuntimeError):
                self.candidate()

    def test_native_config_backup_allows_only_one_extra_terminal_blank_line(self):
        printer = self.fx.config / "printer.cfg"
        printer.write_text(self.fx.stock_printer + "\n")
        self.assertEqual(sb.checker.validate_printer_config(
            str(printer), str(self.fx.root / "rom/usr/share/klipper/config" /
                              self.fx.template / "printer.cfg")), {})
        printer.write_text(self.fx.stock_printer + "\n\n")
        with self.assertRaises(RuntimeError):
            sb.checker.validate_printer_config(
                str(printer), str(self.fx.root / "rom/usr/share/klipper/config" /
                                  self.fx.template / "printer.cfg"))

    def test_native_bed_mesh_profile_addition_and_replacement_are_validated(self):
        printer = self.fx.config / "printer.cfg"
        printer.write_text(self.fx.active_printer(
            self.fx.bed_mesh_profile()))
        baseline, _inventory, approvals = self.candidate()
        self.assertEqual(baseline["schema"], 3)
        self.assertEqual(approvals["calibration_fields"]["bed_mesh default"],
                         sorted(sb.CALIBRATION["bed_mesh default"]))

        printer.write_text(self.fx.active_printer(
            self.fx.bed_mesh_profile(point="0.125000")))
        _baseline, _inventory, updated_approvals = self.candidate()
        self.assertIn("bed_mesh default",
                      updated_approvals["calibration_fields"])

        unindented = self.fx.bed_mesh_profile().replace(
            "#*# \t  ", "#*# \t")
        printer.write_text(self.fx.active_printer(unindented))
        self.candidate()

    def test_native_bed_mesh_dimensions_and_bounds_come_from_rom_template(self):
        stock = self.fx.root / "rom/usr/share/klipper/config" / self.fx.template / "printer.cfg"
        stock_text = stock.read_text()
        stock_text = (stock_text.replace("mesh_min: 5,5", "mesh_min: 10,12")
                      .replace("mesh_max: 345,345", "mesh_max: 330,340")
                      .replace("probe_count: 9,9", "probe_count: 5,4")
                      .replace("mesh_pps: 2,2", "mesh_pps: 1,2"))
        stock.write_text(stock_text)
        shutil.copyfile(
            stock, self.fx.root / "usr/share/klipper/config" /
            self.fx.template / "printer.cfg")
        active = self.fx.active_printer(
            self.fx.bed_mesh_profile(x_count=5, y_count=4,
                                     mesh_min=(10, 12), mesh_max=(330, 340),
                                     x_pps=1, y_pps=2))
        active = (active.replace("mesh_min: 5,5", "mesh_min: 10,12")
                  .replace("mesh_max: 345,345", "mesh_max: 330,340")
                  .replace("probe_count: 9,9", "probe_count: 5,4")
                  .replace("mesh_pps: 2,2", "mesh_pps: 1,2"))
        (self.fx.config / "printer.cfg").write_text(active)
        _baseline, _inventory, approvals = self.candidate()
        self.assertIn("bed_mesh default", approvals["calibration_fields"])

    def test_malformed_native_bed_mesh_dimensions_points_and_parameters_fail(self):
        valid = self.fx.bed_mesh_profile()
        cases = (
            valid.replace("#*# x_count = 9", "#*# x_count = 8", 1),
            valid.replace("#*# y_count = 9", "#*# y_count = 8", 1),
            valid.replace("0.000000", "NaN", 1),
            valid.replace("#*# min_x = 5", "#*# min_x = 6", 1),
            valid.replace("#*# \t  0.000000", "#*# \t 0.000000", 1),
            valid.replace("#*# \t  0.000000", "#*# \t   0.000000", 1),
            valid.replace("#*# mesh_x_pps = 2", "#*# mesh_x_pps = -1", 1),
            valid.replace("#*# version = 1", "#*# version = 2", 1),
            valid.replace("#*# tension = 0.2", "#*# tension = 9.0", 1),
        )
        printer = self.fx.config / "printer.cfg"
        for profile in cases:
            printer.write_text(self.fx.active_printer(profile))
            with self.assertRaises(RuntimeError):
                self.candidate()

    def test_duplicate_unknown_and_protected_saved_sections_fail(self):
        profiles = self.fx.bed_mesh_profile()
        for suffix in (
                profiles + profiles,
                profiles + "#*# [bed_mesh default]\n#*# version = 1\n",
                profiles + "#*# [printer]\n#*# max_velocity = 1\n",
                profiles.replace("#*# algo = bicubic",
                                 "#*# unexpected = enabled\n#*# algo = bicubic")):
            (self.fx.config / "printer.cfg").write_text(
                self.fx.active_printer(suffix))
            with self.assertRaises(RuntimeError):
                self.candidate()

    def test_timestamped_native_printer_backups_require_valid_content_and_metadata(self):
        backup = self.fx.config / "printer-20261130_184201.cfg"
        backup_text = self.fx.active_printer(self.fx.bed_mesh_profile())
        backup_text = backup_text.replace("#*# \t0x", "#*# \t  0x")
        backup.write_text(backup_text)
        _baseline, _inventory, approvals = self.candidate()
        self.assertEqual(approvals["backup_count"], 1)

        backup.write_text("[printer]\nmax_velocity: 999\n")
        with self.assertRaises(RuntimeError):
            self.candidate()
        backup.write_text(self.fx.active_printer(self.fx.bed_mesh_profile()))
        os.chmod(backup, 0o666)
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

    def test_native_auto_addr_serialization_uses_per_entry_hex_byte_rows(self):
        printer = self.fx.config / "printer.cfg"
        printer.write_text(self.fx.active_printer())
        _main, fields = sb.split_config(str(printer))
        rows = sb.checker.parse_saved_config(str(printer))[1]["auto_addr"][
            "mb_addr_table_uniids"]
        self.assertEqual(len(rows), 4)
        self.assertEqual(len(rows[0].split(", ")), 12)
        self.assertEqual(rows[1:], ["0x00", "0x00", "0x00"])
        self.assertIn("auto_addr", fields)
        # Repeated byte values are expected across separate UNIIDs and are not
        # duplicate device identifiers.
        _baseline, _inventory, _approvals = self.candidate()

    def test_native_auto_addr_rejects_non_native_rows_and_wrong_table_shape(self):
        valid = self.fx.active_printer()
        native_first_row = (
            "#*# \t0xA5, 0x00, 0xA5, 0x00, 0xA5, 0x00, "
            "0xA5, 0x00, 0xA5, 0x00, 0xA5, 0x00")
        cases = (
            valid.replace("0xA5, 0x00", "0xG5, 0x00", 1),
            valid.replace("#*# \t0xA5", "#*# \t 0xA5", 1),
            valid.replace("0xA5, 0x00", "0xA5,0x00", 1),
            valid.replace(native_first_row,
                          "#*# \t" + ", ".join(["0xA5"] * 13), 1),
            valid.replace("#*# \t0x00\n#*# \t0x00\n#*# \t0x00\n",
                          "#*# \t0x00\n#*# \t0x00\n", 1),
            valid.replace("#*# \t0x00\n", "#*# \t\n", 1),
            valid.replace("#*# \t0x00\n#*# \t0x00\n#*# \t0x00\n",
                          "#*# \t0x00\n#*# \t0x00\n#*# \t0x00\n"
                          "#*# \t0x00\n", 1),
        )
        printer = self.fx.config / "printer.cfg"
        for content in cases:
            printer.write_text(content)
            with self.assertRaises(RuntimeError):
                self.candidate()

    def test_exact_save_config_marker_and_post_marker_fail_closed(self):
        content = self.fx.active_printer().replace(
            "[printer]\n", "# this mentions SAVE_CONFIG but is not the native marker\n[printer]\n", 1)
        (self.fx.config / "printer.cfg").write_text(content)
        main, fields = sb.split_config(self.fx.config / "printer.cfg")
        self.assertIn("# this mentions SAVE_CONFIG but is not the native marker", main)
        self.assertIn("auto_addr", fields)

        duplicate = self.fx.active_printer() + "#*# <---------------------- SAVE_CONFIG ---------------------->\n"
        (self.fx.config / "printer.cfg").write_text(duplicate)
        with self.assertRaises(RuntimeError):
            self.candidate()

        executable = self.fx.active_printer() + "[printer]\nmax_velocity: 999\n"
        (self.fx.config / "printer.cfg").write_text(executable)
        with self.assertRaises(RuntimeError):
            self.candidate()

        malformed = self.fx.active_printer().replace(
            "#*# [box]", "#*# [box\n", 1)
        (self.fx.config / "printer.cfg").write_text(malformed)
        with self.assertRaises(RuntimeError):
            self.candidate()

        missing_notice = self.fx.active_printer().replace(
            "#*# DO NOT EDIT THIS BLOCK OR BELOW. The contents are auto-generated.\n", "", 1)
        (self.fx.config / "printer.cfg").write_text(missing_notice)
        with self.assertRaises(RuntimeError):
            self.candidate()

        duplicate_notice = self.fx.active_printer().replace(
            "#*# DO NOT EDIT THIS BLOCK OR BELOW. The contents are auto-generated.\n",
            "#*# DO NOT EDIT THIS BLOCK OR BELOW. The contents are auto-generated.\n"
            "#*# DO NOT EDIT THIS BLOCK OR BELOW. The contents are auto-generated.\n", 1)
        (self.fx.config / "printer.cfg").write_text(duplicate_notice)
        with self.assertRaises(RuntimeError):
            self.candidate()

        bad_continuation = self.fx.active_printer().replace(
            "#*# \t0xA5", "#*#    0xA5", 1)
        (self.fx.config / "printer.cfg").write_text(bad_continuation)
        with self.assertRaises(RuntimeError):
            self.candidate()

        bad_continuation = self.fx.active_printer().replace(
            "#*# \t0xA5", "#*# \t0xG5", 1)
        (self.fx.config / "printer.cfg").write_text(bad_continuation)
        with self.assertRaises(RuntimeError):
            self.candidate()

    def test_native_backups_are_explicitly_approval_bound(self):
        (self.fx.config / "printer-20261130_184201.cfg").write_text(
            self.fx.active_printer())
        _, _, approvals = self.candidate()
        self.assertEqual(approvals["backup_count"], 1)
        self.assertEqual(len(approvals["backup_hashes_digest"]), 64)

    def test_native_backup_requires_its_own_digest_approval(self):
        (self.fx.config / "printer-20261130_184201.cfg").write_text(
            self.fx.active_printer())
        baseline, inventory, approvals = self.candidate()
        candidate_dir = self.fx.root / "candidate-with-backup"
        sb.write_candidate(str(candidate_dir), baseline, inventory, approvals)
        sb.validate_candidate_directory(str(candidate_dir))
        self.assertEqual(os.stat(candidate_dir).st_mode & 0o777, 0o700)
        self.assertTrue(all(os.stat(candidate_dir / name).st_mode & 0o777 == 0o600
                            for name in os.listdir(candidate_dir)))
        args = type("Args", (), {
            "candidate": str(candidate_dir), "output": str(self.fx.root / "no-backup-approval"),
            "approve_candidate": approvals["candidate_digest"],
            "approve_identity": approvals["firmware_identity_digest"],
            "approve_configs": approvals["configuration_hashes_digest"],
            "approve_backups": "",
            "system_root": str(self.fx.root),
        })()
        with self.assertRaises(RuntimeError):
            sb.cmd_finalize(args)
        args.approve_backups = approvals["backup_hashes_digest"]
        with mock.patch.object(sb, "validate_staged_bundle"):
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
            "approve_backups": approvals["backup_hashes_digest"],
            "system_root": str(self.fx.root),
        })()
        with mock.patch.object(sb, "validate_staged_bundle"):
            sb.cmd_finalize(args)
        self.assertTrue((output / "stock-baseline-v3.json").is_file())
        args.output = str(self.fx.root / "changed-output")
        (self.fx.config / "box.cfg").write_text("changed after approval")
        with mock.patch.object(sb, "validate_staged_bundle"):
            with self.assertRaises(RuntimeError):
                sb.cmd_finalize(args)

    def test_live_change_after_staging_blocks_atomic_publication(self):
        baseline, inventory, approvals = self.candidate()
        candidate_dir = self.fx.root / "candidate-before-race"
        sb.write_candidate(str(candidate_dir), baseline, inventory, approvals)
        output = self.fx.root / "race-output"
        args = type("Args", (), {
            "candidate": str(candidate_dir), "output": str(output),
            "approve_candidate": approvals["candidate_digest"],
            "approve_identity": approvals["firmware_identity_digest"],
            "approve_configs": approvals["configuration_hashes_digest"],
            "approve_backups": approvals["backup_hashes_digest"],
            "system_root": str(self.fx.root),
        })()
        write_file = sb._write_secure_file
        def mutate_after_staging(path, data):
            write_file(path, data)
            if str(path).endswith("stock-config-inventory-v3.json.sha256"):
                (self.fx.config / "box.cfg").write_text("changed during finalization")
        with mock.patch.object(sb, "_write_secure_file", side_effect=mutate_after_staging):
            with mock.patch.object(sb, "validate_staged_bundle"):
                with self.assertRaises(RuntimeError):
                    sb.cmd_finalize(args)
        self.assertFalse(output.exists())
        self.assertFalse(list(self.fx.root.glob(".stock-baseline-*")))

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

    def test_editable_approval_metadata_is_never_authoritative(self):
        (self.fx.config / "printer-20261130_184201.cfg").write_text(
            self.fx.active_printer())
        baseline, inventory, approvals = self.candidate()
        directory = self.fx.root / "approval-tamper"
        sb.write_candidate(str(directory), baseline, inventory, approvals)
        args = type("Args", (), {
            "candidate": str(directory), "output": str(self.fx.root / "tamper-out"),
            "approve_candidate": approvals["candidate_digest"],
            "approve_identity": approvals["firmware_identity_digest"],
            "approve_configs": approvals["configuration_hashes_digest"],
            "approve_backups": approvals["backup_hashes_digest"],
            "system_root": str(self.fx.root),
        })()
        metadata_path = directory / "approval-digests.json"
        original = json.loads(metadata_path.read_text())
        for key, bad in (("backup_count", 0),
                         ("firmware_identity_digest", "0" * 64),
                         ("calibration_fields", {}),
                         ("backup_hashes_digest", "f" * 64)):
            changed = dict(original)
            changed[key] = bad
            metadata_path.write_text(json.dumps(changed, sort_keys=True))
            os.chmod(metadata_path, 0o600)
            with self.assertRaises(RuntimeError):
                sb.cmd_finalize(args)
        metadata_path.write_text(json.dumps(original, sort_keys=True))
        os.chmod(metadata_path, 0o600)
        args.approve_identity = "0" * 64
        with self.assertRaises(RuntimeError):
            sb.cmd_finalize(args)

    def test_candidate_content_tampering_is_rejected(self):
        baseline, inventory, approvals = self.candidate()
        directory = self.fx.root / "candidate-content-tamper"
        sb.write_candidate(str(directory), baseline, inventory, approvals)
        args = type("Args", (), {
            "candidate": str(directory), "output": str(self.fx.root / "tamper-content-out"),
            "approve_candidate": approvals["candidate_digest"],
            "approve_identity": approvals["firmware_identity_digest"],
            "approve_configs": approvals["configuration_hashes_digest"],
            "approve_backups": approvals["backup_hashes_digest"],
            "system_root": str(self.fx.root),
        })()
        candidate_path = directory / "candidate.json"
        changed = json.loads(candidate_path.read_text())
        changed["identity"]["kernel"] = "tampered"
        candidate_path.write_text(json.dumps(changed, sort_keys=True))
        os.chmod(candidate_path, 0o600)
        with self.assertRaises(RuntimeError):
            sb.cmd_finalize(args)

    def test_atomic_publication_and_overwrite_prevention(self):
        baseline, inventory, approvals = self.candidate()
        out = self.fx.root / "published"
        sb.atomic_publish(str(out), baseline, inventory, approvals)
        self.assertTrue((out / "stock-baseline-v3.json.sha256").is_file())
        for name in ("stock-baseline-v3.json", "stock-baseline-v3.json.sha256",
                     "stock-config-inventory-v3.json",
                     "stock-config-inventory-v3.json.sha256"):
            sb.checker.secure_reference(str(out / name))
            self.assertEqual(os.stat(out / name).st_mode & 0o777, 0o600)
        self.assertEqual(os.stat(out).st_mode & 0o777, 0o700)
        before = (out / "stock-baseline-v3.json").read_bytes()
        with self.assertRaises(RuntimeError):
            sb.atomic_publish(str(out), baseline, inventory, approvals)
        self.assertEqual((out / "stock-baseline-v3.json").read_bytes(), before)
        alias = self.fx.root / "approved-link"
        alias.symlink_to(out, target_is_directory=True)
        with self.assertRaises(RuntimeError):
            sb.atomic_publish(str(alias), baseline, inventory, approvals)
        empty = self.fx.root / "existing-empty-reference"
        empty.mkdir()
        with self.assertRaises(RuntimeError):
            sb.atomic_publish(str(empty), baseline, inventory, approvals)
        self.assertEqual(list(empty.iterdir()), [])

    def test_insecure_reference_parent_is_rejected(self):
        baseline, inventory, approvals = self.candidate()
        parent = self.fx.root / "insecure-parent"
        parent.mkdir()
        os.chmod(parent, 0o777)
        with self.assertRaises(RuntimeError):
            sb.atomic_publish(str(parent / "reference"), baseline, inventory, approvals)

        real_parent = self.fx.root / "secure-parent"
        real_parent.mkdir()
        link_parent = self.fx.root / "parent-link"
        link_parent.symlink_to(real_parent, target_is_directory=True)
        with self.assertRaises(RuntimeError):
            sb.atomic_publish(str(link_parent / "reference"), baseline, inventory, approvals)

    def test_concurrent_publication_cannot_replace_existing_reference(self):
        baseline, inventory, approvals = self.candidate()
        out = self.fx.root / "concurrent-approved"
        def publish():
            try:
                sb.atomic_publish(str(out), baseline, inventory, approvals)
                return "published"
            except (OSError, RuntimeError):
                return "rejected"
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: publish(), range(2)))
        self.assertEqual(results.count("published"), 1)
        self.assertEqual(results.count("rejected"), 1)
        self.assertTrue((out / "stock-baseline-v3.json").is_file())

    def test_interrupted_publication_leaves_no_partial_destination(self):
        baseline, inventory, approvals = self.candidate()
        out = self.fx.root / "interrupted"
        with mock.patch.object(sb, "_rename_noreplace",
                               side_effect=OSError("synthetic interrupted publication")):
            with self.assertRaises(OSError):
                sb.atomic_publish(str(out), baseline, inventory, approvals)
        self.assertFalse(out.exists())
        self.assertFalse(list(self.fx.root.glob(".stock-baseline-*")))

    def test_publication_fails_closed_without_linux_noreplace_support(self):
        baseline, inventory, approvals = self.candidate()
        out = self.fx.root / "unsupported-publication"
        with mock.patch.object(sb.sys, "platform", "win32"):
            with self.assertRaises(RuntimeError):
                sb.atomic_publish(str(out), baseline, inventory, approvals)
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
        original_open = getattr(sb.checker, "open", None)
        original_argv = sys.argv
        checker_outputs = []
        def mapped(path):
            if path == "/rom" or path.startswith("/rom/"):
                return str(self.fx.root / path.lstrip("/"))
            if any(path == root or path.startswith(root + "/") or
                   root.startswith(path.rstrip("/") + "/")
                   for root in sb.ROOTS + (sb.CONFIG_ROOT,)):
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
            # This proxy remaps pathname APIs into the synthetic firmware tree;
            # descriptor-relative operations would escape that mapping. Keep
            # these compatibility tests on the path walker. Dedicated tests
            # exercise descriptor-relative traversal against real POSIX paths.
            supports_dir_fd = set()
            supports_fd = set()
            def __getattr__(self, name):
                member = getattr(os, name)
                if name == "statvfs":
                    return lambda path: types.SimpleNamespace(f_flag=os.ST_RDONLY)
                if name in ("lstat", "stat", "listdir", "readlink"):
                    return lambda path, *a, **kw: member(mapped(path), *a, **kw)
                return member
        try:
            sb.checker.os = OSProxy()
            sb.checker.metadata = lambda path: original_metadata(mapped(path))
            sb.checker.digest = lambda path: original_digest(mapped(path))
            sb.checker.open = lambda path, *args, **kwargs: open(
                mapped(path), *args, **kwargs)
            def run_checker():
                sys.argv = ["checker", *paths["baseline.json"], *paths["inventory.json"]]
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    result = sb.checker.main()
                checker_outputs.append(output.getvalue())
                return result
            self.assertEqual(run_checker(), 0)
            approved_baseline_bytes = pathlib.Path(paths["baseline.json"][0]).read_bytes()
            approved_inventory_bytes = pathlib.Path(paths["inventory.json"][0]).read_bytes()
            original_printer_bytes = (self.fx.config / "printer.cfg").read_bytes()
            (self.fx.config / "printer.cfg").write_text(
                self.fx.active_printer(self.fx.bed_mesh_profile()))
            self.assertEqual(run_checker(), 0)
            self.assertIn("Validated native calibration differences: 1",
                          checker_outputs[-1])
            self.assertIn("[bed_mesh default]", checker_outputs[-1])
            self.assertNotIn("0.000000", checker_outputs[-1])
            self.assertEqual(pathlib.Path(paths["baseline.json"][0]).read_bytes(),
                             approved_baseline_bytes)
            self.assertEqual(pathlib.Path(paths["inventory.json"][0]).read_bytes(),
                             approved_inventory_bytes)

            backup = self.fx.config / "printer-20261130_184201.cfg"
            backup.write_text(self.fx.active_printer(self.fx.bed_mesh_profile()))
            self.assertEqual(run_checker(), 0)
            self.assertIn("Validated native SAVE_CONFIG backups: 1",
                          checker_outputs[-1])
            modified_main = original_printer_bytes.replace(
                b"max_velocity: 300", b"max_velocity: 301", 1)
            (self.fx.config / "printer.cfg").write_bytes(modified_main)
            self.assertEqual(run_checker(), 2)
            self.assertIn("MODIFIED: 1", checker_outputs[-1])
            self.assertIn("[MODIFIED] [CONFIG, CONFIG_INVENTORY]",
                          checker_outputs[-1])
            (self.fx.config / "printer.cfg").write_bytes(original_printer_bytes)
            backup.write_text("arbitrary printer configuration")
            self.assertEqual(run_checker(), 2)
            backup.unlink()
            (self.fx.config / "printer.cfg").write_bytes(original_printer_bytes)

            rom_os_release = self.fx.root / "rom/etc/os-release"
            rom_os_release.unlink()
            rom_os_release.symlink_to("../../outside-os-release")
            with self.assertRaisesRegex(RuntimeError, "Unsupported firmware identity symlink target"):
                run_checker()
            rom_os_release.unlink()
            rom_os_release.symlink_to("../usr/lib/os-release")

            published = self.fx.root / "checker-validated-publication"
            sb.atomic_publish(
                str(published), baseline, inventory, {},
                validate_bundle=sb.validate_staged_bundle,
            )
            self.assertTrue((published / "stock-baseline-v3.json").is_file())

            # Duplicate object keys and malformed metadata must fail before
            # the checker trusts any part of the serialized reference.
            baseline_path, baseline_sum = paths["baseline.json"]
            baseline_data = pathlib.Path(baseline_path).read_bytes()
            pathlib.Path(baseline_path).write_bytes(
                baseline_data.rstrip()[:-1] + b', "schema": 3}\n'
            )
            pathlib.Path(baseline_sum).write_text(
                hashlib.sha256(pathlib.Path(baseline_path).read_bytes()).hexdigest() + "\n"
            )
            with self.assertRaisesRegex(RuntimeError, "Duplicate JSON key"):
                run_checker()
            pathlib.Path(baseline_path).write_bytes(baseline_data)
            pathlib.Path(baseline_sum).write_text(
                hashlib.sha256(baseline_data).hexdigest() + "\n"
            )

            malformed = json.loads(baseline_data)
            firmware_path = next(iter(malformed["firmware"]))
            malformed["firmware"][firmware_path]["mode"] = "0644"
            malformed_data = json.dumps(malformed, sort_keys=True).encode() + b"\n"
            pathlib.Path(baseline_path).write_bytes(malformed_data)
            pathlib.Path(baseline_sum).write_text(
                hashlib.sha256(malformed_data).hexdigest() + "\n"
            )
            with self.assertRaisesRegex(RuntimeError, "Malformed reference metadata"):
                run_checker()
            pathlib.Path(baseline_path).write_bytes(baseline_data)
            pathlib.Path(baseline_sum).write_text(
                hashlib.sha256(baseline_data).hexdigest() + "\n"
            )

            inventory_path, inventory_sum = paths["inventory.json"]
            inventory_data = pathlib.Path(inventory_path).read_bytes()
            pathlib.Path(inventory_path).write_bytes(
                inventory_data.rstrip()[:-1] + b', "' + sb.CONFIG_ROOT.encode() + b'": {}}\n'
            )
            pathlib.Path(inventory_sum).write_text(
                hashlib.sha256(pathlib.Path(inventory_path).read_bytes()).hexdigest() + "\n"
            )
            with self.assertRaisesRegex(RuntimeError, "Duplicate JSON key"):
                run_checker()
            pathlib.Path(inventory_path).write_bytes(inventory_data)
            pathlib.Path(inventory_sum).write_text(
                hashlib.sha256(inventory_data).hexdigest() + "\n"
            )

            malformed_inventory = json.loads(inventory_data)
            malformed_inventory[sb.CONFIG_ROOT]["uid"] = True
            bad_inventory_data = json.dumps(
                malformed_inventory, sort_keys=True
            ).encode() + b"\n"
            pathlib.Path(inventory_path).write_bytes(bad_inventory_data)
            pathlib.Path(inventory_sum).write_text(
                hashlib.sha256(bad_inventory_data).hexdigest() + "\n"
            )
            with self.assertRaisesRegex(RuntimeError, "Malformed reference metadata"):
                run_checker()
            pathlib.Path(inventory_path).write_bytes(inventory_data)
            pathlib.Path(inventory_sum).write_text(
                hashlib.sha256(inventory_data).hexdigest() + "\n"
            )

            with mock.patch.object(sb, "validate_staged_bundle",
                                   side_effect=RuntimeError("checker rejected bundle")):
                rejected = self.fx.root / "checker-rejection-publication"
                with self.assertRaisesRegex(RuntimeError, "checker rejected"):
                    sb.atomic_publish(str(rejected), baseline, inventory, {},
                                      validate_bundle=sb.validate_staged_bundle)
                self.assertFalse(rejected.exists())
                self.assertFalse(list(self.fx.root.glob(".stock-baseline-*")))
            (self.fx.config / "new.cfg").write_text("unexpected executable config")
            self.assertEqual(run_checker(), 2)
            (self.fx.config / "new.cfg").unlink()
            (self.fx.config / "new-dir").mkdir()
            self.assertEqual(run_checker(), 2)
            (self.fx.config / "new-dir").rmdir()
            link = self.fx.config / "new-link"
            link.symlink_to("printer.cfg")
            self.assertEqual(run_checker(), 2)
            link.unlink()
            box = self.fx.config / "box.cfg"
            original_box = box.read_bytes()
            box.write_text("modified protected config")
            self.assertEqual(run_checker(), 2)
            box.write_bytes(original_box)
            box.unlink()
            self.assertEqual(run_checker(), 2)
            box.write_bytes(original_box)
        finally:
            sb.checker.os = original_os
            sb.checker.metadata = original_metadata
            sb.checker.digest = original_digest
            if original_open is None:
                del sb.checker.open
            else:
                sb.checker.open = original_open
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
