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

    def test_empty_or_cut_off_reply_is_not_scored_as_wrong(self):
        for extra in ({"answer": ""}, {"truncated": True}):
            raw = run(json.dumps(GOOD))
            raw.update(extra)
            self.assertEqual(report_card.build(raw)["outcome"], "incomplete")

    def test_reasoning_that_hits_the_reply_limit_is_recorded_and_not_scored(self):
        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ, {"VULCARIS_HOME": td}):
            eng = BenchEngine(hardware=_mock_hw(16, 32), config=BenchConfig(models_dir=td))
            sent = []

            def stream(payload):
                sent.append(payload)
                think = json.dumps({"choices": [{"delta": {"reasoning_content": "Let me think..."}}]}).encode()
                stop = json.dumps({"choices": [{"delta": {}, "finish_reason": "length"}]}).encode()
                return iter([b"data: " + think + b"\n\n", b"data: " + stop + b"\n\n", b"data: [DONE]\n\n"])

            ready = {"lifecycle": "ready", "backend_mode": "llama-server", "gguf_path": None,
                     "active_plan": {"gpu_layers": 28, "moe_offload_pattern": None}}
            with (patch.object(eng, "stop"), patch.object(eng, "launch", return_value=ready),
                  patch.object(eng, "stream_chat_completions", side_effect=stream)):
                report, _ = run_vision_eval(eng, "qwen2.5-coder-7b", personal_case=report_card.print_shop_case(),
                                            case_id=report_card.PRINT_SHOP, loose=True, evals_root=Path(td) / "evals")
            self.assertGreaterEqual(sent[0]["max_tokens"], 4096)
            self.assertTrue(report["truncated"])
            self.assertEqual(report["checks"], {})
            card = report_card.build(report)
            self.assertEqual(card["outcome"], "incomplete")
            self.assertIn("still reasoning", card["next_action"])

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


def card(model, answer=None, **extra):
    return report_card.build(run(answer, model_id=model, model_name=model, **extra))


class ComparisonTests(unittest.TestCase):
    good, miss = json.dumps(GOOD), json.dumps(dict(GOOD, **{"P-102": "RELEASE"}))

    def test_faster_candidate_that_misses_a_check_cannot_win(self):
        slow = card("Big", self.good, total_elapsed_ms=30000.0, peak_vram_gb=12.0)
        fast = card("Small", self.miss, total_elapsed_ms=5000.0, peak_vram_gb=3.0)
        for a, b in ((slow, fast), (fast, slow)):
            result = report_card.compare(a, b)
            self.assertEqual((result["verdict"], result["preferred"]), ("one_passes", "Big"))
            self.assertIn("Small missed P-102", result["headline"])
            self.assertIn("outweighs any speed", result["headline"])
        self.assertIn("Model: Big → Small", report_card.compare(slow, fast)["changes"])

    def test_neither_passes_shows_both_misses(self):
        other = card("B", json.dumps(dict(GOOD, **{"P-102": "RELEASE", "P-103": "RELEASE"})))
        result = report_card.compare(card("A", self.miss), other)
        self.assertEqual((result["verdict"], result["preferred"]), ("neither_passes", None))
        for text in ("A missed P-102 (3 of 4)", "B missed P-102, P-103 (2 of 4)", "Both missed P-102"):
            self.assertIn(text, result["headline"])

    def test_both_pass_keeps_ties_and_unknowns_visible(self):
        tie = report_card.compare(card("A", self.good), card("B", self.good, total_elapsed_ms=9200.0, peak_vram_gb=6.3))
        self.assertEqual((tie["verdict"], tie["preferred"]), ("both_pass", None))
        self.assertIn("about the same", tie["headline"])
        self.assertIn("neither is clearly cheaper", tie["headline"])
        self.assertIn("One run each", tie["notes"][0])

        cheap = report_card.compare(card("A", self.good), card("B", self.good, total_elapsed_ms=6000.0, peak_vram_gb=3.0))
        self.assertEqual(cheap["preferred"], "B")
        self.assertIn("B used less GPU memory", cheap["headline"])

        unknown = report_card.compare(card("A", self.good, peak_vram_gb=None),
                                      card("B", self.good, peak_vram_gb=3.0, total_elapsed_ms=6000.0))
        self.assertIn("memory is not compared", unknown["headline"])

        mixed = report_card.compare(card("A", self.good, total_elapsed_ms=6000.0, peak_vram_gb=9.0),
                                    card("B", self.good, peak_vram_gb=3.0))
        self.assertIsNone(mixed["preferred"])

        squeezed = report_card.compare(card("A", self.good, peak_vram_gb=3.0, reserve_met=False), card("B", self.good))
        self.assertEqual(squeezed["preferred"], "B")
        self.assertIn("exceeded your memory reserve", squeezed["headline"])

    def test_unfinished_stale_imported_and_mismatched_runs_are_not_compared(self):
        done = card("A", self.good)
        cases = {
            "inconclusive": card("B", None, error="Stopped."),
            "not_comparable": card("B", self.good, case_id="other"),
        }
        for verdict, other in cases.items():
            self.assertEqual(report_card.compare(done, other)["verdict"], verdict)
            self.assertIsNone(report_card.compare(done, other)["preferred"])
        self.assertIn("not a wrong answer", report_card.compare(done, cases["inconclusive"])["headline"])
        stale = report_card.build(run(self.good, model_id="B", model_name="B"), current_revision="new")
        self.assertEqual(report_card.compare(done, stale)["verdict"], "not_comparable")
        imported = card("B", self.good, installation="someone-else")
        self.assertFalse(imported["local"])
        self.assertIn("another installation", report_card.compare(done, imported)["headline"])

    def test_same_model_other_settings_names_the_difference(self):
        a = card("M", self.good, settings={"context_length": 8192, "kv_quant": "f16", "reserve_gb": 0})
        b = card("M", self.miss, settings={"context_length": 4096, "kv_quant": "q8_0", "reserve_gb": 0})
        result = report_card.compare(a, b)
        self.assertIn("Context: 8192 → 4096", result["changes"])
        self.assertIn("M (8192 context, F16 cache)", result["headline"])


if __name__ == "__main__":
    unittest.main()
