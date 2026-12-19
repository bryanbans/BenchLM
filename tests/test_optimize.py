"""Offline tests for local tuning, including fallback and stale preset handling."""
import json
import tempfile
import threading
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock, patch

from vulcaris.models import get_model
from vulcaris.optimize import Optimizer, candidates, choose, fingerprint, measure, recommendation
from vulcaris.planner import plan_execution
from tests.test_benchlm import _mock_hw


class TestOptimizer(unittest.TestCase):
    def setUp(self):
        self.hw = _mock_hw(4, 10)
        self.model = get_model("qwen2.5-coder-3b")
        self.settings = next(candidates(self.hw, self.model, 0))

    @patch("vulcaris.optimize.AIRLOCK")
    def test_validation_requires_matching_preset_task_and_privacy(self, lock):
        from vulcaris.screening import CODING
        opt = Optimizer(Mock(), threading.Lock())
        lock.ephemeral_mode = False
        opt.saved = Mock(side_effect=lambda task: dict(timestamp=42, winners={"Balanced": 0},
                                                       rows=[dict(settings=self.settings)]))
        screen = dict(protocol=dict(tuning=dict(timestamp=42)), requested=self.settings, workload=CODING,
                      recorded=55, candidate=dict(passed=9, missed=["Replace once"]), stock=dict(passed=9))
        opt.screens[self.model.id, False] = screen
        self.assertEqual(opt.reviewed_presets("coding")["rows"][0]["validation"]["passed"], 9)
        self.assertNotIn("validation", opt.reviewed_presets("chat")["rows"][0])
        lock.ephemeral_mode = True
        self.assertNotIn("validation", opt.reviewed_presets("coding")["rows"][0])
        lock.ephemeral_mode = False
        screen["protocol"]["tuning"]["timestamp"] = 41
        self.assertNotIn("validation", opt.reviewed_presets("coding")["rows"][0])

    @patch("vulcaris.optimize.BenchEngine")
    @patch("vulcaris.community_bench.benchmark")
    def test_native_history_lock_and_cancellation(self, benchmark, worker):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        home = patch("vulcaris.optimize.vulcaris_home", return_value=Path(folder.name))
        home.start()
        self.addCleanup(home.stop)
        engine = Mock()
        engine.api_activity.active = engine._ocr_lock.locked.return_value = False
        engine.refresh_hardware.return_value = replace(self.hw, llama_server_path="engine")
        engine.all_models.return_value = [replace(self.model, local_path="installed")]
        worker.return_value.all_models.return_value = engine.all_models.return_value
        worker.return_value.hardware = engine.refresh_hardware.return_value
        identity = patch("vulcaris.optimize.fingerprint", return_value="stamp")
        identity.start()
        self.addCleanup(identity.stop)
        lock = threading.Lock()
        opt = Optimizer(engine, lock)
        request = dict(model_id=self.model.id)

        def run():
            opt.action(dict(request, action="native"))
            self.assertTrue(lock.acquire(timeout=3))
            lock.release()
            return opt.action(dict(request, action="native_status"))

        benchmark.side_effect = [{"speed": 1}, {"speed": 2}, {"speed": 3}, ValueError("No memory")]
        for i in range(3):
            self.assertEqual(run()["history"][0]["speed"], i + 1)
        last = run()
        self.assertEqual(last["phase"], "No memory")
        self.assertEqual(last["history"], [{"speed": 3}, {"speed": 2}])
        self.assertFalse(opt.action(dict(action="native_status", model_id="other"))["history"])

        started, resume = threading.Event(), threading.Event()

        def pause(*args, **kwargs):
            kwargs["on_step"](3, "Reply 1")
            started.set()
            resume.wait(3)
            return {"speed": 4}

        benchmark.side_effect = pause
        opt.action(dict(request, action="native"))
        try:
            self.assertTrue(started.wait(3))
            self.assertEqual(opt.action(dict(request, action="native_status"))["completed"], 3)
            with self.assertRaisesRegex(ValueError, "Another benchmark"):
                opt.action(dict(action="start"))
            opt.action(dict(action="cancel"))
            self.assertFalse(opt.cancel.is_set())
            opt.action(dict(request, action="native_cancel"))
        finally:
            resume.set()
        self.assertTrue(lock.acquire(timeout=3))
        lock.release()
        self.assertEqual(opt.action(dict(request, action="native_status"))["history"], last["history"])

    def test_cpu_search_uses_realistic_cache_and_no_disk_spill(self):
        trials = list(candidates(_mock_hw(0, 5), self.model, 0))
        self.assertTrue(trials)
        self.assertEqual({trial["kv_quant"] for trial in trials}, {"f16"})
        self.assertGreater(len({trial["_threads"] for trial in trials}), 1)
        self.assertEqual(list(candidates(_mock_hw(0, 2), self.model, 0)), [])

    def test_gpu_balanced_compares_threads_and_breaks_only_close_ties(self):
        trials = [t for t in candidates(_mock_hw(16, 32), self.model, 0) if t["context_length"] == 4096]
        self.assertGreater(len({t["_threads"] for t in trials}), 1)

        def trial(threads, speed, spread=3):
            return dict(settings=dict(self.settings, _threads=threads), size=3, first_ms=30, speed=speed,
                        min_available_gib=2, checks=2,
                        samples=[[30, rate] for rate in (speed - spread, speed, speed + spread)])

        leader = trial(8, 100)
        close = trial(6, 99)
        self.assertEqual(choose([leader, close], "coding"),
                         {"Fastest": 0, "Balanced": 1, "Context & Precision": 0})
        self.assertEqual(choose([trial(8, 100, 0), trial(6, 99, 0)], "coding")["Balanced"], 0)
        for other in (trial(6, 95, 10), dict(close, tier="cpu"), dict(close, checks=1),
                      dict(close, settings=dict(close["settings"], reserve_gb=1))):
            self.assertEqual(choose([leader, other], "coding")["Balanced"], 0)
        for bad in (dict(close, min_available_gib=1), dict(close, speed=120),
                    dict(close, samples=[[30, float("nan")]] * 3), dict(close, failure="OOM")):
            self.assertEqual(choose([bad], "coding"), {})

    def test_quality_gate_and_tradeoffs(self):
        def row(ctx, speed, checks):
            return dict(settings=dict(context_length=ctx, kv_quant="f16"),
                        speed=speed, checks=checks, first_ms=100, size=3)
        rows = [row(2048, 30, 2), row(4096, 25, 2), row(8192, 12, 2), row(8192, 99, 1)]
        self.assertEqual(choose(rows, "coding"), {"Fastest": 0, "Balanced": 1, "Context & Precision": 2})
        self.assertEqual(choose([rows[-1], {"failure": "OOM"}], "chat"), {})

    @patch("vulcaris.optimize.ResourceSampler")
    @patch("vulcaris.optimize._stream_timed_turn")
    def test_timing_median_and_cleanup(self, turn, sampler):
        worker = Mock()
        worker.state = Mock(lifecycle="ready", backend_mode="llama-server", oom_retries=0,
                            active_plan=plan_execution(self.model, self.hw, kv_quant="f16"))
        turn.side_effect = [(text, 45, speed, None, None) for text, speed in
                            [("Riga.", 1), ("7", 1), ("a", 12), ("b", 21), ("c", 95)]]
        result = measure(worker, self.settings, "chat", threading.Event())
        self.assertEqual((result["checks"], result["speed"]), (2, 21))
        self.assertEqual(result["outcomes"], {"Fact lookup": True, "Arithmetic": True})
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
            plan = plan_execution(model, self.hw, context_length=self.settings["context_length"],
                                  kv_quant=self.settings["kv_quant"])
            row = dict(settings=self.settings, stamp=fingerprint(self.hw, model), checks=2,
                       speed=20, first_ms=50, tier=plan.tier_mode, layers=plan.gpu_layers,
                       experts=plan.moe_offload_pattern)
            request = {"action": "apply", "choice": "Balanced"}
            with patch("vulcaris.optimize.vulcaris_home", return_value=Path(td)):
                job.path("chat").write_text(json.dumps(dict(task="chat", timestamp=1, rows=[row], winners={"Balanced": 0})))
                job.action(request)
                engine.launch.assert_called_once_with(**self.settings, _remember=True)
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


class MeasuredRecommendationTests(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        folder = Path(root.name)
        home = patch("vulcaris.optimize.vulcaris_home", return_value=folder)
        home.start()
        self.addCleanup(home.stop)
        binary = folder / "server"
        binary.write_bytes(b"engine")
        self.model_file = folder / "small.gguf"
        self.model_file.write_bytes(b"weights")
        self.hw = replace(_mock_hw(8, 16), llama_server_path=str(binary))
        self.model = replace(get_model("qwen2.5-coder-1.5b"), local_path=str(self.model_file))
        larger = replace(get_model("qwen2.5-coder-3b"), local_path=str(folder / "large.gguf"))
        self.engine = Mock(hardware=self.hw)
        self.engine.all_models.return_value = [self.model, larger]
        self.engine.config.runtime_profile = "quality"
        self.engine.api_activity.active = self.engine._ocr_lock.locked.return_value = False
        self.job = Optimizer(self.engine, threading.Lock())
        self.path = self.job.path("coding")
        self.settings = dict(model_id=self.model.id, context_length=4096, kv_quant="f16",
                             reserve_gb=0, _threads=2)
        self.row = dict(settings=self.settings, stamp=fingerprint(self.hw, self.model), speed=22.5,
                        checks=2, first_ms=123, tier="gpu_only", layers=self.model.layers, experts=None)
        self.save()

    def test_explains_balanced_thread_choice(self):
        self.engine.config.runtime_profile = "balanced"
        self.row.update(size=1, samples=[[123, x] for x in (22, 22.5, 23)])
        other = dict(self.row, speed=22.6, settings=dict(self.settings, _threads=4),
                     samples=[[123, x] for x in (22, 22.6, 23)])
        self.path.write_text(json.dumps(dict(task="coding", timestamp=1234, rows=[self.row, other],
                                             winners={"Balanced": 0})), "utf8")
        rec = recommendation(self.engine, "coding")
        self.assertIn("fewer threads", rec.rationale)
        self.assertEqual(rec.measurement["threads"], 2)

    def test_saved_screen_must_match_samples_and_memory(self):
        self.row.update(samples=[[123, 22.5]] * 3, min_available_gib=2)
        self.save()
        rec = recommendation(self.engine, "coding")
        self.assertEqual(rec.measurement["sample_count"], 3)
        self.assertEqual(rec.measurement["reply_range_ms"], [3678.6, 3678.6])
        self.assertIn("one launch", rec.rationale)
        for free, speed in ((1.49, 22.5), (2, 99)):
            self.row.update(min_available_gib=free, speed=speed)
            self.save()
            self.assertIsNone(recommendation(self.engine, "coding").measurement)

    def save(self):
        self.path.write_text(json.dumps(dict(task="coding", timestamp=1234, rows=[self.row],
                                            winners={"Best Quality": 0})), "utf8")

    @patch("vulcaris.optimize.BenchEngine")
    @patch("vulcaris.community_bench.verify_sha256", return_value=True)
    @patch("vulcaris.community_bench.measure")
    def test_retests_use_verified_settings_and_keep_fixed_baseline(self, measure_chat, verify, worker):
        self.engine.refresh_hardware.return_value = self.hw
        worker.return_value = self.engine
        self.settings.update(kv_quant="q8_0", reserve_gb=0.5)
        self.save()
        request = dict(action="native", model_id=self.model.id)
        target = dict(task="coding", choice="Context & Precision", timestamp=1234)
        measure_chat.return_value = dict(samples=[(25, 20)] * 9, speed=20, first_ms=25,
                                         layers=self.model.layers, tier="gpu_only", experts=None,
                                         ram=7, vram=4, load_s=2, checks=1,
                                         outcomes={"Fact lookup": True, "Arithmetic": False})

        def run(**kwargs):
            self.job.action(dict(request, **kwargs))
            self.assertTrue(self.job.lock.acquire(timeout=3))
            self.job.lock.release()
            return self.job.action(dict(request, action="native_status"))

        with self.assertRaisesRegex(ValueError, "baseline"):
            run(preset=target)
        initial = run()
        baseline = initial["history"][0]
        self.assertIn("answer quality", initial["findings"][0]["title"])
        self.assertNotIn("findings", baseline)
        self.assertEqual(baseline["context_length"], 2048)
        for seconds in (60, 300):
            status = self.job.action(dict(request, action="native_status", duration_s=seconds))
            self.assertFalse(status["history"])
            with self.assertRaisesRegex(ValueError, "baseline"):
                run(preset=target, duration_s=seconds)
        with self.assertRaisesRegex(ValueError, "Preset changed"):
            run(preset=dict(target, timestamp=1233))
        for _ in range(2):
            tuned, original = run(preset=target)["history"]
            self.assertEqual(original, baseline)
            self.assertEqual(tuned["kind"], "tuned_chat_benchmark")
            self.assertEqual(tuned["preset"], "Context & Precision")
            self.assertEqual(measure_chat.call_args.args[1], self.settings)
            self.assertEqual(measure_chat.call_args.args[2], "chat")
        measure_chat.return_value["layers"] = 0
        failed = run(preset=target)
        self.assertIn("placement changed", failed["phase"])
        self.assertEqual(failed["history"], [tuned, baseline])
        self.assertEqual(failed["findings"], initial["findings"])
        self.model_file.write_bytes(b"replacement")
        with self.assertRaisesRegex(ValueError, "Preset changed"):
            run(preset=target)

    @patch("vulcaris.downloader.verify_sha256", return_value=True)
    def test_restart_restores_previous_passing_plan(self, verify):
        from vulcaris.screening import launch_view
        self.engine.refresh_hardware.return_value = self.hw
        self.engine.state.lifecycle = "ready"
        self.engine.state.active_model = self.model
        self.engine.state.oom_retries = 0
        self.row["outcomes"] = {"Python range": True, "String slicing": True}
        for threads in (2, 3):
            self.settings["_threads"] = threads
            self.engine.state.process.args = ["server", "-t", str(threads)]
            self.row["launch"] = launch_view(self.engine.state)
            self.save()
            self.job.action(dict(action="apply", task="coding", choice="Context & Precision"))
        restarted = Optimizer(self.engine, threading.Lock())
        latest, previous = restarted.action(dict(action="history"))["plans"]
        request = dict(action="restore_preset", plan_id=previous["id"])
        with self.assertRaisesRegex(ValueError, "did not match"):
            restarted.action(request)
        self.assertEqual(restarted.action(dict(action="history"))["plans"][0], latest)
        self.engine.state.process.args = ["server", "-t", "2"]
        restarted.action(request)
        self.assertEqual(self.engine.launch.call_args.kwargs["_threads"], 2)
        self.assertEqual(restarted.action(dict(action="history"))["plans"][0]["settings"]["_threads"], 2)

    def test_winner_beats_size_heuristic_and_launches_with_measured_threads(self):
        rec = recommendation(self.engine, "coding")
        self.assertEqual(rec.model["id"], self.model.id)
        self.assertEqual(rec.measurement["speed"], 22.5)
        self.assertEqual(rec.plan["recommended_context"], 4096)
        args = rec.plan["llama_server_args"]
        self.assertEqual(args[args.index("-t") + 1], "2")
        request = dict(action="apply", task="coding", model_id=self.model.id, recommendation=rec.measurement)
        self.job.action(request)
        self.engine.launch.assert_called_once_with(self.model.id, context_length=4096, kv_quant="f16",
                                                  reserve_gb=0, _threads=2)
        self.model_file.write_bytes(b"replacement")
        with self.assertRaises(ValueError):
            self.job.action(request)
        self.assertEqual(self.engine.launch.call_count, 1)

    def test_overrides_workload_and_changed_free_memory_fall_back(self):
        self.assertIsNone(recommendation(self.engine, "chat").measurement)
        self.assertIsNone(recommendation(self.engine, "coding", "q4_0").measurement)
        self.assertIsNone(recommendation(self.engine, "coding", reserve_gb=1).measurement)
        self.engine.hardware.gpus[0].vram_free_gb = 0.5
        self.assertIsNone(recommendation(self.engine, "coding").measurement)

    def test_corrupt_failed_or_changed_results_fall_back(self):
        self.path.write_text("{")
        self.assertIsNone(recommendation(self.engine, "coding").measurement)
        for key, value in [("checks", 1), ("speed", float("nan")), ("stamp", "old")]:
            with self.subTest(key=key), patch.dict(self.row, {key: value}):
                self.save()
                rec = recommendation(self.engine, "coding")
                self.assertIsNone(rec.measurement)
                self.assertEqual(rec.model["id"], "qwen2.5-coder-3b")

    def test_profile_controls_which_winner_is_recommended(self):
        self.engine.config.runtime_profile = "max_speed"
        self.assertIsNone(recommendation(self.engine, "coding").measurement)
        self.path.write_text(json.dumps(dict(task="coding", timestamp=1234, rows=[self.row],
                                             winners={"Fastest": 0})), "utf8")
        rec = recommendation(self.engine, "coding")
        self.assertEqual(rec.measurement["preset"], "Fastest")
        self.assertEqual(rec.measurement["first_ms"], 123)
