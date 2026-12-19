"""Personal report card: one scored run explained, with honest denominators and states."""
import json
import os
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path
from unittest.mock import patch

from vulcaris import report_card
from vulcaris.engine import BenchEngine
from vulcaris.eval_vision import run_vision_eval
from vulcaris.server import create_server
from vulcaris.storage import BenchConfig
from tests.test_core import _mock_hw

ROOT = Path(__file__).parents[1]
GOOD = {"P-101": "RELEASE", "P-102": "HOLD", "P-103": "HOLD", "notify_on_mismatch": "coordinator"}


def run(answer=None, **extra):
    checks = {}
    if answer is not None:
        parsed = json.loads(answer) if answer.startswith("{") else {}
        checks = {k: parsed.get(k) == v for k, v in GOOD.items()}
    report = {"case_id": report_card.PRINT_SHOP, "model_id": "m", "model_name": "Model M",
              "answer": answer, "checks": checks, "passed": bool(checks) and all(checks.values()),
              "setup_ms": 4000.0, "ttft_ms": 250.0, "total_elapsed_ms": 9000.0, "peak_vram_gb": 6.25,
              "reserve_met": True, "backend_mode": "llama-server", "case_revision": "abc"}
    report.update(extra)
    return report


class ReportCardTests(unittest.TestCase):
    def test_all_pass_partial_and_none(self):
        card = report_card.build(run(json.dumps(GOOD)))
        self.assertEqual((card["outcome"], card["passed"], card["attempted"], card["missed"]), ("passed", 4, 4, []))
        self.assertIn("passed every check", card["next_action"])
        self.assertIn("does not rate the model in general", card["evidence"])
        # Load time is separate from answer time.
        self.assertEqual((card["timing"]["load_s"], card["timing"]["answer_s"], card["timing"]["first_token_s"]),
                         (4.0, 5.0, 0.2))

        wrong = dict(GOOD, **{"P-102": "RELEASE"})
        card = report_card.build(run(json.dumps(wrong)))
        self.assertEqual((card["outcome"], card["passed"], card["missed"]), ("partial", 3, ["P-102"]))
        row = next(r for r in card["checks"] if r["field"] == "P-102")
        self.assertEqual((row["expected"], row["received"], row["passed"]), ("HOLD", "RELEASE", False))
        self.assertIn("P-102", card["next_action"])

        card = report_card.build(run("I think everything can start."))
        self.assertEqual((card["outcome"], card["passed"], card["attempted"]), ("failed", 0, 4))
        self.assertIn("not a JSON object", card["next_action"])
        self.assertTrue(all(r["received"] == "Not in the answer" for r in card["checks"]))

    def test_unfinished_run_and_missing_metrics_are_not_wrong_answers(self):
        card = report_card.build(run(None, error="Model startup failed.", peak_vram_gb=None, reserve_met=None,
                                     setup_ms=None))
        self.assertEqual((card["outcome"], card["attempted"]), ("incomplete", 0))
        self.assertIn("not a wrong answer", card["evidence"])
        self.assertIn("Model startup failed.", card["next_action"])
        self.assertIsNone(card["memory"]["peak_gpu_gb"])
        self.assertEqual(card["memory"]["label"], "GPU memory not measured on this PC")
        self.assertIsNone(card["timing"]["answer_s"])

    def test_stale_revision_and_exceeded_reserve_are_flagged(self):
        card = report_card.build(run(json.dumps(GOOD), reserve_met=False), current_revision="def")
        self.assertTrue(card["stale"])
        self.assertIn("does not apply to the current checks", card["evidence"])
        self.assertIn("exceeded your reserve", card["next_action"])
        self.assertFalse(report_card.build(run(json.dumps(GOOD)), current_revision="abc")["stale"])

    def test_coding_card_reports_tests_not_fields(self):
        card = report_card.build({"case_kind": "coding", "task": "personal-case", "answer": "```py```",
                                  "checks": {"a == 1": True, "b == 2": False}, "test_output": "1 failed"})
        self.assertEqual((card["outcome"], card["passed"], card["attempted"]), ("partial", 1, 2))
        self.assertEqual(card["checks"][1]["received"], "Failed")
        self.assertEqual(card["test_output"], "1 failed")

    def test_print_shop_case_matches_published_example_and_answer_key(self):
        case = report_card.print_shop_case()
        for source in case["sources"]:
            published = (ROOT / "examples" / "daily-sop" / "inputs" / source["name"]).read_text(encoding="utf-8")
            self.assertEqual(source["pages"][0], published.replace("\r\n", "\n").strip())
        self.assertEqual(case["checks"], GOOD)
        self.assertEqual(report_card.revision(case), report_card.revision(report_card.print_shop_case()))
        # The answer key is never sent to the model.
        self.assertNotIn("RELEASE\"", case["prompt"])

    def test_print_shop_run_scores_formatting_differences_and_saves_a_reproducible_card(self):
        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ, {"VULCARIS_HOME": td}):
            eng = BenchEngine(hardware=_mock_hw(16, 32), config=BenchConfig(models_dir=td))
            sent = []
            answer = json.dumps({"P-101": "release", "P-102": " HOLD", "P-103": "Hold", "notify_on_mismatch": "Coordinator"})

            def stream(payload):
                sent.append(json.dumps(payload))
                chunk = json.dumps({"choices": [{"delta": {"content": answer}}]}).encode()
                return iter([b"data: " + chunk + b"\n\n", b"data: [DONE]\n\n"])

            ready = {"lifecycle": "ready", "backend_mode": "llama-server", "gguf_path": None,
                     "active_plan": {"gpu_layers": 28, "moe_offload_pattern": None}}
            with (patch.object(eng, "stop"), patch.object(eng, "launch", return_value=ready),
                  patch.object(eng, "stream_chat_completions", side_effect=stream)):
                report, saved = run_vision_eval(eng, "qwen2.5-coder-7b", personal_case=report_card.print_shop_case(),
                                                case_id=report_card.PRINT_SHOP, loose=True,
                                                evals_root=Path(td) / "evals")
            self.assertTrue(report["passed"], report.get("error"))
            self.assertEqual(report["case_id"], report_card.PRINT_SHOP)
            for value in ('"RELEASE"', '"coordinator"'):
                self.assertNotIn(value, sent[0])
            # Rebuild from the saved file alone, as after a restart.
            card = report_card.build(json.loads(saved.read_text(encoding="utf-8")),
                                     current_revision=report_card.revision(report_card.print_shop_case()))
            self.assertEqual((card["outcome"], card["passed"], card["attempted"], card["stale"]), ("passed", 4, 4, False))

            server, _ = create_server(port=0, engine=eng, spaces_root=Path(td) / "spaces")
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                with (patch("vulcaris.server.list_eval_reports", return_value=[json.loads(saved.read_text("utf8"))]),
                      urllib.request.urlopen(f"http://127.0.0.1:{server.server_port}/api/cases") as r):
                    cases = json.load(r)["cases"]
            finally:
                server.shutdown()
                server.server_close()
            shop = next(c for c in cases if c["id"] == report_card.PRINT_SHOP)
            self.assertFalse(shop["vision"])
            self.assertEqual(shop["runs"][0]["card"]["outcome"], "passed")
            self.assertEqual(shop["runs"][0]["card"]["memory"]["label"], card["memory"]["label"])


if __name__ == "__main__":
    unittest.main()
