"""End-to-end unit and integration tests for Airlock, Private Spaces, Office docs, PII Redactor, and Sandbox Runner."""

from __future__ import annotations

import email.message
import json
import os
import socket
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from io import BytesIO
from pathlib import Path
from unittest.mock import Mock, patch

from pypdf import PdfReader, PdfWriter

from vulcaris.airlock import AIRLOCK, AirlockBlockedError, detect_device_offline, is_loopback_target
from vulcaris.documents import MAX_SCAN_PAGES, ScanNeedsVision, extract_document
from vulcaris.engine import BenchEngine, EngineState
from vulcaris.models import get_model
from vulcaris.redactor import redact_sensitive_text
from vulcaris.sample_packs import build_clean_pdf, build_clean_docx, build_clean_xlsx, get_sample_packs_metadata
from vulcaris.sandbox import run_isolated_script
from tests.isolation import require_isolation
from vulcaris.server import create_server
from vulcaris.spaces import retrieve_relevant_pages
from vulcaris.storage import BenchConfig
from tests.test_benchlm import _mock_hw


class TestSpacesAirlockDocsAndSandbox(unittest.TestCase):
    def tearDown(self) -> None:
        AIRLOCK.set_locked(False)
        AIRLOCK.set_ephemeral_mode(False)
        AIRLOCK.reset_counters()

    def test_offline_lock_snapshot_never_resolves_hostname(self):
        AIRLOCK.set_locked(True)
        with patch("vulcaris.airlock.detect_device_offline") as probe:
            state = AIRLOCK.snapshot()
        probe.assert_not_called()
        self.assertTrue(state["airlock_locked"])
        self.assertIsNone(state["device_offline"])
        self.assertIn("Offline Lock ON", state["headline"])

    @patch("vulcaris.airlock.sys.platform", "darwin")
    @patch("socket.getaddrinfo", side_effect=AssertionError("unexpected DNS lookup"))
    @patch("vulcaris.hardware._run_quiet")
    def test_macos_interface_snapshot(self, run, resolver):
        local = "lo0:\n inet 127.0.0.1 netmask 0xff000000\n inet6 fe80::1%lo0 prefixlen 64"
        for output, expected in [(None, None), ("no addresses", None), (local, True),
                                 (local + "\n inet 192.168.1.2 netmask 0xffffff00", False),
                                 ("inet6 2001:db8::2 prefixlen 64", False)]:
            run.return_value = output
            self.assertIs(detect_device_offline(), expected)
        run.assert_called_with(["/sbin/ifconfig", "-a"], timeout=1.0)

    def test_airlock_socket_guard_blocks_external_and_allows_loopback(self) -> None:
        self.assertTrue(is_loopback_target("127.0.0.1"))
        self.assertTrue(is_loopback_target("localhost"))
        self.assertTrue(is_loopback_target("::1"))
        self.assertFalse(is_loopback_target("93.184.216.34"))
        self.assertFalse(is_loopback_target("huggingface.co"))

        AIRLOCK.reset_counters()
        AIRLOCK.set_locked(True)

        # External TCP connect must fail before sending a single packet
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            with self.assertRaises(AirlockBlockedError):
                s.connect(("93.184.216.34", 443))
        finally:
            s.close()
        self.assertEqual(AIRLOCK.blocked_attempts, 1)

        # Loopback TCP connect must remain permitted
        listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)
        port = listener.getsockname()[1]
        client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            client.connect(("127.0.0.1", port))
            conn, _ = listener.accept()
            conn.close()
        finally:
            client.close()
            listener.close()

    def test_pdf_scans_keep_page_order_and_report_missing_text(self) -> None:
        writer = PdfWriter()
        embedded = PdfReader(BytesIO(build_clean_pdf([[("Embedded source text", False)]])))
        writer.add_page(embedded.pages[0])
        writer.add_blank_page(width=612, height=792)
        writer.add_blank_page(width=612, height=792)
        data = BytesIO()
        writer.write(data)
        transcribe = Mock(side_effect=["Scanned approval code R36", ""])
        result = extract_document("mixed.pdf", data.getvalue(), transcribe_page=transcribe)
        self.assertEqual(result["pages"], [embedded.pages[0].extract_text().strip(), "Scanned approval code R36", ""])
        self.assertEqual(result["ocr_pages"], [2])
        self.assertIn("1 of 3 pages", result["scan_notice"])
        self.assertEqual(transcribe.call_count, 2)
        self.assertTrue(transcribe.call_args.args[0].startswith("data:image/png;base64,"))
        result = extract_document("mixed.pdf", data.getvalue())
        self.assertIn("Start a local vision model", result["scan_notice"])
        self.assertTrue(result["needs_vision"])

    def test_scan_limit_prevents_unbounded_inference(self) -> None:
        writer = PdfWriter()
        for _ in range(MAX_SCAN_PAGES + 1):
            writer.add_blank_page(width=612, height=792)
        data = BytesIO()
        writer.write(data)
        transcribe = Mock()
        with self.assertRaisesRegex(ValueError, "Split the PDF"):
            extract_document("scan.pdf", data.getvalue(), transcribe_page=transcribe)
        transcribe.assert_not_called()

    def test_scan_requires_ready_vision_and_rejects_incomplete_transcripts(self) -> None:
        engine = BenchEngine(hardware=_mock_hw(vram=16, ram_avail=32))
        image = "data:image/png;base64,example"
        with self.assertRaisesRegex(ScanNeedsVision, "Start a local vision model"):
            engine.transcribe_pdf_page(image)
        engine.state = EngineState(
            active_model=get_model("qwen2.5-vl-7b"), backend_mode="llama-server", lifecycle="ready",
            mmproj_path="projector.gguf", upstream_url="http://127.0.0.1:1234",
        )
        choice = {"message": {"content": "Scanned text"}, "finish_reason": "length"}
        with patch.object(engine, "_forward_json", return_value={"choices": [choice]}) as forward:
            with self.assertRaisesRegex(ValueError, "Could not finish"):
                engine.transcribe_pdf_page(image)
            choice["finish_reason"] = "stop"
            self.assertEqual(engine.transcribe_pdf_page(image), "Scanned text")
        messages = forward.call_args.args[1]["messages"]
        self.assertEqual(messages[0]["content"][-1]["image_url"]["url"], image)
        with patch.object(engine, "_forward_json", side_effect=urllib.error.URLError("offline")):
            with self.assertRaisesRegex(ValueError, "Could not finish"):
                engine.transcribe_pdf_page(image)

    def test_docx_xlsx_and_eml_extraction(self) -> None:
        docx_bytes = build_clean_docx(
            [
                ["Section 1: Purchasing sign-off required above $3,500."],
                ["Section 2: Field verification 24h before crew mobilization."],
            ]
        )
        doc_res = extract_document("SOP.docx", docx_bytes)
        self.assertEqual(len(doc_res["pages"]), 2)
        self.assertIn("$3,500", doc_res["pages"][0])
        self.assertIn("24h before crew", doc_res["pages"][1])

        xlsx_bytes = build_clean_xlsx(
            [
                ("Margins", [["Job", "Variance"], ["JB-204", "-$23,520"]]),
                ("Standby", [["Code", "Amount"], ["99-STANDBY", "$34,720"]]),
            ]
        )
        xls_res = extract_document("Costs.xlsx", xlsx_bytes)
        self.assertEqual(len(xls_res["pages"]), 2)
        self.assertIn("Worksheet: Margins", xls_res["pages"][0])
        self.assertIn("-$23,520", xls_res["pages"][0])
        self.assertIn("99-STANDBY", xls_res["pages"][1])

        msg = email.message.EmailMessage()
        msg["Subject"] = "Updated Lumber Drop"
        msg["From"] = "dispatcher@vendor.example"
        msg["To"] = "pm@ridgeway.example"
        msg.set_content("LVL beams are backordered until Friday at 10:30 AM.")
        eml_res = extract_document("vendor-update.eml", msg.as_bytes())
        self.assertEqual(len(eml_res["pages"]), 1)
        self.assertIn("Updated Lumber Drop", eml_res["pages"][0])
        self.assertIn("backordered until Friday", eml_res["pages"][0])

    def test_pii_redactor_preserves_citations_and_scrubs_identifiers(self) -> None:
        sample = (
            "Client Arthur Pendelton (SSN: 412-58-9034, Member ID: HBP-884920-A, Acct: 7749-2201-883, "
            "EIN: 84-3920144) can be reached at a.pendelton61@example.org or (503) 555-0194. "
            "Check [Source: Health-Benefits-Summary.pdf, p. 2] before 2026-12-18 for the $4,500 cap."
        )
        res = redact_sensitive_text(sample, custom_terms=["Arthur Pendelton"])
        out = res["redacted_text"]
        self.assertNotIn("412-58-9034", out)
        self.assertNotIn("HBP-884920-A", out)
        self.assertNotIn("7749-2201-883", out)
        self.assertNotIn("84-3920144", out)
        self.assertNotIn("a.pendelton61@example.org", out)
        self.assertNotIn("555-0194", out)
        self.assertNotIn("Arthur Pendelton", out)
        # Citations, dates, and dollar figures must remain intact!
        self.assertIn("[Source: Health-Benefits-Summary.pdf, p. 2]", out)
        self.assertIn("2026-12-18", out)
        self.assertIn("$4,500", out)
        self.assertGreaterEqual(res["total_redactions"], 6)

    def test_bm25_page_retrieval_scales_across_semester_collection(self) -> None:
        # Simulate a 30-page semester note collection where only page 19 discusses Peevyhouse restoration cost
        filler_pages = [
            f"Lecture {i}: Offer, acceptance, mailbox rule, and consideration basics for week {i}."
            for i in range(1, 31)
        ]
        filler_pages[18] = (
            "Lecture 19 Remedies Deep Dive: Peevyhouse v. Garland Coal restoration cost ($29,000) "
            "versus diminution in value ($300) and willful breach under Restatement 348."
        )
        sources = [
            {"name": "Contracts-Semester-Outline.docx", "kind": "document", "pages": filler_pages},
            {
                "name": "Exam-Checklist.txt",
                "kind": "document",
                "pages": ["Always check express conditions precedent and subjective homestead value in Peevyhouse hypos."],
            },
        ]
        ret = retrieve_relevant_pages(
            sources,
            "How does Peevyhouse handle restoration cost versus diminution in value?",
            token_budget=320,
        )
        self.assertTrue(ret["retrieved"])
        self.assertEqual(ret["total_pages"], 31)
        self.assertLess(ret["selected_pages"], 15)
        cited_pairs = {(p["name"], p["page"]) for p in ret["pages"]}
        self.assertIn(("Contracts-Semester-Outline.docx", 19), cited_pairs)
        self.assertIn(("Exam-Checklist.txt", 1), cited_pairs)

    def test_isolated_sandbox_script_executes_math_and_blocks_escape(self) -> None:
        require_isolation(self)

        res = run_isolated_script(
            code=(
                "import csv\n"
                "with open('costs.csv', encoding='utf-8') as f:\n"
                "    total = sum(int(r['overrun']) for r in csv.DictReader(f))\n"
                "print(f'TOTAL_OVERRUN={total}')\n"
            ),
            data_files={"costs.csv": "category,overrun\nstandby,31720\nrush,10340\n"},
        )
        self.assertTrue(res["available"])
        self.assertTrue(res["ok"])
        self.assertIn("TOTAL_OVERRUN=42060", res["stdout"])

        escape = run_isolated_script(
            code="import socket\ns = socket.socket()\ns.connect(('127.0.0.1', 4141))\n"
        )
        self.assertFalse(escape["ok"])

    def test_server_spaces_sample_packs_airlock_ephemeral_and_brief_apis(self) -> None:
        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ, {"VULCARIS_HOME": str(Path(td) / "home")}):
            models_d = Path(td) / "models"
            chats_d = Path(td) / "chats"
            spaces_d = Path(td) / "spaces"
            models_d.mkdir()
            cfg = BenchConfig(models_dir=str(models_d))
            engine = BenchEngine(hardware=_mock_hw(vram=16.0, ram_avail=32.0), config=cfg)
            server, _ = create_server(
                host="127.0.0.1",
                port=0,
                engine=engine,
                chats_root=chats_d,
                spaces_root=spaces_d,
            )
            port = server.server_address[1]
            root = f"http://127.0.0.1:{port}"
            threading.Thread(target=server.serve_forever, daemon=True).start()

            def _api(path: str, body: dict | None = None) -> dict:
                req = urllib.request.Request(
                    root + path,
                    data=None if body is None else json.dumps(body).encode("utf-8"),
                    headers={"Content-Type": "application/json", "Origin": root, "Host": f"127.0.0.1:{port}"},
                    method="GET" if body is None else "POST",
                )
                with urllib.request.urlopen(req, timeout=15) as resp:
                    return json.loads(resp.read().decode("utf-8"))

            try:
                # 1. UI & documents.js serve new positioning & features cleanly
                with urllib.request.urlopen(root + "/") as r:
                    html_txt = r.read().decode("utf-8")
                self.assertIn("What would you like to do?", html_txt)
                self.assertIn("Everyday tasks", html_txt)
                self.assertIn("Sample files", html_txt)
                self.assertIn("Developer tools", html_txt)
                self.assertNotIn("0 B sent", html_txt)
                self.assertIn("airlockPopover", html_txt)
                self.assertIn("briefPane", html_txt)
                self.assertIn("Second opinion", html_txt)

                # 2. Sample packs metadata & 1-click Retirement Space instantiation
                packs = _api("/api/sample-packs")["packs"]
                self.assertEqual(len(packs), len(get_sample_packs_metadata()))
                created = _api("/api/spaces/from-sample", {"pack_id": "retirement-prep"})
                sp = created["space"]
                sid = sp["id"]
                self.assertEqual(len(sp["sources"]), 3)
                self.assertFalse(_api("/api/spaces")["spaces"][0]["has_assistant"])
                settings = {"id": sid, "name": sp["name"], "default_mode": sp["default_mode"]}
                _api("/api/spaces", {**settings, "assistant_instructions": " Cite the benefits guide. "})
                self.assertTrue(_api("/api/spaces")["spaces"][0]["has_assistant"])
                _api("/api/spaces", settings)
                reopened = _api(f"/api/spaces/{sid}")
                self.assertEqual(reopened["assistant_instructions"], "Cite the benefits guide.")
                self.assertEqual(len(reopened["sources"]), 3)
                _api("/api/spaces", {**settings, "assistant_instructions": ""})
                self.assertFalse(_api("/api/spaces")["spaces"][0]["has_assistant"])

                # 3. Render original PDF page from the Space's stored PDF blob
                pg_img = _api(
                    "/api/spaces/document-page",
                    {"space_id": sid, "name": "Health-Benefits-Summary.pdf", "page": 1},
                )
                self.assertTrue(pg_img["image"].startswith("data:image/png;base64,"))

                # 4. Working Brief pinning + PII-redacted export
                _api(
                    "/api/spaces/pins/add",
                    {
                        "space_id": sid,
                        "category": "Questions to Ask",
                        "text": "Confirm Medicare Part B coordination for Member ID: HBP-884920-A (SSN: 412-58-9034).",
                    },
                )
                brief_clean = _api("/api/spaces/brief", {"space_id": sid, "redact": False})
                self.assertIn("412-58-9034", brief_clean["markdown"])
                brief_redacted = _api("/api/spaces/brief", {"space_id": sid, "redact": True})
                self.assertNotIn("412-58-9034", brief_redacted["markdown"])
                self.assertNotIn("HBP-884920-A", brief_redacted["markdown"])
                self.assertGreaterEqual(brief_redacted["total_redactions"], 2)

                # 5. Ephemeral Private Session writes zero chat files to disk
                _api("/api/airlock", {"ephemeral_mode": True, "airlock_locked": True})
                eph_saved = _api(
                    "/api/chats",
                    {"id": "private_1", "messages": [{"role": "user", "content": "Sensitive note"}]},
                )
                self.assertTrue(eph_saved.get("ephemeral"))
                self.assertEqual(list(chats_d.glob("*.json")) if chats_d.exists() else [], [])

                # 6. Offline Lock rejects model downloads with 403 Forbidden
                dl_req = urllib.request.Request(
                    root + "/api/downloads/start",
                    data=json.dumps({"model_id": "qwen2.5-coder-7b"}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with self.assertRaises(urllib.error.HTTPError) as err_ctx:
                    urllib.request.urlopen(dl_req)
                self.assertEqual(err_ctx.exception.code, 403)
            finally:
                AIRLOCK.set_locked(False)
                AIRLOCK.set_ephemeral_mode(False)
                engine.stop()
                server.shutdown()
                server.server_close()


if __name__ == "__main__":
    unittest.main()
