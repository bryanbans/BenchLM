"""Reproducible workspace benchmarks. All generated state lives in a temporary home."""
import argparse
import json
import os
from pathlib import Path
from statistics import median
import tempfile
from time import perf_counter, sleep
from types import SimpleNamespace


def measure(fn, repeats=7):
    times = []
    for _ in range(repeats):
        start = perf_counter()
        value = fn()
        times.append((perf_counter() - start) * 1000)
    return round(median(times), 3), value


def run(root, model=None):
    from vulcaris.projects import Projects
    from vulcaris.spaces import retrieve_relevant_pages
    import inspect

    report = {}
    engine = SimpleNamespace(state=SimpleNamespace(active_model=None, backend_mode="idle", lifecycle="idle"))
    ws = Projects(engine, root)
    ws.data["threads"] = {
        str(i): dict(title=f"Observation {i}", project="", updated=i, pinned=False, archived=False,
                     messages=[dict(role="assistant", text="sample text " * 170) for _ in range(10)])
        for i in range(500)}
    ws.save()
    ws = Projects(engine, root)
    state = ws.api({"action": "state", "compact": True})
    report["initial_bytes"] = len(json.dumps(state).encode())
    assert len(state["threads"]) == 500
    if "version" in state:
        assert report["initial_bytes"] < 200000
        report["reply_search_ms"], match = measure(lambda: ws.api(dict(action="search", query="Observation 479")))
        assert match["matches"] == ["479"]
    request = dict(action="state", compact=True, since=state.get("version"))
    report["idle_ms"], body = measure(lambda: json.dumps(ws.api(request)).encode())
    report["idle_bytes"] = len(body)
    report["rename_ms"], _ = measure(lambda: ws.api(dict(action="rename", thread="1", title="Review")))
    delta = ws.api(request)
    assert delta["threads"]["1"]["title"] == "Review"
    report["rename_bytes"] = len(json.dumps(delta).encode())
    if "version" in state:
        assert len(delta["threads"]) == 1 and len(body) < 1024
    docs = [dict(name="costs.pdf", pages=[
        ("Crew standby exceeded budget. Review delivery receipts for project %d. " % i) * 28
        for i in range(1000)])]
    options = {}
    if "index_path" in inspect.signature(retrieve_relevant_pages).parameters:
        options["index_path"] = root / "pages.bm25"
    (root / "pages.json").write_text(json.dumps({"sources": docs}), encoding="utf8")

    def search():
        return retrieve_relevant_pages(docs, "Which project exceeded the crew standby budget?", **options)
    report["first_query_ms"], first = measure(search, 1)
    report["repeat_query_ms"], repeat = measure(search)
    assert first == repeat and repeat["pages"]
    if options:
        assert options["index_path"].is_file()
    if model:
        from vulcaris.engine import BenchEngine
        from vulcaris.storage import BenchConfig
        runtime = BenchEngine(config=BenchConfig(models_dir=str(model.parent), placement_check=False))
        def launch():
            kwargs = {"reuse": True} if "reuse" in inspect.signature(runtime.launch).parameters else {}
            runtime.launch(str(model), context_length=8192, **kwargs)
            deadline = perf_counter() + 180
            while runtime.state.lifecycle == "loading" and perf_counter() < deadline:
                sleep(0.05)
            assert runtime.state.backend_mode == "llama-server" and runtime.state.lifecycle == "ready", runtime.status()
            return runtime.state.process.pid
        try:
            report["first_launch_ms"], pid = measure(launch, 1)
            report["repeat_launch_ms"], again = measure(launch, 1)
            report["same_process"] = pid == again
            if "reuse" in inspect.signature(runtime.launch).parameters:
                assert pid == again
        finally:
            runtime.stop()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, help="Optional local GGUF. Requires llama-server on PATH and a free engine port.")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["VULCARIS_HOME"] = tmp
        print(json.dumps(run(Path(tmp), args.model), indent=2))


if __name__ == "__main__":
    main()
