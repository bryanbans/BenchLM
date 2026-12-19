from dataclasses import replace
import tempfile
import unittest
from pathlib import Path

from vulcaris import active_settings
from vulcaris.engine import BenchEngine
from vulcaris.models import get_model
from vulcaris.planner import plan_execution
from vulcaris.storage import BenchConfig
from tests.test_benchlm import _mock_hw


class PinnedExpertTests(unittest.TestCase):
    def setUp(self):
        self.model = replace(get_model("qwen3-30b-a3b"), layers=16, size_gb=18,
                             routed_expert_bytes=(2**30,) * 16, input_embedding_bytes=2**27,
                             head_count=16, head_count_kv=4, embedding_length=2048)

    def plan(self, vram=16, ram=48, **kw):
        return plan_execution(self.model, _mock_hw(vram, ram), 16384, "f16", **kw)

    def test_hybrid_moe_with_spare_ram_loads_experts_into_ram(self):
        plan = self.plan()
        self.assertTrue(plan.moe_offload_pattern)
        self.assertTrue(plan.pinned_experts)
        self.assertFalse(plan.use_mmap)
        args = plan.llama_server_args
        self.assertEqual(args[args.index("--load-mode") + 1], "none")
        self.assertIn("pinned memory", plan.notes)

    def test_little_spare_ram_keeps_memory_mapping(self):
        # About 4 GiB of experts stay in RAM. 6 GiB available would leave under 4 GiB after pinning.
        plan = self.plan(ram=6)
        self.assertTrue(plan.moe_offload_pattern)
        self.assertGreater(plan.ram_allocated_gb, 0)
        self.assertFalse(plan.pinned_experts)
        self.assertNotIn("--load-mode", plan.llama_server_args)

    def test_only_cuda_hybrid_moe_plans(self):
        dense = replace(get_model("qwen2.5-coder-7b"))
        self.assertNotIn("--load-mode", plan_execution(dense, _mock_hw(4, 48), 8192).llama_server_args)
        self.assertNotIn("--load-mode", self.plan(vram=0).llama_server_args)
        big_gpu = self.plan(vram=48)
        self.assertFalse(big_gpu.moe_offload_pattern)
        self.assertNotIn("--load-mode", big_gpu.llama_server_args)
        vulkan = _mock_hw(16, 48)
        vulkan = replace(vulkan, gpu_backend="vulkan", gpus=[replace(vulkan.gpus[0], backend="vulkan")])
        self.assertNotIn("--load-mode", plan_execution(self.model, vulkan, 16384, "f16").llama_server_args)

    def test_settings_list_names_the_loading_mode(self):
        pinned = {s["name"]: s for s in active_settings.describe(self.plan().llama_server_args)}
        self.assertEqual(pinned["Model loading"]["value"], "Copied into RAM")
        self.assertEqual(pinned["Model loading"]["effect"], active_settings.FULL)
        self.assertNotIn("\u00c2", pinned["Placement"]["value"])
        mapped = {s["name"]: s for s in active_settings.describe(self.plan(ram=6).llama_server_args)}
        self.assertEqual(mapped["Model loading"]["value"], "Read from the file as needed")
        self.assertTrue(active_settings.summary(self.plan().llama_server_args)["full_quality"])

    def test_engine_drops_pinned_loading_after_a_failed_start(self):
        plan = self.plan()
        with tempfile.TemporaryDirectory() as td:
            engine = BenchEngine(hardware=_mock_hw(16, 48), config=BenchConfig(models_dir=td))
            gguf = Path(td) / "m.gguf"
            self.assertIn("--load-mode", engine._launch_command("llama-server.exe", plan, gguf, None))
            engine._mapped_only_files().add(str(gguf))
            command = engine._launch_command("llama-server.exe", plan, gguf, None)
            self.assertNotIn("--load-mode", command)
            self.assertIn("-ot", command)


if __name__ == "__main__":
    unittest.main()
