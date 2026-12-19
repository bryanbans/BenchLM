"""Manual Windows QA. Optional Playwright + installed Edge, never a runtime dependency."""
import argparse
import json
import os
from pathlib import Path
import shutil
import tempfile
import threading
import time

MODEL = "qwen2.5-coder-7b"
DRAFT = "next question " * 2
COLLECT = """() => {
    const input = document.querySelector('#promptInput');
    const data = window.probe = {keys: [], frames: [], running: true};
    let last;
    function tick(now) {
        if (!data.running) return;
        if (last !== undefined) data.frames.push(now - last);
        last = now;
        requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);
    input.oninput = e => {
        const start = e.timeStamp;
        requestAnimationFrame(() => requestAnimationFrame(() => data.keys.push(performance.now() - start)));
    };
}"""


def sample(page, streaming):
    from vulcaris.message_probe import distribution
    box = page.locator("#promptInput")
    box.fill("")
    box.click()
    page.evaluate(COLLECT)
    box.press_sequentially(DRAFT, delay=45)
    page.wait_for_function("n => probe.keys.length >= n", arg=len(DRAFT))
    data = page.evaluate("""() => {
        probe.running = false;
        document.querySelector('#promptInput').oninput = null;
        return probe;
    }""")
    if box.input_value() != DRAFT or len(data["keys"]) != len(DRAFT) or not data["frames"]:
        raise RuntimeError("Draft or frame sample incomplete.")
    if streaming != page.locator("#stopBtn").is_visible():
        raise RuntimeError("Generation changed state while typing.")
    return dict(input_to_second_frame_ms=distribution(data["keys"]), frame_gap_ms=distribution(data["frames"]))


def trial(browser, port, engine, reserve, threads, screen):
    page = browser.new_page(viewport={"width": 1360, "height": 890})
    page.set_default_timeout(15000)
    try:
        engine.launch(MODEL, context_length=2048, kv_quant="f16", reserve_gb=reserve, _threads=threads)
        deadline = time.monotonic() + 120
        while engine.state.lifecycle == "loading" and time.monotonic() < deadline:
            time.sleep(.1)
        state = engine.state
        if state.lifecycle != "ready" or state.backend_mode != "llama-server" or state.oom_retries:
            raise RuntimeError("Model did not load as requested.")
        page.goto(f"http://127.0.0.1:{port}")
        page.wait_for_function("() => latestStatus?.lifecycle === 'ready'")
        page.wait_for_timeout(1500)
        page.evaluate("""([model, reserve]) => {
            document.querySelector('#setupWizard').close();
            switchView('chat');
            selectedModelId = model;
            setRoutingMode('manual');
            document.querySelector('#reserveInput').value = String(reserve);
        }""", [MODEL, reserve])
        page.wait_for_timeout(500)
        if state.active_plan.tier_mode != ("hybrid_gpu_ram" if reserve else "gpu_only"):
            raise RuntimeError("Expected GPU and hybrid placements. Check available VRAM.")
        idle = sample(page, False)
        page.locator("#promptInput").fill("Write 100 numbered travel tips for train journeys. Give each tip two sentences.")
        page.locator("#sendBtn").click()
        page.wait_for_function("() => document.querySelector('.msg-asst-body')?.innerText.length > 20 && !!activeAbort")
        reply = page.locator(".msg-asst-body").last
        before = len(reply.inner_text())
        active = sample(page, True)
        if len(reply.inner_text()) <= before or engine.state is not state or state.active_plan.reserve_gb != reserve:
            raise RuntimeError("Stream or launch changed during measurement.")
        if screen:
            page.screenshot(path=str(screen))
        page.locator("#stopBtn").click()
        page.locator("#stopBtn").wait_for(state="hidden")
        if page.locator("#promptInput").input_value() != DRAFT:
            raise RuntimeError("Stop discarded the draft.")
        return dict(threads=threads, simulated_reserve_gib=reserve, tier=state.active_plan.tier_mode,
                    layers=state.active_plan.gpu_layers, idle=idle, streaming=active, draft_preserved=True)
    finally:
        page.close()
        engine.stop()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--export", type=Path, required=True)
    parser.add_argument("--screenshot", type=Path)
    parser.add_argument("--reverse", action="store_true", help="Reverse the order of the four launches")
    args = parser.parse_args()
    if os.name != "nt":
        parser.error("Windows required.")
    source = args.source.resolve()
    if args.export.exists() or (args.screenshot and (args.screenshot.exists() or args.screenshot == args.export)):
        parser.error("Use new output paths.")
    with tempfile.TemporaryDirectory() as folder:
        os.environ["VULCARIS_HOME"] = folder
        from playwright.sync_api import sync_playwright
        from vulcaris.server import create_server
        from vulcaris.models import get_model
        from vulcaris.downloader import verify_sha256
        from vulcaris.screening import runtime_digest

        spec = get_model(MODEL)
        file = source / "models" / spec.default_filename
        if not file.is_file() or not verify_sha256(file, spec.sha256):
            parser.error("Model checksum mismatch.")
        shutil.copytree(source / "bin", Path(folder) / "bin")
        models = Path(folder) / "models"
        models.mkdir(exist_ok=True)
        shutil.copyfile(file, models / file.name)
        server, engine = create_server(port=0)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        report = dict(schema="studio-edge-v1", reverse=args.reverse, model=MODEL, sha256=spec.sha256, outcome="failed", runs=[],
                      runtime=runtime_digest(engine.hardware.llama_server_path))
        try:
            with args.export.open("x", encoding="utf8") as out:
                try:
                    with sync_playwright() as pw:
                        browser = pw.chromium.launch(channel="msedge", headless=True)
                        report["edge"] = browser.version
                        order = [(0, 4), (0, 8), (12, 8), (12, 4)]
                        if args.reverse:
                            order.reverse()
                        for i, (reserve, threads) in enumerate(order):
                            row = trial(browser, server.server_port, engine, reserve, threads,
                                        args.screenshot if i == 0 else None)
                            report["runs"].append(row)
                            print(row, flush=True)
                        browser.close()
                    report["outcome"] = "complete"
                finally:
                    json.dump(report, out, indent=2, allow_nan=False)
        finally:
            server.shutdown()
            server.server_close()
            engine.stop()


if __name__ == "__main__":
    main()
