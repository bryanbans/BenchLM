"""A failed real engine must never silently answer from Demo Runtime."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from benchlm.engine import BenchEngine
from benchlm.models import get_model
from benchlm.storage import BenchConfig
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
            with patch("benchlm.engine.subprocess.Popen", side_effect=OSError("injected startup failure")):
                status = engine.launch(model.id)
            self.assertEqual(status["lifecycle"], "error")
            request = {"model": model.id, "messages": [{"role": "user", "content": "hello"}]}
            with patch.object(engine, "_demo_completion", side_effect=AssertionError("demo fallback")):
                response = engine.chat_completions(request)
                self.assertIn("injected startup failure", str(response))
                streamed = b"".join(engine.stream_chat_completions(request))
                self.assertIn(b"injected startup failure", streamed)
