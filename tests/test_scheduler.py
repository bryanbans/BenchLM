import threading
import time
import unittest
from dataclasses import replace

from vulcaris.models import get_model
from vulcaris.planner import choose_parallel, plan_execution
from vulcaris.scheduler import Admission, QueueFull
from tests.test_placement import _hw


def _model():
    return get_model("qwen2.5-coder-7b")


_started = []


def _start(adm, client, results, gone=None, cancel=None):
    gone = gone or threading.Event()

    def run():
        try:
            ticket = adm.enter(client, "/v1/chat/completions", None, False, cancel or (lambda: None), gone)
            results.append((client, ticket))
        except QueueFull as exc:
            results.append((client, exc))

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    _started.append((thread, gone))
    return thread, gone


def _release_all():
    """End every waiting request so no thread outlives its test."""
    while _started:
        thread, gone = _started.pop()
        gone.set()
        thread.join(5)


def _wait(predicate, timeout=2.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.01)
    return False


class AdmissionTests(unittest.TestCase):
    def tearDown(self):
        _release_all()

    def test_admits_up_to_capacity_then_queues(self):
        adm = Admission(lambda: 2)
        results = []
        for name in ("a", "b", "c"):
            _start(adm, name, results)
        self.assertTrue(_wait(lambda: len(results) == 2))
        self.assertEqual(adm.counts(), (2, 1))
        adm.leave(results[0][1])
        self.assertTrue(_wait(lambda: len(results) == 3))
        self.assertEqual(adm.counts(), (2, 0))

    def test_round_robin_across_clients(self):
        adm = Admission(lambda: 1)
        results = []
        _start(adm, "busy", results)
        self.assertTrue(_wait(lambda: len(results) == 1))
        # One client queues three requests, then another client queues one.
        for _ in range(3):
            _start(adm, "busy", results)
            self.assertTrue(_wait(lambda n=len(adm.snapshot()["waiting"]): adm.counts()[1] > n - 1))
            time.sleep(0.02)
        _start(adm, "other", results)
        self.assertTrue(_wait(lambda: adm.counts()[1] == 4))
        order = []
        for _ in range(4):
            current = results[-1][1] if order else results[0][1]
            adm.leave(current)
            self.assertTrue(_wait(lambda n=len(results): len(results) == n + 1))
            order.append(results[-1][0])
        # The other client is served next, not after all of the busy client's requests.
        self.assertEqual(order, ["other", "busy", "busy", "busy"])

    def test_bounded_queue_rejects_with_retry_after(self):
        adm = Admission(lambda: 1, max_waiting=2, max_per_client=1)
        results = []
        _start(adm, "a", results)
        self.assertTrue(_wait(lambda: len(results) == 1))
        _start(adm, "a", results)
        self.assertTrue(_wait(lambda: adm.counts()[1] == 1))
        _start(adm, "a", results)  # this client already has one waiting
        self.assertTrue(_wait(lambda: len(results) == 2))
        self.assertIsInstance(results[1][1], QueueFull)
        self.assertGreaterEqual(results[1][1].retry_after, 1)
        _start(adm, "b", results)
        self.assertTrue(_wait(lambda: adm.counts()[1] == 2))
        _start(adm, "c", results)  # the whole queue is full
        self.assertTrue(_wait(lambda: len(results) == 3))
        self.assertIsInstance(results[2][1], QueueFull)
        self.assertEqual(adm.snapshot()["rejected"], 2)

    def test_departed_client_gives_up_its_place(self):
        adm = Admission(lambda: 1)
        results = []
        _start(adm, "a", results)
        self.assertTrue(_wait(lambda: len(results) == 1))
        _, gone = _start(adm, "b", results)
        _start(adm, "c", results)
        self.assertTrue(_wait(lambda: adm.counts()[1] == 2))
        gone.set()
        self.assertTrue(_wait(lambda: len(results) == 2))
        self.assertEqual(results[1], ("b", None))
        adm.leave(results[0][1])
        self.assertTrue(_wait(lambda: len(results) == 3))
        self.assertEqual(results[2][0], "c")

    def test_admin_cancel_waiting_and_running(self):
        adm = Admission(lambda: 1)
        results, stopped = [], threading.Event()
        _start(adm, "a", results, cancel=stopped.set)
        self.assertTrue(_wait(lambda: len(results) == 1))
        _start(adm, "b", results)
        self.assertTrue(_wait(lambda: adm.counts()[1] == 1))
        waiting_id = adm.snapshot()["waiting"][0]["id"]
        self.assertTrue(adm.cancel(waiting_id))
        self.assertTrue(_wait(lambda: len(results) == 2))
        self.assertIsNone(results[1][1])
        running = results[0][1]
        self.assertTrue(adm.cancel(running.id))
        self.assertTrue(stopped.is_set())
        self.assertTrue(running.cancelled_by_admin)
        adm.leave(running)
        self.assertFalse(adm.cancel(running.id))
        self.assertEqual(adm.counts(), (0, 0))

    def test_unlimited_capacity_and_wait_limit(self):
        adm = Admission(lambda: None)
        results = []
        for name in "abcde":
            _start(adm, name, results)
        self.assertTrue(_wait(lambda: len(results) == 5))
        slow = Admission(lambda: 1, max_wait_s=0.1)
        results = []
        _start(slow, "a", results)
        self.assertTrue(_wait(lambda: len(results) == 1))
        _start(slow, "b", results)
        self.assertTrue(_wait(lambda: len(results) == 2))
        self.assertIsInstance(results[1][1], QueueFull)
        self.assertEqual(slow.counts(), (1, 0))


class ParallelPlanTests(unittest.TestCase):
    def test_slots_multiply_kv_and_context(self):
        model, hw = _model(), _hw()
        one = plan_execution(model, hw, context_length=8192, kv_quant="f16")
        two = plan_execution(model, hw, context_length=8192, kv_quant="f16", parallel_slots=2)
        args = two.llama_server_args
        self.assertEqual(args[args.index("-np") + 1], "2")
        self.assertEqual(args[args.index("-c") + 1], "16384")
        self.assertEqual(two.recommended_context, 8192)
        self.assertGreater(two.kv_cache_gb, one.kv_cache_gb)
        with self.assertRaises(ValueError):
            plan_execution(model, hw, parallel_slots=3)

    def test_choose_parallel_keeps_single_request_plan(self):
        model, hw = _model(), _hw()
        make = lambda slots: plan_execution(model, hw, context_length=8192, kv_quant="f16", parallel_slots=slots)
        base = make(1)
        chosen = choose_parallel(base, "auto", make)
        if base.tier_mode == "gpu_only" and make(2).tier_mode == "gpu_only":
            self.assertEqual(chosen.parallel_slots, 2)
            self.assertIn("2 requests can run at once", chosen.parallel_note)
        self.assertIs(choose_parallel(base, "1", make), base)
        # When an extra slot would push layers off the GPU, stay at one.
        tight = lambda slots: replace(make(slots), gpu_layers=base.gpu_layers - 1) if slots > 1 else base
        kept = choose_parallel(make(1), "4", tight)
        self.assertEqual(kept.parallel_slots, 1)
        self.assertIn("One request at a time", kept.parallel_note)
        with self.assertRaises(ValueError):
            choose_parallel(base, "8", make)

    def test_auto_needs_gpu_only(self):
        model, hw = _model(), _hw()
        base = replace(plan_execution(model, hw, context_length=8192, kv_quant="f16"), tier_mode="hybrid_gpu_ram")
        chosen = choose_parallel(base, "auto", lambda slots: self.fail("should not re-plan"))
        self.assertEqual(chosen.parallel_slots, 1)
        self.assertIn("whole model on the GPU", chosen.parallel_note)


class ModelFileTests(unittest.TestCase):
    def test_named_model_must_own_the_file(self):
        import tempfile
        from pathlib import Path

        from vulcaris.engine import _is_own_file

        small = get_model("qwen2.5-coder-1.5b")
        with tempfile.TemporaryDirectory() as temp:
            other = Path(temp) / "qwen2.5-coder-7b-instruct-q4_k_m.gguf"
            own = Path(temp) / small.default_filename.upper()
            other.write_bytes(b"GGUF")
            own.write_bytes(b"GGUF")
            self.assertFalse(_is_own_file(small, other))
            self.assertTrue(_is_own_file(small, own))
            imported = replace(small, local_path=str(other))
            self.assertTrue(_is_own_file(imported, other))
            self.assertFalse(_is_own_file(imported, own))


class RequestApiTests(unittest.TestCase):
    def setUp(self):
        import tempfile
        from pathlib import Path

        from vulcaris.engine import BenchEngine
        from vulcaris.server import create_server
        from vulcaris.storage import BenchConfig
        from tests.test_core import _mock_hw

        self.temp = tempfile.TemporaryDirectory()
        self.engine = BenchEngine(hardware=_mock_hw(8, 16), config=BenchConfig(models_dir=self.temp.name))
        self.server, _ = create_server(port=0, engine=self.engine, spaces_root=Path(self.temp.name) / "spaces")
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.root = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.temp.cleanup()

    def call(self, path, body=None, headers=None):
        import json
        import urllib.error
        import urllib.request

        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(self.root + path, data=data, headers={
            "Content-Type": "application/json", **(headers or {})})
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                return response.status, json.load(response), dict(response.headers)
        except urllib.error.HTTPError as exc:
            return exc.code, json.load(exc), dict(exc.headers)

    def test_full_queue_returns_429_with_retry_after(self):
        adm = self.engine.admission
        adm.capacity = lambda: 1
        adm.max_waiting = 0
        holder = adm.enter("other", "/v1/chat/completions", None, False, lambda: None, threading.Event())
        try:
            status, body, headers = self.call("/v1/chat/completions", {"messages": [{"role": "user", "content": "hi"}]})
            self.assertEqual(status, 429)
            self.assertEqual(body["error"]["type"], "rate_limit_error")
            self.assertGreaterEqual(int(headers["Retry-After"]), 1)
            listing = self.call("/api/requests")[1]
            self.assertEqual(listing["slots"], 1)
            self.assertEqual([r["client"] for r in listing["running"]], ["other"])
            self.assertEqual(listing["rejected"], 1)
            self.assertTrue(_wait(lambda: self.engine.api_activity.snapshot(include_rows=True)["recent"]))
            row = self.engine.api_activity.snapshot(include_rows=True)["recent"][0]
            self.assertEqual(row["outcome"], "rejected")
        finally:
            adm.leave(holder)

    def test_queued_request_cancelled_by_admin(self):
        adm = self.engine.admission
        adm.capacity = lambda: 1
        holder = adm.enter("other", "/v1/chat/completions", None, False, lambda: None, threading.Event())
        result = {}
        thread = threading.Thread(target=lambda: result.update(r=self.call(
            "/v1/chat/completions", {"messages": [{"role": "user", "content": "hi"}]})))
        thread.start()
        try:
            self.assertTrue(_wait(lambda: adm.counts()[1] == 1))
            waiting = self.call("/api/requests")[1]["waiting"]
            self.assertEqual(waiting[0]["position"], 1)
            self.assertEqual(self.call(f"/api/requests/{waiting[0]['id']}/cancel", {})[0], 200)
            thread.join(5)
            status, body, _ = result["r"]
            self.assertEqual((status, body["error"]["type"]), (400, "cancelled"))
            self.assertEqual(self.call(f"/api/requests/{waiting[0]['id']}/cancel", {})[0], 404)
        finally:
            adm.leave(holder)
        # With the slot free, requests are served again.
        status, body, _ = self.call("/v1/chat/completions", {"messages": [{"role": "user", "content": "hi"}]})
        self.assertEqual(status, 200)

    def test_refused_post_reads_its_body_before_replying(self):
        import socket

        body = b'{"padding": "' + b"x" * 2000 + b'"}'
        head = (f"POST /api/requests/1/cancel HTTP/1.1\r\nHost: 127.0.0.1:{self.server.server_port}\r\n"
                f"Origin: http://example.com\r\nContent-Type: application/json\r\n"
                f"Content-Length: {len(body)}\r\n\r\n").encode()
        with socket.create_connection(("127.0.0.1", self.server.server_port), timeout=5) as sock:
            sock.sendall(head)
            sock.settimeout(0.3)
            # The refusal waits for the body, so no unread data is left when the socket closes.
            with self.assertRaises(socket.timeout):
                sock.recv(1)
            sock.settimeout(5)
            sock.sendall(body)
            reply = b""
            while chunk := sock.recv(4096):
                reply += chunk
        self.assertTrue(reply.startswith(b"HTTP/1.0 403"), reply[:40])
        for _ in range(50):
            self.assertEqual(self.call("/api/requests/1/cancel", {"padding": "x" * 2000},
                                       headers={"Origin": "http://example.com"})[0], 403)

    def test_admin_routes_refuse_other_origins(self):
        evil = {"Origin": "http://example.com"}
        self.assertEqual(self.call("/api/requests", headers=evil)[0], 403)
        self.assertEqual(self.call("/api/requests/1/cancel", {}, headers=evil)[0], 403)
        self.assertEqual(self.call("/api/engine/cache/clear", {}, headers=evil)[0], 403)
        self.assertEqual(self.call("/api/requests", headers={"Sec-Fetch-Site": "cross-site"})[0], 403)
        # Demo Runtime has no engine cache to clear.
        self.assertEqual(self.call("/api/engine/cache/clear", {})[0], 409)

    def test_parallel_setting_is_saved(self):
        from vulcaris.storage import load_config

        origin = {"Origin": self.root}
        self.assertEqual(self.call("/api/settings/parallel-requests", {"parallel": "8"}, origin)[0], 400)
        self.assertEqual(self.call("/api/settings/parallel-requests", {"parallel": 2}, origin)[0], 400)
        self.assertEqual(self.call("/api/settings/parallel-requests", {"parallel": "4"}, origin)[0], 200)
        self.assertEqual(self.engine.config.parallel_requests, "4")
        self.assertEqual(load_config().parallel_requests, "4")
        self.assertEqual(self.call("/api/settings/parallel-requests", {"parallel": "1"},
                                   {"Origin": "http://example.com"})[0], 403)


if __name__ == "__main__":
    unittest.main()
