"""Interpret measured evidence without implying causation or inventing telemetry."""
import unittest
from unittest.mock import patch

from vulcaris.hardware import _detect_ram_gb
from vulcaris.benchmark_advice import explain_run
from tests.test_benchlm import _mock_hw


class PerformanceTests(unittest.TestCase):
    def setUp(self):
        self.hw = _mock_hw(4, 4)
        self.report = dict(planned_backend="cuda", placement="gpu_only", threads=4,
                           gpu_layers=24, first_token_ms=150, decode_tok_s=10,
                           checks={"Arithmetic": True, "Fact lookup": True},
                           first_three_tok_s=10, last_three_tok_s=10,
                           peak_system_ram_gib=5, peak_system_vram_gib=2)

    def test_pressure_and_shared_memory(self):
        self.report.update(peak_system_ram_gib=7.2, peak_system_vram_gib=3.8)
        notes = explain_run(self.report, self.hw)
        self.assertEqual([item["route"] for item in notes], ["models", "tune"])
        self.hw.gpus[0].shared_memory = True
        self.hw.gpus[0].backend = "vulkan"
        self.report.update(planned_backend="vulkan", placement="hybrid_gpu_ram")
        notes = explain_run(self.report, self.hw)
        self.assertIn("share", notes[0]["evidence"])
        self.assertNotIn("nearly full", str(notes))
        self.assertNotIn("entirely on the GPU", str(notes))

    def test_unknown_memory_and_aggregate_gpu_usage(self):
        self.report.update(peak_system_ram_gib=None, peak_system_vram_gib=None)
        self.assertIn("No clear", explain_run(self.report, self.hw)[0]["title"])
        self.hw.gpus *= 2
        self.report.update(peak_system_vram_gib=4)
        self.assertIn("No clear", explain_run(self.report, self.hw)[0]["title"])

    def test_cpu_engine_and_cpu_only(self):
        self.report.update(planned_backend="cpu", placement="cpu_ram", gpu_layers=0)
        self.assertEqual(explain_run(self.report, self.hw)[0]["route"], "setup")
        self.assertEqual(explain_run(self.report, _mock_hw(0, 4))[0]["route"], "tune")

    def test_speed_and_correctness_regressions(self):
        before = self.report.copy()
        self.report.update(preset="Balanced", checks={"Arithmetic": False}, first_token_ms=1100,
                           last_three_tok_s=8, decode_tok_s=4)
        notes = explain_run(self.report, self.hw, before)
        self.assertIn("previously passing", notes[0]["title"])
        self.assertIn("cannot establish", str(notes))
        self.assertIn("baseline", str(notes))
        self.assertIn("25 seconds", str(notes))
        self.assertIn("first token", str(notes))

    def test_hybrid_and_minor_variation(self):
        self.report.update(placement="hybrid_gpu_ram", last_three_tok_s=9.9)
        notes = explain_run(self.report, self.hw, dict(decode_tok_s=10.1))
        self.assertEqual(len(notes), 1)
        self.assertIn("split", notes[0]["title"])

    def test_planning_estimates_never_become_samples(self):
        with patch("vulcaris.hardware.platform.system", return_value="Darwin"), patch(
                "vulcaris.hardware._run_quiet", return_value=str(8 * 1024**3)):
            self.assertEqual(_detect_ram_gb(), (8, 5.6))
            self.assertEqual(_detect_ram_gb(measured_only=True), (0, 0))
