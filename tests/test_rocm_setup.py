"""Experimental Windows HIP setup and single-device memory accounting."""
import tempfile
import unittest
import zipfile
from argparse import Namespace
from pathlib import Path
from unittest.mock import patch

from vulcaris.cli import _cmd_setup
from vulcaris.hardware import _parse_rocm_device, engine_hardware
from vulcaris.models import get_model
from vulcaris.planner import plan_execution
from vulcaris.setup_engine import bootstrap_llama_server, select_release_asset, WINDOWS_ROCM_ASSET
from vulcaris.storage import BenchConfig
from tests.test_benchlm import _mock_hw


class RocmSetupTests(unittest.TestCase):
    def test_cli_setup_respects_saved_offline_lock(self):
        with (patch("vulcaris.cli.load_config", return_value=BenchConfig(models_dir="unused", airlock_locked=True)),
              patch("vulcaris.cli.bootstrap_llama_server") as install):
            self.assertEqual(_cmd_setup(Namespace(backend="rocm", dry_run=False)), 1)
        install.assert_not_called()

    def test_pinned_preview_and_explicit_backend_selection(self):
        with (patch("vulcaris.setup_engine.platform.system", return_value="Windows"),
              patch("vulcaris.setup_engine.platform.machine", return_value="AMD64"),
              patch("vulcaris.setup_engine.fetch_latest_release") as latest,
              patch("vulcaris.setup_engine._download_asset") as download):
            preview = bootstrap_llama_server(_mock_hw(8, 12), "rocm", dry_run=True)
        self.assertEqual(preview["asset"]["backend"], "rocm")
        self.assertEqual(preview["archives"], [WINDOWS_ROCM_ASSET])
        self.assertEqual(preview["download_mib"], 301.6)
        latest.assert_not_called()
        download.assert_not_called()
        release = {"assets": [{"name": "llama-b1-bin-win-vulkan-x64.zip",
                                "browser_download_url": "https://example.invalid/vulkan.zip"}]}
        with self.assertRaisesRegex(RuntimeError, "No matching"):
            select_release_asset(release, "Windows", "AMD64", "rocm")

    def test_missing_device_keeps_existing_engine(self):
        with tempfile.TemporaryDirectory() as temp:
            install = Path(temp) / "bin"
            install.mkdir()
            previous = install / "llama-server.exe"
            previous.write_bytes(b"working engine")

            def download(asset, path, on_progress):
                self.assertTrue(callable(on_progress))
                self.assertTrue(asset["digest"].startswith("sha256:"))
                with zipfile.ZipFile(path, "w") as archive:
                    archive.writestr("llama-server.exe", b"candidate")

            with (patch("vulcaris.setup_engine.platform.system", return_value="Windows"),
                  patch("vulcaris.setup_engine.platform.machine", return_value="AMD64"),
                  patch("vulcaris.setup_engine._download_asset", side_effect=download),
                  patch("vulcaris.setup_engine._verify_engine", return_value="version: 13171"),
                  patch("vulcaris.setup_engine.probe_rocm_device", return_value=None)):
                with self.assertRaisesRegex(RuntimeError, "exactly one usable ROCm GPU"):
                    bootstrap_llama_server(_mock_hw(8, 12), "rocm", target_bin_dir=install)
            self.assertEqual(previous.read_bytes(), b"working engine")
            self.assertFalse(install.with_name("bin-previous").exists())

    def test_device_probe_rejects_empty_zero_and_multiple_devices(self):
        line = "  ROCm0: AMD Radeon RX 7900 XT (20464 MiB, 20315 MiB free)"
        device = _parse_rocm_device("Available devices:\n" + line)
        self.assertEqual((device.backend, device.shared_memory, device.vram_free_gb), ("rocm", False, 19.84))
        for output in ["Available devices:", line.replace("20315", "0"), line + "\n" + line.replace("ROCm0", "ROCm1")]:
            self.assertIsNone(_parse_rocm_device(output))

    def test_shared_memory_plans_use_one_pool_and_runtime_device(self):
        device = _parse_rocm_device("ROCm0: AMD Radeon 8060S Graphics (98304 MiB, 81920 MiB free)")
        self.assertTrue(device.shared_memory)
        with tempfile.TemporaryDirectory() as temp:
            hw = _mock_hw(8, 12)
            hw.llama_server_path = str(Path(temp) / "llama-server.exe")
            Path(temp, "benchlm-engine.json").write_text('{"backend":"rocm"}')
            with patch("vulcaris.hardware.probe_rocm_device", return_value=device):
                effective = engine_hardware(hw)
            self.assertEqual(effective.gpu_backend, "rocm")
            plan = plan_execution(get_model("qwen2.5-coder-7b"), effective, context_length=4096, kv_quant="f16")
            self.assertLessEqual(plan.vram_allocated_gb + plan.ram_allocated_gb, 10.5)
            self.assertIn("ROCm0", plan.llama_server_args)
            self.assertEqual(hw.gpu_backend, "cuda")
            with patch("vulcaris.hardware.probe_rocm_device", return_value=None):
                self.assertEqual(engine_hardware(hw).gpu_backend, "cpu")
