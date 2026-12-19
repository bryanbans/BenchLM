"""Staff copies: rule links, withheld private values, owner approval and staleness."""
import tempfile
import unittest
from pathlib import Path

from vulcaris import decisions, staff_copy
from vulcaris.sample_packs import instantiate_sample_space
from vulcaris.spaces import load_space, remove_source_from_space
from tests.test_decisions import EVIDENCE, RULE

DRAFT = """**Production board for today**

1. P-101: RELEASE. Proof approved and deposit cleared. [Source: 05-Private-ledger.csv, p. 1]
2. P-102: HOLD. Deposit Due (USD): 600, cleared 400. Rush does not skip the deposit. [Decision D-1]
3. P-103: HOLD until written approval of the latest proof. [D1P1]
- At 08:15 print one test sheet. On a mismatch, stop and notify the coordinator. [Source: 03-Press-MOP.txt, p. 1]
---
"""


class StaffCopyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.sid = instantiate_sample_space("daily-sop", base_dir=self.root)["space"]["id"]
        sp = decisions.add(self.sid, rule=RULE, evidence=EVIDENCE, rationale="Margins are thin this month.",
                           base_dir=self.root)
        decisions.update(self.sid, sp["decisions"][0]["id"], "approve", base_dir=self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def make(self, text=DRAFT):
        sp = staff_copy.act(self.sid, "create", {"text": text, "title": "Monday board"}, base_dir=self.root)
        return sp["staff_copies"][0]

    def act(self, action, **payload):
        return staff_copy.act(self.sid, action, payload, base_dir=self.root)["staff_copies"][0]

    def test_sample_marks_ledger_private(self):
        self.assertEqual(staff_copy.private_sources(load_space(self.sid, self.root)), ["05-Private-ledger.csv"])

    def test_lines_link_tagged_decisions_and_drop_formatting(self):
        c = self.make()
        self.assertEqual([r["decision"] for r in c["lines"]], [None, None, "D-1", None, None])
        self.assertEqual(c["lines"][0]["text"], "Production board for today")
        self.assertTrue(c["lines"][2]["text"].startswith("P-102: HOLD."))
        self.assertNotIn("[Decision", c["lines"][2]["text"])
        self.assertEqual(c["lines"][2]["rule"], RULE)
        self.assertEqual(c["rules"], [{"label": "D-1", "rule": RULE}])

    def test_staff_preview_withholds_private_values_names_and_notes(self):
        c = self.make()
        md = c["markdown"]
        for secret in ("600", "400", "05-Private-ledger.csv", "Margins are thin", "No rush order may start",
                       "[D1P1]"):
            self.assertNotIn(secret, md)
        self.assertIn("P-101: RELEASE", md)
        self.assertIn("P-102: HOLD. Deposit Due (USD): [withheld], cleared [withheld].", md)
        self.assertIn("At 08:15 print one test sheet. On a mismatch, stop and notify the coordinator.", md)
        self.assertIn("(Rule D-1)", md)
        self.assertIn("- **D-1** " + RULE, md)
        self.assertEqual(c["lines"][0]["removed"], [])
        self.assertIn("private file reference", c["lines"][1]["removed"])
        self.assertIn("value from a private file", c["lines"][2]["removed"])
        self.assertEqual(c["lines"][2]["text"].count("600"), 1, "the owner view keeps the original text")

    def test_unmarking_the_ledger_releases_its_values_only_after_review(self):
        c = self.make()
        self.act("approve", copy_id=c["id"], reviewed=True)
        c = self.act("private", names=[])
        self.assertFalse(c["ready"])
        self.assertIn("private files changed", " ".join(c["problems"]))
        self.assertIn("cleared 400", c["markdown"])
        with self.assertRaisesRegex(ValueError, "Approve this staff copy"):
            staff_copy.export(load_space(self.sid, self.root), c["id"])

    def test_export_requires_owner_review(self):
        c = self.make()
        sp = load_space(self.sid, self.root)
        with self.assertRaisesRegex(ValueError, "Approve this staff copy"):
            staff_copy.export(sp, c["id"])
        with self.assertRaisesRegex(ValueError, "read every line"):
            self.act("approve", copy_id=c["id"])
        c = self.act("approve", copy_id=c["id"], reviewed=True)
        self.assertEqual((c["status"], c["ready"]), ("approved", True))
        md = staff_copy.export(load_space(self.sid, self.root), c["id"])
        self.assertIn("Reviewed by the owner on", md)

    def test_editing_after_approval_needs_new_approval(self):
        c = self.act("approve", copy_id=self.make()["id"], reviewed=True)
        rows = [{**r, "include": i != 0} for i, r in enumerate(c["lines"])]
        c = self.act("update", copy_id=c["id"], lines=rows)
        self.assertEqual(c["status"], "draft")
        self.assertNotIn("Production board for today", c["markdown"])
        with self.assertRaisesRegex(ValueError, "not a decision"):
            self.act("update", copy_id=c["id"], lines=[{**rows[0], "decision": "D-9"}])

    def test_changed_decision_or_source_sends_copy_back_for_review(self):
        c = self.act("approve", copy_id=self.make()["id"], reviewed=True)
        remove_source_from_space(self.sid, "03-Press-MOP.txt", self.root)
        c = staff_copy.view(load_space(self.sid, self.root))[0]
        self.assertEqual(c["status"], "needs_review")
        self.assertIn("D-1 is not current (needs review).", c["problems"])
        with self.assertRaisesRegex(ValueError, "D-1 is not current"):
            self.act("approve", copy_id=c["id"], reviewed=True)
        rows = [{**r, "decision": None} for r in c["lines"]]
        self.act("update", copy_id=c["id"], lines=rows)
        self.assertTrue(self.act("approve", copy_id=c["id"], reviewed=True)["ready"])

    def test_revised_decision_in_the_same_clock_tick_still_needs_review(self):
        from unittest import mock
        with mock.patch("vulcaris.decisions.time.time", return_value=5000.0), \
                mock.patch("vulcaris.staff_copy.time.time", return_value=5000.0):
            self.test_revised_decision_after_approval_needs_review()

    def test_revised_decision_after_approval_needs_review(self):
        c = self.act("approve", copy_id=self.make()["id"], reviewed=True)
        d = decisions.view(load_space(self.sid, self.root))[0]
        decisions.update(self.sid, d["id"], "revise", rule="Rush orders need a cleared deposit and a written proof.",
                         base_dir=self.root)
        decisions.update(self.sid, d["id"], "approve", base_dir=self.root)
        c = staff_copy.view(load_space(self.sid, self.root))[0]
        self.assertIn("D-1 changed after this copy was approved.", c["problems"])
        self.assertIn("written proof", c["markdown"])

    def test_line_repeating_an_overridden_passage_blocks_approval(self):
        c = self.make("- Match the revision to the proof.\n"
                      "- For rush jobs with a written proof, start production while Finance chases the deposit.")
        self.assertIn("repeats a passage that D-1 overrides", c["lines"][1]["decision_state"])
        with self.assertRaisesRegex(ValueError, "D-1 overrides"):
            self.act("approve", copy_id=c["id"], reviewed=True)
        rows = [c["lines"][0], {**c["lines"][1], "text": "Rush jobs wait for a cleared deposit."}]
        c = self.act("update", copy_id=c["id"], lines=rows)
        self.assertTrue(self.act("approve", copy_id=c["id"], reviewed=True)["ready"])

    def test_rejects_empty_drafts_and_foreign_files(self):
        with self.assertRaisesRegex(ValueError, "no instructions"):
            self.make("---\n\n***")
        with self.assertRaisesRegex(ValueError, "files from this Space"):
            staff_copy.act(self.sid, "private", {"names": ["elsewhere.csv"]}, base_dir=self.root)

    def test_general_amounts_are_withheld_even_without_private_files(self):
        staff_copy.act(self.sid, "private", {"names": []}, base_dir=self.root)
        text, removed = staff_copy.mask(load_space(self.sid, self.root), "Collect $1,250.00 or 300 USD before 09:00.")
        self.assertEqual(text, "Collect [withheld] or [withheld] before 09:00.")
        self.assertEqual(removed, ["amount"])


if __name__ == "__main__":
    unittest.main()
