"""Focused checks for the shared operation display."""
import importlib.util
import io
from pathlib import Path
import unittest


SPEC = importlib.util.spec_from_file_location(
    "stock_first_progress_ui", Path(__file__).resolve().parents[1] / "scripts/stock-first-ui.py")
UI = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(UI)


class OperationProgressTests(unittest.TestCase):
    def setUp(self):
        self.output = io.StringIO()
        self.ui = UI.TerminalUI(output=self.output, input_stream=io.StringIO(), color=False)

    def test_completed_stages_and_nested_operations(self):
        def operation():
            self.ui.operation_checkpoint(1, "Prerequisites checked")
            self.ui.perform("Nested", lambda: self.ui.operation_checkpoint(2, "Published"))
            self.ui.operation_progress("Install", "Feature", "Checking", completed=3, total=3)
            self.ui.operation_checkpoint(3, "Verified")
            return True

        self.assertTrue(self.ui.perform("Install feature", operation))
        text = self.output.getvalue()
        for percent in (0, 25, 50, 75, 100):
            self.assertIn("] {}%".format(percent), text)
        self.assertEqual(text.count("] 100%"), 1)
        self.assertNotIn("NESTED", text)

    def test_cancel_and_error_never_report_completion(self):
        for outcome in (False, None):
            self.ui.perform("Remove", lambda: outcome)
        with self.assertRaises(ValueError):
            self.ui.perform("Restore", lambda: (_ for _ in ()).throw(ValueError()))
        text = self.output.getvalue()
        self.assertNotIn("] 100%", text)
        self.assertIn("completion not verified", text)
        self.assertIsNone(self.ui._operation_task)

    def test_stage_file_count_cannot_complete_operation(self):
        self.ui.operation_progress("Install", "Feature", "Copying", completed=2, total=2,
                                   finished=True)
        self.assertNotIn("] 100%", self.output.getvalue())


if __name__ == "__main__":
    unittest.main()
