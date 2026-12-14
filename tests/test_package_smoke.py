"""Packaged first-inference cleanup must target only the process launched by the test."""
import importlib.util
import subprocess
import unittest
from pathlib import Path
from unittest.mock import Mock, patch


spec = importlib.util.spec_from_file_location(
    "smoke", Path(__file__).resolve().parents[1] / "packaging/smoke_first_inference.py")
smoke = importlib.util.module_from_spec(spec)
spec.loader.exec_module(smoke)


class SmokeCleanupTests(unittest.TestCase):
    @patch.dict("os.environ", {"SystemRoot": "Windows"})
    @patch("platform.system", return_value="Windows")
    @patch("subprocess.run")
    def test_windows_launcher_tree(self, run, system):
        process = Mock(pid=123)
        process.poll.return_value = None
        smoke.stop_package(process)
        self.assertEqual(run.call_args.args[0][1:], ["/PID", "123", "/T"])
        run.assert_called_once()
        process.wait.assert_called_once()
        process.terminate.assert_not_called()

    @patch.dict("os.environ", {"SystemRoot": "Windows"})
    @patch("platform.system", return_value="Windows")
    @patch("subprocess.run")
    def test_force_only_after_timeout(self, run, system):
        process = Mock(pid=123)
        process.poll.return_value = None
        process.wait.side_effect = [subprocess.TimeoutExpired("app", 10), 0]
        smoke.stop_package(process)
        self.assertEqual(run.call_count, 2)
        self.assertEqual(run.call_args.args[0][1:], ["/PID", "123", "/T", "/F"])

    @patch("platform.system", return_value="Linux")
    @patch("subprocess.run")
    def test_posix_and_already_closed(self, run, system):
        process = Mock()
        process.poll.side_effect = [0, None]
        smoke.stop_package(process)
        process.terminate.assert_not_called()
        smoke.stop_package(process)
        process.terminate.assert_called_once()
        process.wait.assert_called_once()
        run.assert_not_called()
