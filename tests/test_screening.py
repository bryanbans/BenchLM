"""Offline replays for placement screening and streaming diagnostics."""
import io
import json
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from benchlm.calibrate import _stream_timed_turn
from benchlm.screening import compare, decision, launch_view
from benchlm.verify_tools import _read_anthropic_sse, verify_external_coding_workflows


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

    @patch("benchlm.placement.load_results", return_value={})
    @patch("benchlm.optimize.measure")
    def test_failed_and_cancelled(self, measure, load):
        for error, expected in [(InterruptedError, "cancelled"), (ValueError, "failed")]:
            report = {}
            measure.side_effect = error
            with self.assertRaises(error):
                compare(Mock(), {}, "digest", SimpleNamespace(llama_server_path=None, gpu_backend="cpu"),
                        threading.Event(), lambda _: None, report)
            self.assertEqual(report["outcome"], expected)
            self.assertTrue(next(iter(report["pairs"][0].values()))["failed"])

    @patch("benchlm.placement.load_results", return_value={})
    @patch("benchlm.optimize.measure")
    def test_randomized_pair_protocol(self, measure, load):
        settings = dict(model_id="model", context_length=2048, _threads=4, kv_quant="f16")
        worker = Mock()
        worker.placement_mode.return_value = "fastest"

        def run(worker, options, task, cancel, repeats):
            stock = options["placement"] == "stock"
            row = trial(100 if stock else 80)
            row.update(load_s=2, outcomes={}, vram=None)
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

    def test_redacted_launch_and_retry(self):
        process = SimpleNamespace(args=["server", "-m", "private", "-ngl", "auto", "--fit", "on"])
        view = launch_view(SimpleNamespace(process=process, oom_retries=1))
        self.assertNotIn("private", json.dumps(view))
        self.assertEqual((view["layers"], view["retries"], view["observed_layers"]), ("auto", 1, None))

    @patch("benchlm.calibrate.time.perf_counter", side_effect=[0, .01, .04, .05])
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
        path = Path(__file__).resolve().parents[1] / "benchlm/benchmarks/8-gib-7b.json"
        row = json.loads(path.read_text("utf8"))["rows"][0]
        control, miss = row["tool_checks"]
        self.assertTrue(control["passed"])
        self.assertFalse(miss["passed"])
        self.assertEqual(miss["tool_called"], "run_pytest")
        self.assertGreater(miss["turn2_ttft_ms"], 0)
        self.assertNotIn("turn2_stop_reason", miss)

    @patch("benchlm.verify_tools.verify_isolation_boundary")
    @patch("benchlm.verify_tools._post_json")
    @patch("benchlm.verify_tools._read_anthropic_sse")
    @patch("urllib.request.urlopen", side_effect=OSError)
    def test_two_turn_summary_miss_replay(self, health, sse, post, isolation):
        # Synthetic failure matching the historical shape. Original SSE was not archived.
        from benchlm.engine import BenchEngine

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
