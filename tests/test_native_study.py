"""Offline tests for the independent thread search and paired session estimates."""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from vulcaris import cli, code_screen
from vulcaris.native_study import review_batch, stage, summarize
from vulcaris.screening import coding_result, decision, scenarios, study_fixtures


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

    def test_case_sensitive_code_diagnostics_and_reference_outputs(self):
        self.assertEqual(coding_result("AbAb\n", "AbAb", "stop"), "pass")
        self.assertEqual(coding_result("abab", "AbAb", "stop"), "case_mismatch")
        self.assertEqual(coding_result("'AbAb'", "AbAb", "stop"), "wrapped")
        self.assertEqual(coding_result("not AbAb", "AbAb", "stop"), "extra_text")
        self.assertEqual(coding_result("12", "2", "stop"), "mismatch")
        self.assertEqual(coding_result("AbAb", "AbAb", "length"), "truncated")
        fixtures = study_fixtures("coding")
        self.assertEqual(tuple(pair[:2] for pair in fixtures), scenarios("coding"))
        a = [1]
        b = a
        b.append(2)
        it = iter([2, 4, 8])
        next(it)
        answers = [len(a), sorted(["Z", "Alpha", "B"], key=len)[1], "BenchLM"[-3:], sum(it), "Ab"*2]
        self.assertEqual([pair[-1][1][1] for pair in fixtures], list(map(str, answers)))
        self.assertEqual(study_fixtures("chat"), scenarios("chat"))

    def test_batch_confirmation_requires_frozen_flags_and_all_fifteen_checks(self):
        for run in self.runs:
            run["protocol"].update(study="native-batch-v2", native_batch=[1024, 512])
            for pair, fixtures in zip(run["pairs"], study_fixtures("coding")):
                pair["stock"]["launch"].update(batch="1024", microbatch="512", fit="on")
                for row in pair.values():
                    reply = row["events"][-1]
                    reply.update(prompt_tokens=1400, first_ms=130, prefill=10100)
                    row["events"] = [dict(check=label, passed=True, result="pass", finish="stop",
                                          prompt_tokens=25) for label, _ in fixtures] + [reply]
                    row["checks"] = 3
        result = summarize(self.runs, 6, "coding")
        self.assertEqual(result["qualified_interval_ms"], [1, 6])
        self.assertEqual(result["stock"]["total"], 90)
        row = self.runs[0]["pairs"][0]["candidate"]
        row["events"][2].update(result="wrapped", passed=False)
        row["checks"] = 2
        result = summarize(self.runs, 6, "coding")
        self.assertIsNone(result["qualified_interval_ms"])
        self.assertEqual(result["candidate"]["misses"], [dict(check="Shared list", reason="wrapped", count=1)])
        for run in self.runs:
            run["protocol"]["native_batch"] = [512, 128]
        self.assertIsNone(summarize(self.runs, 6, "coding")["timing_interval_ms"])

    def test_equivalent_examples_and_legacy_replay(self):
        base = study_fixtures("coding")
        old = code_screen.study_checks(base, legacy=True)
        current = code_screen.study_checks(base)
        values = [4, 7]
        alias = values
        alias.append(9)
        targets = [str(len(values)), sorted(["K", "Orbit", "Q"], key=len)[1],
                   "Sunrise"[-3:], "mom".replace("m", "p", 1), "Go" * 2]
        for group, previous, target in zip(current, old, targets, strict=True):
            self.assertEqual(group[:-1], previous)
            self.assertEqual(group[-1][1][1], target)
            self.assertIn("Return only the printed output.", group[-1][1][0])

    def test_executable_study_controls_and_evidence(self):
        from vulcaris.native_study import batch_prompt
        from vulcaris.screening import fixture_digest

        base = study_fixtures("coding")
        fixtures = code_screen.study_checks(base)
        digest = fixture_digest(fixtures, batch_prompt("coding", True))
        for original, expanded, (name, _) in zip(base, fixtures, code_screen.CONTRASTS, strict=True):
            self.assertEqual(original, expanded[:3])
            prompt, target = dict(original)[name]
            wording, spacing = [entry[1] for entry in expanded[4:6]]
            self.assertEqual((wording[1], spacing[1]), (target, target))
            self.assertNotEqual(prompt, wording[0])
            self.assertNotEqual(prompt, spacing[0])
            self.assertEqual(prompt.split("Return only")[0], wording[0].split("Reply with")[0])
            self.assertEqual("".join(prompt.split()), "".join(spacing[0].split()))
        for run in self.runs:
            run["workload"] = code_screen.STUDY
            run["protocol"].update(study=code_screen.STUDY, native_batch=None, code_limit=192,
                                   execution="windows-appcontainer-job", fixtures_sha256=digest)
            for pair, group in zip(run["pairs"], fixtures, strict=True):
                pair["stock"]["launch"]["fit"] = "on"
                for row in pair.values():
                    timed = row["events"][-1]
                    timed["prompt_tokens"] = 1320
                    events = [dict(check=name, result="pass", passed=True, finish="stop",
                                   limit=32, prompt_tokens=20) for name, _ in group]
                    events[3].update(completed=True, format_ok=True, semantic_ok=True, limit=192)
                    row.update(events=events + [timed], checks=7)
        result = summarize(self.runs, 6, "coding")
        self.assertEqual(result["qualified_interval_ms"], [1, 6])
        self.assertEqual(result["stock"]["total"], 210)
        row = self.runs[0]["pairs"][0]["candidate"]
        row["events"][2].update(result="mismatch", passed=False)
        row["events"][3].update(result="format", passed=False, format_ok=False)
        row["checks"] = 5
        other = self.runs[1]["pairs"][0]["candidate"]
        other["events"][4].update(result="mismatch", passed=False)
        other["checks"] = 6
        result = summarize(self.runs, 6, "coding")
        self.assertIsNone(result["qualified_interval_ms"])
        self.assertEqual(result["timing_interval_ms"], [1, 6])
        self.assertEqual(result["candidate"]["functions"],
                         dict(completed=30, format_ok=29, semantic_ok=30, total=30))
        scores = result["candidate"]["contrasts"]["Shared list"]
        self.assertEqual(scores["original"], 5)
        self.assertEqual(scores["equivalent"], dict(passed=6, recovered=1, lost=0))
        self.assertEqual(scores["wording"], dict(passed=5, recovered=1, lost=1))
        row["events"][3]["format_ok"] = True
        self.assertIsNone(summarize(self.runs, 6, "coding")["timing_interval_ms"])
        row["events"][3]["format_ok"] = False
        for run in self.runs:
            run["protocol"]["fixtures_sha256"] = "different"
        self.assertIn("fixtures changed", summarize(self.runs, 6, "coding")["conclusion"])

    @patch("vulcaris.native_study.run_study")
    def test_cli_executable_batch_options(self, study):
        with tempfile.TemporaryDirectory() as folder, redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            args = ["bench-hardware", "m", "--paired", "--candidate", "balanced", "--native-study", "6",
                    "--execute-checks", "--export", str(Path(folder) / "study.json"), "--json"]
            self.assertEqual(cli.main(args + ["--batch-study"]), 1)
            self.assertEqual(cli.main(args + ["--paired-task", "coding"]), 1)
            study.assert_not_called()
            study.return_value = {}
            self.assertEqual(cli.main(args + ["--paired-task", "coding", "--batch-study"]), 0)
            options, count = study.call_args.args[:2]
            self.assertEqual(count, 6)
            self.assertTrue(options["execute_checks"] and options["batch_study"])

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

    @patch("vulcaris.optimize.fingerprint", return_value="stamp")
    @patch("vulcaris.optimize.measure")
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
        with patch("vulcaris.native_study.compare") as compare:
            stage(*args, result)
            self.assertEqual(compare.call_args.kwargs["native_threads"], 16)
            from vulcaris.optimize import PROMPTS
            self.assertNotEqual(compare.call_args.kwargs["timed_prompt"], PROMPTS["coding"])
            self.assertEqual(measure.call_count, 3)
        with self.assertRaisesRegex(ValueError, "inputs changed"):
            stage(*args, dict(result, identity={}))

    @patch("vulcaris.optimize.fingerprint", return_value="stamp")
    @patch("vulcaris.optimize.measure")
    def test_batch_grid_and_tuning_prompt(self, measure, fingerprint):
        worker = Mock()
        worker.all_models.return_value = [SimpleNamespace(id="m")]
        hw = SimpleNamespace(llama_server_path=None, cpu_cores=16, cpu_physical_cores=8)
        settings = dict(model_id="m", _threads=8, context_length=4096, kv_quant="f16")
        preset = SimpleNamespace(measurement={}, plan={"llama_server_args": ["-b", "2048", "-ub", "2048"]})

        def trial(worker, options, task, cancel, repeats, fixtures, timed_prompt, strict_output):
            self.assertTrue(strict_output)
            t = options["_threads"]
            batch, micro = options.get("_native_batch", (2048, 2048))
            launch = dict(threads=str(t), context="4096", fit="on", cache_k="f16", cache_v="f16",
                          batch=str(batch), microbatch=str(micro), retries=0)
            event = dict(prompt_tokens=1300, limit=80, generated=80, finish="length", total_ms=batch+t)
            checks = [dict(passed=True, finish="stop") for _ in fixtures]
            return dict(launch=launch, checks=2, ram=5, min_available_gib=3, events=checks+[event]*3)

        measure.side_effect = trial
        args = (worker, settings, "digest", hw, print, "coding", "balanced", 42, preset, None)
        result = stage(*args, {}, True)
        self.assertEqual(len(result["trials"]), 9)
        self.assertEqual((result["threads"], result["batch"]), (4, (512, 128)))
        with patch("vulcaris.native_study.compare") as compare:
            stage(*args, result, True)
            self.assertEqual(compare.call_args.kwargs["native_batch"], (512, 128))
            self.assertNotEqual(compare.call_args.kwargs["timed_prompt"], measure.call_args.kwargs["timed_prompt"])

        with patch("vulcaris.code_screen.require_isolation") as verify, patch("vulcaris.native_study.compare") as compare:
            executable = stage(*args, {}, True, True)
            self.assertEqual(executable["identity"]["study"], code_screen.STUDY)
            def grid(search):
                return [(t["threads"], t["batch"], t["median_ms"]) for t in search["trials"]]

            self.assertEqual(len(grid(executable)), 27)
            self.assertEqual(grid(executable)[:9], grid(result))
            repeated = dict(schema=code_screen.STUDY, outcome="complete", native=executable,
                            planned=6, sessions=[], seed=42)
            self.assertTrue(review_batch(repeated)["repeatability"]["stable"])
            first = next(t for t in executable["trials"] if t["median_ms"] == 516)
            first["median_ms"] = 525
            first["events"][2:] = [dict(e, total_ms=525) for e in first["events"][2:]]
            # A single bad launch changes one round, not the overall median.
            replay = json.loads(json.dumps(repeated))
            review = review_batch(replay)
            self.assertFalse(review["repeatability"]["stable"])
            self.assertEqual(review["repeatability"]["ranking"][0]["median_ms"], 516)
            first["launch"]["context"] = "8192"
            with self.assertRaisesRegex(ValueError, "launch changed"):
                review_batch(repeated)
            first["launch"]["context"] = "4096"
            first["eligible"] = False
            with self.assertRaisesRegex(ValueError, "winner differs"):
                review_batch(repeated)
            executable["trials"].pop()
            with self.assertRaisesRegex(ValueError, "order or configuration"):
                review_batch(repeated)
            self.assertEqual(len(measure.call_args.kwargs["fixtures"]), 2)
            with self.assertRaisesRegex(ValueError, "inputs changed"):
                stage(*args, result, True, True)
            stage(*args, executable, True, True)
            self.assertTrue(compare.call_args.kwargs["execute_checks"])
            self.assertEqual(compare.call_args.kwargs["native_batch"], (512, 128))
            verify.side_effect = ValueError("Isolation verification failed")
            with self.assertRaisesRegex(ValueError, "Isolation"):
                stage(*args, executable, True, True)
            compare.assert_called_once()

        report = dict(schema="native-batch-v2", outcome="complete", native=result, planned=6, sessions=[], seed=42)
        review = review_batch(report)
        self.assertEqual(review["conclusion"], "Incomplete study")
        self.assertEqual(review["selection"]["gap_ms"], 4)
        self.assertFalse(review["selection"]["ranges_overlap"])
        with self.assertRaisesRegex(ValueError, "winner differs"):
            review_batch(dict(report, native=dict(result, threads=8)))
        with self.assertRaisesRegex(ValueError, "Incomplete native"):
            review_batch(dict(report, native=dict(result, trials=result["trials"][:-1])))
        result["trials"][0]["median_ms"] = 0
        with self.assertRaisesRegex(ValueError, "Invalid native"):
            review_batch(report)

    @patch("vulcaris.native_study.fresh")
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
