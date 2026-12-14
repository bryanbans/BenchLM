"""Offline tests for the independent thread search and paired session estimates."""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from benchlm import cli
from benchlm.native_study import stage, summarize
from benchlm.screening import decision, scenarios


def session(index, delta):
    pairs = []
    for fixtures in scenarios("coding"):
        pair = {}
        for arm, threads in (("stock", "4"), ("candidate", "8")):
            checks = [dict(check=label, passed=True, finish="stop", prompt_tokens=25) for label, _ in fixtures]
            timed = dict(prompt_tokens=50, generated=80, limit=80, finish="length",
                         total_ms=100 + (delta if arm == "stock" else 0))
            pair[arm] = dict(launch=dict(threads=threads, retries=0), ram=5, checks=2, min_available_gib=3,
                             events=checks + [timed])
        pairs.append(pair)
    return dict(run_id=str(index), outcome="complete", pairs=pairs, protocol={"native_threads": 4},
                sha256="file", backend="cpu", build="b1", sampling={"seed": 7}, requested={"_threads": 8},
                workload="coding-placement-v1", stock={"median_ms": 100+delta}, candidate={"median_ms": 100},
                verdict="test")


class TestNativeStudy(unittest.TestCase):
    def setUp(self):
        self.runs = [session(i, i+1) for i in range(6)]

    def test_session_unit_and_thread_exception(self):
        self.assertEqual(decision(self.runs[0]["pairs"]), "Unmatched launch settings")
        result = summarize(self.runs, 6, "coding")
        self.assertEqual(result["qualified_interval_ms"], [1, 6])
        self.assertEqual(result["median_ms"], 3.5)
        self.assertEqual(result["candidate"]["passed"], 60)
        self.assertIsNone(summarize(self.runs[:5], 5, "coding")["timing_interval_ms"])
        self.assertIsNone(summarize(self.runs[:5]+self.runs[:1], 6, "coding")["timing_interval_ms"])
        self.runs[0] = session(0, -1)
        self.assertIn("Inconclusive", summarize(self.runs, 6, "coding")["conclusion"])

    def test_missed_session_kept_in_timing_only(self):
        row = self.runs[0]["pairs"][0]["candidate"]
        row["checks"] = 1
        row["events"][0]["passed"] = False
        result = summarize(self.runs, 6, "coding")
        self.assertEqual(result["timing_interval_ms"], [1, 6])
        self.assertIsNone(result["qualified_interval_ms"])
        self.assertEqual(result["accuracy_failures"], 1)
        self.assertEqual(result["candidate"]["passed"], 59)

    def test_unmatched_sessions_block_both_intervals(self):
        for key, value in (("protocol", {}), ("outcome", "failed"), ("build", "other")):
            runs = self.runs[:-1] + [dict(self.runs[-1], **{key: value})]
            self.assertIsNone(summarize(runs, 6, "coding")["timing_interval_ms"])
        self.runs[2]["pairs"][0]["stock"]["events"][-1]["generated"] = 79
        self.assertIsNone(summarize(self.runs, 6, "coding")["timing_interval_ms"])

    @patch("benchlm.optimize.fingerprint", return_value="stamp")
    @patch("benchlm.optimize.measure")
    def test_selection_excludes_inaccurate_or_pressured_trials(self, measure, fingerprint):
        worker = Mock()
        worker.all_models.return_value = [SimpleNamespace(id="m")]
        hw = SimpleNamespace(llama_server_path=None, cpu_cores=16, cpu_physical_cores=8)
        settings = dict(model_id="m", _threads=8, context_length=4096, kv_quant="f16")

        def trial(worker, options, task, cancel, repeats, fixtures):
            self.assertEqual(options["placement"], "stock")
            t = options["_threads"]
            launch = dict(threads=str(t), context="4096", fit="on", cache_k="f16", cache_v="f16", retries=0)
            return dict(launch=launch, checks=1 if t == 4 else 2, ram=5, min_available_gib=1 if t == 8 else 5,
                        events=[{}, {}]+[dict(generated=80, finish="length", total_ms=t)]*3)

        measure.side_effect = trial
        args = (worker, settings, "digest", hw, print, "coding", "balanced", 42,
                SimpleNamespace(measurement={"timestamp": 1}), None)
        result = stage(*args, {})
        self.assertEqual(result["threads"], 16)
        self.assertEqual(len(result["trials"]), 3)
        with patch("benchlm.native_study.compare") as compare:
            stage(*args, result)
            self.assertEqual(compare.call_args.kwargs["native_threads"], 16)
            from benchlm.optimize import PROMPTS
            self.assertNotEqual(compare.call_args.kwargs["timed_prompt"], PROMPTS["coding"])
            self.assertEqual(measure.call_count, 3)
        with self.assertRaisesRegex(ValueError, "inputs changed"):
            stage(*args, dict(result, identity={}))

    @patch("benchlm.native_study.fresh")
    def test_cli_redaction_and_failure_retention(self, fresh):
        with tempfile.TemporaryDirectory() as folder, redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            path = Path(folder) / "report.json"
            args = ["bench-hardware", "m", "--paired", "--native-study", "6", "--paired-task", "coding",
                    "--export", str(path), "--order-seed", "180"]
            self.assertEqual(cli.main(args), 1)
            fresh.assert_not_called()
            args += ["--candidate", "balanced"]
            fresh.side_effect = [dict(identity={"stamp": "private"}, threads=4), *self.runs]
            self.assertEqual(cli.main(args), 0)
            self.assertEqual([c.args[2] for c in fresh.call_args_list], list(range(180, 187)))
            self.assertNotIn("private", path.read_text())
            self.assertEqual(json.loads(path.read_text())["summary"]["qualified_interval_ms"], [1, 6])
            self.assertEqual(cli.main(args), 1)
            path.unlink()
            fresh.side_effect = [dict(identity={}, threads=4), self.runs[0], ValueError("private path")]
            self.assertEqual(cli.main(args), 1)
            saved = json.loads(path.read_text())
            self.assertEqual(saved["outcome"], "failed")
            self.assertEqual(len(saved["sessions"]), 1)
            self.assertNotIn("private", path.read_text())
