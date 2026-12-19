import os
import unittest
from unittest.mock import patch

from vulcaris import cli, code_screen
from vulcaris.screening import scenarios


@unittest.skipUnless(os.name == "nt", "Windows executable screening")
class CodeScreenTests(unittest.TestCase):
    def test_behavior_and_format_are_independent(self):
        pairs = code_screen.fixtures(scenarios("coding"))
        self.assertEqual([len(pair) for pair in pairs], [3] * 5)
        cases = pairs[-1][-1][1][1]
        solution = "def solve(values): return [sum(t) for t in zip(values, values[1:], values[2:])]"
        self.assertEqual(code_screen.grade(solution, cases, "stop")["result"], "pass")
        fenced = code_screen.grade("```python\n" + solution + "\n```", cases, "stop")
        self.assertTrue(fenced["semantic_ok"])
        self.assertEqual(fenced["result"], "format")
        bad = code_screen.grade("def solve(values): return []", cases, "stop")
        self.assertFalse(bad["semantic_ok"])
        self.assertTrue(bad["format_ok"])

    @patch("vulcaris.code_screen.require_isolation")
    @patch("vulcaris.sandbox.run_isolated_grading")
    def test_incomplete_and_unverified(self, run, isolation):
        for text, finish in (("", "stop"), ("partial", "length")):
            self.assertFalse(code_screen.grade(text, [], finish)["completed"])
        run.assert_not_called()
        run.return_value.verdict = None
        run.return_value.timed_out = False
        self.assertEqual(code_screen.grade("x", [], "stop")["result"], "unverified")
        run.return_value.timed_out = True
        self.assertEqual(code_screen.grade("x", [], "stop")["result"], "timeout")

    @patch("vulcaris.sandbox.run_isolated_grading")
    @patch("vulcaris.sandbox.verify_isolation_boundary")
    def test_refuses_partial_verification(self, probe, run):
        probe.return_value.mechanism = "windows-appcontainer-job"
        probe.return_value.network_blocked = False
        with self.assertRaises(ValueError):
            code_screen.grade("x", [], "stop")
        run.assert_not_called()

    @patch("vulcaris.community_bench.benchmark")
    def test_requires_explicit_paired_coding(self, benchmark):
        for flags in ([], ["--paired"], ["--paired", "--paired-task", "coding", "--native-study", "6"]):
            self.assertNotEqual(cli.main(["bench-hardware", "m", "--execute-checks", *flags]), 0)
        benchmark.assert_not_called()
