"""Corrections as local checks: approval, comparison rules, versions, Space scope and runs."""
import json
import os
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import patch

from vulcaris import corrections
from vulcaris.engine import BenchEngine
from vulcaris.sample_packs import instantiate_sample_space
from vulcaris.server import create_server
from vulcaris.spaces import load_space, remove_source_from_space
from vulcaris.storage import BenchConfig
from tests.test_core import _mock_hw

QUESTION = "Which print jobs can start today? Give a verdict for P-102."
PASSAGE = "No rush order may start before the deposit clears."


def payload(**kw):
    base = {"question": QUESTION, "field": "P-102 verdict", "expected": "HOLD", "wrong": "RELEASE",
            "rule": "same_text", "files": ["02-Deposits-SOP.txt", "05-Private-ledger.csv"],
            "excerpt": {"source": "02-Deposits-SOP.txt", "page": 1, "text": PASSAGE}, "approved": True}
    base.update(kw)
    return base


def reply(text):
    chunk = json.dumps({"choices": [{"delta": {"content": text}}]}).encode()
    return iter([b"data: " + chunk + b"\n\n", b"data: [DONE]\n\n"])


class CompareTests(unittest.TestCase):
    def test_known_wrong_corrected_and_formatting_differences(self):
        cases = [
            ("RELEASE", "HOLD", "same_text", False, "Expected “HOLD”. The answer said “RELEASE”."),
            ("HOLD", "HOLD", "same_text", True, "Same words."),
            (" hold. ", "HOLD", "same_text", True, "Same words, written as"),
            ("Hold", "HOLD", "exact", False, "this check requires exact text"),
            ("$1,200.00", "1200", "number", True, "Same number, written as"),
            ("1200", "1,200", "number", True, "Same number"),
            ("about 12", "12", "number", False, "not a single number"),
            ("1300", "1200", "number", False, "Expected 1200."),
            ("the Coordinator.", "coordinator", "includes", True, "expected words"),
            ("coordinators", "coordinator", "includes", False, "does not include"),
            (None, "HOLD", "same_text", False, "no value"),
        ]
        for got, want, rule, ok, reason in cases:
            with self.subTest(got=got, rule=rule):
                passed, why = corrections.compare(got, want, rule, "P-102 verdict")
                self.assertEqual(passed, ok)
                self.assertIn(reason, why)

    def test_reads_the_field_from_prose_fences_and_loose_keys(self):
        version = {"field": "P-102 verdict", "expected": "HOLD", "rule": "same_text"}
        for answer in ('{"P-102 verdict": "hold"}', '```json\n{"p-102  VERDICT": "HOLD"}\n```',
                       'Here you go: {"P-102 verdict": "HOLD"} Thanks.'):
            self.assertTrue(corrections.explain(answer, version)["passed"], answer)
        missing = corrections.explain("P-102 should be held.", version)
        self.assertFalse(missing["passed"])
        self.assertIn("not a JSON object", missing["reason"])
        other = corrections.explain('{"P-101 verdict": "HOLD"}', version)
        self.assertIn("no value", other["reason"])


class CorrectionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.env = patch.dict(os.environ, {"VULCARIS_HOME": str(self.root / "home")})
        self.env.start()
        self.spaces = self.root / "spaces"
        self.sid = instantiate_sample_space("daily-sop", base_dir=self.spaces)["space"]["id"]

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def space(self):
        return load_space(self.sid, base_dir=self.spaces)

    def test_save_needs_approval_a_real_passage_and_a_rule_that_rejects_the_wrong_answer(self):
        for bad, message in (
            ({"approved": False}, "Confirm that you checked"),
            ({"excerpt": {"source": "02-Deposits-SOP.txt", "page": 1, "text": "Rush jobs may start early."}},
             "Copy the passage exactly"),
            ({"excerpt": {"source": "01-Orders-SOP.txt", "page": 1, "text": "Mark missing approvals HOLD"}},
             "files sent with this check"),
            ({"wrong": "hold"}, "would accept the wrong answer"),
            ({"rule": "number"}, "single number"),
            ({"files": ["Missing.txt"]}, "not a text file in this Space"),
            ({"field": ""}, "what to check"),
        ):
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                corrections.save(payload(**bad), self.space())
        record = corrections.save(payload(), self.space())
        view = corrections.view(record, self.space())
        self.assertEqual((view["version"], view["field"], view["expected"], view["review"]),
                         (1, "P-102 verdict", "HOLD", []))
        self.assertEqual(view["files"], ["02-Deposits-SOP.txt", "05-Private-ledger.csv"])
        # The correct value and the recorded wrong answer never reach the model.
        case = corrections.case_for_version(corrections.current(record))
        self.assertNotIn("HOLD", case["prompt"] + view["model_prompt"])
        self.assertNotIn("RELEASE", case["prompt"] + view["model_prompt"])
        self.assertIn('["P-102 verdict"]', view["model_prompt"])

    def test_chat_correction_keeps_its_own_file_copy_and_lists_outside_spaces(self):
        sources = [{"name": "notes.txt", "kind": "document", "pages": ["The deposit for P-102 is due Friday."]},
                   {"name": "photo.png", "kind": "image", "content": "data:image/png;base64,AAAA"}]
        record = corrections.save(payload(files=None, sources=sources, question="When is the P-102 deposit due?",
                                          field="due day", expected="Friday", wrong="Monday",
                                          excerpt={"source": "notes.txt", "page": 1, "text": "due Friday"}))
        view = corrections.view(record)
        self.assertEqual((view["space_id"], view["files"], view["review"]), (None, ["notes.txt"], []))
        self.assertEqual([c["id"] for c in corrections.listing(None)], [record["id"]])
        self.assertEqual(corrections.listing(self.sid, self.space()), [])
        no_files = corrections.save(payload(files=None, sources=[], excerpt=None))
        self.assertEqual(corrections.view(no_files)["files"], [])

    def test_edits_add_versions_and_old_runs_are_outdated(self):
        record = corrections.save(payload(), self.space())
        runs = corrections.runs_dir(record["id"])
        runs.mkdir(parents=True)
        v1 = corrections.current(record)
        (runs / "a.json").write_text(json.dumps({
            "case_id": corrections.PREFIX + record["id"], "model_id": "m", "model_name": "M",
            "answer": '{"P-102 verdict": "HOLD"}', "checks": {"P-102 verdict": True}, "passed": True,
            "correction_revision": v1["revision"], "correction_version": 1}), encoding="utf-8")
        self.assertFalse(corrections.view(record, self.space())["runs"][0]["stale"])
        with self.assertRaisesRegex(ValueError, "Nothing changed"):
            corrections.revise(record["id"], payload(), self.space())
        record = corrections.revise(record["id"], payload(expected="HOLD until paid", rule="includes",
                                                          wrong="RELEASE"), self.space())
        view = corrections.view(record, self.space())
        self.assertEqual([h["version"] for h in view["history"]], [2, 1])
        card = view["runs"][0]
        self.assertTrue(card["stale"])
        self.assertIn("version 1", card["evidence"])
        self.assertEqual(card["checks"][0]["expected"], "HOLD")  # scored against its own version
        self.assertIsNone(view["comparison"])

    def test_changed_or_removed_space_file_needs_review_and_space_deletion_removes_it(self):
        record = corrections.save(payload(), self.space())
        sp = self.space()
        for source in sp["sources"]:
            if source["name"] == "02-Deposits-SOP.txt":
                source["pages"] = ["Rush orders may start once the proof is approved."]
        reasons = corrections.view(record, sp)["review"]
        self.assertEqual(len(reasons), 1)
        self.assertIn("changed in this Space", reasons[0])
        self.assertIn("linked passage is no longer there", reasons[0])
        remove_source_from_space(self.sid, "05-Private-ledger.csv", base_dir=self.spaces)
        self.assertIn("05-Private-ledger.csv was removed from this Space.",
                      corrections.view(record, self.space())["review"])
        # Space scope: listed only in its Space, never in plain chat.
        self.assertEqual([c["id"] for c in corrections.listing(self.sid, self.space())], [record["id"]])
        self.assertEqual(corrections.listing(None), [])
        other = instantiate_sample_space("daily-sop", base_dir=self.spaces)["space"]
        with self.assertRaisesRegex(ValueError, "another Space"):
            corrections.revise(record["id"], payload(expected="Hold"), other)
        self.assertEqual(corrections.delete_for_space(self.sid), 1)
        self.assertFalse((corrections.runs_dir(record["id"]).parent).exists())

    def test_server_saves_runs_two_models_and_keeps_results_out_of_shared_history(self):
        engine = BenchEngine(hardware=_mock_hw(16, 32), config=BenchConfig(models_dir=str(self.root)))
        server, _ = create_server(port=0, engine=engine, spaces_root=self.spaces)
        base = f"http://127.0.0.1:{server.server_port}"
        threading.Thread(target=server.serve_forever, daemon=True).start()

        def call(path, body=None):
            req = urllib.request.Request(base + path, data=None if body is None else json.dumps(body).encode(),
                                         headers={"Content-Type": "application/json", "Origin": base})
            try:
                with urllib.request.urlopen(req) as r:
                    return r.status, json.load(r)
            except urllib.error.HTTPError as e:
                return e.code, json.load(e)

        sent = []
        answers = iter(['{"P-102 verdict": "RELEASE"}', '{"P-102 verdict": "hold."}'])

        def stream(body):
            sent.append(json.dumps(body))
            return reply(next(answers))

        ready = {"lifecycle": "ready", "backend_mode": "llama-server", "gguf_path": None,
                 "active_plan": {"gpu_layers": 28, "moe_offload_pattern": None}}
        try:
            code, made = call("/api/corrections", {"action": "save", "space_id": self.sid, **payload()})
            self.assertEqual(code, 200, made)
            case_id = made["case_id"]
            with (patch.object(engine, "stop"), patch.object(engine, "launch", return_value=ready),
                  patch.object(engine, "stream_chat_completions", side_effect=stream)):
                _, first = call("/api/cases/run", {"case_id": case_id, "model_id": "qwen2.5-coder-7b"})
                _, second = call("/api/cases/run", {"case_id": case_id, "model_id": "qwen3-30b-a3b"})
            self.assertEqual(first["card"]["outcome"], "failed")
            self.assertIn("The answer said “RELEASE”", first["card"]["explanation"]["reason"])
            self.assertEqual(second["card"]["outcome"], "passed")
            self.assertIn("Same words", second["card"]["explanation"]["reason"])
            self.assertTrue(all('"HOLD"' not in s and "RELEASE" not in s for s in sent))
            _, view = call("/api/corrections/" + made["id"])
            self.assertEqual(len(view["runs"]), 2)
            self.assertEqual(view["comparison"]["verdict"], "one_passes")
            # Results stay with the correction, outside ordinary benchmark history and sharing.
            _, evals = call("/api/evals")
            self.assertEqual(evals["evals"], [])
            _, listed = call("/api/corrections?space_id=" + self.sid)
            self.assertEqual([c["id"] for c in listed["corrections"]], [made["id"]])
            _, plain = call("/api/corrections")
            self.assertEqual(plain["corrections"], [])
            with patch("vulcaris.server.AIRLOCK") as airlock:
                airlock.ephemeral_mode = True
                airlock.locked = False
                code, err = call("/api/corrections", {"action": "save", "space_id": self.sid, **payload()})
            self.assertEqual(code, 400)
            self.assertIn("Private conversations save nothing", err["error"])
            req = urllib.request.Request(base + "/api/spaces/" + self.sid, method="DELETE", headers={"Origin": base})
            urllib.request.urlopen(req).close()
            code, gone = call("/api/corrections/" + made["id"])
            self.assertEqual(code, 400)
            self.assertIn("no longer on this PC", gone["error"])
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
