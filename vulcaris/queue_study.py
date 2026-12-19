"""Bounded synthetic single-slot Windows diagnostics. Discard all raw server logs."""
from concurrent.futures import ThreadPoolExecutor
import json
import math
import os
from pathlib import Path
import re
from statistics import median
import threading
import time

from vulcaris.downloader import verify_sha256
from vulcaris.engine import BenchEngine
from vulcaris.models import get_model
from vulcaris.screening import runtime_digest

STAMP = re.compile(r"^\[llama-server\] (\d+)\.(\d{2})\.(\d{3})\.(\d{3}) [ID] (.*)")
POST = re.compile(r"que +post: new task, id = (\d+)/1,")
START = re.compile(r"slot +launch_slot_: id +0 \| task (\d+) \| processing task,")
DEFER = re.compile(r"que +defer: defer task, id = (\d+)$")


class TraceEngine(BenchEngine):
    def __init__(self, config):
        self.posts = {}
        self.starts = {}
        self.deferred = set()
        self.active = threading.Event()
        self.invalid = False
        super().__init__(config=config)

    def _launch_command(self, *args):
        cmd = super()._launch_command(*args)
        if cmd[cmd.index("-np") + 1] != "1":
            raise ValueError("A single inference slot is required.")
        return cmd + ["--log-timestamps", "--log-verbosity", "5"]

    def _log(self, msg):
        match = STAMP.match(msg)
        if not match:
            return
        minute, second, millis, micros = map(int, match.groups()[:4])
        stamp = ((minute * 60 + second) * 1000 + millis) * 1000 + micros
        line = match[5]
        if post := POST.match(line):
            self.invalid |= post[1] in self.posts
            self.posts[post[1]] = stamp
        elif launch := START.match(line):
            self.invalid |= launch[1] in self.starts or launch[1] not in self.posts
            self.starts[launch[1]] = stamp
            self.active.set()
        elif wait := DEFER.match(line):
            self.deferred.add(wait[1])

    def attach(self, events):
        if (self.invalid or list(self.posts) != list(self.starts) or len(self.posts) != len(events)
                or not self.deferred.issubset(self.posts)):
            raise ValueError("Missing or ambiguous llama.cpp task timestamps. Check runtime compatibility.")
        for task, event in zip(self.posts, events, strict=True):
            delay = (self.starts[task] - self.posts[task]) / 1000
            if not 0 <= delay <= event["first_ms"] or (task in self.deferred) != (event["condition"] == "occupied"):
                raise ValueError("Slot contention did not match the planned requests.")
            event.update(queue_ms=delay, deferred=task in self.deferred, task_id=int(task),
                         posted_us=self.posts[task], slot_start_us=self.starts[task])


def _request(worker, model, condition):
    event = dict(condition=condition)
    payload = dict(model=model, messages=[dict(role="user", content="List 100 European cities and describe each.")],
                   max_tokens=96, temperature=0, seed=7, cache_prompt=False,
                   chat_template_kwargs={"enable_thinking": False}, stream_options={"include_usage": True})
    start = time.perf_counter()
    for raw in worker.stream_chat_completions(payload, timing=event):
        if not raw.startswith(b"data:") or raw[5:].strip() == b"[DONE]":
            continue
        data = json.loads(raw[5:])
        choices = data.get("choices") or []
        if choices:
            if (choices[0].get("delta") or {}).get("content") and "first_ms" not in event:
                event["first_ms"] = round((time.perf_counter() - start) * 1000, 3)
            if choices[0].get("finish_reason") == "length":
                event["at_limit"] = True
        if data.get("timings"):
            for key in ("prompt_ms", "prompt_n", "predicted_n"):
                event[key] = data["timings"].get(key)
    if (not event.get("at_limit") or event.get("predicted_n") != 96
            or not all(type(event.get(k)) in (int, float) and math.isfinite(event[k]) and event[k] > 0
                       for k in ("prompt_ms", "first_ms", "prompt_n", "headers_ms", "prepare_ms"))):
        raise ValueError("Incomplete generation or timing evidence.")
    return event


def run(config, model_id, path):
    if os.name != "nt" or path.exists():
        raise ValueError("Use Windows and a new export path.")
    spec = get_model(model_id)
    worker = TraceEngine(config)
    model = next((m for m in worker.all_models() if m.id == model_id and m.local_path), None)
    if (not spec or not spec.sha256 or spec.mmproj_filename or not model
            or not verify_sha256(Path(model.local_path), spec.sha256)):
        raise ValueError("Install a verified catalog text model first.")
    events = []
    report = dict(schema="windows-queue-v1", model_id=model_id, sha256=spec.sha256, events=events,
                  runtime=runtime_digest(worker.hardware.llama_server_path), outcome="failed")
    with path.open("x", encoding="utf8") as output:
        try:
            worker.launch(model_id, context_length=2048, kv_quant="f16", placement="plan")
            deadline = time.monotonic() + 180
            while worker.state.lifecycle == "loading" and time.monotonic() < deadline:
                time.sleep(.1)
            if (worker.state.lifecycle != "ready" or worker.state.backend_mode != "llama-server"
                    or worker.state.oom_retries or worker.state.active_plan.ssd_mmap_gb):
                raise ValueError("Expected an in-memory llama-server launch without retries.")
            plan = worker.state.active_plan
            report.update(context=plan.recommended_context, cache=plan.kv_quant, planned_gpu_layers=plan.gpu_layers,
                          tier=plan.tier_mode, seed=7, slots=1, cache_prompt=False)
            events.append(_request(worker, model_id, "warmup"))
            worker.attach(events)
            with ThreadPoolExecutor(max_workers=1) as pool:
                for i in range(6):
                    if i % 2 == 0:
                        events.append(_request(worker, model_id, "free"))
                    worker.active.clear()
                    blocker = pool.submit(_request, worker, model_id, "blocker")
                    if not worker.active.wait(15):
                        raise ValueError("No slot activation timestamp.")
                    try:
                        occupied = _request(worker, model_id, "occupied")
                    finally:
                        events.append(blocker.result())
                    events.append(occupied)
                    if i % 2:
                        events.append(_request(worker, model_id, "free"))
                    worker.attach(events)
            if len({e["prompt_n"] for e in events}) != 1:
                raise ValueError("Prompt processing varied between trials.")
            report["medians"] = {
                condition: {k: round(median(e[k] for e in events if e["condition"] == condition), 3)
                            for k in ("prepare_ms", "headers_ms", "queue_ms", "prompt_ms", "first_ms")}
                for condition in ("free", "occupied")}
            report["outcome"] = "complete"
        except KeyboardInterrupt:
            report["outcome"] = "cancelled"
            raise
        except Exception as exc:
            report["error_type"] = type(exc).__name__
            raise
        finally:
            worker.stop()
            json.dump(report, output, allow_nan=False, indent=2)
    return report
