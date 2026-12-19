"""Windows message sampling, matched work, redaction and pressure transitions."""
import json
import os
import tempfile
import time
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock, patch

from vulcaris import desktop_study as study
from vulcaris.calibrate import _stream_timed_turn
from vulcaris.message_probe import MessageProbe, distribution
from vulcaris.models import get_model
from tests.test_benchlm import _mock_hw


def events(order):
    return [dict(prompt_tokens=31 if key == "short" else 1350, generated=80, limit=80,
                 finish="length", first_ms=20 + i, prompt_ms=15 + i, first_data_ms=18 + i,
                 visible_ms=23 + i, total_ms=800, decode=101) for i, key in enumerate(order)]


class DesktopStudyTests(unittest.TestCase):
    def test_deadlines_and_queue_are_separate(self):
        self.assertIsNone(distribution([]))
        self.assertEqual(distribution(range(1, 21)), dict(count=20, p50=10.5, p95=19, maximum=20))

    @unittest.skipUnless(os.name == "nt", "Win32 message sampling")
    def test_live_queue_and_shutdown(self):
        with MessageProbe() as probe:
            deadline = time.monotonic() + 5
            while len(probe.samples) < 23 and time.monotonic() < deadline:
                time.sleep(.05)
        result = probe.summary()
        self.assertGreaterEqual(result["dispatch_ms"]["count"], 20)
        self.assertGreater(result["interval_ms"]["p50"], 0)
        self.assertFalse(probe.sender.is_alive() or probe.receiver.is_alive())

    @patch("vulcaris.calibrate.time.perf_counter", side_effect=[0, .01, .02, .03, .04])
    def test_arrival_prefill_and_visible_content(self, clock):
        engine = Mock()
        engine.stream_chat_completions.return_value = [
            b'data: {"choices":[{"delta":{"role":"assistant"}}]}',
            b'data: {"choices":[{"delta":{"content":"private"}}]}',
            b'data: {"timings":{"prompt_ms":15,"prompt_n":31}}']
        rows = []
        _stream_timed_turn(engine, "m", [], events=rows, track_arrival=True)
        self.assertEqual([rows[0][k] for k in ("first_data_ms", "first_ms", "visible_ms", "prompt_ms", "prompt_n")],
                         [10, 20, 30, 15, 31])
        self.assertNotIn("private", json.dumps(rows))

    def test_matching_and_missing_prefill(self):
        for order in (study.ORDER, study.ORDER[::-1]):
            rows = events(order)
            report = study.latency(rows, order)
            self.assertEqual(report["short"]["prompt_tokens"], 31)
            self.assertEqual(report["long"]["residual_ms"]["p50"], 5)
            del rows[0]["prompt_ms"]
            self.assertIsNone(study.latency(rows, order)[order[0]]["residual_ms"])
            for change in (dict(prompt_n=2), dict(generated=79), dict(finish="stop"), dict(prompt_tokens=14)):
                with self.assertRaises(ValueError):
                    study.latency([dict(rows[0], **change), *rows[1:]], order)

    def test_budget_is_temporary_and_fails_closed(self):
        model = get_model("qwen2.5-coder-7b")
        hw = _mock_hw(16, 32)
        normal = study._plan(model, hw, False)
        partial, reserve, target = study._plan(model, hw, True)
        self.assertGreater(reserve, 0)
        self.assertLess(target, model.size_gb)
        self.assertGreater(partial.gpu_layers, 0)
        self.assertLess(partial.gpu_layers, model.layers)
        self.assertEqual(study._plan(model, hw, False), normal)
        for bad in (_mock_hw(0, 32), _mock_hw(3, 32), _mock_hw(16, 2), replace(hw, gpus=hw.gpus * 2)):
            with self.assertRaises(ValueError):
                study._plan(model, bad, True)

    @unittest.skipUnless(os.name == "nt", "Windows CLI study")
    @patch.object(study, "runtime_digest", return_value="digest")
    @patch.object(study, "verify_sha256", return_value=True)
    @patch.object(study, "_idle", return_value={"dispatch_ms": {"p95": .1}})
    @patch.object(study, "BenchEngine")
    @patch.object(study, "measure")
    def test_reverse_launches_failures_and_export(self, measure, engine, idle, verify, digest):
        hw = replace(_mock_hw(16, 32), llama_server_path="private")
        worker = engine.return_value
        model = replace(get_model("qwen2.5-coder-7b"), local_path="private")
        worker.hardware = worker.refresh_hardware.return_value = hw
        worker.all_models.return_value = [model]

        def run_trial(worker, settings, *args, **kwargs):
            plan = study._plan(model, hw, bool(settings["reserve_gb"]))[0]
            launch = dict(threads=str(settings["_threads"]), context="2048", cache_k="f16", cache_v="f16",
                          layers="999" if plan.gpu_layers == model.layers else str(plan.gpu_layers), retries=0)
            return dict(launch=launch, layers=plan.gpu_layers, tier=plan.tier_mode, min_available_gib=3,
                        ram=9, vram=4, outcomes={}, checks=1, load_s=3, messages=idle.return_value,
                        events=[dict(prompt_tokens=45)] * 2 + events(study.ORDER[::-1]), logs="private")

        measure.side_effect = run_trial
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "report.json"
            report = study.run(None, model.id, path, Mock(), reverse=True)
            self.assertEqual([r["threads"] for r in report["runs"]], [8, 4, 4, 8, 8, 4])
            self.assertIn("Accuracy missed", report["conclusion"])
            self.assertNotIn("private", path.read_text())
            with self.assertRaises(ValueError):
                study.run(None, model.id, path, Mock())
            other = path.with_name("failed.json")
            measure.side_effect = ValueError("private")
            with self.assertRaises(ValueError):
                study.run(None, model.id, other, Mock())
            self.assertEqual(json.loads(other.read_text())["outcome"], "failed")
            self.assertNotIn("private", other.read_text())
