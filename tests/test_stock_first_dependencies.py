import importlib.util
import pathlib
import unittest

ROOT = pathlib.Path(__file__).parent.parent
SPEC = importlib.util.spec_from_file_location(
    "stock_first_dependencies", ROOT / "scripts/stock-first-dependencies.py")
deps = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(deps)


class FakeUI:
    def __init__(self, answers=()):
        self.answers = list(answers)
        self.prompts = []
        self.messages = []

    def confirm(self, explanation, question):
        self.prompts.append((explanation, question))
        return self.answers.pop(0) if self.answers else False

    def status(self, kind, message):
        self.messages.append((kind, message))

    def error(self, message):
        self.messages.append(("FAIL", message))

    def progress(self, message):
        self.messages.append(("INFO", message))

    def final_result(self, title, explanation=None, success=False):
        self.messages.append(("RESULT", (title, explanation, success)))


def spec(feature_id, name=None, required=(), optional=(), **overrides):
    state = {"installed": False, "healthy": False, "version": "1.0"}
    calls = []
    item = {
        "id": feature_id,
        "name": name or feature_id.title(),
        "required": list(required),
        "optional": list(optional),
        "compatible": lambda: True,
        "installed": lambda: state["installed"],
        "healthy": lambda: state["healthy"],
        "version": lambda: state["version"],
        "install": lambda: (calls.append("install"), state.update(
            installed=True, healthy=True))[0],
        "verify": lambda: state["installed"] and state["healthy"],
        "remove": lambda: (calls.append("remove"), state.update(
            installed=False, healthy=False))[0],
        "_state": state,
        "_calls": calls,
    }
    item.update(overrides)
    return item


class DependencyManagerTests(unittest.TestCase):
    def manager(self, specs, answers=(), integrity=None):
        ui = FakeUI(answers)
        manager = deps.DependencyManager(specs, ui, integrity_check=integrity)
        return manager, ui

    def test_feature_with_no_dependencies(self):
        feature = spec("feature")
        manager, ui = self.manager([feature], (True,))
        self.assertEqual(manager.install("feature")["result"], "success")
        self.assertEqual(len(ui.prompts), 1)

    def test_healthy_existing_dependency_is_reused(self):
        dep = spec("dep")
        dep["_state"].update(installed=True, healthy=True)
        feature = spec("feature", required=("dep",))
        manager, ui = self.manager([dep, feature], (True,))
        self.assertEqual(manager.install("feature")["result"], "success")
        self.assertEqual(dep["_calls"], [])
        self.assertEqual(len(ui.prompts), 1)

    def test_missing_dependency_declined_blocks_feature(self):
        dep, feature = spec("dep"), spec("feature", required=("dep",))
        manager, ui = self.manager([dep, feature], (False,))
        result = manager.install("feature")
        self.assertEqual(result["result"], "cancelled")
        self.assertFalse(feature["_state"]["installed"])
        self.assertEqual(ui.prompts[0][0], "This requires Dep to be installed.")
        self.assertEqual(ui.prompts[0][1], "Do you want to install Dep first: yes (y) / no (n)?")

    def test_dependency_then_feature_prompts_in_order(self):
        dep, feature = spec("dep"), spec("feature", name="Fluidd", required=("dep",))
        manager, ui = self.manager([dep, feature], (True, True))
        self.assertEqual(manager.install("feature")["result"], "success")
        self.assertIn("This requires Dep", ui.prompts[0][0])
        self.assertEqual(ui.prompts[1][0], "This will install Fluidd.")

    def test_multiple_nested_shared_dependencies_install_once(self):
        shared = spec("shared")
        left = spec("left", required=("shared",))
        right = spec("right", required=("shared",))
        feature = spec("feature", required=("left", "right"))
        manager, ui = self.manager([shared, left, right, feature],
                                   (True, True, True, True))
        result = manager.install("feature")
        self.assertEqual(result["result"], "success")
        self.assertEqual(shared["_calls"].count("install"), 1)
        self.assertEqual([x[0] for x in ui.prompts], [
            "This requires Shared to be installed.",
            "This requires Left to be installed.",
            "This requires Right to be installed.",
            "This will install Feature.",
        ])

    def test_optional_dependency_is_not_installed(self):
        optional = spec("optional")
        feature = spec("feature", optional=("optional",))
        manager, ui = self.manager([optional, feature], (True,))
        self.assertEqual(manager.install("feature")["result"], "success")
        self.assertFalse(optional["_state"]["installed"])
        self.assertEqual(len(ui.prompts), 1)

    def test_incompatible_dependency_blocks_parent(self):
        dep = spec("dep", compatible=lambda: False)
        feature = spec("feature", required=("dep",))
        manager, _ui = self.manager([dep, feature], (True, True))
        self.assertEqual(manager.install("feature")["result"], "failed")
        self.assertFalse(feature["_state"]["installed"])

    def test_version_requirement_mismatch_blocks_before_parent(self):
        dep = spec("dep")
        feature = spec("feature", required=({"id": "dep", "version": {"min": "2.0"}},))
        manager, _ui = self.manager([dep, feature], (True, True))
        self.assertEqual(manager.install("feature")["result"], "failed")
        self.assertFalse(feature["_state"]["installed"])

    def test_dependency_version_mismatch_is_updated_only_after_consent(self):
        dep = spec("dep")
        dep["_state"].update(installed=True, healthy=True)
        dep["update"] = lambda requirement: dep["_state"].update(version="2.0")
        dep["restore"] = lambda: dep["_state"].update(version="1.0", healthy=True)
        feature = spec("feature", required=({"id": "dep", "version": {"min": "2.0"}},))
        manager, ui = self.manager([dep, feature], (True, True))
        self.assertEqual(manager.install("feature")["result"], "success")
        self.assertIn("This will update Dep", ui.prompts[0][0])
        self.assertEqual(ui.prompts[1][0], "This will install Feature.")

    def test_dependency_handler_exception_rolls_back_before_parent(self):
        dep = spec("dep", install=lambda: (_ for _ in ()).throw(RuntimeError("failed")))
        feature = spec("feature", required=("dep",))
        manager, _ui = self.manager([dep, feature], (True, True))
        result = manager.install("feature")
        self.assertEqual(result["result"], "failed")
        self.assertFalse(dep["_state"]["installed"])
        self.assertFalse(feature["_state"]["installed"])

    def test_circular_dependency_detected(self):
        one = spec("one", required=("two",))
        two = spec("two", required=("one",))
        manager, _ui = self.manager([one, two], (True, True))
        result = manager.install("one")
        self.assertEqual(result["result"], "failed")
        self.assertIn("Circular dependency", result["error"])

    def test_failed_dependency_is_rolled_back_and_parent_is_not_installed(self):
        dep = spec("dep", verify=lambda: False)
        feature = spec("feature", required=("dep",))
        manager, _ui = self.manager([dep, feature], (True, True))
        result = manager.install("feature")
        self.assertEqual(result["result"], "failed")
        self.assertEqual(dep["_calls"], ["install", "remove"])
        self.assertFalse(feature["_state"]["installed"])
        self.assertTrue(result["recovered"])

    def test_integrity_failure_blocks_operation(self):
        feature = spec("feature")
        manager, _ui = self.manager([feature], (True,), integrity=lambda: 3)
        result = manager.install("feature")
        self.assertEqual(result["result"], "failed")
        self.assertFalse(feature["_state"]["installed"])

    def test_declined_parent_keeps_explicitly_approved_healthy_dependency(self):
        dep, feature = spec("dep"), spec("feature", required=("dep",))
        manager, _ui = self.manager([dep, feature], (True, False))
        result = manager.install("feature")
        self.assertEqual(result["result"], "cancelled")
        self.assertTrue(dep["_state"]["installed"])
        self.assertFalse(feature["_state"]["installed"])

    def test_preexisting_dependency_is_never_removed(self):
        dep = spec("dep")
        dep["_state"].update(installed=True, healthy=True)
        feature = spec("feature", required=("dep",), verify=lambda: False)
        manager, _ui = self.manager([dep, feature], (True,))
        self.assertEqual(manager.install("feature")["result"], "failed")
        self.assertTrue(dep["_state"]["installed"])
        self.assertEqual(dep["_calls"], [])

    def test_unhealthy_dependency_requires_reversible_repair(self):
        dep = spec("dep")
        dep["_state"].update(installed=True, healthy=False)
        feature = spec("feature", required=("dep",))
        manager, _ui = self.manager([dep, feature], (True, True))
        result = manager.install("feature")
        self.assertEqual(result["result"], "failed")
        self.assertEqual(dep["_calls"], [])

    def test_repair_and_update_are_explicit_and_reversible(self):
        dep = spec("dep")
        dep["_state"].update(installed=True, healthy=False)
        dep["repair"] = lambda: dep["_state"].update(healthy=True)
        dep["restore"] = lambda: dep["_state"].update(healthy=False)
        feature = spec("feature", required=("dep",))
        manager, ui = self.manager([dep, feature], (True, True))
        self.assertEqual(manager.install("feature")["result"], "success")
        self.assertIn("This will repair Dep", ui.prompts[0][0])

    def test_feature_update_success_and_rollback(self):
        feature = spec("feature")
        feature["_state"].update(installed=True, healthy=True)
        feature["update"] = lambda target: feature["_state"].update(version=target)
        feature["restore"] = lambda: feature["_state"].update(version="1.0", healthy=True)
        manager, ui = self.manager([feature], (True,))
        result = manager.update("feature", "2.0")
        self.assertEqual(result["result"], "success")
        self.assertEqual(feature["_state"]["version"], "2.0")
        self.assertIn("Installed version: 1.0", ui.prompts[0][0])
        self.assertIn("Target version: 2.0", ui.prompts[0][0])

        feature["update"] = lambda target: feature["_state"].update(version=target, healthy=False)
        result = manager.update("feature", "3.0")
        self.assertEqual(result["result"], "cancelled")

    def test_declined_or_failed_update_preserves_previous_version(self):
        feature = spec("feature")
        feature["_state"].update(installed=True, healthy=True)
        feature["update"] = lambda target: feature["_state"].update(version=target, healthy=False)
        feature["restore"] = lambda: feature["_state"].update(version="1.0", healthy=True)
        manager, _ui = self.manager([feature], (True,))
        result = manager.update("feature", "2.0")
        self.assertEqual(result["result"], "failed")
        self.assertTrue(result["recovered"])
        self.assertEqual(feature["_state"]["version"], "1.0")

    def test_shared_dependency_cannot_be_removed_while_dependent_is_installed(self):
        dep = spec("dep")
        dep["_state"].update(installed=True, healthy=True)
        parent = spec("parent", required=("dep",))
        parent["_state"].update(installed=True, healthy=True)
        manager, ui = self.manager([dep, parent], (True,))
        result = manager.remove("dep")
        self.assertEqual(result["result"], "failed")
        self.assertFalse(ui.prompts)
        self.assertTrue(dep["_state"]["installed"])

    def test_remove_only_after_confirmation_and_never_removes_dependency_implicitly(self):
        dep = spec("dep")
        dep["_state"].update(installed=True, healthy=True)
        manager, ui = self.manager([dep], (True,))
        self.assertEqual(manager.remove("dep")["result"], "success")
        self.assertFalse(dep["_state"]["installed"])
        self.assertEqual(ui.prompts[0], ("This will remove Dep.",
                                         "Do you want to proceed: yes (y) / no (n)?"))

    def test_duplicate_feature_ids_are_rejected(self):
        with self.assertRaisesRegex(deps.DependencyError, "Duplicate feature"):
            deps.DependencyManager([spec("one"), spec("one")], FakeUI())


if __name__ == "__main__":
    unittest.main()
