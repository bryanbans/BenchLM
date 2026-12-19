"""A failed real engine must never silently answer from Demo Runtime."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from vulcaris.engine import BenchEngine
from vulcaris.models import get_model
from vulcaris.storage import BenchConfig
from tests.test_benchlm import _mock_hw


class FailedStartupTest(unittest.TestCase):
    def test_process_creation_failure_never_falls_back_to_demo(self):
        with tempfile.TemporaryDirectory() as root:
            model = get_model("qwen2.5-coder-7b")
            (Path(root) / model.default_filename).write_bytes(b"fixture")
            binary = Path(root) / "llama-server.exe"
            binary.write_bytes(b"fixture")
            hw = _mock_hw(16, 32)
            hw.llama_server_path = str(binary)
            engine = BenchEngine(hardware=hw, config=BenchConfig(models_dir=root))
            with patch("vulcaris.engine.subprocess.Popen", side_effect=OSError("injected startup failure")):
                status = engine.launch(model.id)
            self.assertEqual(status["lifecycle"], "error")
            request = {"model": model.id, "messages": [{"role": "user", "content": "hello"}]}
            with patch.object(engine, "_demo_completion", side_effect=AssertionError("demo fallback")):
                response = engine.chat_completions(request)
                self.assertIn("injected startup failure", str(response))
                streamed = b"".join(engine.stream_chat_completions(request))
                self.assertIn(b"injected startup failure", streamed)

    def test_restart_error_with_no_active_model_does_not_auto_launch(self):
        with tempfile.TemporaryDirectory() as root:
            engine = BenchEngine(hardware=_mock_hw(16, 32), config=BenchConfig(models_dir=root))
            engine.state.backend_mode = "llama-server"
            engine.state.lifecycle = "error"
            engine.state.last_error = "Saved launch changed"
            with patch.object(engine, "launch", side_effect=AssertionError("unexpected launch")):
                response = engine.chat_completions({"messages": [{"role": "user", "content": "hello"}]})
            self.assertIn("Saved launch changed", str(response))

    def test_chat_during_initial_verification_does_not_auto_launch(self):
        with tempfile.TemporaryDirectory() as root:
            engine = BenchEngine(hardware=_mock_hw(16, 32), config=BenchConfig(models_dir=root))
            engine.state.backend_mode = "llama-server"
            engine.state.lifecycle = "loading"
            with patch.object(engine, "launch", side_effect=AssertionError("unexpected launch")):
                response = engine.chat_completions({"messages": [{"role": "user", "content": "hello"}]})
            self.assertIn("still loading", str(response))
