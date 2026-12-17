import ast
import hashlib
import importlib.util
import os
import pathlib
import tempfile
import types
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


bootstrap = load("stock_timing_bootstrap", "scripts/stock-first-bootstrap.py")
ui = load("stock_timing_ui", "scripts/stock-first-ui.py")


class StockTimingEvidenceTests(unittest.TestCase):
    def test_phase_names_cover_checker_instrumentation(self):
        source = (ROOT / "scripts/integrity/stock-integrity-check.py").read_text(
            encoding="utf-8")
        tree = ast.parse(source)
        main = next(node for node in tree.body
                    if isinstance(node, ast.FunctionDef) and node.name == "main")
        phases = {node.args[0].value for node in ast.walk(main)
                  if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                  and node.func.id == "phase" and len(node.args) == 1
                  and isinstance(node.args[0], ast.Constant)}
        self.assertEqual(phases, set(bootstrap.STOCK_TIMING_PHASES))

    def test_invalid_or_unknown_values_are_not_reported_as_complete(self):
        phase = bootstrap.STOCK_TIMING_PHASES[0]
        for value in (True, float("nan"), float("inf"), -1, 86401, "1.0"):
            result = bootstrap._stock_timing_evidence({phase: value, "secret": 1})
            self.assertEqual(result["seconds_by_phase"], {})
            self.assertFalse(result["complete"])

    @unittest.skipUnless(os.name == "posix" and os.geteuid() == 0,
                         "private diagnostic logger requires root ownership")
    def test_complete_and_partial_timings_survive_private_logging(self):
        with tempfile.TemporaryDirectory() as root:
            checker = pathlib.Path(root) / "scripts/integrity/stock-integrity-check.py"
            checker.parent.mkdir(parents=True)
            checker.write_bytes(b"fixture")
            digest = hashlib.sha256(checker.read_bytes()).hexdigest()
            session = bootstrap.ScopedStockCheckSession(root, digest)

            def success(_args, **kwargs):
                print("x" * 4000)
                kwargs["timings"].update(
                    (phase, index + 0.125) for index, phase in
                    enumerate(bootstrap.STOCK_TIMING_PHASES))
                return 0

            def failure(_args, **kwargs):
                kwargs["timings"][bootstrap.STOCK_TIMING_PHASES[0]] = 0.25
                raise RuntimeError("fixture failure")

            logger = ui.DiagnosticLogger(root)
            try:
                session.module = types.SimpleNamespace(main=success)
                self.assertEqual(bootstrap.run_checker_file(
                    str(checker), root, False, logger, "fixture_success",
                    operation_scoped=True, session=session), 0)
                session.module = types.SimpleNamespace(main=failure)
                self.assertEqual(bootstrap.run_checker_file(
                    str(checker), root, False, logger, "fixture_failure",
                    operation_scoped=True, session=session), 1)
            finally:
                logger.close()

            lines = (pathlib.Path(root) / "diagnostics/operations.log").read_text(
                encoding="utf-8").splitlines()
            records = [ast.literal_eval(line.split("details=", 1)[1]) for line in lines]
            complete, partial = records
            self.assertEqual(len(complete["stdout"]), 1000)
            evidence = complete["stock_verification"]
            self.assertTrue(evidence["complete"])
            self.assertEqual(evidence["seconds_by_phase"], {
                phase: index + 0.125 for index, phase in
                enumerate(bootstrap.STOCK_TIMING_PHASES)})
            self.assertFalse(partial["stock_verification"]["complete"])
            self.assertEqual(partial["stock_verification"]["seconds_by_phase"],
                             {bootstrap.STOCK_TIMING_PHASES[0]: 0.25})
            self.assertEqual(session.active_cache, {})


if __name__ == "__main__":
    unittest.main()
