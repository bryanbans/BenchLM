import unittest
from unittest import mock

from benchlm import active_settings
from benchlm.engine import BenchEngine, EngineState


BASE = ["C:/bin/llama-server.exe", "-m", "m.gguf", "--host", "127.0.0.1", "--port", "5000", "-c", "16384",
        "-np", "2", "--cache-reuse", "256", "-ngl", "999", "-t", "8", "--cache-type-k", "f16",
        "--cache-type-v", "f16", "--jinja", "--no-ui", "-fa", "on"]


class ActiveSettingsTests(unittest.TestCase):
    def by_name(self, cmd):
        return {item["name"]: item for item in active_settings.describe(cmd)}

    def test_quality_command_is_full_quality(self):
        info = active_settings.summary(BASE)
        self.assertTrue(info["full_quality"])
        items = self.by_name(BASE)
        self.assertEqual(items["KV cache"]["value"], "FP16")
        self.assertEqual(items["Context window"]["value"], "8,192 tokens per request (16,384 total)")
        self.assertEqual(items["Parallel requests"]["effect"], active_settings.VARIES)
        self.assertEqual(items["Prompt cache reuse"]["effect"], active_settings.VARIES)
        self.assertEqual(items["Placement"]["value"], "All layers on GPU")

    def test_quantized_cache_is_reduced(self):
        cmd = [a if a != "f16" else "q8_0" for a in BASE]
        info = active_settings.summary(cmd)
        self.assertFalse(info["full_quality"])
        self.assertEqual(info["reduced"], ["KV cache"])
        mixed = list(BASE)
        mixed[mixed.index("--cache-type-k") + 1] = "q8_0"
        self.assertEqual(self.by_name(mixed)["KV cache"]["value"], "K Q8_0, V FP16")

    def test_expert_placement_and_native_fit(self):
        moe = [*BASE, "-ot", r"blk\.(1|2)\.ffn_.*_exps\.=CPU"]
        self.assertIn("experts in RAM", self.by_name(moe)["Placement"]["value"])
        fit = [a for a in BASE if a not in ("-ngl", "999")] + ["--fit", "on", "--fit-target", "1024"]
        self.assertEqual(self.by_name(fit)["Placement"]["value"], "llama.cpp automatic fit")
        self.assertEqual(self.by_name([*BASE[:1], "-ngl", "0"])["Placement"]["value"], "CPU only")

    def test_single_slot_has_no_parallel_entry(self):
        cmd = [*BASE]
        cmd[cmd.index("-np") + 1] = "1"
        items = self.by_name(cmd)
        self.assertNotIn("Parallel requests", items)
        self.assertEqual(items["Context window"]["value"], "16,384 tokens")

    def test_empty_command(self):
        self.assertEqual(active_settings.summary(None)["settings"], [])


class StatusReportsRunningCommandTests(unittest.TestCase):
    def test_status_reports_live_command_only_while_running(self):
        with mock.patch.object(BenchEngine, "__init__", lambda self: None):
            eng = BenchEngine()
        eng.state = EngineState(backend_mode="llama-server", lifecycle="ready", command=list(BASE))
        self.assertEqual(eng._public_command()[0], "llama-server")
        self.assertEqual(eng._public_command()[1:], BASE[1:])
        self.assertTrue(active_settings.summary(eng._live_command())["settings"])
        eng.state.lifecycle = "error"
        self.assertIsNone(eng._public_command())


if __name__ == "__main__":
    unittest.main()
