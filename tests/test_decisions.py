"""Owner decisions in Private Spaces: evidence, approval, changed sources and isolation."""
import json
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path

from vulcaris import decisions
from vulcaris.engine import BenchEngine
from vulcaris.sample_packs import instantiate_sample_space
from vulcaris.server import create_server
from vulcaris.spaces import add_source_to_space, delete_space, load_space, remove_source_from_space
from vulcaris.storage import BenchConfig
from tests.test_core import _mock_hw

FINANCE = "No rush order may start before the deposit clears."
PRESS = "For rush jobs with a written proof, start production while Finance chases the deposit."
RULE = "A rush order still requires a cleared deposit before setup."
EVIDENCE = [{"source": "02-Deposits-SOP.txt", "page": 1, "excerpt": FINANCE, "role": "relied_on"},
            {"source": "03-Press-MOP.txt", "page": 1, "excerpt": "  for rush jobs with a written proof, START production "
             "while Finance chases the deposit. ", "role": "overridden"}]


class DecisionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.sid = instantiate_sample_space("daily-sop", base_dir=self.root)["space"]["id"]

    def tearDown(self):
        self.tmp.cleanup()

    def record(self, **kw):
        sp = decisions.add(self.sid, rule=RULE, evidence=EVIDENCE, rationale="Finance controls.", base_dir=self.root, **kw)
        return sp, sp["decisions"][0]

    def act(self, d, action, **kw):
        return decisions.update(self.sid, d["id"], action, base_dir=self.root, **kw)

    def test_owner_records_both_passages_and_approves(self):
        sp, d = self.record()
        self.assertEqual((d["label"], d["status"], d["origin"], d["current"]), ("D-1", "draft", "owner", False))
        self.assertEqual([e["role"] for e in d["evidence"]], ["relied_on", "overridden"])
        self.assertIsNone(decisions.prompt_block(load_space(self.sid, self.root)))
        d = self.act(d, "approve")["decisions"][0]
        self.assertTrue(d["current"])
        block = decisions.prompt_block(load_space(self.sid, self.root))
        self.assertIn("D-1: " + RULE, block["text"])
        self.assertIn("Based on 02-Deposits-SOP.txt p. 1", block["text"])
        self.assertIn("Overrides 03-Press-MOP.txt p. 1", block["text"])
        self.assertIn("[Decision D-1]", block["text"])

    def test_same_timestamp_lists_the_later_decision_first(self):
        from unittest import mock
        with mock.patch("vulcaris.decisions.time.time", return_value=1000.0):
            self.record()
            sp = decisions.add(self.sid, rule="Hold P-103 until approval.", base_dir=self.root,
                               evidence=[{"source": "01-Orders-SOP.txt", "page": 1, "excerpt": "Mark missing approvals HOLD"}])
        self.assertEqual([d["label"] for d in sp["decisions"]], ["D-2", "D-1"])

    def test_passages_must_come_from_this_space(self):
        for bad in ([], [{"source": "02-Deposits-SOP.txt", "page": 1, "excerpt": "Rush orders may start anytime."}],
                    [{"source": "missing.txt", "page": 1, "excerpt": FINANCE}],
                    [{"source": "02-Deposits-SOP.txt", "page": 2, "excerpt": FINANCE}]):
            with self.assertRaises(ValueError):
                decisions.add(self.sid, rule=RULE, evidence=bad, base_dir=self.root)

    def test_model_suggestion_needs_owner_words_and_passages(self):
        sp = decisions.add(self.sid, rule="Rush jobs can skip the deposit.", evidence=[], suggested=True, base_dir=self.root)
        d = sp["decisions"][0]
        self.assertEqual((d["status"], d["origin"]), ("suggested", "model"))
        with self.assertRaisesRegex(ValueError, "Link at least one passage"):
            self.act(d, "approve")
        with self.assertRaisesRegex(ValueError, "own words"):
            self.act(d, "approve", evidence=EVIDENCE)
        d = self.act(d, "approve", rule=RULE, evidence=EVIDENCE)["decisions"][0]
        self.assertEqual((d["status"], d["origin"], d["suggested_by_model"]), ("approved", "owner", True))

    def test_revising_or_retiring_keeps_history_and_stops_use(self):
        _, d = self.record()
        self.act(d, "approve")
        d = self.act(d, "revise", rule="Rush orders need a cleared deposit and written proof.")["decisions"][0]
        self.assertEqual(d["status"], "draft")
        self.assertEqual(d["history"][-1]["previous_rule"], RULE)
        self.assertIsNone(decisions.prompt_block(load_space(self.sid, self.root)))
        self.act(d, "approve")
        d = self.act(d, "retire")["decisions"][0]
        self.assertEqual(d["status"], "retired")
        self.assertEqual(d["rationale"], "Finance controls.")
        self.assertIsNone(decisions.prompt_block(load_space(self.sid, self.root)))

    def test_changed_source_flags_review_and_withholds_until_reapproved(self):
        _, d = self.record()
        self.act(d, "approve")
        remove_source_from_space(self.sid, "03-Press-MOP.txt", self.root)
        d = decisions.view(load_space(self.sid, self.root))[0]
        self.assertEqual(d["review"], ["03-Press-MOP.txt was removed from this Space."])
        self.assertFalse(d["current"])
        self.assertEqual(d["rationale"], "Finance controls.")
        self.assertIsNone(decisions.prompt_block(load_space(self.sid, self.root)))

        changed = (b"Print shop | Press setup method of procedure | Revised\n"
                   b"08:15 - The press lead matches the ticket revision. Rush jobs wait for CLEARED like every job.")
        add_source_to_space(self.sid, name="03-Press-MOP.txt", raw_bytes=changed, base_dir=self.root)
        d = decisions.view(load_space(self.sid, self.root))[0]
        self.assertEqual(d["review"], ["03-Press-MOP.txt page 1 changed. The linked passage is no longer there."])
        with self.assertRaisesRegex(ValueError, "passage is gone"):
            self.act(d, "approve")
        new = [EVIDENCE[0], {"source": "03-Press-MOP.txt", "page": 1, "excerpt": "Rush jobs wait for CLEARED like every job.",
                             "role": "relied_on"}]
        d = self.act(d, "approve", evidence=new)["decisions"][0]
        self.assertTrue(d["current"])
        self.assertIn("after review", d["history"][-1]["note"])
        self.assertEqual(d["history"][-1]["previous_evidence"][1]["role"], "overridden")

    def test_changed_page_with_passage_still_present_can_be_reapproved(self):
        _, d = self.record()
        self.act(d, "approve")
        remove_source_from_space(self.sid, "02-Deposits-SOP.txt", self.root)
        add_source_to_space(self.sid, name="02-Deposits-SOP.txt",
                            raw_bytes=("Finance SOP v2\n" + FINANCE + " Weekend jobs follow the same rule.").encode(),
                            base_dir=self.root)
        d = decisions.view(load_space(self.sid, self.root))[0]
        self.assertEqual(d["review"], ["02-Deposits-SOP.txt page 1 changed."])
        self.assertTrue(self.act(d, "approve")["decisions"][0]["current"])

    def test_decisions_are_scoped_to_their_space_and_deleted_with_it(self):
        _, d = self.record()
        other = instantiate_sample_space("daily-sop", base_dir=self.root)["space"]["id"]
        self.assertEqual(decisions.view(load_space(other, self.root)), [])
        with self.assertRaisesRegex(ValueError, "not found"):
            decisions.update(other, d["id"], "approve", base_dir=self.root)
        self.assertTrue(delete_space(self.sid, self.root))
        self.assertFalse(any(self.root.rglob(f"{self.sid}*")))
        self.assertNotIn(RULE, "".join(p.read_text("utf8") for p in self.root.glob("*.json")))

    def test_server_returns_review_state_and_sends_only_current_decisions(self):
        _, d = self.record()
        self.act(d, "approve")
        engine = BenchEngine(hardware=_mock_hw(8, 12), config=BenchConfig(models_dir=str(self.root)))
        server, _ = create_server(port=0, engine=engine, spaces_root=self.root)
        base = f"http://127.0.0.1:{server.server_port}"
        threading.Thread(target=server.serve_forever, daemon=True).start()

        def post(path, body):
            req = urllib.request.Request(base + path, data=json.dumps(body).encode(),
                                         headers={"Content-Type": "application/json", "Origin": base})
            with urllib.request.urlopen(req) as r:
                return json.load(r)

        try:
            got = post("/api/spaces/retrieve", {"space_id": self.sid, "query": "rush deposit", "token_budget": 4000})
            self.assertIn("D-1: " + RULE, got["decisions"]["text"])
            self.assertEqual((got["decisions"]["used"], got["decisions"]["withheld"]), (["D-1"], []))
            self.assertNotIn("Owner decisions", [p["name"] for p in got["pages"]])
            post("/api/spaces/sources/remove", {"space_id": self.sid, "name": "02-Deposits-SOP.txt"})
            with urllib.request.urlopen(base + "/api/spaces/" + self.sid) as r:
                self.assertFalse(json.load(r)["decisions"][0]["current"])
            got = post("/api/spaces/retrieve", {"space_id": self.sid, "query": "rush deposit", "token_budget": 4000})
            self.assertNotIn("text", got["decisions"])
            self.assertEqual(got["decisions"]["withheld"], ["D-1"])
            added = post("/api/spaces/decisions", {"space_id": self.sid, "action": "add", "rule": "Hold P-103 until approval.",
                                                   "evidence": [{"source": "01-Orders-SOP.txt", "page": 1,
                                                                 "excerpt": "Mark missing approvals HOLD"}]})
            self.assertEqual([d["label"] for d in added["decisions"]], ["D-2", "D-1"])
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
