"""Offline routing contracts. All weights, measurements and hardware here are fixtures."""
import json
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from vulcaris.engine import BenchEngine
from vulcaris.hardware import GPUDevice, HardwareProfile
from vulcaris.models import get_model
from vulcaris.routing import SUITE_ID, SUITE_VERSION, choose, classify, evidence, planning_hardware
from vulcaris.server import create_server
from vulcaris.storage import BenchConfig


class RoutingTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.hw = HardwareProfile("Windows", "CPU", 12, 64, 48, "Test GPU", 16, "cuda", 300, str(self.root),
                                  "llama-server", [GPUDevice(0, "Test GPU", 16, 15, "cuda")])
        self.small = self.install("qwen2.5-coder-7b")
        self.large = self.install("qwen3-30b-a3b")
        self.vision = self.install("qwen2.5-vl-7b")
        self.models = [self.large, self.small, self.vision]

    def install(self, name):
        spec = get_model(name)
        path = self.root / spec.default_filename
        path.touch()
        projector = None
        if spec.mmproj_filename:
            projector = self.root / spec.mmproj_filename
            projector.touch()
        return replace(spec, local_path=str(path), local_mmproj_path=str(projector) if projector else None)

    def pick(self, hw=None, speeds=None, scores=None, **request):
        return choose(request, self.models, hw or self.hw, speeds or {}, scores or {})

    def test_everyday_and_quality(self):
        self.assertEqual(self.pick(prompt="How many days in May?")["model_id"], self.small.id)
        self.assertEqual(self.pick(mode="quality")["model_id"], self.large.id)

    def test_verified_code_beats_capacity(self):
        scores = {self.small.id: (3, 3, "suite tasks"), self.large.id: (2, 3, "suite tasks")}
        result = self.pick(scores=scores, prompt="Refactor a Python parser and add unit tests")
        self.assertEqual(result["model_id"], self.small.id)
        self.assertIn("3/3", result["reason"])
        self.assertEqual(self.pick(scores=scores, mode="quality", preset="coding")["model_id"], self.small.id)
        self.assertIn("estimated", self.pick(prompt="debug this code")["reason"])

    def test_vision_requires_a_real_projector(self):
        self.assertEqual(self.pick(vision=True, prompt="debug SQL")["model_id"], self.vision.id)
        Path(self.vision.local_mmproj_path).unlink()
        with self.assertRaisesRegex(ValueError, "projector"):
            self.pick(preset="vision")

    def test_speed_uses_measurements_and_fit(self):
        speeds = {self.small.id: 60, self.vision.id: 89, self.large.id: 200}
        result = self.pick(mode="fastest", speeds=speeds)
        self.assertEqual(result["model_id"], self.vision.id)
        self.assertEqual(result["measured_tps"], 89)
        self.assertEqual(result["runtime_profile"], "max_speed")
        self.assertIn("estimate", self.pick(mode="fastest")["reason"])

    def test_manual_does_not_substitute_another_model(self):
        self.assertEqual(self.pick(mode="manual", model_id=self.large.id)["model_id"], self.large.id)
        with self.assertRaises(ValueError):
            self.pick(mode="manual", model_id=self.small.id, vision=True)
        with self.assertRaises(ValueError):
            self.pick(mode="other")

    def test_low_ram_and_missing_weights(self):
        low = replace(self.hw, gpus=[], gpu_backend="cpu", gpu_vram_gb=0, ram_available_gb=11)
        self.assertEqual(self.pick(hw=low, mode="quality")["model_id"], self.small.id)
        self.assertEqual(self.pick(hw=low, mode="fastest")["runtime_profile"], "quality")
        with self.assertRaisesRegex(ValueError, "fits"):
            self.pick(hw=replace(low, ram_available_gb=2))
        Path(self.large.local_path).unlink()
        self.assertNotEqual(self.pick(mode="quality")["model_id"], self.large.id)

    def test_large_document_targets_longer_context(self):
        small = self.pick(prompt="Hello")
        large = self.pick(documents=True, document_tokens=24000)
        self.assertGreater(large["context_length"], small["context_length"])
        self.assertIn("longer", large["reason"])

    def test_pressure_changes_the_plan(self):
        constrained = replace(self.hw, gpus=[replace(self.hw.gpus[0], vram_free_gb=2)])
        self.assertEqual(self.pick()["tier"], "gpu_only")
        self.assertNotEqual(self.pick(hw=constrained)["tier"], "gpu_only")

    def test_reserve_and_context_limits(self):
        result = self.pick(input_tokens=9000, document_tokens=9000, reserve_gb=13)
        self.assertGreaterEqual(result["context_length"], 10024)
        self.assertNotEqual(result["tier"], "gpu_only")
        with self.assertRaises(ValueError):
            self.pick(input_tokens=250000)
        with self.assertRaises(ValueError):
            self.pick(reserve_gb=-1)

    def test_live_usage_credits_only_a_ready_process(self):
        busy = replace(self.hw, gpus=[replace(self.hw.gpus[0], vram_free_gb=2)])
        state = SimpleNamespace(backend_mode="llama-server", lifecycle="ready",
                                active_plan=SimpleNamespace(vram_allocated_gb=6, ram_allocated_gb=2))
        self.assertEqual(planning_hardware(busy, state).gpus[0].vram_free_gb, 8)
        self.assertEqual(planning_hardware(self.hw, state).gpus[0].vram_free_gb, 16)
        self.assertEqual(busy.gpus[0].vram_free_gb, 2)
        state.lifecycle = "error"
        self.assertEqual(planning_hardware(busy, state), busy)

    def test_excludes_stale_foreign_failed_and_demo_evidence(self):
        common = dict(installation="here", model_id=self.small.id, backend_mode="llama-server")
        profile = dict(common, gpu_name=self.hw.gpu_name, gpu_backend="cuda", status="passed",
                       warm_tok_per_sec=40, cold_tok_per_sec=None)
        profiles = [SimpleNamespace(**dict(profile, **change)) for change in (
            {}, {"warm_tok_per_sec": 60}, {"status": "failed"}, {"gpu_name": "other"},
            {"installation": "elsewhere"}, {"backend_mode": "demo"})]
        suite = dict(common, hardware={"gpu_name": self.hw.gpu_name}, kind="coding_eval", mode="suite",
                     suite_id=SUITE_ID, suite_version=SUITE_VERSION, execution_available=True,
                     tasks_passed=2, tasks_total=3)
        reports = [dict(suite, **change) for change in (
            {}, {"installation": "other"}, {"suite_version": "old"}, {"execution_available": False},
            {"backend_mode": "demo"}, {"reserve_met": False}, {"tasks_passed": 7})]
        reports.append(dict(common, model_id=self.large.id, hardware={"gpu": self.hw.gpu_name},
                            task="personal-case", case_kind="coding", passed=True,
                            execution_available=True, checks={"count": True}))
        speeds, scores = evidence(self.hw, profiles, reports, "here")
        self.assertEqual(speeds, {self.small.id: 50})
        self.assertEqual(scores[self.small.id], (2, 3, "suite tasks"))
        self.assertEqual(scores[self.large.id], (1, 1, "personal cases"))

    def test_task_precedence(self):
        self.assertEqual(classify(dict(prompt="Review this function", vision=True)), "vision")
        self.assertEqual(classify(dict(prompt="Compare the proposals", documents=True)), "documents")
        self.assertEqual(classify(dict(prompt="Compare two timelines")), "reasoning")

    def test_http_preview_manual_and_busy_engine_never_launch(self):
        engine = BenchEngine(config=BenchConfig(models_dir=str(self.root)), hardware=self.hw)
        server, _ = create_server(port=0, engine=engine)
        self.addCleanup(server.server_close)
        Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        base = "http://127.0.0.1:" + str(server.server_port)

        def request(**payload):
            req = Request(base + "/api/route", json.dumps(payload).encode(),
                          headers={"Origin": base, "Content-Type": "application/json"})
            with urlopen(req, timeout=5) as response:
                return json.load(response)

        with patch.object(engine, "all_models", return_value=self.models), patch.object(engine, "launch") as launch:
            self.assertEqual(request(prompt="Hello")["model_id"], self.small.id)
            self.assertEqual(request(mode="manual", model_id=self.large.id, start=True)["model_id"], self.large.id)
            engine.api_activity.active = 1
            with self.assertRaises(HTTPError):
                request(start=True)
            launch.assert_not_called()
            engine.api_activity.active = 0
            launch.return_value = {"lifecycle": "loading", "backend_mode": "llama-server"}
            picked = request(start=True, mode="fastest", vision=True, reserve_gb=2)
            self.assertEqual(picked["model_id"], self.vision.id)
            self.assertEqual(launch.call_args.args, (self.vision.id,))
            self.assertEqual(launch.call_args.kwargs["context_length"], picked["context_length"])
            self.assertEqual(launch.call_args.kwargs["reserve_gb"], 2)
