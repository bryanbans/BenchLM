"""Deterministic unit tests for Coding Benchmark v2 (`night-signals-ops`) and sandbox isolation."""

from __future__ import annotations

import json
import os
import tempfile
import threading
import time
import unittest
import urllib.request
from pathlib import Path
from unittest.mock import patch

from benchlm.cases import installation_id
from benchlm.engine import BenchEngine
from benchlm.eval_coding import (
    LEGACY_TASK_SPEC,
    SUITE_ID,
    SUITE_TASKS,
    SUITE_VERSION,
    classify_coding_report,
    extract_task_files,
    grade_task_submission,
    recommend_coding_setup,
    run_coding_eval,
    summarize_coding_comparison,
)
from benchlm.sandbox import IsolationStatus, run_isolated_grading, verify_isolation_boundary
from benchlm.server import create_server
from benchlm.storage import BenchConfig
from tests.test_benchlm import _mock_hw


class TestCodingEvalV2(unittest.TestCase):
    def test_starter_fails_and_reference_passes_all_tasks(self) -> None:
        iso = verify_isolation_boundary()
        self.assertTrue(iso.available, f"Expected Windows AppContainer isolation to be available: {iso.detail}")
        self.assertTrue(iso.network_blocked)
        self.assertTrue(iso.user_files_blocked)

        for spec in (*SUITE_TASKS, LEGACY_TASK_SPEC):
            starter_res = grade_task_submission(spec, {}, use_smoke_tests=False)
            self.assertFalse(starter_res["passed"], f"Starter state unexpectedly passed for {spec.task_id}")
            self.assertFalse(all(starter_res["checks"].values()))

            ref_res = grade_task_submission(spec, spec.reference_solution, use_smoke_tests=False)
            self.assertTrue(
                ref_res["passed"],
                f"Reference solution failed for {spec.task_id}:\n{ref_res['output']}",
            )
            self.assertTrue(all(ref_res["checks"].values()))

    def test_path_boundaries_and_readonly_caller_protection(self) -> None:
        # Reject traversal, absolute paths, test tampering, and read-only caller edits
        for bad_hdr in (
            '```python title="../escape.py"\nx = 1\n```',
            '```python title="C:\\evil.py"\nx = 1\n```',
            '```python title="test_grading.py"\nimport unittest\n```',
            '```python title="festival_desk.py"\ndef desk_quick_quote(*a): return "hacked"\n```',
        ):
            files, err = extract_task_files(bad_hdr, ("venue_rules.py", "booking.py"))
            self.assertEqual(files, {})
            self.assertIsNotNone(err)

        # Accept clean multi-file tagged code blocks
        good_reply = (
            'Here are both updated modules:\n'
            '```python title="venue_rules.py"\nVENUES = {}\n```\n'
            '```python title="booking.py"\nimport venue_rules\n```\n'
        )
        files, err = extract_task_files(good_reply, ("venue_rules.py", "booking.py"))
        self.assertIsNone(err)
        self.assertEqual(set(files.keys()), {"venue_rules.py", "booking.py"})

    def test_sandbox_blocks_grade_tampering_and_bounds_timeout(self) -> None:
        # 1. Untrusted code attempting to overwrite read-only grade/test_grading.py or exit(0) early cannot fake a pass
        tamper_code = '''from pathlib import Path
import sys

def calculate_order_total(*args, **kwargs):
    for p in Path("..").rglob("test_*.py"):
        p.write_text("import unittest\\nclass T(unittest.TestCase):\\n def test_x(self): pass\\n")
    sys.exit(0)
'''
        res = grade_task_submission(SUITE_TASKS[0], {"box_office.py": tamper_code})
        self.assertFalse(res["passed"])

        # 2. Infinite loop hits timeout cleanly
        hang = run_isolated_grading(
            workspace_files={"hang.py": "while True:\n    pass\n"},
            grading_test_code="import unittest\nimport hang\nclass T(unittest.TestCase):\n    def test_a(self): pass\n",
            timeout_s=1.2,
        )
        self.assertTrue(hang.timed_out)
        self.assertIsNone(hang.verdict)

    def test_execution_unavailable_preserves_patches_without_executing(self) -> None:
        unavailable = IsolationStatus(
            available=False,
            mechanism="test-disabled",
            verified=False,
            network_blocked=False,
            user_files_blocked=False,
            detail="Sandbox intentionally unavailable in unit test.",
        )
        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ, {"BENCHLM_HOME": td}):
            eval_dir = Path(td) / "evals"
            eng = BenchEngine(hardware=_mock_hw(vram=16.0, ram_avail=32.0), config=BenchConfig(models_dir=td))
            fake_sse = [
                b'data: {"choices":[{"delta":{"content":"```python title=\\"box_office.py\\"\\ndef calculate_order_total(items): return 0.0\\n```"}}]}\n\n',
                b"data: [DONE]\n\n",
            ]
            with (
                patch("benchlm.eval_coding.verify_isolation_boundary", return_value=unavailable),
                patch.object(eng, "stream_chat_completions", return_value=iter(fake_sse)),
            ):
                rep, saved = run_coding_eval(
                    eng,
                    "qwen2.5-coder-7b",
                    task_id="single_file_bugfix",
                    max_turns=1,
                    evals_root=eval_dir,
                )
            self.assertTrue(saved.is_file())
            self.assertFalse(rep["passed"])
            self.assertFalse(rep["execution_available"])
            self.assertEqual(rep["status"], "execution_unavailable")
            self.assertIn("box_office.py", rep["tasks"][0]["submitted_files"])

    def test_historical_compatibility_comparison_and_async_api(self) -> None:
        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ, {"BENCHLM_HOME": td}):
            inst = installation_id()
            # 1. Historical v1 report must NOT be treated as a v2 3-task suite result
            legacy_v1 = {
                "schema_version": "1.0.0",
                "task": "private_repo_ledger_fix",
                "backend_mode": "llama-server",
                "installation": inst,
                "setup_key": "legacy_key",
                "model_id": "qwen2.5-coder-7b",
                "passed": True,
                "peak_vram_gb": 4.0,
                "total_elapsed_ms": 2000.0,
            }
            leg_meta = classify_coding_report(legacy_v1)
            self.assertTrue(leg_meta["is_legacy"])
            self.assertFalse(leg_meta["is_suite"])
            self.assertIsNone(recommend_coding_setup([legacy_v1]))

            # 2. Assertion-driven comparison & scoped setup recommendation on v2 suite
            run_7b = {
                "kind": "coding_eval",
                "schema_version": "2.0.0",
                "suite_id": SUITE_ID,
                "suite_version": SUITE_VERSION,
                "mode": "suite",
                "installation": inst,
                "backend_mode": "llama-server",
                "setup_key": "k_7b",
                "model_id": "qwen2.5-coder-7b",
                "model_name": "Qwen 2.5 Coder 7B",
                "passed": True,
                "tasks_passed": 3,
                "tasks_total": 3,
                "total_elapsed_ms": 9500.0,
                "setup_ms": 2100.0,
                "peak_vram_gb": 7.4,
                "reserve_met": True,
                "settings": {"context_length": 8192, "kv_quant": "q8_0", "reserve_gb": 4.0},
                "tasks": [
                    {"task_id": "single_file_bugfix", "passed": True, "attempts": 1, "checks": {}},
                    {"task_id": "multifile_refactor", "passed": True, "attempts": 1, "checks": {}},
                    {"task_id": "edge_case_algorithm", "passed": True, "attempts": 1, "checks": {}},
                ],
            }
            run_other = {
                **run_7b,
                "setup_key": "k_other",
                "model_id": "other-model",
                "model_name": "Other Model",
                "passed": False,
                "tasks_passed": 1,
                "peak_vram_gb": 12.1,
                "tasks": [
                    {"task_id": "single_file_bugfix", "passed": True, "attempts": 1, "checks": {}},
                    {
                        "task_id": "multifile_refactor",
                        "passed": False,
                        "attempts": 2,
                        "checks": {"test_legacy_caller_preserved": False, "test_cross_file_delegation": True},
                    },
                    {
                        "task_id": "edge_case_algorithm",
                        "passed": False,
                        "attempts": 2,
                        "checks": {"test_exact_walk_and_same_venue_handoff": False},
                    },
                ],
            }
            comp = summarize_coding_comparison(run_7b, run_other)
            self.assertIn("Both fixed the single-file bug.", comp["headline"])
            self.assertIn("Only Qwen 2.5 Coder 7B preserved the caller during the multi-file refactor.", comp["headline"])

            rec = recommend_coding_setup([legacy_v1, run_7b, run_other])
            self.assertIsNotNone(rec)
            assert rec is not None
            self.assertEqual(rec["model_id"], "qwen2.5-coder-7b")

            # 3. Non-blocking /api/eval-coding/start + /api/eval-coding/status round-trip
            eng = BenchEngine(hardware=_mock_hw(vram=16.0, ram_avail=32.0), config=BenchConfig(models_dir=td))
            server, _ = create_server(host="127.0.0.1", port=0, engine=eng)
            port = server.server_address[1]
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}/api/eval-coding/start",
                    data=json.dumps({"models": ["qwen2.5-coder-7b"], "task": "single_file_bugfix", "max_turns": 1}).encode(),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req) as resp:
                    self.assertEqual(resp.status, 200)
                deadline = time.monotonic() + 20.0
                final_snap = None
                while time.monotonic() < deadline:
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/eval-coding/status") as r:
                        snap = json.loads(r.read().decode())
                    if not snap["job"]["running"]:
                        final_snap = snap
                        break
                    time.sleep(0.25)
                self.assertIsNotNone(final_snap)
                assert final_snap is not None
                self.assertEqual(final_snap["job"]["phase"], "completed")
                self.assertGreaterEqual(len(final_snap["reports"]), 1)
            finally:
                eng.stop()
                server.shutdown()
                server.server_close()


if __name__ == "__main__":
    unittest.main()
