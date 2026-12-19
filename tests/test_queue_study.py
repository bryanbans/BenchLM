import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from vulcaris.manifest import recommend_for_hardware
from vulcaris.models import get_model
from vulcaris.planner import plan_automatic
from vulcaris.queue_study import TraceEngine, run
from tests.test_benchlm import _mock_hw


class QueueStudyTests(unittest.TestCase):
    def test_studio_disconnect_during_status_write(self):
        from vulcaris.server import _create_handler
        handler = _create_handler(Mock(), "127.0.0.1", 0)
        request = Mock()
        request.wfile.write.side_effect = ConnectionAbortedError()
        handler._send_json(request, {"ok": True})
        self.assertIs(request.close_connection, True)
        request.wfile.write.side_effect = OSError("unexpected")
        with self.assertRaises(OSError):
            handler._send_json(request, {"ok": True})

    def trace(self):
        with patch("vulcaris.engine.BenchEngine.__init__", return_value=None):
            worker = TraceEngine(None)
        worker._log("[llama-server] 0.59.999.000 D que          post: new task, id = 5/1, front = 0")
        worker._log("[llama-server] 0.59.999.002 D que          post: new task, id = 6, front = 0")
        worker._log("[llama-server] 0.59.999.003 D que         defer: defer task, id = 5")
        worker._log("[llama-server] 1.00.003.100 I slot launch_slot_: id  0 | task 5 | processing task, is_child = 0")
        return worker

    def test_queue_matches_ids_and_excludes_internal_tasks(self):
        worker = self.trace()
        events = [dict(condition="occupied", first_ms=25)]
        worker.attach(events)
        self.assertEqual(events[0]["queue_ms"], 4.1)
        self.assertTrue(events[0]["deferred"])
        self.assertEqual(list(worker.posts), ["5"])

    def test_rejects_false_contention_missing_and_duplicate_records(self):
        for condition, first in (("free", 25), ("occupied", 1)):
            with self.assertRaises(ValueError):
                self.trace().attach([dict(condition=condition, first_ms=first)])
        worker = self.trace()
        with self.assertRaises(ValueError):
            worker.attach([])
        worker._log("[llama-server] 1.01.000.100 D que post: new task, id = 5/1, front = 0")
        with self.assertRaises(ValueError):
            worker.attach([dict(condition="occupied", first_ms=25)])

    @unittest.skipUnless(os.name == "nt", "Windows benchmark")
    @patch("vulcaris.queue_study.runtime_digest", return_value="runtime")
    @patch("vulcaris.queue_study.verify_sha256", return_value=True)
    @patch("vulcaris.queue_study.TraceEngine")
    def test_failure_redaction_shutdown_and_exclusive_export(self, engine, verify, digest):
        worker = engine.return_value
        model_id = "qwen2.5-coder-7b"
        worker.all_models.return_value = [Mock(id=model_id, local_path="private")]
        worker.launch.side_effect = RuntimeError("private")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "queue.json"
            with self.assertRaises(RuntimeError):
                run(None, model_id, path)
            worker.stop.assert_called_once()
            self.assertNotIn("private", path.read_text())
            self.assertEqual(json.loads(path.read_text())["outcome"], "failed")
            with self.assertRaises(ValueError):
                run(None, model_id, path)
            worker.launch.assert_called_once()


class PlacementCostTests(unittest.TestCase):
    def test_dense_automatic_quality_reduces_only_implicit_context(self):
        model = get_model("qwen2.5-coder-7b")
        hw = _mock_hw(6.6, 24)
        pick = recommend_for_hardware(hw, models=[model])
        self.assertEqual((pick.plan["recommended_context"], pick.plan["tier_mode"], pick.plan["kv_quant"]),
                         (8192, "gpu_only", "f16"))
        self.assertIn("16,384", pick.rationale)
        original = plan_automatic(model, hw, runtime_profile="quality", context_limit=16384)
        self.assertEqual(original.recommended_context, 16384)
        self.assertEqual(original.tier_mode, "hybrid_gpu_ram")
        self.assertIn("every token", original.placement_advice)

    def test_no_unbounded_context_cut_or_reserve_override(self):
        model = get_model("qwen2.5-coder-7b")
        plan = plan_automatic(model, _mock_hw(6.6, 24), runtime_profile="quality", reserve_gb=.5)
        self.assertEqual((plan.tier_mode, plan.recommended_context, plan.reserve_gb),
                         ("hybrid_gpu_ram", model.default_context, .5))
        self.assertIn("smaller model", plan.placement_advice)
        cpu = plan_automatic(model, _mock_hw(0, 24), runtime_profile="quality")
        self.assertFalse(cpu.placement_advice)
