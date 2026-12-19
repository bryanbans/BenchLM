"""Time-controlled coverage of sustained workloads on fast and slow machines."""
import threading
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from vulcaris.benchmark_advice import explain_run
from vulcaris.calibrate import _stream_timed_turn
from vulcaris.optimize import measure
from vulcaris.stability import duration_seconds, sustained
from tests.test_benchlm import _mock_hw


class StabilityTests(unittest.TestCase):
    def test_allowed_durations(self):
        for seconds in (0, 60, 300):
            self.assertEqual(duration_seconds(seconds), seconds)
        for invalid in (-1, 1, 99999, True, "60", 60.0, None):
            with self.assertRaises(ValueError):
                duration_seconds(invalid)

    def test_repeated_replies_and_independent_memory_samples(self):
        now = 0
        sampler = SimpleNamespace(timeline=[(-1, 99, 99), (0, 5, None), (40, 6, None),
                                            (100, 6, None), (200, 7, None), (300, 99, 99)])

        def reply(prompt, tokens):
            nonlocal now
            now += 30
            return "text", now, 20 if now < 200 else 10, None, None

        samples, summary = sustained(reply, "prompt", 300, sampler, None, lambda: now)
        phases = summary["phases"]
        self.assertEqual(len(samples), 10)
        self.assertEqual([p["replies"] for p in phases], [4, 3, 3])
        self.assertEqual([p["system_ram_gib"] for p in phases], [5.5, 6, 7])
        self.assertEqual(phases[0]["first_token_ms"], 75)
        self.assertIsNone(phases[1]["system_vram_gib"])
        findings = explain_run(summary, _mock_hw(0, 4))
        self.assertIn("RAM use rose", str(findings))
        self.assertIn("slowed down", str(findings))

    def test_slow_replies_finish_and_sparse_windows_are_not_invented(self):
        clock = Mock(side_effect=[0, 0, 80, 80])
        _, result = sustained(lambda *_: ("text", 1200, 1, None, None), "prompt", 60,
                              SimpleNamespace(timeline=[]), None, clock)
        self.assertEqual(result["elapsed_s"], 80)
        self.assertIsNone(result["phases"][2]["decode_tok_s"])
        self.assertIn("Few replies", str(explain_run(result, _mock_hw(0, 4))))

    @patch("vulcaris.optimize.ResourceSampler")
    @patch("vulcaris.optimize._stream_timed_turn")
    @patch("vulcaris.optimize.sustained")
    def test_final_check_failure_disqualifies_restore(self, loop, stream, sampler):
        worker = Mock()
        worker.state = Mock(lifecycle="ready", backend_mode="llama-server", oom_retries=0,
                            active_plan=Mock(kv_quant="f16", ssd_mmap_gb=0))
        stream.side_effect = [(s, 10, 20, None, None) for s in ("Riga", "7", "Riga", "9")]
        loop.return_value = ([(10, 20)], {"duration_s": 60})
        result = measure(worker, dict(model_id="test", kv_quant="f16"), "chat",
                         threading.Event(), duration_s=60)
        self.assertTrue(result["initial_checks"]["Arithmetic"])
        self.assertFalse(result["final_checks"]["Arithmetic"])
        self.assertEqual(result["checks"], 1)
        worker.stop.assert_called_once()
        sampler.return_value.stop.assert_called_once()

    def test_cancel_during_stream(self):
        cancel = threading.Event()

        def stream(_):
            yield b'data: {"choices":[{"delta":{"content":"one"}}]}'
            cancel.set()
            yield b'data: {"choices":[{"delta":{"content":"two"}}]}'
            self.fail("Stream should have stopped")

        with self.assertRaises(InterruptedError):
            _stream_timed_turn(SimpleNamespace(stream_chat_completions=stream), "model", [], cancel=cancel)

    def test_later_response_delay(self):
        phases = [dict(replies=4, decode_tok_s=14, first_token_ms=delay, system_ram_gib=None,
                       system_vram_gib=None) for delay in (150, 180, 500)]
        findings = explain_run(dict(phases=phases), _mock_hw(0, 4))
        self.assertIn("longer to start", str(findings))

    def test_unusable_response_stops_run(self):
        with self.assertRaisesRegex(ValueError, "No stability result"):
            sustained(lambda *_: ("", 10, 25, None, None), "prompt", 60, Mock(), None)
