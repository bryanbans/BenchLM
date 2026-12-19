import getpass
from pathlib import Path
import socket
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from vulcaris import feedback


def gpu(name, vram):
    return SimpleNamespace(name=name, vram_total_gb=vram)


class FeedbackReportTests(unittest.TestCase):
    def engine(self, error=None):
        home = str(Path.home())
        hw = SimpleNamespace(cpu_name="AMD Ryzen 7 7800X3D", cpu_cores=16, ram_total_gb=63.2, gpu_backend="cuda",
                             gpus=[gpu("NVIDIA GeForce RTX 5070 Ti", 15.9)], llama_server_path=None)
        models = [SimpleNamespace(id="qwen2.5-coder-7b", source="catalog", local_path=home + r"\.benchlm\models\a.gguf"),
                  SimpleNamespace(id="secret-project-model", source="imported", local_path=r"D:\Work\secret-project-model.gguf")]
        state = SimpleNamespace(active_model=models[1], lifecycle="error", last_error=error, active_plan=None)
        return SimpleNamespace(hardware=hw, state=state, all_models=lambda: models)

    def test_report_names_hardware_but_no_private_details(self):
        error = (f"Could not open {Path.home()}\\.benchlm\\models\\x.gguf on {socket.gethostname()} "
                 f"for {getpass.getuser()}; see /Users/{getpass.getuser()}/log and \\\\server\\share\\f")
        result = feedback.report(self.engine(error), "problem")
        text = result["text"]
        self.assertIn("RTX 5070 Ti (16 GiB)", text)
        self.assertIn("AMD Ryzen 7 7800X3D", text)
        self.assertIn("qwen2.5-coder-7b + 1 other", text)
        self.assertIn("Running: an imported GGUF file (error)", text)
        self.assertIn("Engine: cuda, not installed", text)
        for private in ("secret-project-model", str(Path.home()), "\\\\server", "/Users/", ".gguf"):
            self.assertNotIn(private, text)
        for name in (getpass.getuser(), socket.gethostname()):
            if len(name) >= 3:
                self.assertNotIn(name.lower(), text.lower())
        self.assertIn("<path>", text)
        self.assertTrue(result["form"].endswith("template=problem.yml"))

    def test_preview_systems_and_installed_backend(self):
        engine = self.engine()
        engine.hardware.llama_server_path = __file__
        with (patch.object(feedback, "installed_engine_backend", return_value="cpu"),
              patch.object(feedback, "engine_build", return_value="b123"),
              patch("platform.system", return_value="Linux"),
              patch("platform.release", return_value="6.8.0-private-host"),
              patch("platform.machine", return_value="x86_64")):
            text = feedback.report(engine)["text"]
            self.assertIn("Linux kernel: 6.8.0 (x86_64)", text)
            self.assertNotIn("private-host", text)
            self.assertIn("Engine: cpu, build b123", text)
            self.assertNotIn("Windows:", text)
        with (patch("platform.system", return_value="Darwin"),
              patch("platform.mac_ver", return_value=("15.2", (), "arm64")),
              patch("platform.machine", return_value="arm64")):
            self.assertIn("macOS: 15.2 (arm64)", feedback.report(engine)["text"])

    def test_unknown_kind_and_long_error(self):
        result = feedback.report(self.engine("x" * 2000), "first-run")
        self.assertTrue(result["form"].endswith("template=first-run.yml"))
        self.assertLess(len(result["text"]), 1200)

    def test_demo_mode_is_not_reported_as_a_running_model(self):
        engine = self.engine()
        engine.state.backend_mode = "demo"
        engine.state.active_plan = SimpleNamespace(recommended_context=8192, gpu_layers=28, kv_quant="f16")
        text = feedback.report(engine)["text"]
        self.assertIn("Running: demo mode, no engine", text)
        self.assertNotIn("Plan:", text)

    def test_offline_lock_shown(self):
        with patch.object(feedback, "AIRLOCK", SimpleNamespace(locked=True)):
            self.assertIn("Offline Lock: on", feedback.report(self.engine())["text"])

    def test_templates_exist_for_each_form(self):
        root = Path(__file__).resolve().parents[1] / ".github" / "ISSUE_TEMPLATE"
        for url in feedback.FORMS.values():
            self.assertTrue((root / url.rsplit("=", 1)[1]).is_file(), url)


if __name__ == "__main__":
    unittest.main()
