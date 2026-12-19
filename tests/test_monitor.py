"""Live resource monitor: parsing, adapter matching, warnings, unavailable sensors and the API."""
import json
import tempfile
import threading
import time
import types
import unittest
import urllib.request
from pathlib import Path
from unittest import mock

from vulcaris import monitor as M
from vulcaris.telemetry import ApiActivity, RequestMetrics

GIB = 2**30


def _gpu(**over):
    row = {"index": 0, "name": "Test GPU", "source": "nvml", "utilization_pct": 50.0, "dedicated_used_gib": 4.0,
           "dedicated_total_gib": 16.0, "shared_used_gib": 0.1, "temperature_c": 50.0, "power_w": 100.0,
           "power_limit_w": 300.0}
    row.update(over)
    return row


def _sample(**over):
    row = {"time": time.time(), "cpu_pct": 10.0,
           "memory": {"ram_total_gib": 64.0, "ram_used_gib": 16.0, "ram_available_gib": 48.0,
                      "commit_limit_gib": 70.0, "commit_used_gib": 20.0},
           "gpus": [_gpu()], "engine": {"lifecycle": "ready", "pid": 1, "gpu_memory": {"shared_gib": 0.1}},
           "context": {"context_tokens": 100, "context_limit": 8192, "processing": 0},
           "queue": {"active": 0, "processing": 0, "waiting": 0}}
    row.update(over)
    return row


def _codes(history, profile=()):
    return [w["code"] for w in M.warnings_for(history, list(profile))]


class SlotStateTests(unittest.TestCase):
    # Shapes recorded from llama-server build 13171.
    def test_idle_minimal_slot(self):
        state = M.slot_state([{"id": 0, "n_ctx": 8192, "speculative": False, "is_processing": False}])
        self.assertEqual(state["slots"][0]["phase"], "idle")
        self.assertIsNone(state["context_tokens"])
        self.assertEqual(state["context_limit"], 8192)

    def test_prompt_and_generation_phases(self):
        prompt = M.slot_state([{"id": 0, "n_ctx": 8192, "is_processing": True, "n_prompt_tokens": 254,
                                "n_prompt_tokens_processed": 42, "next_token": [{"n_decoded": 0}]}])
        self.assertEqual(prompt["slots"][0]["phase"], "prompt")
        self.assertEqual(prompt["processing"], 1)
        generating = M.slot_state([{"id": 0, "n_ctx": 8192, "is_processing": True, "n_prompt_tokens": 254,
                                    "n_prompt_tokens_processed": 42, "next_token": [{"n_decoded": 212}]}])
        self.assertEqual(generating["slots"][0]["phase"], "generating")
        self.assertEqual(generating["slots"][0]["decoded_tokens"], 212)
        self.assertEqual(generating["context_tokens"], 254)

    def test_rejects_malformed(self):
        self.assertIsNone(M.slot_state({"error": "x"}))
        self.assertIsNone(M.slot_state([]))
        state = M.slot_state([{"n_ctx": -1, "n_prompt_tokens": "x"}])
        self.assertIsNone(state["context_limit"])
        self.assertIsNone(state["context_tokens"])


class CounterParsingTests(unittest.TestCase):
    COUNTERS = {
        "dedicated": {"luid_0x00000000_0x00013EB1_phys_0": 6 * GIB, "luid_0x00000000_0x00015CD1_phys_0": 0.0},
        "shared": {"luid_0x00000000_0x00013EB1_phys_0": 0.25 * GIB, "luid_0x00000000_0x00015C8D_phys_0": 8192.0,
                   "luid_0x00000000_0x00015CD1_phys_0": 0.0},
        "engine": {"pid_1_luid_0x00000000_0x00013EB1_phys_0_eng_0_engtype_3D": 30.0,
                   "pid_2_luid_0x00000000_0x00013EB1_phys_0_eng_0_engtype_3D": 25.0,
                   "pid_2_luid_0x00000000_0x00013EB1_phys_0_eng_1_engtype_Compute_0": 40.0},
        "proc_dedicated": {"pid_42_luid_0x00000000_0x00013EB1_phys_0": 5 * GIB,
                           "pid_420_luid_0x00000000_0x00013EB1_phys_0": 1 * GIB},
        "proc_shared": {"pid_42_luid_0x00000000_0x00013EB1_phys_0": 0.5 * GIB},
    }

    def test_adapters_sum_engine_types_and_drop_empty(self):
        adapters = M.pdh_adapters(self.COUNTERS)
        main = adapters["0x00000000_0x00013EB1"]
        self.assertAlmostEqual(main["dedicated_gib"], 6.0)
        self.assertAlmostEqual(main["shared_gib"], 0.25)
        self.assertEqual(main["utilization_pct"], 55.0)  # busiest engine type across processes
        self.assertNotIn("0x00000000_0x00015CD1", adapters)

    def test_process_memory_matches_exact_pid(self):
        usage = M.process_gpu_memory(self.COUNTERS, 42)
        self.assertEqual(usage, {"dedicated_gib": 5.0, "shared_gib": 0.5})
        self.assertIsNone(M.process_gpu_memory({}, 42)["shared_gib"])

    def test_nvml_device_gets_matching_shared_memory(self):
        gpus = M.match_adapters([_gpu(dedicated_used_gib=6.2, shared_used_gib=None)],
                                M.pdh_adapters(self.COUNTERS), ["Test GPU"])
        self.assertEqual(len(gpus), 1)
        self.assertEqual(gpus[0]["shared_used_gib"], 0.25)

    def test_unmatched_adapter_is_listed_without_inventing_sensors(self):
        adapters = {"a": {"luid": "a", "dedicated_gib": 0.5, "shared_gib": 3.0, "utilization_pct": 12.0}}
        gpus = M.match_adapters([_gpu(dedicated_used_gib=9.0, shared_used_gib=None)], adapters,
                                ["Test GPU", "Radeon 890M"])
        self.assertIsNone(gpus[0]["shared_used_gib"])
        other = gpus[1]
        self.assertEqual(other["name"], "Radeon 890M")
        self.assertEqual(other["source"], "windows")
        for key in ("temperature_c", "power_w", "dedicated_total_gib"):
            self.assertIsNone(other[key])
        ambiguous = M.match_adapters([], adapters, ["One", "Two"])
        self.assertIsNone(ambiguous[0]["name"])


class WarningTests(unittest.TestCase):
    def test_quiet_when_healthy(self):
        self.assertEqual(_codes([_sample()] * 5), [])

    def test_vram_full_and_integrated_gpu_exemption(self):
        hot = _sample(gpus=[_gpu(dedicated_used_gib=15.5)])
        self.assertIn("vram_full", _codes([hot]))
        shared_gpu = types.SimpleNamespace(name="Test GPU", shared_memory=True)
        self.assertNotIn("vram_full", _codes([hot], [shared_gpu]))

    def test_engine_shared_memory_spill(self):
        spill = _sample(engine={"pid": 1, "gpu_memory": {"shared_gib": M.ENGINE_SHARED_GIB + 0.5}})
        self.assertIn("engine_shared_memory", _codes([spill]))
        shared_gpu = types.SimpleNamespace(name="Test GPU", shared_memory=True)
        self.assertNotIn("engine_shared_memory", _codes([spill], [shared_gpu]))

    def test_pinned_experts_are_not_a_spill(self):
        pinned = _sample(engine={"pid": 1, "pinned_gib": 11.5, "gpu_memory": {"shared_gib": 11.7}})
        self.assertNotIn("engine_shared_memory", _codes([pinned]))
        spilled = _sample(engine={"pid": 1, "pinned_gib": 11.5, "gpu_memory": {"shared_gib": 11.5 + M.ENGINE_SHARED_GIB + 0.2}})
        warning = next(w for w in M.warnings_for([spilled], []) if w["code"] == "engine_shared_memory")
        self.assertIn("more shared GPU memory than its 11.5 GiB", warning["title"])

    def test_memory_temperature_and_context(self):
        sample = _sample(memory={"ram_total_gib": 64.0, "ram_used_gib": 62.5, "ram_available_gib": 1.5,
                                 "commit_limit_gib": 70.0, "commit_used_gib": 66.0},
                         gpus=[_gpu(temperature_c=88.0)],
                         context={"context_tokens": 7900, "context_limit": 8192})
        codes = _codes([sample])
        for code in ("ram_low", "commit_high", "gpu_hot", "context_full"):
            self.assertIn(code, codes)

    def test_sustained_conditions_need_repeated_samples(self):
        waiting = _sample(queue={"active": 3, "processing": 1, "waiting": 2})
        self.assertNotIn("queue_wait", _codes([_sample(), waiting]))
        self.assertIn("queue_wait", _codes([waiting, waiting]))
        busy = _sample(cpu_pct=99.0)
        self.assertNotIn("cpu_busy", _codes([_sample()] + [busy] * 4))
        self.assertIn("cpu_busy", _codes([busy] * 5))
        capped = _sample(gpus=[_gpu(power_w=299.0)])
        self.assertNotIn("power_cap", _codes([_sample(), capped, capped]))
        self.assertIn("power_cap", _codes([capped] * 3))

    def test_unavailable_readings_never_warn(self):
        blank = _sample(cpu_pct=None, memory=None, context=None,
                        gpus=[_gpu(**{k: None for k in ("utilization_pct", "dedicated_used_gib", "dedicated_total_gib",
                                                       "temperature_c", "power_w", "power_limit_w")})],
                        engine={"pid": None})
        self.assertEqual(_codes([blank] * 5), [])

    def test_warnings_are_actionable(self):
        sample = _sample(gpus=[_gpu(dedicated_used_gib=15.9, temperature_c=90.0)])
        for warning in M.warnings_for([sample], []):
            self.assertIn(warning["severity"], ("info", "warning", "critical"))
            self.assertTrue(warning["title"] and warning["action"].endswith("."))


def _engine(**state):
    defaults = dict(backend_mode="demo", lifecycle="idle", upstream_url=None, process=None)
    defaults.update(state)
    return types.SimpleNamespace(hardware=types.SimpleNamespace(gpus=[]), api_activity=ApiActivity(),
                                 state=types.SimpleNamespace(**defaults))


class MonitorLifecycleTests(unittest.TestCase):
    def test_unavailable_sensors_report_reasons_and_nulls(self):
        with mock.patch.object(M, "_Pdh", side_effect=OSError("blocked")), \
             mock.patch.object(M, "_Nvml", side_effect=OSError("missing")):
            monitor = M.ResourceMonitor(_engine(), interval=0.05, idle_stop=0.3)
            monitor.snapshot()
            deadline = time.time() + 3
            while not monitor.samples and time.time() < deadline:
                time.sleep(0.02)
            snap = monitor.snapshot()
        latest = snap["latest"]
        self.assertIsNotNone(latest)
        self.assertIsNone(latest["cpu_pct"])
        self.assertEqual(latest["gpus"], [])
        self.assertIsNone(latest["context"])
        for sensor in snap["sensors"].values():
            self.assertFalse(sensor["available"])
            self.assertTrue(sensor["detail"])
        self.assertEqual(snap["warnings"], [])

    def test_incremental_history_and_idle_stop(self):
        with mock.patch.object(M, "_Pdh", side_effect=OSError), mock.patch.object(M, "_Nvml", side_effect=OSError):
            monitor = M.ResourceMonitor(_engine(), interval=0.05, idle_stop=0.4)
            first = monitor.snapshot()
            time.sleep(0.3)
            middle = monitor.snapshot()
            self.assertGreater(middle["sequence"], first["sequence"])
            later = monitor.snapshot(since=middle["sequence"])
            self.assertTrue(all(s["seq"] > middle["sequence"] for s in later["samples"]))
            monitor.thread.join(timeout=3)
            self.assertFalse(monitor.thread.is_alive())
            stopped = monitor.sequence
            time.sleep(0.2)
            self.assertEqual(monitor.sequence, stopped)

    def test_queue_counts_waiting_requests(self):
        engine = _engine()
        engine.api_activity.begin()
        engine.api_activity.begin()
        with mock.patch.object(M, "_Pdh", side_effect=OSError), mock.patch.object(M, "_Nvml", side_effect=OSError):
            monitor = M.ResourceMonitor(engine)
            monitor._open_sensors()
            sample = monitor.sample()
        self.assertEqual(sample["queue"], {"active": 2, "processing": 0, "waiting": 1, "slots": None})

    def test_sensor_fault_is_recorded_not_raised(self):
        monitor = M.ResourceMonitor(_engine())
        with mock.patch.object(monitor, "sample", side_effect=RuntimeError("driver")):
            monitor._record()
        self.assertEqual(monitor.samples[-1]["error"], "RuntimeError")


class PromptSpeedTests(unittest.TestCase):
    def test_prompt_rate_from_engine_timings(self):
        metrics = RequestMetrics()
        metrics.observe_upstream({"timings": {"prompt_per_second": 318.98, "predicted_per_second": 151.7, "prompt_n": 42}})
        row = metrics.row("/v1/chat/completions", {"messages": []}, "m", "External client", False, "ok", 0.1, None)
        self.assertEqual(row["prompt_tok_s"], 319.0)
        self.assertEqual(row["generation_tok_s"], 151.7)
        failed = metrics.row("/v1/chat/completions", {"messages": []}, "m", "External client", False, "error", 0.1, None)
        self.assertIsNone(failed["prompt_tok_s"])
        activity = ApiActivity()
        activity.finish(activity.begin(), {**row, "id": 0})
        self.assertEqual(activity.snapshot()["median_prompt_tok_s"], 319.0)

    def test_speculative_acceptance_from_engine_timings(self):
        metrics = RequestMetrics()
        metrics.observe_upstream({"timings": {"predicted_per_second": 900.0, "draft_n": 701, "draft_n_accepted": 649}})
        row = metrics.row("/v1/chat/completions", {"messages": []}, "m", "External client", False, "ok", 0.1, None)
        self.assertEqual((row["draft_tokens"], row["draft_accepted"]), (701, 649))
        self.assertEqual(row["recovered_tool_calls"], 0)
        metrics.recovered_calls = 2
        row = metrics.row("/v1/chat/completions", {"messages": []}, "m", "External client", False, "ok", 0.1, None)
        self.assertEqual(row["recovered_tool_calls"], 2)
        plain = RequestMetrics()
        plain.observe_upstream({"timings": {"predicted_per_second": 150.0}})
        row = plain.row("/v1/chat/completions", {"messages": []}, "m", "External client", False, "ok", 0.1, None)
        self.assertIsNone(row["draft_tokens"])

    def test_invalid_prompt_rates_ignored(self):
        metrics = RequestMetrics()
        for bad in (float("nan"), float("inf"), -1, 0, "fast"):
            metrics.observe_upstream({"timings": {"prompt_per_second": bad}})
        self.assertIsNone(metrics.prompt_rate)


class MonitorApiTests(unittest.TestCase):
    def test_endpoint_and_ui_assets(self):
        from vulcaris.engine import BenchEngine
        from vulcaris.server import create_server
        from vulcaris.storage import BenchConfig
        from tests.test_benchlm import _mock_hw

        with tempfile.TemporaryDirectory() as temp:
            engine = BenchEngine(hardware=_mock_hw(8, 16), config=BenchConfig(models_dir=temp))
            server, _ = create_server(port=0, engine=engine, spaces_root=Path(temp) / "spaces")
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                root = f"http://127.0.0.1:{server.server_port}"
                with urllib.request.urlopen(root + "/api/monitor?since=abc") as response:
                    data = json.load(response)
                for key in ("interval_s", "sequence", "samples", "sensors", "warnings", "sampler"):
                    self.assertIn(key, data)
                with urllib.request.urlopen(root + "/monitor.js") as response:
                    script = response.read().decode()
                self.assertIn("async function pollMonitor", script)
                self.assertIn("Data table", script)
                with urllib.request.urlopen(root + "/") as response:
                    page = response.read().decode()
                self.assertIn('<script src="/monitor.js"></script>', page)
                self.assertIn('id="monitorWarnings"', page)
                self.assertIn('role="status"', page)
            finally:
                server.shutdown()
                server.server_close()


if __name__ == "__main__":
    unittest.main()
