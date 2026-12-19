import json
import unittest
from unittest import mock

from vulcaris import tool_suite as ts


def _oai_call(name, args, call_id="c1"):
    return {"choices": [{"message": {"content": None, "tool_calls": [
        {"id": call_id, "type": "function", "function": {"name": name, "arguments": args if isinstance(args, str) else json.dumps(args)}}]}}]}


def _oai_text(text):
    return {"choices": [{"message": {"content": text}}]}


def _task(task_id):
    return next(t for t in ts.TASKS if t.id == task_id)


class ToolSuiteTests(unittest.TestCase):
    def run_task(self, task_id, responses, repeats=1):
        sent = []

        def fake_post(url, payload, headers, timeout):
            sent.append((url, json.loads(json.dumps(payload))))
            return responses.pop(0)
        with mock.patch.object(ts, "_post", side_effect=fake_post):
            report = ts.run_tool_suite("http://x", "m", tasks=[_task(task_id)], repeats=repeats)
        return report, sent

    def test_openai_round_trip_passes_and_returns_tool_results(self):
        report, sent = self.run_task("weather_args", [
            _oai_call("get_weather", {"city": "Oslo", "unit": "fahrenheit"}), _oai_text("It is 27 °F in Oslo.")])
        self.assertEqual(report["runs_passed"], 1)
        tool_msg = sent[1][1]["messages"][-1]
        self.assertEqual(tool_msg["role"], "tool")
        self.assertEqual(json.loads(tool_msg["content"])["temperature"], 27)
        self.assertEqual(sent[0][1]["temperature"], 0.0)

    def test_call_written_as_text_fails(self):
        report, _ = self.run_task("weather_args", [
            _oai_text('<function name="get_weather" arguments=\'{"city": "Oslo", "unit": "fahrenheit"}\' />')])
        self.assertEqual(report["runs_passed"], 0)
        self.assertEqual(report["tasks"][0]["runs"][0]["calls"], [])

    def test_invalid_json_arguments_fail(self):
        report, _ = self.run_task("number_argument", [
            _oai_call("convert_currency", "{amount: 1250.5"), _oai_text("203,706.45 JPY")])
        run = report["tasks"][0]["runs"][0]
        self.assertFalse(run["passed"])
        self.assertFalse(run["calls"][0]["valid_json"])

    def test_restraint_task_fails_when_a_tool_is_called(self):
        report, _ = self.run_task("no_tool_needed", [_oai_call("run_tests", {}), _oai_text("144")])
        self.assertEqual(report["runs_passed"], 0)
        report, _ = self.run_task("no_tool_needed", [_oai_text("144")])
        self.assertEqual(report["runs_passed"], 1)

    def test_forced_choice_is_sent_on_the_first_turn_only(self):
        responses = [
            {"content": [{"type": "tool_use", "id": "t1", "name": "run_tests", "input": {}}], "stop_reason": "tool_use"},
            {"content": [{"type": "text", "text": "11 passed, 1 failed."}], "stop_reason": "end_turn"},
        ]
        report, sent = self.run_task("forced_tool", responses)
        self.assertEqual(report["runs_passed"], 1)
        self.assertTrue(sent[0][0].endswith("/v1/messages"))
        self.assertEqual(sent[0][1]["tool_choice"], {"type": "tool", "name": "run_tests"})
        self.assertNotIn("tool_choice", sent[1][1])
        result = sent[1][1]["messages"][-1]["content"][0]
        self.assertEqual((result["type"], result["tool_use_id"]), ("tool_result", "t1"))

    def test_repeats_sample_after_a_greedy_first_run(self):
        responses = [_oai_text("144"), _oai_text("144"), _oai_text("I think 145")]
        report, sent = self.run_task("no_tool_needed", responses, repeats=3)
        self.assertEqual([p["temperature"] for _, p in sent], [0.0, ts.SAMPLED_TEMPERATURE, ts.SAMPLED_TEMPERATURE])
        self.assertEqual([p["seed"] for _, p in sent], [1000, 1001, 1002])
        self.assertEqual((report["runs_passed"], report["runs_total"], report["greedy_passed"]), (2, 3, 1))
        self.assertEqual(report["pass_rate"], 0.667)
        self.assertEqual(report["tasks_always_passed"], 0)

    def test_request_errors_count_as_failed_runs(self):
        with mock.patch.object(ts, "_post", side_effect=OSError("connection refused")):
            report = ts.run_tool_suite("http://x", "m", tasks=[_task("weather_args")], repeats=2)
        self.assertEqual(report["runs_passed"], 0)
        self.assertIn("connection refused", report["tasks"][0]["runs"][0]["error"])

    def test_edit_grader_runs_the_written_code_in_the_sandbox(self):
        good = "def total(items):\n    return sum(i.price for i in items if i.price is not None)\n"
        trace = ts.Trace(calls=[ts.Call("read_file", {"path": "src/pricing.py"}),
                                ts.Call("write_file", {"path": "src/pricing.py", "content": good})])
        verdict = mock.Mock(verdict={"passed": True})
        with mock.patch("vulcaris.sandbox.verify_isolation_boundary") as iso, \
                mock.patch("vulcaris.sandbox.run_isolated_grading", return_value=verdict) as grade:
            iso.return_value.available = True
            self.assertTrue(_task("edit_file").grade(trace))
        self.assertEqual(grade.call_args.args[0], {"pricing.py": good})
        no_write = ts.Trace(calls=[ts.Call("read_file", {"path": "src/pricing.py"})])
        self.assertFalse(_task("edit_file").grade(no_write))

    def test_runs_without_a_sandbox_are_ungraded_not_failed(self):
        responses = [
            {"content": [{"type": "tool_use", "id": "a", "name": "read_file", "input": {"path": "src/pricing.py"}}]},
            {"content": [{"type": "tool_use", "id": "b", "name": "write_file",
                          "input": {"path": "src/pricing.py", "content": "def total(items):\n    return 0\n"}}]},
            {"content": [{"type": "text", "text": "Done."}]},
        ]
        with mock.patch("vulcaris.sandbox.verify_isolation_boundary") as iso:
            iso.return_value.available = False
            report, _ = self.run_task("edit_file", responses)
        self.assertEqual((report["runs_total"], report["tasks_ungraded"]), (0, 1))
        self.assertIsNone(report["pass_rate"])
        self.assertIsNone(report["tasks"][0]["runs"][0]["passed"])

    def test_suite_shape(self):
        self.assertEqual(len(ts.TASKS), 12)
        self.assertEqual(len({t.id for t in ts.TASKS}), 12)
        self.assertEqual({t.protocol for t in ts.TASKS}, {"openai", "anthropic"})


if __name__ == "__main__":
    unittest.main()


class ProfileComparisonSuiteTests(unittest.TestCase):
    def test_each_profile_records_the_suite_and_its_time(self):
        import tempfile
        from pathlib import Path
        from vulcaris import eval_profiles
        engine = mock.Mock()
        engine.resolve_model.return_value = mock.Mock(id="m", name="M", quantization="Q4_K_M", local_path="m.gguf",
                                                      context_length=32768)
        engine.hardware.llama_server_path = "llama-server.exe"
        engine.hardware.gpu_name = "Test GPU"
        engine.resolve_model.return_value.name = "M"
        engine.state.active_model = None
        coding = {"backend_mode": "llama-server", "status": "passed", "plan": {}, "tasks": [], "execution_available": True,
                  "tasks_passed": 3, "tasks_total": 3, "work_ms": 10, "peak_vram_gb": 5.0}
        suite = {"suite_version": "1", "repeats": 3, "runs_passed": 30, "runs_total": 36, "pass_rate": 0.833,
                 "greedy_passed": 10, "tasks_total": 12, "tasks_always_passed": 9, "tasks_ungraded": 0, "elapsed_ms": 500.0,
                 "tasks": [{"id": "a", "title": "A", "protocol": "openai", "passes": 3, "graded": 3, "runs": [{}] * 3}]}
        events = []
        with tempfile.TemporaryDirectory() as td, \
                mock.patch.object(eval_profiles, "run_coding_eval", return_value=(coding, None)), \
                mock.patch.object(eval_profiles, "verify_external_coding_workflows",
                                  return_value={"checks": [{"passed": True}], "total_elapsed_ms": 100.0}), \
                mock.patch.object(eval_profiles, "run_tool_suite", return_value=suite) as run:
            report = eval_profiles.compare_runtime_profiles(engine, "m", "http://x", context_length=8192,
                                                            evals_root=Path(td), on_progress=lambda p, e: events.append(e))
        self.assertEqual(run.call_count, 3)
        row = report["profiles"][0]
        self.assertEqual((row["tool_suite"]["runs_passed"], row["tool_suite"]["tasks"][0]["runs"]), (30, 3))
        self.assertEqual(row["tools_ms"], 600.0)
        on_progress = run.call_args.kwargs["on_progress"]
        on_progress({"task_index": 4, "tasks_total": 12, "run": 2, "repeats": 3})
        self.assertEqual(events[-1], {"phase": "tool_calls", "tool_task_index": 5, "tool_tasks_total": 12,
                                      "tool_run": 2, "tool_repeats": 3})
