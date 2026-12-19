import itertools
import json
import os
import tempfile
import threading
import time
import unittest
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from vulcaris.airlock import AIRLOCK
from vulcaris.knowledge import Knowledge
from vulcaris.server import create_server
from vulcaris.spaces import add_source_to_space, create_or_update_space, remove_source_from_space
from vulcaris.workflows import Workflows, next_due, validate
from tests.test_projects import Engine


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(AIRLOCK.set_ephemeral_mode, AIRLOCK.ephemeral_mode)
        AIRLOCK.set_ephemeral_mode(False)
        self.home = Path(tmp.name).resolve() / "home"
        self.spaces = self.home / "spaces"
        self.sid = create_or_update_space(name="Observatory", base_dir=self.spaces)["id"]
        self.add("dome.txt", "Avery to sign off by Friday.")
        self.other = create_or_update_space(name="Other", base_dir=self.spaces)["id"]
        add_source_to_space(self.other, name="other.txt", raw_bytes=b"not authorized", base_dir=self.spaces)
        self.knowledge = Knowledge(self.spaces, interval=.1)
        self.addCleanup(self.knowledge.close)
        self.engine = Engine()
        self.worker = Workflows(self.engine, self.knowledge, self.home, background=False)
        self.addCleanup(self.worker.close)
        self.spec = dict(name="Friday review", instructions="Summarize commitments.", space=self.sid,
                         schedule="weekly", day=4, time="09:00", model="@ready", compare=True,
                         passages=6, tokens=512, seconds=60, keep=4, policy="review", folder=False)
        self.ctx = {}
        self.prompts = []

    def add(self, name, text):
        add_source_to_space(self.sid, name=name, raw_bytes=text.encode(), base_dir=self.spaces)

    def call(self, action, **fields):
        return self.worker.api(dict(action=action, **self.ctx, **fields))

    def save(self, **options):
        self.spec.update(options)
        f = self.call("save", spec=self.spec, consent=True, automatic=True)["flows"][0]
        self.ctx = dict(id=f["id"], revision=f["revision"])
        return f

    def last(self):
        return self.call("detail", run=self.call("state")["runs"][0]["id"])

    def generate(self, engine, spec, prompt, check, deadline):
        self.prompts.append(prompt[-1]["content"])
        return "Draft " + str(len(self.prompts)), dict(model="Test", usage={"completion_tokens": 4})

    def run_once(self):
        self.call("run", consent=True)
        with patch("vulcaris.workflows.generate", self.generate):
            self.assertTrue(self.worker.execute())
        return self.last()

    def test_calendar_rules(self):
        now = datetime(2026, 12, 11, 9).timestamp()
        self.assertEqual(next_due(self.spec, now), datetime(2026, 12, 18, 9).timestamp())
        self.assertEqual(next_due(self.spec, now-1), now)
        self.spec.update(schedule="weekdays")
        self.assertEqual(next_due(self.spec, now), datetime(2026, 12, 14, 9).timestamp())
        self.spec.update(schedule="daily")
        self.assertEqual(next_due(self.spec, now), datetime(2026, 12, 12, 9).timestamp())
        self.spec.update(schedule="manual")
        self.assertIsNone(next_due(self.spec, now))

    def test_consent_limits_and_dry_run(self):
        with self.assertRaises(ValueError):
            self.call("save", spec=self.spec)
        with self.assertRaises(ValueError):
            self.call("save", spec=dict(self.spec, policy="automatic"), consent=True)
        for key, value in dict(time="25:44", tokens=2049, seconds=True, passages=25, keep=1, day=-1).items():
            with self.assertRaises(ValueError):
                validate(dict(self.spec, **{key:value}))
        self.add("status.md", "Alignment successful.")
        preview = self.call("preview", spec=dict(self.spec, passages=1))
        self.assertEqual(len(preview["excerpts"]), 1)
        self.assertFalse(self.worker.path.exists())
        self.assertNotIn("not authorized", str(preview))
        self.assertFalse(self.engine.calls)

    def test_scheduled_review_and_rejection(self):
        f = self.save()
        self.worker.schedule(f["due"])
        self.worker.schedule(f["due"]+1)
        self.assertFalse(self.worker.execute())
        self.assertEqual(self.call("badge")["waiting"], 1)
        run = self.last()
        self.assertEqual(run["status"], "Review")
        self.call("reject", run=run["id"])
        self.assertEqual(self.last()["status"], "Rejected")
        self.assertEqual(self.call("badge")["waiting"], 0)

    def test_approval_pins_preview(self):
        f = self.save()
        self.worker.schedule(f["due"])
        run = self.last()
        preview = self.call("preview", spec=self.spec)
        self.call("approve", run=run["id"], signature=preview["signature"])
        self.add("additional.txt", "A new commitment.")
        with patch("vulcaris.workflows.generate", self.generate):
            self.worker.execute()
        self.assertEqual(self.last()["status"], "Failed")
        self.assertFalse(self.prompts)

    def test_missed_automatic_runs_coalesce_and_survive_restart(self):
        f = self.save(policy="automatic")
        self.worker.schedule(f["due"]+86400*30)
        second = Workflows(self.engine, self.knowledge, self.home, background=False)
        self.addCleanup(second.close)
        second.schedule(f["due"]+86400*60)
        state = second.api(dict(action="state"))
        self.assertEqual(len(state["runs"]), 1)
        self.assertEqual(state["runs"][0]["trigger"], "Missed")
        self.assertEqual(state["runs"][0]["status"], "Review")
        self.assertFalse(second.execute())

    def test_comparison_is_scoped_and_only_uses_success(self):
        self.save()
        first = self.run_once()
        self.assertEqual(first["status"], "Completed")
        self.assertNotIn("not authorized", self.prompts[0])
        self.assertNotIn("Avery", json.dumps(first))
        self.assertNotIn("snapshot", first)
        self.assertIn("Avery", self.call("inspect", run=first["id"], index=0)["text"])
        remove_source_from_space(self.sid, "dome.txt", base_dir=self.spaces)
        self.add("dome.txt", "Avery signed off.")
        self.add("new.txt", "Review optics.")
        with self.assertRaises(ValueError):
            self.call("inspect", run=first["id"], index=0)
        self.call("run", consent=True)
        with patch("vulcaris.workflows.generate", side_effect=ValueError("Busy")):
            self.worker.execute()
        result = self.run_once()
        self.assertIn("Draft 1", self.prompts[-1])
        self.assertEqual(result["details"]["changes"], dict(added=1, removed=0, updated=1))
        self.assertEqual(result["details"]["previous_id"], first["id"])
        self.save(space=self.other)
        self.assertNotIn("Draft 1", str(self.run_once()["details"]))
        self.assertNotIn("Draft 1", self.prompts[-1])

    def test_weekly_prefers_last_week_over_midweek_trial(self):
        self.save()
        first = self.run_once()
        with self.worker.db() as db:
            prior = datetime.now().timestamp() - 7*86400
            db.execute("UPDATE runs SET finished=? WHERE id=?", (prior, first["id"]))
        self.run_once()
        latest = self.run_once()
        self.assertEqual(latest["details"]["previous_id"], first["id"])
        self.assertEqual(latest["details"]["comparison"], "previous calendar week")
        self.assertIn("Draft 1", self.prompts[-1])
        self.assertNotIn("Draft 2", self.prompts[-1])

    def test_timeout_recovery_and_stale_revision(self):
        self.save(seconds=15)
        old = self.ctx.copy()
        self.save(seconds=30)
        with self.assertRaises(ValueError):
            self.worker.api(dict(action="run", consent=True, **old))
        self.call("run", consent=True)
        # Other threads may read the clock too, so every read after the first is past the deadline.
        with patch("vulcaris.workflows.time.monotonic", side_effect=itertools.chain([100], itertools.repeat(131))):
            self.worker.execute()
        self.assertEqual(self.last()["status"], "Timed out")
        self.call("run", consent=True)
        with self.worker.db() as db:
            db.execute("UPDATE runs SET status='Running',deadline=1 WHERE status='Queued'")
        self.worker.schedule(time.time())
        self.assertEqual(self.last()["status"], "Interrupted")
        self.assertFalse(self.worker.execute())

    def test_scheduler_automatic_run_and_delayed_review(self):
        f = self.save(policy="automatic")
        self.worker.schedule(f["due"])
        with patch("vulcaris.workflows.generate", self.generate):
            self.assertTrue(self.worker.execute())
        self.assertEqual(self.last()["status"], "Completed")
        self.worker.schedule(self.call("state")["flows"][0]["due"])
        with self.worker.db() as db:
            db.execute("UPDATE runs SET created=1 WHERE status='Queued'")
        self.assertTrue(self.worker.execute())
        self.assertEqual(self.call("badge")["waiting"], 1)

    def test_retention_pause_and_delete(self):
        f = self.save(keep=2, policy="automatic")
        self.worker.schedule(f["due"])
        self.assertEqual(self.last()["status"], "Queued")
        self.call("pause")
        self.assertEqual(self.last()["status"], "Cancelled")
        with self.assertRaises(ValueError):
            self.call("run", consent=True)
        self.call("resume")
        for _ in range(3):
            self.run_once()
        self.assertEqual(len(self.call("state")["runs"]), 2)
        self.call("clear")
        self.assertFalse(self.call("state")["runs"])
        self.assertIsNone(self.run_once()["details"]["baseline"])
        self.call("delete")
        self.assertFalse(self.call("state")["flows"])

    def test_private_session_and_busy_engine(self):
        self.save()
        self.call("run", consent=True)
        self.worker.busy = lambda: True
        self.assertFalse(self.worker.execute())
        AIRLOCK.set_ephemeral_mode(True)
        self.worker.private()
        for action in ("state", "run", "preview", "approve", "badge"):
            with self.assertRaisesRegex(ValueError, "Private"):
                self.call(action)
        AIRLOCK.set_ephemeral_mode(False)
        self.assertEqual(self.last()["status"], "Review")

    def test_folder_opt_in_and_changed_root(self):
        folder = self.home.parent / "one"
        folder.mkdir()
        (folder / "client.md").write_text("Customer commitment for Thursday")
        def link(path):
            self.knowledge.api(dict(action="link", space_id=self.sid, path=str(path)))
            for _ in range(100):
                if self.knowledge.api(dict(action="status", space_id=self.sid))["checked"]:
                    return
                time.sleep(.05)
            self.fail("Folder not indexed")
        link(folder)
        self.assertNotIn("Customer", str(self.call("preview", spec=self.spec)))
        self.save(folder=True)
        self.run_once()
        self.assertIn("Customer", self.prompts[-1])
        self.knowledge.unlink(self.sid)
        other = folder.with_name("two")
        other.mkdir()
        link(other)
        self.assertEqual(self.run_once()["status"], "Failed")

    def test_cancel_stops_waiting_http_response(self):
        started, release = threading.Event(), threading.Event()
        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                self.server.payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                started.set()
                release.wait(5)
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.addCleanup(release.set)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.engine._lifecycle_lock = threading.RLock()
        self.engine._ocr_lock = threading.Lock()
        self.engine.api_activity = SimpleNamespace(active=0)
        self.engine.state.upstream_url = f"http://127.0.0.1:{server.server_port}"
        self.save()
        self.call("run", consent=True)
        thread = threading.Thread(target=self.worker.execute)
        thread.start()
        self.assertTrue(started.wait(3))
        self.assertEqual(server.payload["max_tokens"], 512)
        self.call("cancel", run=self.last()["id"])
        thread.join(2)
        self.assertFalse(thread.is_alive())
        self.assertEqual(self.last()["status"], "Cancelled")
        self.assertFalse(self.last()["report"])

    def test_loopback_origin(self):
        with patch.dict(os.environ, VULCARIS_HOME=str(self.home)):
            server, _ = create_server(port=0, engine=self.engine)
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            url = f"http://127.0.0.1:{server.server_port}"
            for origin in ("https://example.org",url):
                req = Request(url+"/api/workflows", b'{"action":"state"}',
                              {"Origin":origin, "Content-Type":"application/json"})
                if origin != url:
                    with self.assertRaises(HTTPError) as error:
                        urlopen(req)
                    self.assertEqual(error.exception.code, 403)
                else:
                    with urlopen(req) as response:
                        self.assertEqual(json.load(response)["flows"], [])
