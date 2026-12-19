import base64
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from vulcaris.cases import (
    export_bundle,
    get_case,
    import_bundle,
    installation_id,
    recommend,
    save_case,
    summarize_case_comparison,
    validate_case,
)
from vulcaris.documents import extract_document, page_preview
from vulcaris.engine import BenchEngine
from vulcaris.eval_coding import run_personal_coding_case
from vulcaris.eval_vision import festival_case, score_answer
from vulcaris.storage import BenchConfig
from tests.test_benchlm import _mock_hw
from tests.isolation import require_isolation
from vulcaris.sandbox import IsolationStatus


class CaseTests(unittest.TestCase):
    def test_pdf_and_variant(self):
        case = festival_case()
        pdf = base64.b64decode(case["sources"][0]["pdf"])
        pages = extract_document("programme.pdf", pdf)["pages"]
        self.assertEqual(len(pages), 2)
        self.assertIn("10 minutes", pages[1])
        self.assertTrue(page_preview(pdf, 2).startswith("data:image/png;base64,"))
        with self.assertRaises(ValueError):
            page_preview(pdf, 3)
        self.assertEqual(case, festival_case())
        self.assertNotEqual(case["sources"][2], festival_case("matinee")["sources"][2])
        ans = {
            "board_time": "18:35",
            "revised_time": "18:25",
            "both_possible": True,
            "room": "unconfirmed",
            "board_source": "Board.png",
            "change_source": "Update.txt, p. 1",
            "walk_source": "Programme.pdf, p. 2",
        }
        checks = score_answer(json.dumps(ans), "matinee")
        self.assertEqual(sum(checks.values()), 6)
        self.assertFalse(checks["both_possible"])

    def test_share_requires_explicit_sources_and_verifies_fingerprint(self):
        case = {
            "name": "private label",
            "prompt": "Find the hidden total",
            "checks": {"total": "42"},
            "sources": [
                {"kind": "document", "name": "private.txt", "pages": ["secret text"]}
            ],
        }
        with (
            tempfile.TemporaryDirectory() as td,
            patch.dict(os.environ, {"VULCARIS_HOME": td}),
        ):
            key = save_case(case)
            summary = export_bundle(key, [])
            self.assertNotIn("private", json.dumps(summary))
            portable = export_bundle(key, [], include_sources=True)
            with (
                tempfile.TemporaryDirectory() as dest,
                patch.dict(os.environ, {"VULCARIS_HOME": dest}),
            ):
                self.assertFalse(import_bundle(summary)["runnable"])
                self.assertTrue(import_bundle(portable)["runnable"])
                self.assertEqual(get_case(key), case)
                portable["case"]["checks"]["total"] = "43"
                with self.assertRaises(ValueError):
                    import_bundle(portable)

    def test_rank_uses_comparable_local_successful_runs_and_headroom(self):
        with (
            tempfile.TemporaryDirectory() as td,
            patch.dict(os.environ, {"VULCARIS_HOME": td}),
        ):
            r = dict(
                passed=True,
                backend_mode="llama-server",
                installation=installation_id(),
                settings={},
                setup_key="a",
                model_id="a",
                peak_vram_gb=5,
                total_elapsed_ms=300,
            )
            rows = [
                r,
                dict(r, model_id="b", setup_key="b", peak_vram_gb=4),
                dict(
                    r,
                    model_id="c",
                    setup_key="c",
                    peak_vram_gb=1,
                    installation="another-pc",
                ),
            ]
            self.assertEqual(recommend(rows)["model_id"], "b")
            rows.append(dict(rows[1], reserve_met=False))
            self.assertEqual(recommend(rows)["model_id"], "a")
            rows.append(dict(r, passed=False))
            self.assertIsNone(recommend(rows))

    def test_personal_coding_case_withholds_assertions_and_exchanges_safely(self):
        unavailable = IsolationStatus(available=False, verified=False, mechanism="test-disabled",
                                      network_blocked=False, user_files_blocked=False, detail="Unavailable")
        with patch("vulcaris.eval_coding.verify_isolation_boundary", return_value=unavailable), \
             patch("vulcaris.eval_coding.run_isolated_grading") as grade:
            self._personal_coding_case(live=False)
            grade.assert_not_called()

    def test_personal_coding_case_grades_hidden_assertions(self):
        require_isolation(self)
        self._personal_coding_case(live=True)

    def _personal_coding_case(self, live):
        # 1. AST & filename boundary checks
        for bad_case in (
            {"kind": "coding", "name": "bad file", "prompt": "fix", "editable_files": ["../evil.py"], "assertions": ["1 == 1"]},
            {"kind": "coding", "name": "test file", "prompt": "fix", "editable_files": ["test_hack.py"], "assertions": ["1 == 1"]},
            {"kind": "coding", "name": "import in check", "prompt": "fix", "assertions": ["import os; 1 == 1"]},
            {"kind": "coding", "name": "no assertion", "prompt": "fix", "assertions": ["x = 42"]},
            {"kind": "coding", "name": "bad syntax", "prompt": "fix", "assertions": ["fn(1 =="]},
        ):
            with self.assertRaises(ValueError):
                validate_case(bad_case)

        coding_case = {
            "kind": "coding",
            "name": "Festival duration parser",
            "prompt": "Write parse_duration(text: str) -> int in duration.py converting '1h 30m' or '45m' to minutes and raising ValueError on negative durations.",
            "editable_files": ["duration.py"],
            "starter_files": [{"name": "duration.py", "content": "def parse_duration(text: str) -> int:\n    return 0\n"}],
            "assertions": [
                "parse_duration('1h 30m') == 90",
                "parse_duration('45m') == 45",
                "raises ValueError: parse_duration('-10m')",
            ],
        }

        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ, {"VULCARIS_HOME": td}):
            key = save_case(coding_case)
            self.assertEqual(get_case(key), coding_case)

            eng = BenchEngine(hardware=_mock_hw(vram=16.0, ram_avail=32.0), config=BenchConfig(models_dir=td))
            captured_prompts = []

            good_code = (
                '```python title="duration.py"\n'
                "def parse_duration(text: str) -> int:\n"
                "    if '-' in text or not text.strip():\n"
                "        raise ValueError('invalid')\n"
                "    total = 0\n"
                "    for part in text.split():\n"
                "        if part.endswith('h'): total += int(part[:-1]) * 60\n"
                "        elif part.endswith('m'): total += int(part[:-1])\n"
                "    return total\n"
                "```"
            )
            partial_code = (
                '```python title="duration.py"\n'
                "def parse_duration(text: str) -> int:\n"
                "    total = 0\n"
                "    for part in text.split():\n"
                "        if part.endswith('h'): total += int(part[:-1]) * 60\n"
                "        elif part.endswith('m'): total += int(part[:-1])\n"
                "    return total\n"
                "```"
            )

            def _fake_stream_good(payload):
                captured_prompts.append(json.dumps(payload["messages"]))
                chunk = json.dumps({"choices": [{"delta": {"content": good_code}}]}).encode()
                return iter([b"data: " + chunk + b"\n\n", b"data: [DONE]\n\n"])

            def _fake_stream_partial(payload):
                chunk = json.dumps({"choices": [{"delta": {"content": partial_code}}]}).encode()
                return iter([b"data: " + chunk + b"\n\n", b"data: [DONE]\n\n"])

            eval_dir = Path(td) / "evals"
            with patch.object(eng, "stream_chat_completions", side_effect=_fake_stream_good):
                rep_good, p1 = run_personal_coding_case(eng, "qwen2.5-coder-7b", coding_case, evals_root=eval_dir)
            with patch.object(eng, "stream_chat_completions", side_effect=_fake_stream_partial):
                rep_part, p2 = run_personal_coding_case(eng, "qwen3-30b-a3b", coding_case, evals_root=eval_dir)

            # Confirm hidden assertion literals ('90', '-10m') were NEVER sent to the model during inference
            self.assertNotIn("== 90", captured_prompts[0])
            self.assertNotIn("-10m", captured_prompts[0])

            self.assertTrue(p1.is_file() and p2.is_file())
            if live:
                self.assertTrue(rep_good["passed"])
                self.assertEqual(sum(rep_good["checks"].values()), 3)
                self.assertFalse(rep_part["passed"])
                self.assertEqual(sum(rep_part["checks"].values()), 2)
                self.assertFalse(rep_part["checks"]["raises ValueError: parse_duration('-10m')"])

                comp = summarize_case_comparison(rep_good, rep_part)
                self.assertIsNotNone(comp)
                assert comp is not None
                self.assertIn("Only Qwen 2.5 Coder 7B Instruct passed: raises ValueError: parse_duration('-10m')", comp["headline"])

            else:
                for report in (rep_good, rep_part):
                    self.assertFalse(report["execution_available"])
                    self.assertFalse(report["passed"])
                    self.assertIn("duration.py", report["submitted_files"])
                    self.assertIn("without executing", report["error"])

            # Default export redacts prompt, starter code, and assertions; include_sources=True verifies fingerprint
            redacted = export_bundle(key, [])
            self.assertNotIn("parse_duration", json.dumps(redacted))
            portable = export_bundle(key, [], include_sources=True)
            with tempfile.TemporaryDirectory() as dest, patch.dict(os.environ, {"VULCARIS_HOME": dest}):
                self.assertFalse(import_bundle(redacted)["runnable"])
                self.assertTrue(import_bundle(portable)["runnable"])
                self.assertEqual(get_case(key), coding_case)
                portable["case"]["assertions"][0] = "parse_duration('1h 30m') == 999"
                with self.assertRaises(ValueError):
                    import_bundle(portable)
