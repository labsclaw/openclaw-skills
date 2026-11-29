"""Regressões offline: nenhuma inferência, rede ou configuração externa."""
import contextlib
import importlib.util
import io
import json
import math
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True

spec = importlib.util.spec_from_file_location("hill", Path(__file__).with_name("hill_climb.py"))
hill = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hill)


def command(code):
    argv = [sys.executable, "-c", code]
    return subprocess.list2cmdline(argv) if os.name == "nt" else shlex.join(argv)


def block(before, candidate, after):
    return {"before": [before] * 6, "candidate": [candidate] * 6, "after": [after] * 6}


class ComparisonTests(unittest.TestCase):
    def test_lower_keep(self):
        result = hill.evaluate([block(100, 90, 100)] * 3, True)
        self.assertEqual(result["verdict"], "keep")
        self.assertFalse(result["qualified"])
        self.assertAlmostEqual(result["ratio_median_b_over_neighbor"], .9)

    def test_higher_keep(self):
        self.assertEqual(hill.evaluate([block(100, 110, 100)] * 3, False)["verdict"], "keep")

    def test_identical_reject(self):
        self.assertEqual(hill.evaluate([block(100, 100, 100)] * 3, True)["verdict"], "reject")

    def test_regression_reject(self):
        self.assertEqual(hill.evaluate([block(100, 110, 100)] * 3, True)["verdict"], "reject")

    def test_worse_than_one_neighbor_reject(self):
        # Agregar controles 1 e 1000 daria uma falsa grande melhora para B=2.
        self.assertEqual(hill.evaluate([block(1, 2, 1000)] * 3, True)["verdict"], "reject")
        self.assertEqual(hill.evaluate([block(1, 2, 1000)] * 3, False)["verdict"], "reject")

    def test_one_losing_block_reject(self):
        values = [block(100, 90, 100), block(100, 90, 100), block(100, 101, 100)]
        self.assertEqual(hill.evaluate(values, True)["verdict"], "reject")

    def test_bootstrap_preserves_blocks_and_seed(self):
        values = [.8, .9, 1.1, 1.2]
        self.assertEqual(hill.bootstrap_ci_ratio(values), hill.bootstrap_ci_ratio(values))
        lo, hi = hill.bootstrap_ci_ratio(values)
        self.assertLessEqual(lo, 1)
        self.assertGreaterEqual(hi, 1)

    def test_no_predecision_rounding(self):
        result = hill.evaluate([block(1e-9, 9e-10, 1e-9)] * 3, True)
        self.assertEqual(result["verdict"], "keep")

    def test_nonpositive_nonfinite_refused(self):
        for value in [0, -1, float("nan"), float("inf"), -float("inf")]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                hill.positive(value)


class RunnerTests(unittest.TestCase):
    def test_exact_last_line(self):
        self.assertEqual(hill.run_cmd(command("print('log'); print(12.5)")), 12.5)

    def test_invalid_last_line_does_not_use_previous_number(self):
        with self.assertRaises(ValueError):
            hill.run_cmd(command("print(12.5); print('finished')"))

    def test_number_embedded_in_last_line_refused(self):
        with self.assertRaises(ValueError):
            hill.run_cmd(command("print('latency 12.5')"))

    def test_failure_even_with_metric(self):
        with self.assertRaises(RuntimeError):
            hill.run_cmd(command("import sys; print(1); sys.exit(4)"))

    def test_timeout(self):
        with self.assertRaisesRegex(RuntimeError, "timeout"):
            hill.run_cmd(command("import time; time.sleep(30)"), .15)

    def test_nan_stdout(self):
        with self.assertRaises(ValueError):
            hill.run_cmd(command("print('nan')"))


class EntryTests(unittest.TestCase):
    def run_main(self, directory, extra=(), side_effect=None):
        ledger = Path(directory) / "ledger.jsonl"
        args = ["--baseline", "base", "--candidate", "cand", "--lower-is-better",
                "--ledger", str(ledger), *extra]
        runner = side_effect or (lambda cmd, timeout: 100 if cmd == "base" else 90)
        with patch.object(hill, "run_cmd", side_effect=runner), contextlib.redirect_stdout(io.StringIO()):
            code = hill.main(args)
        return code, ledger

    def test_result_has_commands_raw_blocks_and_not_qualified(self):
        with tempfile.TemporaryDirectory() as td:
            target = Path(td) / "result.json"
            code, ledger = self.run_main(td, ["--result", str(target)])
            entry = json.loads(target.read_text(encoding="utf-8"))
            self.assertEqual(code, 0)
            self.assertEqual(entry["commands"], {"baseline": "base", "candidate": "cand"})
            self.assertEqual(len(entry["blocks"]), 3)
            self.assertEqual(len(entry["blocks"][0]["after"]), 6)
            self.assertFalse(entry["qualified"])
            self.assertEqual(entry, json.loads(ledger.read_text(encoding="utf-8")))
            self.assertFalse((Path(td) / "best-config.json").exists())

    def test_ledger_appends_not_resets(self):
        with tempfile.TemporaryDirectory() as td:
            self.run_main(td)
            _, ledger = self.run_main(td)
            entries = [json.loads(line) for line in ledger.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(len(entries), 2)
            self.assertNotEqual(entries[0]["id"], entries[1]["id"])

    def test_invalid_args_before_runner(self):
        for flags in (["--samples", "1"], ["--rounds", "1"], ["--timeout", "nan"], ["--timeout", "0"]):
            with self.subTest(flags=flags), tempfile.TemporaryDirectory() as td:
                with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
                    self.run_main(td, flags)
                self.assertEqual(error.exception.code, 2)
                self.assertFalse((Path(td) / "ledger.jsonl").exists())

    def test_existing_result_refused_before_runner(self):
        with tempfile.TemporaryDirectory() as td:
            target = Path(td) / "result.json"
            target.write_text("preserve", encoding="utf-8")
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                self.run_main(td, ["--result", str(target)])
            self.assertEqual(target.read_text(), "preserve")
            self.assertFalse((Path(td) / "ledger.jsonl").exists())

    def test_result_cannot_equal_ledger(self):
        with tempfile.TemporaryDirectory() as td:
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                self.run_main(td, ["--result", str(Path(td) / "ledger.jsonl")])

    def test_failed_runner_void_preserves_existing_result(self):
        with tempfile.TemporaryDirectory() as td:
            def fail(cmd, timeout):
                raise RuntimeError("runner falhou: exit 1")
            code, ledger = self.run_main(td, side_effect=fail)
            entry = json.loads(ledger.read_text(encoding="utf-8"))
            self.assertEqual(code, 3)
            self.assertEqual(entry["verdict"], "void")
            self.assertFalse(entry["qualified"])
            self.assertNotIn("ci95_exploratory", entry)

    def test_bad_numeric_runner_void(self):
        with tempfile.TemporaryDirectory() as td:
            # Valores do runner real passam pelo contrato de positive.
            def fail(cmd, timeout):
                return hill.positive(float("inf"))
            code, ledger = self.run_main(td, side_effect=fail)
            self.assertEqual(code, 3)
            self.assertEqual(json.loads(ledger.read_text(encoding="utf-8"))["verdict"], "void")


if __name__ == "__main__":
    unittest.main()
