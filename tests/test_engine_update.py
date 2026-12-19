import json
import os
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from vulcaris import engine_update as eu


def make_engine(folder: Path, build: int, backend="cuda"):
    folder.mkdir(parents=True)
    (folder / eu.SERVER).write_text(f"engine {build}")
    (folder / "benchlm-engine.json").write_text(json.dumps(
        {"backend": backend, "version": f"version: 1.1.1-dev (build {build}, commit abc)"}))


def result(decode, first=100, load=3.0, checks=2):
    return dict(decode_tok_s=decode, first_token_ms=first, load_s=load, chat_checks_passed=checks, chat_checks_total=2)


def release(tag, digest=True):
    def asset(name):
        a = {"name": name, "size": 2**20, "browser_download_url": "https://example.invalid/" + name}
        if digest:
            a["digest"] = "sha256:" + "a" * 64
        return a
    return {"tag_name": tag, "draft": False, "prerelease": True, "assets": [
        asset(f"llama-{tag}-bin-win-cuda-12.4-x64.zip"), asset("cudart-llama-bin-win-cuda-12.4-x64.zip"),
        asset(f"llama-{tag}-bin-win-cpu-x64.zip")]}


class EngineUpdateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        patcher = mock.patch.dict(os.environ, {"VULCARIS_HOME": str(self.home)})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self.tmp.cleanup)
        make_engine(self.home / "bin", 13171)

    def stage_candidate(self, build=13468):
        folder = self.home / "engines" / f"b{build}-cuda"
        make_engine(folder, build)
        return folder

    def fake_bench(self, speeds):
        """A benchmark stand-in that returns results in call order and records which engine ran."""
        calls = []

        def bench(config, model_id, context, cache, progress, *, worker, cancel=None):
            calls.append(Path(worker.hardware.llama_server_path).parent.name)
            return result(**speeds[len(calls) - 1])
        return bench, calls

    def measure(self, speeds):
        bench, calls = self.fake_bench(speeds)
        hw = mock.Mock(llama_server_path=None)
        with mock.patch("vulcaris.hardware.detect_hardware", return_value=hw), \
                mock.patch("vulcaris.engine.BenchEngine") as engine, \
                mock.patch("vulcaris.engine_update.replace", side_effect=lambda h, **kw: mock.Mock(**kw)):
            engine.side_effect = lambda hardware, config: mock.Mock(hardware=hardware)
            comparison = eu.measure(mock.Mock(models_dir="m"), "qwen2.5-coder-7b", self.stage_candidate(), bench=bench)
        return comparison, calls

    def test_receipt_reads_build_and_tolerates_old_folders(self):
        self.assertEqual(eu.receipt(self.home / "bin")["build"], "b13171")
        old = self.home / "bin-previous"
        old.mkdir()
        (old / eu.SERVER).write_text("x")
        self.assertEqual(eu.receipt(old)["backend"], None)
        self.assertIsNone(eu.receipt(self.home / "missing"))

    def test_same_speed_measures_each_engine_once(self):
        comparison, calls = self.measure([dict(decode=150), dict(decode=152)])
        self.assertEqual(calls, ["bin", "b13468-cuda"])
        self.assertEqual(comparison["verdict"], "same")
        self.assertIn("engine b13171", comparison["summary"])

    def test_slower_candidate_is_measured_again_and_best_results_decide(self):
        # One slow first run is not enough to reject the new build.
        comparison, calls = self.measure([dict(decode=150), dict(decode=120), dict(decode=151), dict(decode=149)])
        self.assertEqual(calls, ["bin", "b13468-cuda", "b13468-cuda", "bin"])
        self.assertEqual(comparison["verdict"], "same")
        self.assertEqual(len(comparison["runs"]["candidate"]), 2)

    def test_consistently_slower_candidate_is_rejected(self):
        comparison, _ = self.measure([dict(decode=150), dict(decode=120), dict(decode=121), dict(decode=149)])
        self.assertEqual(comparison["verdict"], "slower")
        with self.assertRaisesRegex(ValueError, "slower"):
            eu.install(self.stage_candidate(13469), comparison)
        self.assertEqual(eu.receipt(self.home / "bin")["build"], "b13171")

    def test_fewer_chat_checks_rejects(self):
        comparison, _ = self.measure([dict(decode=150), dict(decode=160, checks=1), dict(decode=161, checks=1),
                                      dict(decode=150)])
        self.assertEqual(comparison["verdict"], "slower")

    def test_install_requires_a_comparison_unless_unchecked(self):
        candidate = self.stage_candidate()
        with self.assertRaises(ValueError):
            eu.install(candidate, None)
        entry = eu.install(candidate, None, unchecked=True)
        self.assertEqual((entry["from"], entry["to"], entry["checked"]), ("b13171", "b13468", False))

    def test_install_then_rollback_swaps_and_records(self):
        eu.install(self.stage_candidate(), {"verdict": "same", "summary": "About the same."})
        self.assertEqual(eu.receipt(self.home / "bin")["build"], "b13468")
        self.assertEqual(eu.receipt(self.home / "bin-previous")["build"], "b13171")
        self.assertFalse((self.home / "engines" / "b13468-cuda").exists())
        eu.rollback()
        self.assertEqual(eu.receipt(self.home / "bin")["build"], "b13171")
        self.assertEqual(eu.receipt(self.home / "bin-previous")["build"], "b13468")
        self.assertEqual([e["action"] for e in eu.history()], ["rollback", "update"])

    def test_rollback_without_previous_engine_is_refused(self):
        with self.assertRaises(ValueError):
            eu.rollback()

    def test_check_accepts_prereleases_and_requires_digests(self):
        with mock.patch.object(eu, "_get_json", return_value=[release("b13468")]), \
                mock.patch("platform.system", return_value="Windows"), mock.patch("platform.machine", return_value="AMD64"):
            info = eu.check()
        self.assertTrue(info["newer"])
        self.assertEqual(info["assets"], ["llama-b13468-bin-win-cuda-12.4-x64.zip", "cudart-llama-bin-win-cuda-12.4-x64.zip"])
        with mock.patch.object(eu, "_get_json", return_value=[release("b13468", digest=False)]), \
                mock.patch("platform.system", return_value="Windows"), mock.patch("platform.machine", return_value="AMD64"):
            with self.assertRaisesRegex(RuntimeError, "SHA-256"):
                eu.check()

    def test_older_or_same_build_is_not_newer(self):
        with mock.patch.object(eu, "_get_json", return_value=[release("b13171")]), \
                mock.patch("platform.system", return_value="Windows"), mock.patch("platform.machine", return_value="AMD64"):
            self.assertFalse(eu.check()["newer"])

    def test_stage_rejects_bad_tags(self):
        with self.assertRaises(ValueError):
            eu.stage("../b1", "cuda")

    def test_slower_update_job_keeps_current_engine_and_restores_model(self):
        jobs = eu.EngineUpdates()
        engine = mock.Mock()
        engine.state.backend_mode = "llama-server"
        engine.state.active_plan.gpu_layers = 28
        candidate = self.stage_candidate()
        with mock.patch.object(eu, "check", return_value={"newer": True, "latest": "b13468", "current": "b13171",
                                                           "backend": "cuda"}), \
                mock.patch.object(eu, "stage", return_value=candidate), \
                mock.patch.object(eu, "default_model", return_value="qwen2.5-coder-7b"), \
                mock.patch.object(eu, "measure", return_value={"verdict": "slower", "reasons": ["Generation is 20% slower"],
                                                               "summary": "", "runs": {}}):
            jobs._run("start", engine)
        self.assertIn("Kept b13171", jobs.message)
        self.assertEqual(eu.receipt(self.home / "bin")["build"], "b13171")
        self.assertFalse(candidate.exists())
        engine.stop.assert_called_once()
        engine.launch.assert_called_once()
        self.assertFalse(jobs.busy)

    def test_offline_lock_blocks_downloads_but_not_rollback(self):
        jobs = eu.EngineUpdates()
        self.assertIn("Offline Lock", jobs.request("start", mock.Mock(), offline=True)["message"])
        with mock.patch.object(threading, "Thread") as thread:
            jobs.request("rollback", mock.Mock(), offline=True)
        thread.assert_called_once()


if __name__ == "__main__":
    unittest.main()
