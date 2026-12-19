from dataclasses import replace
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch

from vulcaris.engine import BenchEngine
from vulcaris.models import get_model
from vulcaris.placement import placement_eligible
from vulcaris.planner import _expert_window, plan_execution
from vulcaris.storage import BenchConfig
from tests.test_benchlm import _mock_hw


class AdaptiveExpertTests(unittest.TestCase):
    def setUp(self):
        self.hw = _mock_hw(16, 48)
        self.model = replace(get_model("qwen3-30b-a3b"), layers=16, size_gb=18,
                             routed_expert_bytes=(2**30,) * 16, input_embedding_bytes=2**27,
                             head_count=16, head_count_kv=4, embedding_length=2048)

    def plan(self, **kw):
        return plan_execution(self.model, self.hw, 16384, "f16", **kw)

    def test_windows_count_only_expert_layers(self):
        self.assertEqual(_expert_window([0, 0, 5, 2, 2, 1], 5), (3, 6, 5, 3))
        self.assertEqual(_expert_window([3, 3], 2), (0, 0, 0, 0))

    def test_compact_only_when_another_block_fits(self):
        for i in range(10, 40):
            reserve = i/10
            plan = self.plan(reserve_gb=reserve)
            fixed = self.plan(reserve_gb=reserve, adaptive_batch=False)
            self.assertEqual(plan.recommended_context, 16384)
            self.assertEqual(plan.kv_quant, "f16")
            self.assertEqual(plan.reserve_gb, reserve)
            self.assertLessEqual(plan.vram_allocated_gb, 14.7-reserve+0.005)
            self.assertEqual(plan.batch_size, 2048)
            if plan.ubatch_size == 1024:
                self.assertLess(plan.ram_allocated_gb, fixed.ram_allocated_gb)
                self.assertEqual(plan.llama_server_args[plan.llama_server_args.index("-ub")+1], "1024")
                self.assertEqual(fixed.ubatch_size, 2048)
                break
        else:
            self.fail("No compact placement")
        self.assertEqual(self.plan().ubatch_size, 2048)
        self.assertEqual(self.plan(gpu_layers_override=0).gpu_layers, 0)
        self.assertEqual(self.plan(gpu_layers_override=4).gpu_layers, 4)

    def test_timing_cannot_replace_a_memory_budget(self):
        ordinary = self.plan()
        self.assertTrue(placement_eligible(ordinary, "cuda")[0])
        self.assertFalse(placement_eligible(self.plan(reserve_gb=2), "cuda")[0])
        self.assertFalse(placement_eligible(replace(ordinary, ubatch_size=1024), "cuda")[0])

    def test_incremental_retry_then_cpu_experts(self):
        first = self.plan(reserve_gb=1)
        with tempfile.TemporaryDirectory() as td:
            engine = BenchEngine(hardware=self.hw, config=BenchConfig(models_dir=td))
            proc = Mock()
            proc.poll.return_value = 1
            engine.state.process = proc
            engine.state.active_model = self.model
            engine.state.active_plan = first
            ctx = dict(model_id=self.model.id, gguf_path=None, mmproj_path=None,
                       context_length=16384, kv_quant="f16", reserve_gb=1, automatic=False,
                       runtime_profile="quality", oom=threading.Event())
            ctx["oom"].set()
            with patch.object(engine, "launch") as launch:
                engine._poll_readiness(proc, "", ctx)
                retry = launch.call_args.kwargs
                self.assertFalse(retry["_force_full_moe_cpu"])
                self.assertEqual(retry["reserve_gb"], 1)
                self.assertEqual(retry["context_length"], 16384)
                self.assertEqual(retry["kv_quant"], "f16")
                second = self.plan(reserve_gb=1, moe_limit_gb=retry["_moe_limit_gb"])
                self.assertLessEqual(second.vram_allocated_gb, first.vram_allocated_gb-0.99)
                self.assertGreater(second.ram_allocated_gb, first.ram_allocated_gb)
                engine.state.active_plan = second
                engine._poll_readiness(proc, "", dict(ctx, oom_retries=1))
                self.assertTrue(launch.call_args.kwargs["_force_full_moe_cpu"])
                self.assertEqual(launch.call_count, 2)
