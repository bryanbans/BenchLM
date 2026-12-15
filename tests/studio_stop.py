"""Manual Windows QA for Studio Stop. Optional Playwright + installed Edge, never a runtime dependency.

Run with an isolated BENCHLM_HOME that already holds the engine (bin) and one verified model:
    python tests/studio_stop.py --export stop-studio.json
Reports three separate facts per stop: the browser disconnect, the observed slot idle and verified recovery.
"""
import argparse
import json
import os
import threading
import time
from pathlib import Path
from urllib.request import urlopen

MODEL = "qwen2.5-coder-7b"
DRAFT = "next question about the archive"
FILLER = "Record %d: the survey team logged a fictional repair at relay station %d. "


def slots(engine):
    with urlopen(engine.state.upstream_url + "/slots", timeout=5) as response:
        return json.load(response)[0]


def wait_idle(engine, started, limit=30):
    while time.perf_counter() - started < limit:
        if not slots(engine)["is_processing"]:
            return round((time.perf_counter() - started) * 1000, 1)
        time.sleep(0.01)
    raise TimeoutError("Slot stayed busy after Stop.")


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def history(page):
    return page.evaluate("() => chatHistory.map(m => ({role: m.role, stopped: !!m.stopped, text: m.content}))")


def send(page, text):
    page.locator("#promptInput").fill(text)
    page.locator("#sendBtn").click()


def finish(page):
    page.wait_for_function("() => !activeAbort", timeout=120000)


def stop_row(page, engine, mode, text):
    before = len(history(page))
    send(page, text)
    if mode == "generation":
        page.wait_for_function("() => document.querySelector('.msg-asst-body:last-of-type, .msg-asst-body')"
                               " && [...document.querySelectorAll('.msg-asst-body')].at(-1).innerText.length > 20")
    else:
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            slot = slots(engine)
            if slot["is_processing"] and 0 < slot.get("n_prompt_tokens_processed", 0):
                break
            time.sleep(0.005)
        else:
            raise TimeoutError("Ingestion never observed.")
    page.locator("#promptInput").fill(DRAFT)  # an unsent draft typed while the reply runs
    shown_before = page.locator(".msg-asst-body").last.inner_text()
    started = time.perf_counter()
    page.locator("#stopBtn").click()
    page.locator("#stopBtn").wait_for(state="hidden")
    disconnected_ms = round((time.perf_counter() - started) * 1000, 1)
    idle_ms = wait_idle(engine, started)
    rows = history(page)
    last = rows[-1]
    check(len(rows) == before + 2 and last["role"] == "assistant" and last["stopped"], "Stopped reply not stored with flag.")
    check("Generation stopped" not in last["text"], "Display note leaked into stored text.")
    check("Generation stopped" in page.locator(".msg-asst-body").last.inner_text(), "Stopped reply not labeled on screen.")
    check(page.locator("#promptInput").input_value() == DRAFT, "Stop discarded the unsent draft.")
    if mode == "ingestion":
        check(not shown_before.strip() and not last["text"].strip(), "Text appeared before ingestion finished.")
    else:
        check(last["text"].strip(), "Generation stop kept no partial text.")
    return dict(mode=mode, ui_disconnect_ms=disconnected_ms, slot_idle_ms=idle_ms,
                partial_chars=len(last["text"]), history_before=before, history_after=len(rows))


def verify_next(page, requests, expected_note):
    requests.clear()
    page.locator("#promptInput").fill("Reply with just the two letters OK without punctuation")
    page.locator("#sendBtn").click()
    deadline = time.monotonic() + 30
    while not requests and time.monotonic() < deadline:
        page.wait_for_timeout(50)
    check(requests, "Studio sent no request.")
    finish(page)
    body = json.loads(requests[-1])
    texts = [m["content"] if isinstance(m["content"], str) else json.dumps(m["content"]) for m in body["messages"]]
    check(any(expected_note in t for t in texts), "Model was not told the earlier reply was stopped.")
    check(not any("*(Generation stopped)*" in t for t in texts), "Display note was sent to the model.")
    reply = page.locator(".msg-asst-body").last.inner_text().strip()
    check(reply.startswith("OK"), "Next request did not succeed: " + reply[:40])
    return dict(next_request_ok=True, prior_messages_sent=len(body["messages"]) - 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--export", type=Path, required=True)
    args = parser.parse_args()
    if args.export.exists():
        parser.error("Use a new output path.")
    if "BENCHLM_HOME" not in os.environ:
        parser.error("Set an isolated BENCHLM_HOME.")
    from playwright.sync_api import sync_playwright
    from benchlm.server import create_server

    server, engine = create_server(port=0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    report = dict(schema="studio-stop-v1", model=MODEL, outcome="failed", rows=[])
    try:
        engine.launch(MODEL, context_length=8192, kv_quant="f16")
        deadline = time.monotonic() + 180
        while engine.state.lifecycle == "loading" and time.monotonic() < deadline:
            time.sleep(0.1)
        check(engine.state.lifecycle == "ready" and engine.state.backend_mode == "llama-server", "Model did not load.")
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="msedge", headless=True)
            page = browser.new_page(viewport={"width": 1360, "height": 890})
            page.set_default_timeout(30000)
            requests = []
            page.on("request", lambda r: requests.append(r.post_data) if r.url.endswith("/v1/chat/completions") else None)
            page.goto(f"http://127.0.0.1:{server.server_port}")
            page.wait_for_function("() => latestStatus?.lifecycle === 'ready'")
            page.evaluate("""model => {
                document.querySelector('#setupWizard').close();
                switchView('chat');
                selectedModelId = model;
                setRoutingMode('manual');
            }""", MODEL)
            long_text = "".join(FILLER % (i, i) for i in range(260)) + "\nList every record in detail."
            for mode, text, note in (
                ("generation", "Write 100 numbered travel tips for train journeys. Give each tip two sentences.",
                 "[Reply stopped by user before it finished.]"),
                ("ingestion", long_text, "[Reply stopped by user before any text appeared.]"),
            ):
                row = stop_row(page, engine, mode, text)
                row.update(verify_next(page, requests, note))
                report["rows"].append(row)
            chat_id = page.evaluate("() => chatId")
            with urlopen(f"http://127.0.0.1:{server.server_port}/api/chats/{chat_id}", timeout=5) as response:
                saved = json.load(response)
            flags = [m.get("stopped", False) for m in saved["messages"] if m["role"] == "assistant"]
            check(flags == [True, False, True, False], f"Saved chat flags unexpected: {flags}")
            report["saved_stop_flags"] = flags
            page.reload()
            page.wait_for_function("() => latestStatus?.lifecycle === 'ready'")
            page.evaluate("id => switchChatSession(id)", chat_id)
            page.wait_for_timeout(1500)
            report["reloaded_notes"] = page.locator("#chatThread").inner_text().count("Generation stopped")
            check(report["reloaded_notes"] == 2, "Reloaded chat did not show both stop notes.")
            browser.close()
        report["outcome"] = "passed"
    finally:
        engine.stop()
        server.shutdown()
        args.export.write_text(json.dumps(report, indent=2), encoding="utf8")
    print(json.dumps(report, indent=2))
    return 0 if report["outcome"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
