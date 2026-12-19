"""Setup preflight and completion checks against a disposable local server."""
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import patch

from vulcaris.engine import BenchEngine
from vulcaris.hardware import engine_hardware
from vulcaris.models import get_model
from vulcaris.server import create_server
from vulcaris.setup_engine import bootstrap_llama_server
from vulcaris.storage import BenchConfig
from tests.test_benchlm import _mock_hw


class WizardTests(unittest.TestCase):
    def test_engine_estimate_includes_only_matching_cuda_runtime(self):
        names = ["llama-b9999-bin-win-cuda-12.4-x64.zip", "cudart-llama-bin-win-cuda-12.4-x64.zip",
                 "cudart-llama-bin-win-cuda-13.0-x64.zip"]
        assets = [{"name": name, "browser_download_url": "https://example.invalid/" + name,
                   "size": size * 2**20} for name, size in zip(names, [10, 15, 20])]
        with (patch("vulcaris.setup_engine.platform.system", return_value="Windows"),
              patch("vulcaris.setup_engine.platform.machine", return_value="AMD64"),
              patch("vulcaris.setup_engine.fetch_latest_release", return_value={"assets": assets}),
              patch("vulcaris.setup_engine._download_asset") as download):
            preview = bootstrap_llama_server(_mock_hw(8, 12), dry_run=True)
        self.assertEqual(preview["download_mib"], 25)
        self.assertEqual(preview["archives"], names[:2])
        download.assert_not_called()

    def test_runtime_does_not_hide_physical_gpu(self):
        with tempfile.TemporaryDirectory() as td:
            hw = _mock_hw(8, 12)
            hw.llama_server_path = str(Path(td) / "llama-server")
            receipt = Path(td) / "benchlm-engine.json"
            receipt.write_text('{"backend":"cpu"}')
            cpu = engine_hardware(hw)
            self.assertEqual((cpu.gpu_backend, cpu.gpu_vram_gb, cpu.gpus), ("cpu", 0, []))
            self.assertEqual(hw.gpu_backend, "cuda")
            receipt.write_text('{"backend":"cuda"}')
            self.assertIs(engine_hardware(hw), hw)

    def test_count_is_local_and_requires_the_loaded_model(self):
        with tempfile.TemporaryDirectory() as td:
            engine = BenchEngine(hardware=_mock_hw(4, 10), config=BenchConfig(models_dir=td))
            target = "qwen2.5-coder-7b"
            engine.state.active_model = get_model(target)
            engine.state.lifecycle = "ready"
            engine.state.backend_mode = "llama-server"
            server, _ = create_server(port=0, engine=engine, spaces_root=Path(td) / "spaces")
            root = "http://127.0.0.1:" + str(server.server_port)
            threading.Thread(target=server.serve_forever, daemon=True).start()

            def count(model, origin):
                req = urllib.request.Request(root + "/api/plan/count", data=json.dumps({
                    "model_id": model, "messages": [{"role": "user", "content": "private"}]
                }).encode(), headers={"Content-Type": "application/json", "Origin": origin})
                with urllib.request.urlopen(req) as result:
                    return json.load(result)

            try:
                with patch("vulcaris.long_context._runtime_json") as runtime:
                    for model, origin, status in [(target, "https://example.com", 403), ("other", root, 409)]:
                        with self.assertRaises(urllib.error.HTTPError) as bad:
                            count(model, origin)
                        self.assertEqual(bad.exception.code, status)
                    runtime.assert_not_called()
                    runtime.side_effect = [{"prompt": "rendered"}, {"tokens": [1, 2, 3]}]
                    self.assertEqual(count(target, root), {"tokens": 3})
                    self.assertEqual(runtime.call_args.args[2]["content"], "rendered")
            finally:
                server.shutdown()
                server.server_close()

    def test_model_choice_and_finish_require_real_ready_model(self):
        with tempfile.TemporaryDirectory() as td, patch("vulcaris.server.save_config") as save:
            cfg = BenchConfig(models_dir=td, default_model="original")
            engine = BenchEngine(hardware=_mock_hw(4, 10), config=cfg)
            server, _ = create_server(port=0, engine=engine, spaces_root=Path(td) / "spaces")
            root = "http://127.0.0.1:" + str(server.server_port)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                target = "qwen2.5-coder-1.5b"
                url = root + "/api/plan?model_id=" + target + "&input_tokens=1500&gpu=0"
                with self.assertRaises(urllib.error.HTTPError) as bad:
                    urllib.request.urlopen(url)
                self.assertEqual(bad.exception.code, 400)
                with patch.object(engine, "refresh_hardware"), urllib.request.urlopen(url + "&output_tokens=600") as response:
                    preview = json.load(response)
                self.assertGreaterEqual(preview["recommended_context"], 2100)
                self.assertEqual(preview["gpu_layers"], 0)
                with patch.object(engine, "refresh_hardware"), urllib.request.urlopen(
                        url + "&output_tokens=600&min_context=8192") as response:
                    self.assertGreaterEqual(json.load(response)["recommended_context"], 8192)
                with self.assertRaises(urllib.error.HTTPError) as too_large:
                    urllib.request.urlopen(url + "&output_tokens=600&min_context=99999999")
                self.assertEqual(too_large.exception.code, 400)
                self.assertEqual(cfg.default_model, "original")
                save.assert_not_called()
                with urllib.request.urlopen(root + "/api/recommend?workload=coding&model_id=" + target) as r:
                    preview = json.load(r)
                self.assertEqual(preview["model"]["id"], target)
                self.assertEqual(preview["download_gb"], 1.04)
                with urllib.request.urlopen(root + "/setup.js") as r:
                    self.assertIn(b"require_ready", r.read())
                req = urllib.request.Request(root + "/api/settings/finish-setup",
                    data=json.dumps({"model_id": target, "require_ready": True}).encode(),
                    headers={"Content-Type": "application/json"})
                engine.state.active_model = get_model(target)
                for mode, status in [("demo", "ready"), ("llama-server", "loading")]:
                    engine.state.backend_mode = mode
                    engine.state.lifecycle = status
                    with self.assertRaises(urllib.error.HTTPError) as err:
                        urllib.request.urlopen(req)
                    self.assertEqual(err.exception.code, 409)
                    err.exception.close()
                save.assert_not_called()
                self.assertEqual(engine.config.default_model, "original")
                engine.state.lifecycle = "ready"
                with urllib.request.urlopen(req) as r:
                    self.assertEqual(r.status, 200)
                self.assertEqual(engine.config.default_model, target)
                self.assertTrue(engine.config.setup_complete)
            finally:
                server.shutdown()
                server.server_close()
