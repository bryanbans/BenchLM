"""Offline replays for placement screening and streaming diagnostics."""
import io
import json
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from vulcaris.calibrate import _stream_timed_turn
from vulcaris.screening import check_result, compare, decision, launch_view, median_interval, scenarios, session_summary, WORKLOAD
from vulcaris.verify_tools import _read_anthropic_sse, verify_external_coding_workflows


def trial(ms):
    event = dict(limit=80, prompt_tokens=44, generated=80, finish="length", total_ms=ms)
    return dict(launch=dict(retries=0, context="2048"), ram=5, checks=2, events=[{}, {}, event])


class ScreeningTests(unittest.TestCase):
    def setUp(self):
        self.pairs = [dict(stock=trial(100), candidate=trial(80)) for _ in range(5)]

    def test_faster_candidate_loses_on_correctness(self):
        self.assertIn("Candidate finished", decision(self.pairs))
        self.pairs[-1]["candidate"]["checks"] = 1
        self.assertIn("missed", decision(self.pairs))

    def test_distinct_checks_and_session_interval(self):
        labels = [name for group in scenarios() for name, _ in group]
        self.assertEqual(len(set(labels)), 10)
        self.assertEqual(labels[:2], ["Fact lookup", "Arithmetic"])
        self.assertIsNone(median_interval(range(5)))
        self.assertEqual(median_interval(range(6)), [0, 5])
        self.assertEqual(median_interval(range(10)), [1, 8])
        for i, pair in enumerate(self.pairs):
            for arm, row in pair.items():
                row.update(mode=arm, min_available_gib=8)
                for j, event in enumerate(row["events"][:2]):
                    event.update(check=labels[i*2+j], passed=True, finish="stop", prompt_tokens=20)
        current = dict(workload=WORKLOAD, schema=1, build="b1", backend="cpu", sha256="file", stamp="pc",
                       pairs=self.pairs, session="s", requested={"threads": 4}, sampling={"seed": 7}, outcome="complete")
        runs = [dict(current, session=str(i)) for i in range(6)]
        runs.extend([current | {"session": "0"}, current | {"build": "old"}, current | {"stamp": "different"}])
        runs.append(dict(current, protocol={"candidate": "plan"}, session="different"))
        summary = session_summary(current, runs)
        self.assertEqual(summary["sessions"], 6)
        self.assertEqual(summary["interval_ms"], [20, 20])
        runs.append(dict(current, outcome="cancelled"))
        self.assertIsNone(session_summary(current, runs)["interval_ms"])
        runs.pop()
        self.pairs[0]["candidate"]["events"][0]["passed"] = False
        self.assertIsNone(session_summary(current, runs)["interval_ms"])

    def test_diagnostics_do_not_relax_scoring(self):
        self.assertEqual(check_result("7.", "7", "stop"), "pass")
        self.assertEqual(check_result("17", "7", "stop"), "mismatch")
        self.assertEqual(check_result("24 - 17 = 7", "7", "stop"), "extra_text")
        self.assertEqual(check_result("Not blue", "blue", "stop"), "extra_text")
        self.assertEqual(check_result("**Answer: Blue**.", "blue", "stop"), "extra_text")
        self.assertEqual(check_result("7", "7", "length"), "truncated")
        self.assertEqual(check_result("7", "7", None), "incomplete")

    def test_memory_and_task_mismatch(self):
        row = self.pairs[0]["candidate"]
        for remaining in (None, 1.49):
            row["min_available_gib"] = remaining
            self.assertIn("RAM", decision(self.pairs))
        row["min_available_gib"] = 1.5
        row["events"][0]["check"] = "different"
        self.assertIn("Unmatched checks", decision(self.pairs))

    def test_tie_loss_and_sparse(self):
        self.assertIn("Incomplete", decision(self.pairs[:-1]))
        for row in self.pairs:
            row["candidate"] = trial(110)
        self.assertIn("Stock finished", decision(self.pairs))
        self.pairs[0]["stock"] = trial(110)
        self.assertIn("Inconclusive", decision(self.pairs))

    def test_incompatible_and_missing(self):
        row = self.pairs[0]["stock"]
        row["launch"]["context"] = "4096"
        self.assertIn("Unmatched", decision(self.pairs))
        row["launch"]["context"] = "2048"
        event = row["events"][-1]
        event.pop("total_ms")
        self.assertIn("Missing", decision(self.pairs))
        event["generated"] = 42
        self.assertIn("Unmatched", decision(self.pairs))

    @patch("vulcaris.placement.load_results", return_value={})
    @patch("vulcaris.optimize.measure")
    def test_failed_and_cancelled(self, measure, load):
        for error, expected in [(InterruptedError, "cancelled"), (ValueError, "failed")]:
            report = {}
            measure.side_effect = error
            with self.assertRaises(error):
                compare(Mock(), {}, "digest", SimpleNamespace(llama_server_path=None, gpu_backend="cpu"),
                        threading.Event(), lambda _: None, report)
            self.assertEqual(report["outcome"], expected)
            self.assertTrue(next(iter(report["pairs"][0].values()))["failed"])

    @patch("vulcaris.placement.load_results", return_value={})
    @patch("vulcaris.optimize.measure")
    def test_randomized_pair_protocol(self, measure, load):
        settings = dict(model_id="model", context_length=2048, _threads=4, kv_quant="f16")
        worker = Mock()
        worker.placement_mode.return_value = "fastest"

        def run(worker, options, task, cancel, repeats, fixtures):
            stock = options["placement"] == "stock"
            row = trial(100 if stock else 80)
            row.update(load_s=2, outcomes={label: True for label, _ in fixtures}, vram=None, min_available_gib=4)
            for event, (label, _) in zip(row["events"], fixtures):
                event.update(total_ms=50, finish="stop", check=label, passed=True, prompt_tokens=30)
            row["launch"].update(threads="4", cache_k="f16", cache_v="f16", fit="on" if stock else None)
            row["events"][-1].update(visible_ms=15, decode=24)
            return row

        measure.side_effect = run
        screen = compare(worker, settings, "digest", SimpleNamespace(llama_server_path=None, gpu_backend="cpu"),
                         threading.Event(), lambda _: None, {})
        self.assertEqual(measure.call_count, 10)
        self.assertEqual(screen["candidate"]["median_ms"], 80)
        self.assertEqual(screen["stock"]["passed"], 10)
        self.assertEqual(screen["outcome"], "complete")
        self.assertIn("Candidate finished", screen["verdict"])

        self.assertEqual(screen["stock_minus_candidate_ms"], dict(values=[20]*5, median=20, mad=0))
        self.assertEqual(screen["candidate"]["mad_ms"], 0)

    def test_order_and_coding_holdout(self):
        from vulcaris.optimize import CHECKS
        from vulcaris.screening import run_order
        for seed in range(20):
            order = run_order(seed)
            self.assertEqual(order, run_order(seed))
            self.assertIn(sum(pair[0] == "stock" for pair in order), (2, 3))
            self.assertTrue(all(set(pair) == {"candidate", "stock"} for pair in order))
        checks = [value for pair in scenarios("coding") for _, value in pair]
        self.assertEqual(len(set(checks)), 10)
        self.assertFalse(set(checks).intersection(CHECKS["coding"]))

    def test_pin_detects_library_change_before_launch(self):
        import tempfile
        from vulcaris.screening import runtime_digest
        with tempfile.TemporaryDirectory() as folder:
            binary = Path(folder) / "server"
            binary.write_bytes(b"unchanged")
            dll = Path(folder) / "ggml-base.dll"
            dll.write_bytes(b"one")
            pin = runtime_digest(binary)
            dll.write_bytes(b"two")
            worker = Mock()
            with self.assertRaisesRegex(ValueError, "Runtime SHA-256"):
                compare(worker, {}, "digest", SimpleNamespace(llama_server_path=binary),
                        threading.Event(), print, {}, expected_runtime=pin)
            worker.launch.assert_not_called()

    def test_redacted_launch_and_retry(self):
        process = SimpleNamespace(args=["server", "-m", "private", "-ngl", "auto", "--fit", "on"])
        view = launch_view(SimpleNamespace(process=process, oom_retries=1))
        self.assertNotIn("private", json.dumps(view))
        self.assertEqual((view["layers"], view["retries"], view["observed_layers"]), ("auto", 1, None))

    @patch("vulcaris.calibrate.time.perf_counter", side_effect=[0, .01, .04, .05])
    def test_reasoning_precedes_visible_answer(self, clock):
        events = []
        chunks = [dict(reasoning_content="thinking"), dict(content="reply")]
        engine = Mock()
        engine.stream_chat_completions.return_value = [
            b"data: " + json.dumps(dict(choices=[dict(delta=d)])).encode() for d in chunks]
        _stream_timed_turn(engine, "model", [], events=events)
        self.assertEqual([events[0][k] for k in ("first_ms", "visible_ms", "total_ms")], [10, 40, 50])
        self.assertNotIn("reply", json.dumps(events))

    def test_historical_miss_has_no_finish_evidence(self):
        path = Path(__file__).resolve().parents[1] / "vulcaris/benchmarks/8-gib-7b.json"
        row = json.loads(path.read_text("utf8"))["rows"][0]
        control, miss = row["tool_checks"]
        self.assertTrue(control["passed"])
        self.assertFalse(miss["passed"])
        self.assertEqual(miss["tool_called"], "run_pytest")
        self.assertGreater(miss["turn2_ttft_ms"], 0)
        self.assertNotIn("turn2_stop_reason", miss)

    @patch("vulcaris.verify_tools.verify_isolation_boundary")
    @patch("vulcaris.verify_tools._post_json")
    @patch("vulcaris.verify_tools._read_anthropic_sse")
    @patch("urllib.request.urlopen", side_effect=OSError)
    def test_two_turn_summary_miss_replay(self, health, sse, post, isolation):
        # Synthetic failure matching the historical shape. Original SSE was not archived.
        from vulcaris.engine import BenchEngine

        isolation.return_value.available = False
        post.side_effect = [{"choices": [{"message": {"content": "done"}}]}, {"input_tokens": 14}]
        tool = dict(id="call_discount", name="run_pytest", input={"target": "tests/test_discount.py"})
        sse.side_effect = [
            dict(events=["message_stop"], ttft_ms=40.4, text="", stop_reason="tool_use", tool_uses=[tool]),
            dict(events=["message_stop"], ttft_ms=28.6, text="Tests passed.", stop_reason="end_turn", tool_uses=[]),
        ]
        report = verify_external_coding_workflows(roundtrips_only=True)
        check = report["checks"][1]
        self.assertFalse(check["passed"])
        self.assertEqual(check["failure_stage"], "summary_check")
        request = sse.call_args.args[1]
        converted = BenchEngine._anthropic_to_openai_payload(BenchEngine.__new__(BenchEngine), request)
        self.assertFalse(converted["chat_template_kwargs"]["enable_thinking"])
        assistant, result, followup = converted["messages"][-3:]
        self.assertEqual(assistant["tool_calls"][0]["id"], result["tool_call_id"])
        self.assertEqual(result["content"], "3 passed in 0.04s")
        self.assertEqual(followup["role"], "user")

    @patch("urllib.request.urlopen")
    def test_sse_inline_and_fragmented_tool_input(self, open_url):
        args = {"target": "tests/test_discount.py"}
        for inline in (True, False):
            block = dict(type="tool_use", id="tool-1", name="run_pytest", input=args if inline else {})
            events = [("content_block_start", dict(content_block=block))]
            if not inline:
                for part in ('{"target":', '"tests/test_discount.py"}'):
                    events.append(("content_block_delta", dict(delta=dict(type="input_json_delta", partial_json=part))))
            events.extend([("message_delta", dict(delta=dict(stop_reason="tool_use"))), ("message_stop", {})])
            stream = "".join(f"event: {name}\ndata: {json.dumps(data)}\n\n" for name, data in events)
            open_url.return_value = io.BytesIO(stream.encode())
            result = _read_anthropic_sse("http://localhost", {}, {})
            self.assertEqual(result["tool_uses"], [dict(id="tool-1", name="run_pytest", input=args)])
            self.assertEqual(result["stop_reason"], "tool_use")
