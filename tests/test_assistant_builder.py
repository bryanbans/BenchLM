"""Create my AI assistant: a plain description becomes a plan, then an ordinary Private Space."""
import json
import os
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import patch

from vulcaris import assistant_builder as ab
from vulcaris.engine import BenchEngine
from vulcaris.server import create_server
from vulcaris.spaces import add_source_to_space
from vulcaris.storage import BenchConfig
from tests.test_core import _mock_hw


class PlanTests(unittest.TestCase):
    def test_everyday_descriptions_choose_a_job_with_its_reason(self):
        cases = {
            "Check our print job tickets against our shop procedures": ("checklist", "gaps", "Grounded"),
            "Quiz me on my biology notes before the exam": ("tutor", "tutor", "Grounded"),
            "Help me prepare questions for my doctor's appointment": ("questions", "questions", "Grounded"),
            "Help me write Python scripts to rename photos": ("coding", "coding", "General"),
            "Read the photos of my receipts and list the totals": ("vision", "vision", "General"),
            "Summarize what changed in our project notes": ("summary", "concise", "Grounded"),
            "Draft polite email replies to customers": ("writing", "general", "General"),
            "Answer only from our employee handbook, never guess": ("lookup", "general", "Strict"),
            "Plan meals for the week": ("general", "general", "General"),
        }
        for text, (job, preset, mode) in cases.items():
            with self.subTest(text=text):
                result = ab.plan(text)
                self.assertEqual((result["job"], result["preset"], result["answer_mode"]), (job, preset, mode))
                self.assertTrue(result["reasons"]["job"])
        self.assertEqual(ab.plan("Help me write Python scripts")["workload"], "coding")
        self.assertEqual(ab.plan("Read my scanned receipts")["workload"], "vision")
        receipts = ab.plan("Read my scanned receipts and list the totals")
        self.assertIn("attach them in chat", receipts["reasons"]["files"])
        self.assertTrue(receipts["name"].startswith("Scanned receipts"))
        self.assertFalse(receipts["needs_files"])
        self.assertEqual(ab.plan("Help me write Python scripts to rename my photos")["name"], "Coding helper")
        self.assertIn("“quiz”", ab.plan("Quiz me on my notes")["reasons"]["job"])
        self.assertEqual(ab.plan("Plan meals for the week")["starters"][0], "Plan meals for the week.")

    def test_names_and_starters_use_the_owners_own_words_for_their_files(self):
        shop = ab.plan("Check our print job tickets against our shop procedures")
        self.assertEqual(shop["name"], "Shop procedures · Checklist assistant")
        self.assertEqual(shop["starters"][0], "Which steps in our shop procedures are missing or unclear?")
        self.assertEqual(shop["reasons"]["files"], "You mentioned your shop procedures.")
        self.assertEqual(ab.plan("Help with my files please")["name"], "Everyday assistant")
        # A verb before the file noun is not part of its name.
        self.assertEqual(ab.plan("My clients send contracts; flag risky clauses")["name"], "Contracts · Checklist assistant")
        self.assertIn("“Quiz me on my biology notes”", ab.plan("Quiz me on my biology notes")["instructions"])

    def test_strict_answers_only_when_asked_and_files_are_involved(self):
        strict = ab.plan("Answer only from our employee handbook and quote it")
        self.assertIn("Answer only from the supplied files", strict["instructions"])
        self.assertIn("only from", strict["reasons"]["mode"])
        self.assertEqual(ab.plan("Quote famous people for my speech")["answer_mode"], "General")

    def test_schedules_need_files_and_read_days_and_times(self):
        weekly = ab.plan("Every Monday at 8am summarize what changed in our project notes")
        self.assertEqual(weekly["schedule"], {"schedule": "weekly", "day": 0, "time": "08:00"})
        self.assertEqual(weekly["schedule_text"], "Every Monday at 08:00")
        self.assertIn("review", weekly["reasons"]["schedule"])
        self.assertEqual(ab.plan("Each weekday at 4:30 pm check our orders against the procedures")["schedule"],
                         {"schedule": "weekdays", "day": 0, "time": "16:30"})
        self.assertEqual(ab.plan("Summarize my notes every morning")["schedule"]["schedule"], "daily")
        self.assertIsNone(ab.plan("Every Monday give me a Python tip")["schedule"])
        self.assertIsNone(ab.plan("Summarize my notes")["schedule"])
        spec = ab.workflow_spec(weekly, "space_abc", "@ready")
        self.assertEqual((spec["policy"], spec["schedule"], spec["day"], spec["time"], spec["compare"]),
                         ("review", "weekly", 0, "08:00", True))

    def test_private_words_are_noted_and_bad_input_is_refused(self):
        self.assertTrue(ab.plan("Review my clients' tax files")["private"])
        self.assertIn("Offline Lock", ab.plan("Review my clients' tax files")["reasons"]["private"])
        self.assertFalse(ab.plan("Quiz me on my notes")["private"])
        with self.assertRaises(ValueError):
            ab.plan("   ")
        with self.assertRaises(ValueError):
            ab.plan("x" * 601)
        self.assertEqual(ab.plan("Quiz me on my notes"), ab.plan("Quiz  me on my notes"))


class ServerTests(unittest.TestCase):
    def test_plan_create_and_schedule_through_the_api(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"VULCARIS_HOME": str(Path(tmp) / "home")}):
            root = Path(tmp)
            engine = BenchEngine(hardware=_mock_hw(16, 32), config=BenchConfig(models_dir=str(root)))
            server, _ = create_server(port=0, engine=engine, spaces_root=root / "spaces", chats_root=root / "chats")
            base = f"http://127.0.0.1:{server.server_port}"
            threading.Thread(target=server.serve_forever, daemon=True).start()

            def call(path, body):
                req = urllib.request.Request(base + path, data=json.dumps(body).encode(),
                                             headers={"Content-Type": "application/json", "Origin": base})
                try:
                    with urllib.request.urlopen(req, timeout=10) as r:
                        return r.status, json.load(r)
                except urllib.error.HTTPError as e:
                    return e.code, json.load(e)

            request = "Every Friday at 3pm check our job tickets against our shop procedures"
            try:
                code, plan = call("/api/spaces/assistant-plan", {"request": request})
                self.assertEqual((code, plan["job"], plan["schedule_text"]), (200, "checklist", "Every Friday at 15:00"))
                code, err = call("/api/spaces/assistant-plan", {"request": ""})
                self.assertEqual(code, 400)
                code, space = call("/api/spaces/assistant", {"request": request, "name": "Press checks",
                                                              "answer_mode": "Strict", "schedule": True})
                self.assertEqual(code, 200, space)
                self.assertEqual((space["name"], space["default_mode"], space["answer_mode"]),
                                 ("Press checks", "gaps", "Strict"))
                self.assertIn("job tickets", space["assistant_instructions"])
                self.assertEqual(space["assistant"]["schedule"]["day"], 4)
                code, err = call("/api/spaces/assistant", {"request": request, "answer_mode": "Loose"})
                self.assertEqual(code, 400)
                # A schedule that waits for files is kept for later; declining it is remembered.
                code, later = call("/api/spaces/assistant", {"request": request, "schedule": "later", "model": "m1"})
                self.assertEqual((later["assistant"]["schedule"]["day"], later["assistant"]["schedule_declined"],
                                  later["assistant"]["model"], later["assistant"]["workload"]), (4, False, "m1", "chat"))
                code, no = call("/api/spaces/assistant-schedule", {"space_id": later["id"], "decline": True})
                self.assertTrue(no["space"]["assistant"]["schedule_declined"])
                code, kept = call("/api/spaces/assistant", {"request": request, "schedule": False})
                self.assertTrue(kept["assistant"]["schedule_declined"])
                # Space settings change how it answers and keep image assistants as they are.
                code, scans = call("/api/spaces/assistant", {"request": "Read my scanned receipts"})
                code, edited = call("/api/spaces", {"id": scans["id"], "name": "Receipts", "default_mode": "vision",
                                                    "answer_mode": "Grounded", "assistant_instructions": "Read totals."})
                self.assertEqual((edited["default_mode"], edited["answer_mode"], edited["assistant"]["workload"]),
                                 ("vision", "Grounded", "vision"))
                code, err = call("/api/spaces", {"id": scans["id"], "name": "Receipts", "answer_mode": "Loose"})
                self.assertEqual(code, 400)
                code, err = call("/api/spaces/assistant-schedule", {"space_id": space["id"], "consent": True})
                self.assertIn("Add files", err["error"])
                add_source_to_space(space["id"], name="Press-SOP.txt", raw_bytes=b"Check the proof before setup.",
                                    base_dir=root / "spaces")
                code, err = call("/api/spaces/assistant-schedule", {"space_id": space["id"]})
                self.assertIn("Confirm", err["error"])
                code, done = call("/api/spaces/assistant-schedule", {"space_id": space["id"], "consent": True})
                self.assertEqual(code, 200, done)
                self.assertTrue(done["space"]["assistant"]["workflow"])
                flow = done["workflows"]["flows"][0]["spec"]
                self.assertEqual((flow["schedule"], flow["day"], flow["time"], flow["policy"], flow["space"]),
                                 ("weekly", 4, "15:00", "review", space["id"]))
                code, err = call("/api/spaces/assistant-schedule", {"space_id": space["id"], "consent": True})
                self.assertIn("already scheduled", err["error"])
                # Deleting the assistant removes its scheduled report too.
                req = urllib.request.Request(base + "/api/spaces/" + space["id"], method="DELETE", headers={"Origin": base})
                urllib.request.urlopen(req).close()
                self.assertEqual([f for f in call("/api/workflows", {"action": "state"})[1]["flows"]
                                  if f["spec"]["space"] == space["id"]], [])
                with patch("vulcaris.server.AIRLOCK") as airlock:
                    airlock.ephemeral_mode = True
                    airlock.locked = False
                    code, err = call("/api/spaces/assistant", {"request": request})
                self.assertIn("Private conversations save nothing", err["error"])
            finally:
                server.shutdown()
                server.server_close()


if __name__ == "__main__":
    unittest.main()
