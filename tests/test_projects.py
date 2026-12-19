import json
from pathlib import Path
import shutil
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch, MagicMock
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from vulcaris.projects import Projects, git
from vulcaris.memory import memories
from vulcaris.server import create_server


class Engine:
    def __init__(self):
        self.state = SimpleNamespace(active_model=SimpleNamespace(id="tiny"), lifecycle="ready",
                                     backend_mode="llama-server")
        self.config = SimpleNamespace(api_key="", airlock_locked=False)
        self.calls = []
        self.started = threading.Event()
        self.release = threading.Event()
        self.release.set()

    def stream_chat_completions(self, payload):
        self.calls.append(payload["messages"][0]["content"])
        self.started.set()
        self.release.wait(4)
        yield b'data: {"choices":[{"delta":{"content":"result"}}]}\n\n'
        yield b'data: [DONE]\n\n'


class TestProjects(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.project = self.root / "demo"
        self.project.mkdir()
        self.engine = Engine()
        self.ws = Projects(self.engine, self.root / "home")
        self.key = self.call("open", path=str(self.project))["project"]
        self.tid = self.call("new", project=self.key)["thread"]

    def call(self, action, **kwargs):
        return self.ws.api(dict(action=action, **kwargs))

    def send(self, **extra):
        opts = dict(thread=self.tid, agent="local", prompt="check", model="tiny", mode="single")
        opts.update(extra)
        return self.call("send", **opts)["job"]

    def finish(self):
        worker = self.ws.worker
        if worker:
            worker.join(6)
        self.assertIsNone(self.ws.worker)
        return self.ws.data["threads"][self.tid]["messages"]

    def test_project_memory_is_explicit_and_local(self):
        scope = "project:" + self.key
        item = memories(self.ws.home, scope, dict(action="create", text="Use UTC", days=1))["items"][0]
        key = item["id"]
        memories(self.ws.home, scope, dict(action="approve", id=key))
        with self.assertRaises(ValueError):
            self.send(memory=[key], mode="review", reviewer="local")
        self.send(memory=[key])
        history = self.finish()
        self.assertIn("Use UTC", self.engine.calls[0])
        self.assertNotIn("Use UTC", json.dumps(history))
        self.assertEqual(history[0]["memory"], [key])
        self.send()
        self.finish()
        self.assertNotIn("Use UTC", self.engine.calls[1])

    def test_queue_isolation_edit_reorder_cancel(self):
        self.engine.release.clear()
        first = self.send()
        self.assertTrue(self.engine.started.wait(2))
        other = self.call("new")["thread"]
        self.send(thread=other, prompt="second")
        third = self.send(prompt="third")
        self.call("edit", thread=self.tid, job=third, prompt="revised")
        self.call("up", thread=self.tid, job=third)
        self.call("cancel", thread=self.tid, job=first)
        self.engine.release.set()
        msgs = self.finish()
        self.assertEqual(self.engine.calls, ["check", "revised", "second"])
        self.assertEqual(msgs[1]["status"], "stopped")
        self.assertEqual(msgs[-1]["text"], "result")

    def test_restart_pauses_and_fork_is_independent(self):
        self.engine.release.clear()
        self.send()
        self.assertTrue(self.engine.started.wait(2))
        recovered = Projects(self.engine, self.ws.home)
        self.assertEqual(recovered.data["queue"][0]["status"], "paused")
        self.assertIsNone(recovered.worker)
        self.engine.release.set()
        self.finish()
        child = self.call("fork", thread=self.tid, through=1)["thread"]
        self.send(prompt="next")
        self.finish()
        self.assertEqual(len(self.ws.data["threads"][child]["messages"]), 2)
        self.assertIn("result", self.engine.calls[-1])

    def test_preview_excludes_secrets_and_traversal(self):
        (self.project / "note.txt").write_text("hello")
        self.assertEqual(self.call("file", project=self.key, path="note.txt")["text"], "hello")
        for path in ("../outside", ".env", ".git/config", "dir:stream"):
            with self.assertRaises(ValueError):
                self.call("file", project=self.key, path=path)

    @unittest.skipUnless(shutil.which("git"), "Requires git")
    def test_worktree_changes_and_safe_cleanup(self):
        git(self.project, "init")
        (self.project / "hello").write_text("before\n")
        git(self.project, "add", "hello")
        git(self.project, "-c", "user.name=Test", "-c", "user.email=test@example.org", "commit", "-m", "init")
        key = self.call("worktree", project=self.key)["project"]
        file = self.ws.root(key) / "hello"
        file.write_text("after\n")
        self.assertIn("+after", self.call("diff", project=key)["text"])
        with self.assertRaises(ValueError):
            self.call("remove", project=key)
        git(file.parent, "restore", "hello")
        self.call("remove", project=key)
        self.assertFalse(file.exists())
        self.assertTrue((self.project / "hello").exists())

    def test_permissions(self):
        with patch("vulcaris.projects.AIRLOCK") as air:
            air.ephemeral_mode = True
            with self.assertRaises(ValueError):
                self.send()
            air.ephemeral_mode = False
            air.locked = True
            with self.assertRaises(ValueError):
                self.send(agent="codex", approved=True)
            air.locked = False
            with self.assertRaises(ValueError):
                self.send(agent="claude")
            with patch("vulcaris.projects.executable", return_value="codex"):
                with self.assertRaises(ValueError):
                    self.send(agent="codex", approved=True, edit=True)

    def test_agent_adapters_and_review(self):
        proc = MagicMock()
        proc.communicate.return_value = (b"checked", b"")
        proc.returncode = 0
        proc.poll.return_value = 0
        with patch("vulcaris.projects.executable", side_effect=lambda n: n), patch(
                "vulcaris.projects.subprocess.Popen") as popen:
            popen.return_value.__enter__.return_value = proc
            self.send(agent="codex", mode="review", reviewer="claude", approved=True, models={"codex":"test-model"})
            self.assertIn("Review · claude", self.finish()[-1]["text"])
            self.assertIn("test-model", popen.call_args_list[0].args[0])
            self.assertIn("read-only", popen.call_args_list[0].args[0])
            self.assertIn("dontAsk", popen.call_args_list[1].args[0])
            self.assertIn(b"checked", proc.communicate.call_args.args[0])

    def test_parallel_swarm_then_synthesis(self):
        gate = threading.Barrier(2)
        def fake(job, root, agent, prompt, edit):
            if "Resolve the two" not in prompt:
                gate.wait(3)
            yield "answer from " + agent
        with patch("vulcaris.projects.executable", return_value="ok"), patch.object(self.ws, "cli", fake):
            self.send(agent="codex", mode="swarm", reviewer="claude", approved=True)
            answer = self.finish()[-1]
            self.assertEqual(answer["status"], "done")
            self.assertIn("Risks · claude", answer["text"])
            self.assertEqual(answer["text"].count("answer from codex"), 2)

    def test_http_origin(self):
        server, _ = create_server(port=0, engine=self.engine)
        self.addCleanup(server.server_close)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        base = "http://127.0.0.1:" + str(server.server_port)
        for origin in ("https://example.org", "null", base):
            req = Request(base + "/api/projects", b'{"action":"state"}',
                          headers={"Origin": origin, "Content-Type": "application/json"})
            if origin == base:
                with urlopen(req, timeout=3) as response:
                    self.assertEqual(json.load(response)["local"], "tiny")
            else:
                with self.assertRaises(HTTPError) as error:
                    urlopen(req, timeout=3)
                self.assertEqual(error.exception.code, 403)
