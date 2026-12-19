import tempfile
import unittest
from unittest import mock

from vulcaris import active_settings
from vulcaris.engine import BenchEngine, EngineState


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


class ReasoningSettingTests(unittest.TestCase):
    def by_name(self, cmd):
        return {item["name"]: item for item in active_settings.describe(cmd)}

    def test_default_reasoning_is_unrestricted_and_full_quality(self):
        item = self.by_name(BASE)["Reasoning"]
        self.assertEqual(item["value"], "Unrestricted (model default)")
        self.assertEqual(item["effect"], active_settings.FULL)
        self.assertEqual(active_settings.reasoning_flags("default"), [])

    def test_limits_are_labelled_as_changing_answers(self):
        off = [*BASE, *active_settings.reasoning_flags("off")]
        budget = [*BASE, *active_settings.reasoning_flags("4096")]
        self.assertEqual(self.by_name(off)["Reasoning"]["value"], "Off")
        self.assertEqual(self.by_name(budget)["Reasoning"]["value"], "Limited to 4,096 tokens")
        info = active_settings.summary(budget)
        self.assertFalse(info["full_quality"])
        self.assertEqual(info["reduced"], ["Reasoning"])

    def test_engine_adds_the_saved_choice_to_the_launch(self):
        from pathlib import Path
        from vulcaris.planner import plan_execution
        from vulcaris.models import load_catalog
        from vulcaris.storage import BenchConfig
        from tests.test_benchlm import _mock_hw
        spec = next(s for s in load_catalog() if s.id == "qwen2.5-coder-1.5b")
        plan = plan_execution(spec, _mock_hw(vram=8, ram_avail=16))
        with mock.patch.object(BenchEngine, "__init__", lambda self: None):
            eng = BenchEngine()
        eng.upstream_port = 5555
        for choice, expected in (("default", None), ("off", ["--reasoning", "off"]), ("1024", ["--reasoning-budget", "1024"])):
            eng.config = BenchConfig(models_dir=".", reasoning=choice)
            with tempfile.TemporaryDirectory() as td, mock.patch("vulcaris.engine.vulcaris_home", return_value=Path(td)):
                cmd = eng._launch_command("llama-server", plan, Path("m.gguf"), None)
            flags = [a for a in cmd if a.startswith("--reasoning")]
            self.assertEqual(flags, [] if expected is None else [expected[0]], choice)
            if expected:
                self.assertEqual(cmd[cmd.index(expected[0]) + 1], expected[1])

    def test_saved_choice_is_validated(self):
        import json, os, tempfile
        from vulcaris.storage import load_config
        with tempfile.TemporaryDirectory() as td, mock.patch.dict(os.environ, {"VULCARIS_HOME": td}):
            from pathlib import Path
            Path(td, "config.json").write_text(json.dumps({"reasoning": "999"}))
            self.assertEqual(load_config().reasoning, "default")
            Path(td, "config.json").write_text(json.dumps({"reasoning": "4096"}))
            self.assertEqual(load_config().reasoning, "4096")


class SpeculativeSettingTests(unittest.TestCase):
    def by_name(self, cmd):
        return {item["name"]: item for item in active_settings.describe(cmd)}

    def test_off_by_default_and_adds_nothing(self):
        from vulcaris.storage import BenchConfig
        self.assertEqual(BenchConfig(models_dir=".").speculative, "off")
        self.assertEqual(active_settings.speculative_flags("off"), [])
        self.assertNotIn("Speculative decoding", self.by_name(BASE))

    def test_repeat_is_labelled_as_wording_may_vary(self):
        cmd = [*BASE, *active_settings.speculative_flags("repeat")]
        self.assertEqual(active_settings.speculative_flags("repeat"), ["--spec-type", "ngram-map-k"])
        item = self.by_name(cmd)["Speculative decoding"]
        self.assertEqual(item["value"], "Reuse repeated text")
        self.assertEqual(item["effect"], active_settings.VARIES)
        self.assertTrue(active_settings.summary(cmd)["full_quality"])

    def test_engine_adds_the_saved_choice_and_validates_it(self):
        import json, os
        from pathlib import Path
        from vulcaris.planner import plan_execution
        from vulcaris.models import load_catalog
        from vulcaris.storage import BenchConfig, load_config
        from tests.test_benchlm import _mock_hw
        spec = next(s for s in load_catalog() if s.id == "qwen2.5-coder-1.5b")
        plan = plan_execution(spec, _mock_hw(vram=8, ram_avail=16))
        with mock.patch.object(BenchEngine, "__init__", lambda self: None):
            eng = BenchEngine()
        eng.upstream_port = 5555
        for choice, present in (("off", False), ("repeat", True)):
            eng.config = BenchConfig(models_dir=".", speculative=choice)
            with tempfile.TemporaryDirectory() as td, mock.patch("vulcaris.engine.vulcaris_home", return_value=Path(td)):
                cmd = eng._launch_command("llama-server", plan, Path("m.gguf"), None)
            self.assertEqual("--spec-type" in cmd, present, choice)
        with tempfile.TemporaryDirectory() as td, mock.patch.dict(os.environ, {"VULCARIS_HOME": td}):
            Path(td, "config.json").write_text(json.dumps({"speculative": "draft-eagle3"}))
            self.assertEqual(load_config().speculative, "off")
            Path(td, "config.json").write_text(json.dumps({"speculative": "repeat"}))
            self.assertEqual(load_config().speculative, "repeat")
