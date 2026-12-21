import importlib.util
import io
import json
import os
import pathlib
import stat
import sys
import types
import tempfile
import time
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).parent.parent
SPEC = importlib.util.spec_from_file_location(
    "stock_first_ui", ROOT / "scripts/stock-first-ui.py")
ui_module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ui_module)
MENU_SPEC = importlib.util.spec_from_file_location(
    "stock_first_menu_test", ROOT / "scripts/stock-first-menu.py")
menu_module = importlib.util.module_from_spec(MENU_SPEC)
MENU_SPEC.loader.exec_module(menu_module)


class TTY(io.StringIO):
    def isatty(self):
        return True


class ASCIITTY(TTY):
    encoding = "ascii"


class StockFirstUITests(unittest.TestCase):
    def make_ui(self, answers=(), color=None, width=80):
        output = TTY()
        input_stream = TTY("\n".join(answers) + ("\n" if answers else ""))
        return ui_module.TerminalUI(output, input_stream, color=color,
                                    width=width), output

    def test_fluidd_option_is_available_only_when_not_installed(self):
        self.assertEqual(menu_module._fluidd_status("/unused", None,
                                                    {"features": {}}), "NOT INSTALLED")
        self.assertEqual(menu_module._fluidd_status("/unused", None, {
            "features": {"fluidd": {"transaction_state": "disabled"}},
        }), "DISABLED")

    def test_mainsail_option_is_available_only_when_not_installed(self):
        self.assertEqual(menu_module._mainsail_status("/unused", None,
                                                     {"features": {}}), "NOT INSTALLED")
        self.assertEqual(menu_module._mainsail_status("/unused", None, {
            "features": {"mainsail": {"transaction_state": "disabled"}},
        }), "DISABLED")

    def test_camera_option_is_available_only_when_not_installed(self):
        self.assertEqual(menu_module._camera_status("/unused", None,
                                                    {"features": {}}), "NOT INSTALLED")
        self.assertEqual(menu_module._camera_status("/unused", None, {
            "features": {"camera": {"transaction_state": "disabled"}},
        }), "DISABLED")

    def test_terminal_typeahead_is_flushed_only_for_interactive_tty(self):
        class FileTTY(TTY):
            def fileno(self):
                return 42

        output = TTY()
        stream = FileTTY()
        ui = ui_module.TerminalUI(output, stream, color=False)
        termios_stub = types.SimpleNamespace(TCIFLUSH=0, tcflush=mock.Mock())
        with mock.patch.object(ui_module.os, "isatty", return_value=True), \
                mock.patch("select.select", return_value=([42], [], [])), \
                mock.patch.dict(sys.modules, {"termios": termios_stub}):
            self.assertEqual(ui.discard_pending_input(), 1)
        termios_stub.tcflush.assert_called_once_with(42, 0)

        ui.interactive = False
        with mock.patch.dict(sys.modules, {"termios": termios_stub}):
            self.assertEqual(ui.discard_pending_input(), 0)
        termios_stub.tcflush.assert_called_once()

    def test_confirmation_flushes_typeahead_before_showing_operation_prompt(self):
        ui, _output = self.make_ui()
        events = []
        ui.discard_pending_input = lambda: events.append("flush")
        ui.line = lambda *_args, **_kwargs: events.append("explanation")
        ui._write = lambda *_args, **_kwargs: events.append("question")
        ui._read = lambda: events.append("read") or "yes"
        self.assertTrue(ui.confirm("Disable Camera Support?"))
        self.assertEqual(events, ["flush", "explanation", "explanation", "explanation", "question", "read"])

    def test_terminal_read_avoids_text_wrapper_read_ahead(self):
        class FileTTY(TTY):
            def fileno(self):
                return 42

            def readline(self):
                raise AssertionError("TTY reads must not use a read-ahead wrapper")

        ui = ui_module.TerminalUI(TTY(), FileTTY(), color=False)
        with mock.patch.object(ui_module.os, "isatty", return_value=True), \
                mock.patch.object(ui_module.os, "read",
                                  side_effect=[b"d", b"i", b"s", b"a", b"b", b"l", b"e", b"\n"]):
            self.assertEqual(ui._read(), "disable")

    def test_timed_operation_discards_typeahead_before_returning_to_menu(self):
        ui = mock.Mock()
        ui.begin_timed_operation.return_value = (1.0, 0.0)
        ui.discard_pending_input.return_value = 1
        result = menu_module._timed_operation(ui, "camera disable", lambda: "done")
        self.assertEqual(result, "done")
        ui.discard_pending_input.assert_called_once_with()
        ui.status.assert_called_once()
        ui.finish_timed_operation.assert_called_once()

    def test_camera_interrupt_revalidates_state_and_returns_to_menu(self):
        ui = mock.Mock()
        registry = {"features": {"camera": {"transaction_state": "active"}}}
        statuses = {5: "INSTALLED"}
        with mock.patch.object(menu_module, "_timed_operation",
                               side_effect=KeyboardInterrupt()), \
                mock.patch.object(menu_module, "_refresh_frontend_statuses",
                                  return_value=(registry, statuses)) as refresh:
            actual_registry, actual_statuses = menu_module._run_camera_operation(
                ui, 5, "/app", object(), ui_module, registry, statuses)
        self.assertIs(actual_registry, registry)
        self.assertIs(actual_statuses, statuses)
        refresh.assert_called_once_with(ui_module, "/app", mock.ANY,
                                        registry, statuses)
        ui.status.assert_called_once()

    def test_latest_integrity_record_is_displayed_as_historical_with_scope(self):
        ui, output = self.make_ui()
        ui.header({"version": "0.3.54-dev", "stock_integrity": "NOT AUDITED",
                   "stock_integrity_source": "NOT_RUN_THIS_SESSION",
                   "latest_integrity_record": {
                       "result": "PASS", "scope": "operation-scoped",
                       "recorded_utc": "2026-12-12T10:00:00+00:00",
                       "source": "VALIDATED_HISTORY_NOT_CURRENT"}})
        text = output.getvalue()
        self.assertIn("Stock integrity: NOT AUDITED (no live scan at startup)", text)
        self.assertIn("Latest recorded check (historical; not current): PASS | scope: operation-scoped | 2026-12-12T10:00:00+00:00", text)

    def test_latest_integrity_record_legacy_scope_is_unknown(self):
        app_root = "/unused/app"
        records = [{"event": "integrity_verification", "recorded_utc": "2026-12-12T10:00:00+00:00",
                    "details": {"returncode": 0}}]
        bootstrap = type("Bootstrap", (), {
            "CORE_FEATURE_ID": "core",
            "reject_symlink_components": staticmethod(lambda _path: None),
            "secure_file": staticmethod(lambda *_args: None),
            "sha256_file": staticmethod(lambda _path: "a" * 64),
        })
        owned = {"path": "scripts/stock-first-reference.py", "mode": 0o700,
                 "uid": 0, "gid": 0, "sha256": "a" * 64}
        registry = {"features": {"core": {"owned_paths": [owned]}}}
        reference = type("Reference", (), {"validate_history": staticmethod(lambda _root: records)})
        info = type("Stat", (), {"st_uid": 0, "st_gid": 0,
                                  "st_mode": stat.S_IFREG | 0o700})()
        with mock.patch.object(menu_module.os.path, "isdir", return_value=True), \
                mock.patch.object(menu_module.os.path, "islink", return_value=False), \
                mock.patch.object(menu_module.os, "lstat", return_value=info), \
                mock.patch.object(menu_module, "load", return_value=reference):
            result = menu_module._latest_integrity_record(app_root, registry, bootstrap)
        self.assertEqual("PASS", result["result"])
        self.assertEqual("UNKNOWN", result["scope"])
        self.assertEqual("VALIDATED_HISTORY_NOT_CURRENT", result["source"])

    def test_latest_integrity_record_rejects_unbacked_pass_label(self):
        record = {"event": "integrity_verification",
                  "recorded_utc": "2026-12-12T10:00:00+00:00",
                  "details": {"result": "PASS"}}
        bootstrap = type("Bootstrap", (), {
            "CORE_FEATURE_ID": "core",
            "reject_symlink_components": staticmethod(lambda _path: None),
            "secure_file": staticmethod(lambda *_args: None),
            "sha256_file": staticmethod(lambda _path: "a" * 64),
        })
        registry = {"features": {"core": {"owned_paths": [{
            "path": "scripts/stock-first-reference.py", "mode": 0o700,
            "uid": 0, "gid": 0, "sha256": "a" * 64}]}}}
        reference = type("Reference", (), {
            "validate_history": staticmethod(lambda _root: [record])})
        info = type("Stat", (), {"st_uid": 0, "st_gid": 0,
                                  "st_mode": stat.S_IFREG | 0o700})()
        with mock.patch.object(menu_module.os.path, "isdir", return_value=True), \
                mock.patch.object(menu_module.os.path, "islink", return_value=False), \
                mock.patch.object(menu_module.os, "lstat", return_value=info), \
                mock.patch.object(menu_module, "load", return_value=reference):
            result = menu_module._latest_integrity_record("/unused/app", registry, bootstrap)
        self.assertEqual("UNKNOWN", result["result"])
        self.assertEqual("UNKNOWN", result["scope"])
        self.assertEqual("VALIDATED_HISTORY_NOT_CURRENT", result["source"])

    def test_active_fluidd_menu_status_is_recorded_state_only(self):
        with mock.patch.object(menu_module, "load",
                                side_effect=AssertionError("Menu status loaded health code")) as load:
            status = menu_module._fluidd_status("/app", object(), {
                "features": {"fluidd": {"transaction_state": "active"}},
            })
        self.assertEqual(status, "INSTALLED")
        load.assert_not_called()

    def test_active_mainsail_menu_status_is_not_a_health_check(self):
        with mock.patch.object(menu_module, "load",
                                side_effect=AssertionError("Menu status loaded health code")) as load:
            status = menu_module._mainsail_status("/app", object(), {
                "features": {"mainsail": {"transaction_state": "active"}},
            })
        self.assertEqual(status, "INSTALLED")
        load.assert_not_called()

    def test_active_camera_menu_status_is_recorded_state_only(self):
        with mock.patch.object(menu_module, "load",
                                side_effect=AssertionError("Menu status loaded health code")) as load:
            status = menu_module._camera_status("/app", object(), {
                "features": {"camera": {"transaction_state": "active"}},
            })
        self.assertEqual(status, "INSTALLED")
        load.assert_not_called()

    def test_explicit_feature_health_uses_bounded_shared_runtime_checks(self):
        calls = []

        class Moonraker:
            @staticmethod
            def probe_native_runtime(*, timeout):
                calls.append(("moonraker", timeout))
                return True

            @staticmethod
            def inspect_installed(_root):
                raise AssertionError("Routine health must not hash the native source tree")

        class Lifecycle:
            @staticmethod
            def health():
                calls.append(("feature",))
                return True

        with mock.patch.object(menu_module, "load", return_value=Moonraker):
            self.assertTrue(menu_module._feature_runtime_healthy(
                "/app", Lifecycle()))
        self.assertEqual(calls, [
            ("moonraker", 1.0), ("feature",),
        ])

    def test_native_frontend_preflight_uses_bounded_moonraker_readiness(self):
        calls = []

        class Recovery:
            @staticmethod
            def evaluate_static_uninstall_status(status):
                calls.append(("idle", status))
                return True, "ready"

        class Moonraker:
            @staticmethod
            def probe_native_runtime(*, timeout):
                calls.append(("api", timeout))
                return True

            @staticmethod
            def inspect_installed(_root):
                raise AssertionError("Frontend preflight must not rescan the native source tree")

        class Manager:
            @staticmethod
            def _verify_feature_scope(feature_id):
                raise AssertionError("Scoped ownership is verified by the lifecycle under lock")

            @staticmethod
            def state_probe():
                return {"print_state": "standby"}

            @staticmethod
            def native_check():
                calls.append(("native",))
                return True, "ready"

        modules = {
            "stock_first_fluidd_preflight_recovery": Recovery,
            "stock_first_fluidd_preflight_moonraker": Moonraker,
        }
        with mock.patch.object(menu_module, "load",
                                side_effect=lambda _path, name: modules[name]):
            menu_module._native_feature_preflight(
                None, "/app", object(), Manager(), "fluidd")
        self.assertEqual(calls, [
            ("idle", {"print_state": "standby"}),
            ("native",),
            ("api", 1.0),
        ])

    def test_native_frontend_preflight_fails_closed_when_moonraker_api_is_unready(self):
        class Recovery:
            @staticmethod
            def evaluate_static_uninstall_status(_status):
                return True, "ready"

        class Moonraker:
            @staticmethod
            def probe_native_runtime(*, timeout):
                return False

            @staticmethod
            def inspect_installed(_root):
                raise AssertionError("A failed readiness check must not start a tree audit")

        class Manager:
            @staticmethod
            def _verify_feature_scope(_feature_id):
                return None

            @staticmethod
            def state_probe():
                return {"print_state": "standby"}

            @staticmethod
            def native_check():
                return True, "ready"

        modules = {
            "stock_first_fluidd_preflight_recovery": Recovery,
            "stock_first_fluidd_preflight_moonraker": Moonraker,
        }
        with mock.patch.object(menu_module, "load",
                                side_effect=lambda _path, name: modules[name]):
            with self.assertRaisesRegex(RuntimeError, "API and required components"):
                menu_module._native_feature_preflight(
                    None, "/app", object(), Manager(), "fluidd")

    def test_read_only_health_action_skips_redundant_menu_registry_refresh(self):
        registry = {"features": {"fluidd": {"transaction_state": "active"}}}
        statuses = {3: "INSTALLED"}
        with mock.patch.object(menu_module, "_dispatch_frontend_action",
                                return_value=menu_module._NO_STATE_CHANGE), \
                mock.patch.object(menu_module, "_refresh_frontend_statuses",
                                  side_effect=AssertionError("health refreshed registry")) as refresh:
            returned_registry, returned_statuses = menu_module._frontend_menu_action(
                3, object(), "/app", object(), object(), registry, statuses)
        self.assertIs(returned_registry, registry)
        self.assertIs(returned_statuses, statuses)
        refresh.assert_not_called()

    def test_fluidd_health_uses_its_scoped_verification_without_extra_registry_walk(self):
        registry = {"schema": 1, "transaction_state": "committed",
                    "features": {"fluidd": {"transaction_state": "active"}}}

        class Bootstrap:
            REGISTRY_NAME = "ownership-registry.json"

            @staticmethod
            def reject_symlink_components(_path):
                return None

            @staticmethod
            def secure_file(_path):
                return None

            @staticmethod
            def load_json_unique(_path):
                return registry

            @staticmethod
            def validate_registry_data(*_args, **_kwargs):
                raise AssertionError("health performed an extra registry walk")

        class Lifecycle:
            def __init__(self, _app_root, _recovery):
                pass

        class Recovery:
            @staticmethod
            def RecoveryManager(*_args, **_kwargs):
                return object()

        class Service:
            FluiddLifecycle = Lifecycle

        modules = {
            "stock_first_fluidd_lifecycle": Service,
            "stock_first_fluidd_lifecycle_recovery": Recovery,
        }
        with mock.patch.object(menu_module, "load",
                               side_effect=lambda _path, name: modules[name]), \
                mock.patch.object(menu_module, "_read_feature_action",
                                  return_value="health"), \
                mock.patch.object(menu_module, "_feature_runtime_healthy",
                                  return_value=True):
            result = menu_module._fluidd_action(mock.Mock(), "/app", Bootstrap)
        self.assertIs(result, menu_module._NO_STATE_CHANGE)

    def test_frontend_menu_status_refreshes_after_install_action(self):
        class Bootstrap:
            REGISTRY_NAME = "ownership-registry.json"
            CORE_UPDATE_JOURNAL = ".core-journal"
            FEATURE_UPDATE_JOURNAL = ".feature-journal"

            @staticmethod
            def reject_symlink_components(_path):
                return None

            @staticmethod
            def secure_file(_path):
                return None

            @staticmethod
            def validate_registry(path, root):
                self.assertEqual(path, os.path.join("/app", "ownership-registry.json"))
                self.assertEqual(root, "/app")
                return {"features": {"mainsail": {"transaction_state": "active"}}}

            @staticmethod
            def load_json_unique(_path):
                return {"schema": 1, "transaction_state": "committed",
                        "features": {"mainsail": {"transaction_state": "active"}}}

            @staticmethod
            def validate_registry_data(_registry, _root, verify_files=False):
                self.assertFalse(verify_files)

        with mock.patch.object(menu_module.os.path, "isfile", return_value=True):
            registry, statuses = menu_module._refresh_frontend_statuses(
                ui_module, "/app", Bootstrap, {"features": {}},
                {3: "AVAILABLE", 4: "AVAILABLE", 5: "LOCKED"})
        self.assertEqual(statuses[3], "NOT INSTALLED")
        self.assertEqual(statuses[4], "INSTALLED")
        self.assertEqual(statuses[5], "NOT INSTALLED")
        self.assertEqual((statuses[31], statuses[32]), ("AVAILABLE", "AVAILABLE"))
        self.assertIn("mainsail", registry["features"])

    def test_menu_option_04_dispatches_to_mainsail_lifecycle(self):
        with mock.patch.object(menu_module, "_mainsail_action") as action:
            menu_module._dispatch_frontend_action(4, "ui", "/app", "bootstrap")
        action.assert_called_once_with("ui", "/app", "bootstrap")

    def test_menu_option_05_dispatches_to_camera_lifecycle(self):
        with mock.patch.object(menu_module, "_camera_action") as action:
            menu_module._dispatch_frontend_action(5, "ui", "/app", "bootstrap")
        action.assert_called_once_with("ui", "/app", "bootstrap")

    def test_disabled_camera_repair_preserves_disabled_state(self):
        calls = []

        class Bootstrap:
            REGISTRY_NAME = "ownership-registry.json"

            @staticmethod
            def reject_symlink_components(_path):
                return None

            @staticmethod
            def secure_file(_path):
                return None

            @staticmethod
            def validate_registry(_path, _root):
                return {"features": {"camera": {"transaction_state": "disabled", "owned_paths": [{"path": "features/camera/go2rtc_linux_arm", "sha256": "a" * 64}]}}}

            @staticmethod
            def load_json_unique(_path):
                return {"schema": 1, "transaction_state": "committed",
                        "features": {"camera": {"transaction_state": "disabled", "owned_paths": [{"path": "features/camera/go2rtc_linux_arm", "sha256": "a" * 64}]}}}

            @staticmethod
            def validate_registry_data(_registry, _root, verify_files=False):
                self.assertFalse(verify_files)

            @staticmethod
            def _registry_entry(_root, _relative):
                return {"path": "features/camera/go2rtc_linux_arm", "sha256": "a" * 64}

            @staticmethod
            def detect_ip_address():
                return "192.0.2.10"

        class Recovery:
            class RecoveryManager:
                def __init__(self, _root, _ui, bootstrap_module=None):
                    self.bootstrap_module = bootstrap_module

        class Lifecycle:
            def __init__(self, _root, _manager):
                pass

            def update(self, binary, *, printer_host, confirm):
                calls.append((binary, printer_host))
                return True

        class Service:
            CameraLifecycle = Lifecycle

        modules = {
            "stock_first_camera_lifecycle": Service,
            "stock_first_camera_lifecycle_recovery": Recovery,
        }
        ui = mock.Mock()
        with mock.patch.object(menu_module, "load",
                               side_effect=lambda _path, name: modules[name]), \
                mock.patch.object(menu_module, "_native_feature_preflight"), \
                mock.patch.object(menu_module, "_read_feature_action",
                                  return_value="repair"):
            menu_module._camera_action(ui, "/app", Bootstrap)
        self.assertEqual(calls, [(
            "/app/features/camera/go2rtc_linux_arm",
            "192.0.2.10")])
        self.assertEqual(ui.status.call_args_list[-1].args[0], "OK")

    def test_fluidd_action_selector_reprompts_on_invalid_choice(self):
        ui, output = self.make_ui(("unknown", "disable"))
        self.assertEqual(menu_module._read_feature_action(ui, ("disable", "update")),
                         "disable")
        self.assertIn("Choose a listed option or 0 to return.", output.getvalue())

    def test_visible_numbers_preserve_internal_dispatch(self):
        expected = (1, 2, 3, 4, 5, 11, 12, 13, 14, 15, 16, 17, 19, 20,
                    24, 25, 26, 27, 28, 29, 31, 32)
        for number, internal in enumerate(expected, 1):
            ui, _ = self.make_ui((str(number),))
            self.assertEqual(ui.select_menu_option(), internal)
        ui, _ = self.make_ui(("R",))
        self.assertEqual(ui.select_menu_option(), -1)

    def test_feature_submenu_and_cancelled_confirmation(self):
        ui, output = self.make_ui(("2", "n"), color=False)
        self.assertEqual(menu_module._choose_frontend_action(ui, "fluidd", "active"), "disable")
        self.assertFalse(menu_module._confirm_feature_action(ui, "fluidd", "disable", "1.38.1"))
        text = output.getvalue()
        self.assertIn("1) Update Full Fluidd", text)
        self.assertIn("2) Disable Full Fluidd", text)
        self.assertIn("0) Back to main menu", text)
        self.assertIn("Installed version: 1.38.1", text)
        self.assertIn("Do you want to proceed? (y/n):", text)

    def test_interface_uses_no_yellow(self):
        ui, output = self.make_ui(("n",), color=True)
        ui._render_menu({}, {})
        ui.status("WARN", "Unavailable")
        ui.error("Failed")
        ui.confirm("Install Full Fluidd")
        self.assertNotIn("\033[93m", output.getvalue())
        self.assertNotIn("\033[33m", output.getvalue())

    def test_github_history_labels_preserve_order_and_reject_unsafe_metadata(self):
        first, second = "a" * 40, "b" * 40
        choices = menu_module._github_history_choices([
            {"sha": first, "commit": {"author": {"date": "2026-12-20T12:34:56Z"}}},
            {"sha": "invalid"},
            {"sha": second, "commit": {"author": {"date": "\x1b[31munsafe"}}},
        ])
        self.assertEqual(choices, [(first, "2026-12-20 12:34 UTC | " + first[:12]),
                                   (second, "Date unavailable | " + second[:12])])

    def test_github_backup_menu_accepts_number_and_cancellation(self):
        ui, output = self.make_ui(("invalid", " 4 "))
        self.assertEqual(menu_module._github_menu_action(ui), "recover")
        self.assertIn("4) Browse backup for selective recovery", output.getvalue())
        ui, _output = self.make_ui(("0",))
        self.assertIsNone(menu_module._github_menu_action(ui))

    def test_yes_variants_and_whitespace(self):
        for answer in ("y", "yes", "Y", "YES", "YeS", "  yes  "):
            ui, output = self.make_ui((answer,))
            self.assertTrue(ui.confirm("This will perform a test."), answer)
            self.assertIn("Do you want to proceed? (y/n):", output.getvalue())

    def test_no_variants_and_empty_default(self):
        for answer in ("n", "no", "N", "NO", "nO", "", "  "):
            ui, _ = self.make_ui((answer,))
            self.assertFalse(ui.confirm("This will perform a test."), answer)

    def test_invalid_then_yes_or_no_reprompts(self):
        for final, expected in (("yes", True), ("no", False)):
            ui, output = self.make_ui(("perhaps", final))
            self.assertEqual(ui.confirm("This will perform a test."), expected)
            self.assertIn("Please answer yes (y) or no (n).", output.getvalue())

    def test_eof_and_ctrl_c_cancel(self):
        ui, output = self.make_ui(())
        self.assertFalse(ui.confirm("This will perform a test."))
        self.assertIn("Operation cancelled", output.getvalue())
        ui, _ = self.make_ui(())
        ui.input_fn = lambda: (_ for _ in ()).throw(KeyboardInterrupt())
        self.assertFalse(ui.confirm("This will perform a test."))

    def test_exact_required_initial_feature_and_dependency_prompts(self):
        ui, output = self.make_ui(("y", "y", "y"), color=False)
        ui.confirm("This will install the Creality K2 Plus Helper Script.")
        ui.confirm("This will install Fluidd.")
        ui.confirm("Install Entware first? It is required by the selected feature.")
        text = output.getvalue()
        self.assertEqual(text.count("Do you want to proceed? (y/n):"), 3)
        self.assertIn("Install Entware first?", text)
        self.assertNotIn("APPROVE", text)

    def test_color_plain_fallback_no_color_term_dumb_and_redirected(self):
        ui, output = self.make_ui(("0",), color=True)
        ui.status("OK", "verified")
        self.assertIn(ui_module.GREEN, output.getvalue())
        for variable, value in (("NO_COLOR", "1"), ("TERM", "dumb")):
            with mock.patch.dict(os.environ, {variable: value}, clear=False):
                ui, output = self.make_ui(("0",))
                ui.status("FAIL", "failed")
                self.assertNotIn("\033[", output.getvalue())
        ui = ui_module.TerminalUI(io.StringIO(), io.StringIO(), color=True)
        self.assertFalse(ui.color)
        with mock.patch.dict(os.environ, {"NO_COLOR": "1"}, clear=False):
            ui, output = self.make_ui(("0",), color=True)
            ui.status("OK", "plain")
            self.assertNotIn("\033[", output.getvalue())

    def test_menu_groups_numbering_status_and_leading_zero(self):
        ui, output = self.make_ui(("23", "02"), color=False)
        ui.startup_started = time.perf_counter() - 0.02
        choice = ui.menu({"version": "test", "model": "UNKNOWN",
                          "firmware": "UNKNOWN", "architecture": "UNKNOWN",
                          "ip": "UNKNOWN", "state": "UNKNOWN",
                          "stock_integrity": "UNKNOWN"},
                         {13: "LOCKED", 31: "AVAILABLE", 32: "AVAILABLE"})
        self.assertEqual(choice, 2)
        text = output.getvalue()
        self.assertEqual(set(ui_module.FEATURES), set(range(1, 33)) - {6, 7, 8, 9, 10, 18, 21, 22, 23, 30})
        self.assertNotIn("Fans Control Macros", text)
        for title in ("01 / STOCK REFERENCE & RECOVERY LIBRARY",
                      "02 / STOCK MOONRAKER & WEB INTERFACES",
                      "03 / PRINTING & CALIBRATION",
                      "04 / APPLICATIONS & INTEGRATIONS",
                      "05 / SYSTEM MAINTENANCE",
                      "06 / DIAGNOSTICS & UPDATES",
                      "07 / RECOVERY"):
            self.assertIn(title, text)
        self.assertIn("02) Install / Restore Stock Moonraker", text)
        self.assertIn("03) Install / Update Full Fluidd", text)
        self.assertIn("04) Install / Update Full Mainsail", text)
        self.assertIn("05) Camera Support", text)
        self.assertIn("[LOCKED]", text)
        self.assertIn("21) Disable All Add-ons (Stock Mode)", text)
        self.assertRegex(text, r"21\) Disable All Add-ons \(Stock Mode\)\s+\[AVAILABLE\]")
        self.assertIn("22) Uninstall Helper Script and Restore Stock", text)
        self.assertIn("0) Exit", text)
        self.assertEqual(list(ui_module.MENU_OPTIONS), list(range(1, 23)))
        self.assertEqual(ui_module.MENU_OPTIONS[18], 27)
        self.assertEqual(ui_module.MENU_OPTIONS[21], 31)
        self.assertIn("[TIME] Main menu render:", text)
        self.assertRegex(text, r"Startup through prompt: [0-9.]+s")

    def test_return_to_menu_timer_stops_before_reading_the_next_choice(self):
        ui, output = self.make_ui(("0",))
        ui.return_to_menu_started = time.perf_counter() - 0.02
        self.assertEqual(ui.menu({"version": "test", "model": "UNKNOWN",
                                  "firmware": "UNKNOWN", "architecture": "UNKNOWN",
                                  "ip": "UNKNOWN", "state": "UNKNOWN",
                                  "stock_integrity": "UNKNOWN"}), 0)
        text = output.getvalue()
        self.assertRegex(text, r"\| Return to menu: [0-9.]+s")

    def test_operation_timer_subtracts_confirmation_input_wait(self):
        ui, output = self.make_ui(("0",))
        token = (time.perf_counter() - 2.0, 0.0)
        ui.input_wait_seconds = 2.0
        elapsed = ui.finish_timed_operation(token, "fixture operation")
        self.assertLess(elapsed, 0.1)
        self.assertNotIn("fixture operation total", output.getvalue())
        self.assertIsNotNone(ui.return_to_menu_started)
        ui.menu({"version": "test", "model": "UNKNOWN",
                 "firmware": "UNKNOWN", "architecture": "UNKNOWN",
                 "ip": "UNKNOWN", "state": "UNKNOWN",
                 "stock_integrity": "UNKNOWN"})
        text = output.getvalue()
        self.assertRegex(text, r"fixture operation total through menu ready: [0-9.]+s")
        self.assertNotIn("confirmation wait included", text)

    def test_narrow_terminal_and_invalid_selection(self):
        ui, output = self.make_ui(("33", "000"), width=28)
        self.assertEqual(ui.menu({"version": "test", "model": "UNKNOWN",
                                  "firmware": "UNKNOWN", "architecture": "UNKNOWN",
                                  "ip": "UNKNOWN", "state": "UNKNOWN",
                                  "stock_integrity": "UNKNOWN"}), 0)
        self.assertIn("Choose a listed option", output.getvalue())
        self.assertLessEqual(ui.width, 28)

    def test_ascii_terminal_uses_safe_framing(self):
        output = ASCIITTY()
        ui = ui_module.TerminalUI(output, TTY(""), color=False, width=40)
        ui.divider()
        self.assertFalse(ui.unicode)
        self.assertTrue(set(output.getvalue().strip()) <= {"-", "\n"})

    def test_header_uses_unknown_when_unverified_and_does_not_claim_hardcoded_device(self):
        ui, output = self.make_ui()
        ui.header({"version": "0.2", "model": "UNKNOWN", "firmware": "UNKNOWN",
                   "architecture": "UNKNOWN", "ip": "UNKNOWN", "state": "UNKNOWN",
                   "stock_integrity": "UNKNOWN"})
        text = output.getvalue()
        self.assertIn("Sw3Defy", text)
        self.assertIn("STOCK FIRST EDITION", text)
        self.assertIn("Stock integrity: UNKNOWN", text)
        self.assertNotIn("192.168.", text)
        self.assertNotIn("READY", text)

    def test_header_displays_detected_os_and_hardware_platform(self):
        ui, output = self.make_ui()
        ui.header({"version": "0.3.0-dev", "model": "Creality K2 Plus",
                   "firmware": "1.1.8.0", "architecture": "armv7l",
                   "model_code": "F008", "firmware_validation": "UNTESTED",
                   "os": "OpenWrt", "openwrt_version": "21.02-SNAPSHOT",
                   "platform": "sun8iw20", "ip": "UNKNOWN", "state": "STANDBY",
                   "cfs": {"units": "UNKNOWN", "filament_slots": "UNKNOWN",
                           "status": "UNKNOWN"},
                   "stock_integrity": "VERIFIED"})
        self.assertIn("OS: OpenWrt 21.02-SNAPSHOT", output.getvalue())
        self.assertIn("Hardware platform: sun8iw20", output.getvalue())
        self.assertIn("Native model family: F008", output.getvalue())
        self.assertIn("CFS: UNKNOWN", output.getvalue())
        self.assertIn("CFS slots (capacity): UNKNOWN", output.getvalue())
        self.assertIn("Firmware build validation: UNTESTED", output.getvalue())

    def test_header_displays_dynamic_native_cfs_capacity_and_version_warning(self):
        ui, output = self.make_ui()
        ui.header({"version": "0.3.0-dev", "model": "Creality K2 Plus",
                   "firmware": "1.1.9.0", "architecture": "armv7l",
                   "model_code": "F008", "firmware_validation": "UNTESTED",
                   "firmware_warning": (
                       "system_version.json reports 1.1.8.0; fw_printenv version reports 1.1.9.0. "
                       "Displaying the native version."),
                   "os": "OpenWrt", "openwrt_version": "21.02-SNAPSHOT",
                   "platform": "sun8iw20", "ip": "UNKNOWN", "state": "STANDBY",
                   "cfs": {"units": 1, "filament_slots": 4,
                           "status": "CONNECTED"},
                   "stock_integrity": "VERIFIED"})
        output_text = output.getvalue()
        self.assertIn("Firmware: 1.1.9.0", output_text)
        self.assertIn("WARNING: system_version.json reports 1.1.8.0; fw_printenv version reports 1.1.9.0. "
                      "Displaying the native version.",
                      output_text)
        self.assertIn("CFS: 1 CONNECTED", output_text)
        self.assertIn("CFS slots (capacity): 4", output_text)
        self.assertNotIn("LOADED", output_text)

    def test_header_labels_live_runtime_and_unaudited_stock_separately(self):
        ui, output = self.make_ui()
        ui.header({"version": "0.3.49-dev", "model": "Creality K2 Plus",
                   "firmware": "1.1.8.0", "firmware_validation": "PHYSICALLY VERIFIED",
                   "firmware_validation_source": "APPROVED_REFERENCE",
                   "architecture": "armv7l", "ip": "UNKNOWN",
                   "state": "STANDBY", "runtime_metadata_source": "LIVE_MOONRAKER",
                   "cfs": {"status": "CONNECTED", "units": 1,
                           "filament_slots": 4},
                   "stock_integrity": "NOT AUDITED",
                   "stock_integrity_source": "NOT_RUN_THIS_SESSION"})
        text = output.getvalue()
        self.assertIn("Firmware build validation (cached reference): PHYSICALLY VERIFIED", text)
        self.assertIn("Printer state (live): STANDBY", text)
        self.assertIn("CFS (live): 1 CONNECTED", text)
        self.assertIn("CFS slots (capacity): 4", text)
        self.assertIn("Stock integrity: NOT AUDITED (no live scan at startup)", text)

    def test_menu_restores_detected_build_and_live_native_metadata(self):
        captured = {}

        class FakeBootstrap:
            APP_VERSION = "0.3.49-dev"
            REGISTRY_NAME = "registry.json"
            CORE_UPDATE_JOURNAL = ".core-journal"
            FEATURE_UPDATE_JOURNAL = ".feature-journal"

            @staticmethod
            def secure_directory(*_args, **_kwargs):
                return None

            @staticmethod
            def reject_symlink_components(*_args, **_kwargs):
                return None

            @staticmethod
            def secure_file(*_args, **_kwargs):
                return None

            @staticmethod
            def load_json_unique(_path):
                return {"schema": 1, "transaction_state": "committed",
                        "features": {}}

            @staticmethod
            def load_approved_identity(_root):
                return {"approved": True}

            @staticmethod
            def detect_device_identity(_identity):
                return {"model": "Creality K2 Plus", "model_code": "F008",
                        "firmware": "1.1.8.0", "architecture": "armv7l",
                        "platform": "sun8iw20", "os": "OpenWrt",
                        "openwrt_version": "21.02-SNAPSHOT",
                        "firmware_build_validation": "PHYSICALLY VERIFIED"}

            @staticmethod
            def detect_menu_runtime(*, timeout):
                captured["timeout"] = timeout
                return {"state": "STANDBY", "source": "LIVE_MOONRAKER",
                        "cfs": {"status": "CONNECTED", "units": 1,
                                "filament_slots": 4}}

        class FakeUI:
            def __init__(self):
                self.messages = []

            def progress(self, message):
                self.messages.append(message)

            def status(self, *_args):
                return None

            def line(self, *_args):
                return None

            def menu(self, information, _statuses):
                captured["information"] = information
                return 0

        with tempfile.TemporaryDirectory() as temp_dir, \
                mock.patch.object(menu_module, "load", return_value=ui_module), \
                mock.patch.object(ui_module, "TerminalUI", FakeUI):
            self.assertEqual(menu_module.run(
                temp_dir, bootstrap_module=FakeBootstrap), 0)
        information = captured["information"]
        self.assertEqual(information["firmware_validation"], "PHYSICALLY VERIFIED")
        self.assertEqual(information["firmware_validation_source"], "APPROVED_REFERENCE")
        self.assertEqual(information["state"], "STANDBY")
        self.assertEqual(information["cfs"]["filament_slots"], 4)
        self.assertEqual(information["stock_integrity"], "NOT AUDITED")
        self.assertEqual(information["stock_integrity_source"], "NOT_RUN_THIS_SESSION")
        self.assertEqual(captured["timeout"], 0.8)

    def test_terminal_renderer_contains_no_hardcoded_printer_ip(self):
        for path in (ROOT / "scripts/stock-first-bootstrap.py",
                     ROOT / "scripts/stock-first-menu.py",
                     ROOT / "scripts/stock-first-ui.py"):
            source = path.read_text()
            for private_prefix in ("192.168.", "10.0.", "172.16."):
                self.assertNotIn(private_prefix, source)

    def test_error_color_is_reset(self):
        ui, output = self.make_ui()
        ui.error("failed")
        ui.line("normal")
        text = output.getvalue()
        self.assertIn(ui_module.RESET, text)
        self.assertTrue(text.endswith("normal" + ui_module.RESET + "\n"))

    def test_progress_output_and_private_diagnostic_redaction_and_bounds(self):
        ui, output = self.make_ui()
        ui.progress("Checking required dependencies...")
        self.assertIn("[ INFO ] Checking required dependencies...", output.getvalue())
        with tempfile.TemporaryDirectory() as temp_dir:
            logger = ui_module.DiagnosticLogger(temp_dir, max_bytes=120, backups=1)
            logger.record("fixture", {"ip": "192.0.2.44", "serial": "private-id",
                                       "candidate_digest": "c" * 64})
            logger.record("fixture2", {"message": "bounded" * 50})
            logger.close()
            log_path = pathlib.Path(temp_dir) / "diagnostics/operations.log"
            text = "\n".join(path.read_text() for path in log_path.parent.iterdir())
            self.assertNotIn("192.0.2.44", text)
            self.assertNotIn("private-id", text)
            self.assertEqual(log_path.stat().st_mode & 0o777, 0o600)
            self.assertEqual(log_path.parent.stat().st_mode & 0o777, 0o700)

    def test_insecure_existing_diagnostic_log_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            log_dir = pathlib.Path(temp_dir) / "diagnostics"
            log_dir.mkdir(mode=0o700)
            log_path = log_dir / "operations.log"
            log_path.write_text("existing\n")
            log_path.chmod(0o644)
            with self.assertRaisesRegex(RuntimeError, "permissions are unsafe"):
                ui_module.DiagnosticLogger(temp_dir)

    def test_log_viewer_redacts_credentials_and_private_network_identifiers(self):
        line = (
            'Authorization: Bearer abc.def; Authorization=Basic encoded-secret '
            'Authorization: Token other-secret; "refresh_token":"json-secret"; '
            'api_key="secret-key" jwt=jwt-secret '
            'token=short-token host=192.168.50.247 '
            'url=/access?access_token=query-secret&oneshot_token=oneshot-secret '
            'mac=aa:bb:cc:dd:ee:ff Cookie: sessionid=cookie-secret; sid=other-cookie'
        )
        redacted = menu_module._redact_log_line(line)
        for secret in ("abc.def", "encoded-secret", "json-secret", "secret-key",
                       "other-secret", "short-token", "query-secret",
                       "oneshot-secret", "jwt-secret", "cookie-secret",
                       "other-cookie",
                       "192.168.50.247", "aa:bb:cc:dd:ee:ff"):
            self.assertNotIn(secret, redacted)
        self.assertIn("[redacted]", redacted)
        self.assertIn("[private-ip]", redacted)
        self.assertIn("[mac]", redacted)

    def test_log_viewer_reads_only_tail_and_redacts_before_display(self):
        ui, output = self.make_ui()
        with tempfile.TemporaryDirectory() as temp_dir:
            log_path = pathlib.Path(temp_dir) / "moonraker.log"
            log_path.write_text(
                "old line\n" + "ordinary\n" * 50 +
                "password=private-value client=10.4.3.2\n",
                encoding="utf-8")
            menu_module._tail(ui, str(log_path), "Moonraker log")
        text = output.getvalue()
        self.assertNotIn("old line", text)
        self.assertNotIn("private-value", text)
        self.assertNotIn("10.4.3.2", text)
        self.assertIn("password=[redacted]", text)
        self.assertIn("[private-ip]", text)

    def test_firmware_inspector_separates_native_version_from_build_validation(self):
        ui, output = self.make_ui()
        with tempfile.TemporaryDirectory() as temp_dir:
            baseline_dir = pathlib.Path(temp_dir) / "references/approved-v3"
            baseline_dir.mkdir(parents=True)
            baseline = {"identity": {
                "architecture": "armv7l", "kernel": "verified-kernel",
                "rom_template": "F008_printer.cfg"}}
            (baseline_dir / "stock-baseline-v3.json").write_text(
                json.dumps(baseline), encoding="utf-8")

            class Firmware:
                @staticmethod
                def load_approved_identity(root):
                    self.assertEqual(root, temp_dir)
                    return {"verified": True}

                @staticmethod
                def detect_device_identity(identity, system_root):
                    self.assertEqual(identity, {"verified": True})
                    self.assertEqual(system_root, "/")
                    return {
                        "firmware": "1.2.3.4",
                        "firmware_source": "Creality fw_printenv version",
                        "firmware_detection_status": "SECONDARY_CONFLICT",
                        "firmware_build_validation": "UNTESTED",
                        "firmware_warning": "Secondary source differs; native value shown.",
                    }

            menu_module._firmware_summary(ui, temp_dir, Firmware)

        text = output.getvalue()
        self.assertIn("Currently detected native firmware: 1.2.3.4", text)
        self.assertIn("Firmware detection: SECONDARY_CONFLICT", text)
        self.assertIn("Build validation: UNTESTED", text)
        self.assertIn("native value shown", text)

    def test_firmware_inspector_keeps_native_version_visible_without_reference(self):
        ui, output = self.make_ui()
        with tempfile.TemporaryDirectory() as temp_dir:
            class Firmware:
                @staticmethod
                def load_approved_identity(_root):
                    raise OSError("reference unavailable")

                @staticmethod
                def detect_device_identity(identity, system_root):
                    self.assertIsNone(identity)
                    self.assertEqual(system_root, "/")
                    return {
                        "firmware": "1.2.3.4",
                        "firmware_source": "Creality fw_printenv version",
                        "firmware_detection_status": "NATIVE_ONLY",
                        "firmware_build_validation": "UNKNOWN",
                    }

            menu_module._firmware_summary(ui, temp_dir, Firmware)

        self.assertIn("Approved firmware reference details are unavailable",
                      output.getvalue())
        self.assertIn("Currently detected native firmware: 1.2.3.4", output.getvalue())


if __name__ == "__main__":
    unittest.main()
