import json
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from vulcaris import acceleration as A

DEVICES = """load_backend: loaded RPC backend
Available devices:
  CUDA0: NVIDIA GeForce RTX 5070 Ti (16302 MiB, 15037 MiB free)
  Vulkan1: AMD Radeon(TM) Graphics (32570 MiB, 30941 MiB free)
"""
# Recorded from llama-server build 13171 at log level 4.
LOG = """0.00.737.624 I load_tensors: offloading output layer to GPU
0.00.737.629 I load_tensors: offloading 27 repeating layers to GPU
0.00.737.629 I load_tensors: offloaded 29/29 layers to GPU
0.00.737.634 I load_tensors:      Vulkan1 model buffer size =  4168.09 MiB
0.00.737.635 I load_tensors:  Vulkan_Host model buffer size =   292.36 MiB
0.01.895.806 I llama_kv_cache:    Vulkan1 KV buffer size =   112.00 MiB
0.01.920.293 I sched_reserve:    Vulkan1 compute buffer size =   141.01 MiB
0.01.920.298 I sched_reserve: Vulkan_Host compute buffer size =    30.02 MiB""".splitlines()


def _row(**kw):
    base = {"device": "CUDA0", "answer_ok": True, "generation_tok_s": 150.0, "layers_offloaded": 29,
            "layers_total": 29, "model": "m.gguf"}
    return {**base, **kw}


class ParsingTests(unittest.TestCase):
    def test_devices(self):
        devices = A.parse_devices(DEVICES)
        self.assertEqual([d["id"] for d in devices], ["CUDA0", "Vulkan1"])
        self.assertEqual(devices[1], {"id": "Vulkan1", "name": "AMD Radeon(TM) Graphics", "total_mib": 32570,
                                      "free_mib": 30941, "backend": "vulkan"})

    def test_engine_log(self):
        parsed = A.parse_engine_log(LOG)
        self.assertEqual((parsed["layers_offloaded"], parsed["layers_total"]), (29, 29))
        self.assertEqual(parsed["buffers_mib"]["Vulkan1"], {"model": 4168.09, "kv": 112.0, "compute": 141.01})
        self.assertEqual(parsed["buffers_mib"]["Vulkan (host)"], {"model": 292.36, "compute": 30.02})
        self.assertEqual(A.parse_engine_log(["nothing"]), {"layers_offloaded": None, "layers_total": None,
                                                           "buffers_mib": {}})


class ClassifyTests(unittest.TestCase):
    def test_statuses(self):
        self.assertEqual(A.classify(_row())[0], "verified")
        self.assertEqual(A.classify(_row(layers_offloaded=20))[0], "partial")
        self.assertEqual(A.classify(_row(answer_ok=False, answer="41"))[0], "failed")
        self.assertEqual(A.classify(_row(error="The engine exited while loading."))[0], "failed")
        self.assertEqual(A.classify(_row(generation_tok_s=None))[0], "failed")
        # Without placement evidence a GPU is not verified, even with a correct answer.
        self.assertEqual(A.classify(_row(layers_offloaded=None, layers_total=None))[0], "failed")
        self.assertEqual(A.classify(_row(device="CPU", layers_offloaded=0))[0], "verified")

    def test_advice_compares_with_cpu(self):
        rows = A.advise([
            _row(status="verified"), _row(device="Vulkan1", status="verified", generation_tok_s=3.7),
            _row(device="CPU", status="verified", generation_tok_s=11.4), _row(device="Vulkan0", status="failed")])
        self.assertIn("13.2x", rows[0]["advice"])
        self.assertIn("Slower than the CPU", rows[1]["advice"])
        self.assertNotIn("advice", rows[2])
        self.assertNotIn("advice", rows[3])
        self.assertEqual(A.advise([_row(status="verified", model="other.gguf"),
                                   _row(device="CPU", status="verified")])[0].get("advice"), None)


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.home = patch.dict("os.environ", {"VULCARIS_HOME": self.temp.name})
        self.home.start()

    def tearDown(self):
        self.home.stop()
        self.temp.cleanup()

    def test_results_merge_by_engine_device_and_driver(self):
        first = _row(status="verified", engine_build="b1", device_name="GPU", driver="1")
        A.save_results([first])
        A.save_results([{**first, "generation_tok_s": 99.0}, {**first, "driver": "2", "status": "failed"}])
        rows = A.load_results()
        self.assertEqual(len(rows), 2)
        self.assertEqual(next(r for r in rows if r["driver"] == "1")["generation_tok_s"], 99.0)
        A.results_path().write_text("not json", encoding="utf-8")
        self.assertEqual(A.load_results(), [])

    def test_summary_lists_unchecked_devices_once(self):
        A.save_results([_row(status="verified", device_name="GPU A")])
        result = A.summary(["GPU A", "GPU B", "GPU B"])
        self.assertEqual(result["not_checked"], ["GPU B"])

    def test_find_engines_and_default_model(self):
        main = Path(self.temp.name) / "bin" / "llama-server.exe"
        extra = A.engines_dir() / "vulkan-b13171" / "llama-server.exe"
        for path in (main, extra):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"MZ")
        engines = A.find_engines(str(main))
        self.assertEqual([e["label"] for e in engines], ["main", "vulkan-b13171"])
        self.assertEqual(len(A.find_engines(str(extra))), 1)
        models = Path(self.temp.name) / "models"
        models.mkdir()
        (models / "big.gguf").write_bytes(b"x" * 20)
        (models / "small.gguf").write_bytes(b"x" * 5)
        (models / "mmproj-tiny.gguf").write_bytes(b"x")
        self.assertEqual(A.default_model(str(models)).name, "small.gguf")
        self.assertEqual(A.default_model(str(models), "BIG.gguf").name, "big.gguf")
        self.assertIsNone(A.default_model(str(models / "missing")))

    def test_check_job_runs_once_and_reports(self):
        started = threading.Event()
        release = threading.Event()

        def fake(main, gguf, progress, cancel):
            progress("Checking GPU")
            started.set()
            release.wait(5)

        job = A.CheckJob()
        with patch.object(A, "check_all", side_effect=fake):
            self.assertTrue(job.start(None, Path("m.gguf")))
            self.assertTrue(started.wait(5))
            self.assertFalse(job.start(None, Path("m.gguf")))
            self.assertEqual(job.state["message"], "Checking GPU")
            release.set()
            deadline = time.monotonic() + 5
            while job.state["running"] and time.monotonic() < deadline:
                time.sleep(0.01)
        self.assertEqual((job.state["running"], job.state["message"], job.state["error"]), (False, "Finished", None))

    def test_extra_engine_is_pinned(self):
        from vulcaris.setup_engine import EXTRA_ENGINES, install_extra_engine

        with patch("vulcaris.setup_engine.platform.system", return_value="Windows"), \
             patch("vulcaris.setup_engine.platform.machine", return_value="AMD64"):
            preview = install_extra_engine("vulkan", dry_run=True)
            with self.assertRaises(RuntimeError):
                install_extra_engine("cuda", dry_run=True)
        self.assertEqual(preview["asset"]["sha256"], EXTRA_ENGINES["vulkan"][2])
        self.assertTrue(preview["asset"]["download_url"].startswith(
            "https://github.com/ggml-org/llama.cpp/releases/download/b13171/"))
        self.assertTrue(preview["dest_dir"].endswith("vulkan-b13171"))


class LaunchTests(unittest.TestCase):
    def test_engine_runs_from_its_own_folder(self):
        from tests.test_placement import FakeProc, _hw
        from vulcaris.engine import BenchEngine
        from vulcaris.storage import BenchConfig

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            binary = root / "engine" / "llama-server.exe"
            binary.parent.mkdir()
            binary.write_bytes(b"MZ")
            gguf = root / "qwen2.5-coder-7b-instruct-q4_k_m.gguf"
            gguf.write_bytes(b"GGUF")
            engine = BenchEngine(hardware=_hw(binary=str(binary)), config=BenchConfig(models_dir=temp))
            calls = []
            with patch("vulcaris.engine.subprocess.Popen", side_effect=lambda cmd, **kw: calls.append(kw) or FakeProc(cmd)), \
                 patch.object(engine, "refresh_hardware", return_value=engine.hardware), \
                 patch.object(BenchEngine, "_poll_readiness", lambda *a, **k: None):
                engine.launch("qwen2.5-coder-7b", gguf_path=str(gguf), context_length=4096)
            self.assertEqual(Path(calls[0]["cwd"]), binary.parent)


class AccelerationApiTests(unittest.TestCase):
    def test_routes_are_local_only(self):
        import urllib.error
        import urllib.request

        from vulcaris.engine import BenchEngine
        from vulcaris.server import create_server
        from vulcaris.storage import BenchConfig
        from tests.test_benchlm import _mock_hw

        with tempfile.TemporaryDirectory() as temp:
            engine = BenchEngine(hardware=_mock_hw(8, 16), config=BenchConfig(models_dir=temp))
            server, _ = create_server(port=0, engine=engine, spaces_root=Path(temp) / "spaces")
            threading.Thread(target=server.serve_forever, daemon=True).start()
            root = f"http://127.0.0.1:{server.server_port}"
            try:
                def call(path, body=None, origin=None):
                    request = urllib.request.Request(root + path, None if body is None else json.dumps(body).encode(),
                                                     {"Content-Type": "application/json",
                                                      **({"Origin": origin} if origin else {})})
                    try:
                        with urllib.request.urlopen(request, timeout=10) as response:
                            return response.status, json.load(response)
                    except urllib.error.HTTPError as exc:
                        return exc.code, json.load(exc)

                with patch.object(A, "driver_versions", return_value={}):
                    status, data = call("/api/acceleration")
                self.assertEqual(status, 200)
                self.assertEqual(data["job"]["running"], False)
                self.assertEqual(call("/api/acceleration", origin="http://example.com")[0], 403)
                self.assertEqual(call("/api/acceleration/check", {}, origin="http://example.com")[0], 403)
                # No model installed in this profile.
                self.assertEqual(call("/api/acceleration/check", {})[0], 400)
                self.assertEqual(call("/api/acceleration/install", {"backend": "cuda", "dry_run": True})[0], 502)
            finally:
                server.shutdown()
                server.server_close()


if __name__ == "__main__":
    unittest.main()
