"""Offline tests for local tuning, including fallback and stale preset handling."""
import json
import tempfile
import threading
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock, patch

from benchlm.models import get_model
from benchlm.optimize import Optimizer, candidates, choose, fingerprint, measure
from benchlm.planner import plan_execution
from tests.test_benchlm import _mock_hw


class TestOptimizer(unittest.TestCase):
    def setUp(self):
        self.hw = _mock_hw(4, 10)
        self.model = get_model("qwen2.5-coder-3b")
        self.settings = next(candidates(self.hw, self.model, 0))

    def test_cpu_search_uses_realistic_cache_and_no_disk_spill(self):
        trials = list(candidates(_mock_hw(0, 5), self.model, 0))
        self.assertTrue(trials)
        self.assertEqual({trial["kv_quant"] for trial in trials}, {"f16"})
        self.assertGreater(len({trial["_threads"] for trial in trials}), 1)
        self.assertEqual(list(candidates(_mock_hw(0, 2), self.model, 0)), [])

    def test_quality_gate_and_tradeoffs(self):
        def row(ctx, speed, checks):
            return dict(settings=dict(context_length=ctx, kv_quant="f16"),
                        speed=speed, checks=checks, first_ms=100, size=3)
        rows = [row(2048, 30, 2), row(4096, 25, 2), row(8192, 12, 2), row(8192, 99, 1)]
        self.assertEqual(choose(rows, "coding"), {"Fastest": 0, "Balanced": 1, "Best Quality": 2})
        self.assertEqual(choose([rows[-1], {"failure": "OOM"}], "chat"), {})

    @patch("benchlm.optimize.ResourceSampler")
    @patch("benchlm.optimize._stream_timed_turn")
    def test_timing_median_and_cleanup(self, turn, sampler):
        worker = Mock()
        worker.state = Mock(lifecycle="ready", backend_mode="llama-server", oom_retries=0,
                            active_plan=plan_execution(self.model, self.hw, kv_quant="f16"))
        turn.side_effect = [(text, 45, speed, None, None) for text, speed in
                            [("Riga.", 1), ("7", 1), ("a", 12), ("b", 21), ("c", 95)]]
        result = measure(worker, self.settings, "chat", threading.Event())
        self.assertEqual((result["checks"], result["speed"]), (2, 21))
        worker.stop.assert_called_once()
        sampler.return_value.stop.assert_called_once()
        worker.state.backend_mode = "demo"
        with self.assertRaises(ValueError):
            measure(worker, self.settings, "chat", threading.Event())
        self.assertEqual(worker.stop.call_count, 2)

    def test_busy_and_invalid_requests_never_stop_existing_model(self):
        engine = Mock()
        lock = threading.Lock()
        job = Optimizer(engine, lock)
        with lock, self.assertRaises(ValueError):
            job.action({"action": "start"})
        with self.assertRaises(ValueError):
            job.action({"action": "start", "task": "unknown"})
        engine.api_activity.active = True
        with self.assertRaises(ValueError):
            job.action({"action": "start"})
        self.assertFalse(lock.locked())
        engine.stop.assert_not_called()

    def test_saved_settings_reapply_only_with_matching_files(self):
        with tempfile.TemporaryDirectory() as td:
            file = Path(td) / "model.gguf"
            file.write_bytes(b"model")
            model = replace(self.model, local_path=str(file))
            engine = Mock(hardware=self.hw)
            engine.refresh_hardware.return_value = self.hw
            engine.all_models.return_value = [model]
            engine.api_activity.active = engine._ocr_lock.locked.return_value = False
            job = Optimizer(engine, threading.Lock())
            row = dict(settings=self.settings, stamp=fingerprint(self.hw, model))
            request = {"action": "apply", "choice": "Balanced"}
            with patch("benchlm.optimize.benchlm_home", return_value=Path(td)):
                job.path("chat").write_text(json.dumps(dict(rows=[row], winners={"Balanced": 0})))
                job.action(request)
                engine.launch.assert_called_once_with(**self.settings)
                file.write_bytes(b"changed model")
                with self.assertRaises(ValueError):
                    job.action(request)
                self.assertFalse(job.lock.locked())

    def test_cancel_before_start_preserves_prior_result(self):
        engine = Mock()
        job = Optimizer(engine, threading.Lock())
        job.lock.acquire()
        job.action({"action": "cancel"})
        job.run("chat", [self.model], 0)
        engine.stop.assert_not_called()
        self.assertFalse(job.state["running"])
        self.assertFalse(job.lock.locked())
