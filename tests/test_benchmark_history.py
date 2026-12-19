"""Local archive retention, privacy and restore checks."""
import json
import tempfile
import threading
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock, patch

from vulcaris import benchmark_history as archive
from vulcaris.models import get_model
from vulcaris.optimize import Optimizer, fingerprint
from tests.test_benchlm import _mock_hw


class HistoryTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        home = patch("vulcaris.optimize.vulcaris_home", return_value=self.home)
        home.start()
        self.addCleanup(home.stop)
        binary = self.home / "llama-server"
        binary.write_bytes(b"engine")
        self.file = self.home / "installed.gguf"
        self.file.write_bytes(b"model")
        self.model = replace(get_model("qwen2.5-coder-1.5b"), local_path=str(self.file))
        self.hw = replace(_mock_hw(8, 16), llama_server_path=str(binary))
        self.stamp = fingerprint(self.hw, self.model)
        self.engine = Mock(hardware=self.hw)
        self.engine.refresh_hardware.return_value = self.hw
        self.engine.all_models.return_value = [self.model]
        self.engine.api_activity.active = self.engine._ocr_lock.locked.return_value = False
        self.report = dict(model_id=self.model.id, sha256=self.model.sha256, version=1,
                           kind="tuned_chat_benchmark", preset="Balanced", tuning_task="chat",
                           planned_backend="cuda", threads=2, context_length=4096, kv_quant="q8_0",
                           reserve_gib=.5, placement="gpu_only", gpu_layers=self.model.layers,
                           chat_checks_passed=2, chat_checks_total=2, decode_tok_s=20,
                           prompt="private", path=str(self.file), response="private")

    def record(self, **updates):
        archive.record(self.home, dict(self.report, **updates), self.stamp, self.hw)

    def test_reopen_last_complete_screen_after_cancellation(self):
        screen = dict(schema=1, outcome="complete", requested=dict(model_id=self.model.id))
        archive.save_screen(self.home, screen)
        archive.save_screen(self.home, dict(screen, outcome="cancelled"))
        self.assertEqual(archive.latest_screen(self.home, self.model.id), screen)
        self.assertIsNone(archive.latest_screen(self.home, "other"))
        self.assertFalse(archive.entries(self.home))

    def test_session_and_machine_keys_stay_local(self):
        archive.save_screen(self.home, dict(schema=1, requested=dict(model_id=self.model.id),
                                            outcome="complete", session="private", stamp="private"))
        self.assertNotIn("private", json.dumps(archive.latest_screen(self.home, self.model.id)))

    def test_verified_plan_rotation(self):
        for threads in (1, 2, 3, 3):
            plans = archive.verified_plans(self.home, dict(row=dict(settings=dict(_threads=threads))))
        self.assertEqual([p["row"]["settings"]["_threads"] for p in plans], [3, 2])
        self.assertEqual(plans, archive.verified_plans(self.home))

    @patch("vulcaris.downloader.verify_sha256")
    def test_history_hash_and_post_start_mismatch(self, verify):
        self.record(evidence=dict(schema=1, outcome="passed", launch=dict(context="4096")))
        job = Optimizer(self.engine, threading.Lock())
        verify.return_value = False
        with self.assertRaisesRegex(ValueError, "checksum"):
            job.action(dict(action="apply", run_id=1))
        self.engine.launch.assert_not_called()
        verify.return_value = True
        self.engine.state.lifecycle = "ready"
        self.engine.state.active_model = self.model
        with self.assertRaisesRegex(ValueError, "did not match"):
            job.action(dict(action="apply", run_id=1))
        self.assertFalse(archive.verified_plans(self.home))

    def test_persistence_retention_and_engine_label(self):
        receipt = self.home / "benchlm-engine.json"
        receipt.write_text('{"version":"version: 1.1.1-dev (build 13171, commit 123)"}')
        with patch.object(archive, "LIMIT", 2):
            for speed in (2, 3, 4):
                self.record(decode_tok_s=speed)
        rows = Optimizer(self.engine, threading.Lock()).action(dict(action="history"))["runs"]
        self.assertEqual([r["decode_tok_s"] for r in rows], [4, 3])
        self.assertEqual(rows[0]["build"], "b13171")
        self.assertNotIn("private", json.dumps(rows))
        self.assertNotIn("path", rows[0])
        with self.assertRaises(ValueError):
            archive.get_entry(self.home, 1)

    def test_restore_loaded_from_disk_ignores_client_settings(self):
        self.record()
        job = Optimizer(self.engine, threading.Lock())
        job.action(dict(action="apply", run_id=1, model_id="other", _threads=500))
        self.engine.launch.assert_called_once_with(self.model.id, context_length=4096,
                                                  kv_quant="q8_0", reserve_gb=.5, _threads=2, _remember=True)
        self.file.write_bytes(b"different")
        with self.assertRaisesRegex(ValueError, "changed"):
            job.action(dict(action="apply", run_id=1))
        self.engine.launch.assert_called_once()

    def test_sustained_restore_requires_both_sets_of_checks(self):
        job = Optimizer(self.engine, threading.Lock())
        good = {"Arithmetic": True, "Fact lookup": True}
        bad = dict(good, Arithmetic=False)
        for before, after in ((bad, good), (good, bad), (good, good)):
            self.record(kind="sustained_chat_benchmark", duration_s=60, initial_checks=before,
                        final_checks=after, replies=99, elapsed_s=60.4)
        for run_id in (1, 2):
            with self.assertRaisesRegex(ValueError, "start and end"):
                job.action(dict(action="apply", run_id=run_id))
        self.engine.launch.assert_not_called()
        job.action(dict(action="apply", run_id=3))
        self.engine.launch.assert_called_once()
        latest = job.action(dict(action="history"))["runs"][0]
        self.assertEqual(latest["duration_s"], 60)
        self.assertEqual(latest["replies"], 99)

    def test_reject_failed_checks_invalid_config_and_placement_drift(self):
        job = Optimizer(self.engine, threading.Lock())
        for i, changes in enumerate((dict(chat_checks_passed=1), dict(threads=0), dict(gpu_layers=0),
                                     dict(kv_quant="invalid"), dict(reserve_gib=-1)), 1):
            self.record(**changes)
            with self.assertRaises(ValueError):
                job.action(dict(action="apply", run_id=i))
        self.engine.launch.assert_not_called()

    @patch("vulcaris.optimize.AIRLOCK")
    @patch("vulcaris.optimize.BenchEngine")
    @patch("vulcaris.community_bench.benchmark")
    def test_private_run_never_written(self, benchmark, worker, airlock):
        airlock.ephemeral_mode = True
        benchmark.return_value = self.report
        worker.return_value = self.engine
        job = Optimizer(self.engine, threading.Lock())
        job.action(dict(action="native", model_id=self.model.id))
        self.assertTrue(job.lock.acquire(timeout=3))
        job.lock.release()
        self.assertIn("Private", job.native_status["phase"])
        self.assertTrue(job.action(dict(action="history"))["private"])
        with self.assertRaisesRegex(ValueError, "Private"):
            job.action(dict(action="apply", run_id=1))
        self.assertFalse((self.home / "benchmark-history.sqlite3").exists())
