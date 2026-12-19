"""Built-in synthetic sample packs for real-world Private Spaces (.pdf, .docx, .xlsx) — works offline and in single-file .exe."""

from __future__ import annotations

import textwrap
import zipfile
from io import BytesIO
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape as xml_escape

from vulcaris.spaces import add_source_to_space, create_or_update_space


def build_clean_pdf(pages_lines: list[list[tuple[str, bool]]]) -> bytes:
    """Build a valid multi-page vector PDF (base14 Helvetica + Helvetica-Bold) readable by pypdf and pypdfium2."""
    objects: list[bytes] = []

    def _add_obj(body: bytes) -> int:
        objects.append(body)
        return len(objects)

    def _esc_pdf(s: str) -> str:
        # Keep printable ASCII / WinAnsi safe characters
        ascii_s = (
            s.replace("—", " - ")
            .replace("–", "-")
            .replace("“", '"')
            .replace("”", '"')
            .replace("’", "'")
            .replace("•", "*")
        )
        ascii_s = ascii_s.encode("latin-1", errors="replace").decode("latin-1")
        return ascii_s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    font_reg_id = _add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    font_bold_id = _add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
    pages_placeholder_id = _add_obj(b"")  # filled after page objects are created

    page_ids: list[int] = []
    total_pgs = len(pages_lines)
    for pg_idx, raw_entries in enumerate(pages_lines, start=1):
        cmds: list[str] = ["BT"]
        y = 742
        for line_text, is_bold in raw_entries:
            if not line_text.strip():
                y -= 10
                continue
            wrap_w = 76 if is_bold else 86
            wrapped = textwrap.wrap(line_text, width=wrap_w) or [""]
            for sub in wrapped:
                if y < 56:
                    break
                font_ref = "/F2 11.5 Tf" if is_bold else "/F1 10 Tf"
                cmds.append(f"{font_ref} 1 0 0 1 52 {y} Tm ({_esc_pdf(sub)}) Tj")
                y -= 16 if is_bold else 13.5
        cmds.append(f"/F1 8.5 Tf 1 0 0 1 52 34 Tm (Synthetic sample document for Vulcaris local demo - Page {pg_idx} of {total_pgs}) Tj")
        cmds.append("ET")
        stream_bytes = "\n".join(cmds).encode("latin-1", errors="replace")
        content_id = _add_obj(
            f"<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii")
            + stream_bytes
            + b"\nendstream"
        )
        page_dict = (
            f"<< /Type /Page /Parent {pages_placeholder_id} 0 R "
            f"/MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 {font_reg_id} 0 R /F2 {font_bold_id} 0 R >> >> "
            f"/Contents {content_id} 0 R >>"
        ).encode("ascii")
        page_ids.append(_add_obj(page_dict))

    kids_str = " ".join(f"{pid} 0 R" for pid in page_ids)
    objects[pages_placeholder_id - 1] = f"<< /Type /Pages /Kids [{kids_str}] /Count {len(page_ids)} >>".encode("ascii")
    catalog_id = _add_obj(f"<< /Type /Catalog /Pages {pages_placeholder_id} 0 R >>".encode("ascii"))

    buf = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets: list[int] = [0]
    for idx, obj_body in enumerate(objects, start=1):
        offsets.append(len(buf))
        buf.extend(f"{idx} 0 obj\n".encode("ascii"))
        buf.extend(obj_body)
        buf.extend(b"\nendobj\n")

    xref_pos = len(buf)
    buf.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    buf.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        buf.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    buf.extend(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root {catalog_id} 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n"
        ).encode("ascii")
    )
    return bytes(buf)


def build_clean_docx(pages_paragraphs: list[list[str]]) -> bytes:
    """Build a valid OOXML Word (.docx) file with paragraphs and explicit page breaks between sections."""
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        "</Types>"
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="word/document.xml"/>'
        "</Relationships>"
    )

    body_xml: list[str] = []
    for p_idx, paras in enumerate(pages_paragraphs):
        if p_idx > 0:
            body_xml.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
        for para in paras:
            body_xml.append(f"<w:p><w:r><w:t xml:space=\"preserve\">{xml_escape(para)}</w:t></w:r></w:p>")

    doc_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{''.join(body_xml)}</w:body>"
        "</w:document>"
    )

    bio = BytesIO()
    with zipfile.ZipFile(bio, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("word/document.xml", doc_xml)
    return bio.getvalue()


def _excel_col_letter(col_idx: int) -> str:
    res = ""
    n = col_idx + 1
    while n > 0:
        n, rem = divmod(n - 1, 26)
        res = chr(65 + rem) + res
    return res


def build_clean_xlsx(sheets: list[tuple[str, list[list[str]]]]) -> bytes:
    """Build a valid OOXML Excel (.xlsx) workbook with named sheets and inline strings."""
    overrides = "".join(
        f'<Override PartName="/xl/worksheets/sheet{i}.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        for i in range(1, len(sheets) + 1)
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        f"{overrides}</Types>"
    )
    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="xl/workbook.xml"/>'
        "</Relationships>"
    )
    wb_rels_items = "".join(
        f'<Relationship Id="rId{i}" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
        f'Target="worksheets/sheet{i}.xml"/>'
        for i in range(1, len(sheets) + 1)
    )
    wb_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{wb_rels_items}</Relationships>'
    )
    wb_sheets = "".join(
        f'<sheet name="{xml_escape(name)}" sheetId="{i}" r:id="rId{i}"/>'
        for i, (name, _) in enumerate(sheets, start=1)
    )
    workbook_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f"<sheets>{wb_sheets}</sheets></workbook>"
    )

    bio = BytesIO()
    with zipfile.ZipFile(bio, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("xl/_rels/workbook.xml.rels", wb_rels)
        zf.writestr("xl/workbook.xml", workbook_xml)
        for s_idx, (_name, rows) in enumerate(sheets, start=1):
            row_xmls: list[str] = []
            for r_idx, row in enumerate(rows, start=1):
                cells: list[str] = []
                for c_idx, val in enumerate(row):
                    ref = f"{_excel_col_letter(c_idx)}{r_idx}"
                    cells.append(
                        f'<c r="{ref}" t="inlineStr"><is><t>{xml_escape(str(val))}</t></is></c>'
                    )
                row_xmls.append(f'<row r="{r_idx}">{"".join(cells)}</row>')
            sheet_xml = (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                f"<sheetData>{''.join(row_xmls)}</sheetData></worksheet>"
            )
            zf.writestr(f"xl/worksheets/sheet{s_idx}.xml", sheet_xml)
    return bio.getvalue()


def get_sample_packs_metadata() -> list[dict[str, Any]]:
    return [
        {
            "id": "daily-sop",
            "title": "Settle conflicting shop procedures and keep the decision",
            "persona": "Small business & operations",
            "space_name": "Print shop — Daily SOP",
            "description": "Three SOPs, a press method of procedure and a private ledger disagree about rush jobs. "
                           "Review both passages, record the owner's rule and draft a daily staff board.",
            "default_mode": "gaps",
            "starter_prompt": (
                "Compare the Finance SOP and the press method of procedure. Where do they disagree about rush jobs "
                "that have not cleared their deposit? Quote both passages with citations. Do not decide which rule controls."
            ),
            "files": ["01-Orders-SOP.txt", "02-Deposits-SOP.txt", "03-Press-MOP.txt", "04-Handover-SOP.txt",
                      "05-Private-ledger.csv"],
            "staff_private": ["05-Private-ledger.csv"],
        },
        {
            "id": "construction-ops",
            "title": "Find where a construction business is losing time",
            "persona": "Small business & operations",
            "space_name": "Ridgeway Builders — Ops & Job Costs",
            "description": "Cross-check purchasing & job-start SOPs (.docx + .pdf) against confidential Q3 job-cost spreadsheets (.xlsx) to catch missing handoffs and margin leaks.",
            "default_mode": "gaps",
            "starter_prompt": (
                "Work through our Purchasing SOP, Job-Start Procedure, and Q3 Job-Cost Report together. "
                "1) Who is currently supposed to confirm materials are physically on site before we send the crew, and where is the handoff breaking? "
                "2) Which jobs lost the most gross margin to crew standby and rush supplier orders? "
                "3) Draft a 5-point 24-hour pre-dispatch checklist for our Project Managers and Superintendents, citing exact files and pages."
            ),
            "files": ["Purchasing-SOP.docx", "Job-Start-Procedure.pdf", "Q3-Job-Cost-Report.xlsx"],
        },
        {
            "id": "law-school-tutor",
            "title": "Turn a semester of law school notes into a personal tutor",
            "persona": "Study & active recall",
            "space_name": "Contracts Remedies — Fall Semester",
            "description": "Compare case briefs (.pdf) and lecture notes (.docx), then practice new fact patterns one step at a time with page-cited feedback.",
            "default_mode": "tutor",
            "starter_prompt": (
                "Using only my Contracts Case Briefs and Remedies Class Notes, first compare in 4 bullet points how "
                "Jacob & Youngs v. Kent and Peevyhouse v. Garland Coal decide between cost-of-completion and diminution-in-value damages (cite pages). "
                "Then give me ONE new short fact pattern testing that boundary and wait for my answer before grading me or telling me which note to revisit."
            ),
            "files": ["Contracts-Case-Briefs.pdf", "Remedies-Class-Notes.docx"],
        },
        {
            "id": "retirement-prep",
            "title": "Walk into retirement appointments with better questions",
            "persona": "Personal finance, health & estate",
            "space_name": "2027 Retirement & Estate Folder",
            "description": "Sort through a retiree health benefits packet (.pdf), account statements (.xlsx), and revocable trust notes (.docx) to prepare grouped questions—with 1-click ID masking.",
            "default_mode": "questions",
            "starter_prompt": (
                "Help me prepare for three upcoming appointments using my folder. "
                "Group your output into three clear sections: "
                "1) Questions for my Health Insurer (flag enrollment deadlines and out-of-network traps), "
                "2) Key Figures & Elections to review with my Financial Adviser, and "
                "3) Unclear provisions to clarify with my Estate Attorney. "
                "Cite the exact file and page for every item."
            ),
            "files": ["Health-Benefits-Summary.pdf", "Retirement-Accounts-Overview.xlsx", "Revocable-Trust-Draft-Notes.docx"],
        },
    ]


def build_sample_pack_files(pack_id: str) -> list[tuple[str, bytes]]:
    """Synthesize realistic .pdf, .docx, and .xlsx bytes for one of the built-in sample packs."""
    if pack_id == "daily-sop":
        folder = Path(__file__).with_name("fixtures") / "print-shop-v1"
        names = next(m["files"] for m in get_sample_packs_metadata() if m["id"] == pack_id)
        return [(name, (folder / name).read_bytes()) for name in names]
    if pack_id == "construction-ops":
        purchasing_docx = build_clean_docx(
            [
                [
                    "RIDGEWAY BUILDERS LLC - STANDARD OPERATING PROCEDURE: PURCHASING & MATERIAL RELEASE (SOP-PUR-04)",
                    "Effective Date: March 1, 2026 | Owner: Purchasing Coordinator (Dana Ortiz) | Confidential Internal Operations",
                    "1. Purchase Order Approval: All job material POs above $3,500 require Project Manager (PM) sign-off against the estimating takeoff before release.",
                    "2. Supplier Lead-Time Log: Purchasing enters expected vendor ship dates into the ERP PO Tracker upon receiving vendor order acknowledgment.",
                    "3. Delivery Routing: Standard lumber, drywall, and conduit orders ship Direct-to-Site. Specialty fixtures and switchgear ship to the Ridgeway Yard.",
                    "4. Purchasing Completion Rule (Section 4.3): Once the vendor sends an electronic 'Order Scheduled / Shipped' confirmation email, Purchasing marks the PO status as 'RELEASED - COMPLETE' in the tracker.",
                ],
                [
                    "SOP-PUR-04 (Continued) - Backorders, Partial Shipments, and Rush Orders",
                    "5. Vendor Backorders: Vendors occasionally split deliveries without updating the master PO header. Purchasing does NOT call the jobsite or verify physical drop-off at the site gate; Purchasing relies on field personnel to report shortages.",
                    "6. Emergency / Same-Day Will-Call Orders (Section 6.2): If a crew is already on site and lacks required materials, Foremen may request an emergency local supply-house courier run. Warning: Same-day rush orders forfeit our 14% trade discount and incur a $185-$320 hot-shot delivery fee.",
                    "7. Yard Transfers: Materials delivered to the Ridgeway Yard require 48 hours notice to schedule the flatbed driver. No automatic alert is sent to the Field Superintendent when Yard items arrive.",
                ],
            ]
        )
        job_start_pdf = build_clean_pdf(
            [
                [
                    ("RIDGEWAY BUILDERS LLC - JOB-START & CREW DISPATCH PROCEDURE (SOP-OPS-09)", True),
                    ("", False),
                    ("Owner: Director of Field Operations ( Marcus Vance ) | Applies to: All Framing, MEP, and Finish Crews", False),
                    ("", False),
                    ("1. Weekly Crew Scheduling (Fridays 2:00 PM):", True),
                    ("Project Managers publish next week's crew dispatch board every Friday afternoon. A job phase is eligible for dispatch whenever its master PO status in the ERP tracker reads 'RELEASED - COMPLETE'.", False),
                    ("", False),
                    ("2. Morning Crew Dispatch (6:30 AM Direct-to-Site):", True),
                    ("To save travel time, 4-to-6 person crews drive directly to the client jobsite for a 6:30 AM start rather than stopping at the Ridgeway Yard.", False),
                    ("", False),
                    ("3. Material Verification Assumption (Section 3.4):", True),
                    ("Field Superintendents manage 4-5 active sites simultaneously and do NOT visit a new phase site 24 hours prior to crew arrival. Field Ops assumes 'RELEASED - COMPLETE' in the ERP means materials were physically delivered and staged on site.", False),
                ],
                [
                    ("SOP-OPS-09 (Page 2) - On-Site Shortages, Standby Time, and Change Logging", True),
                    ("", False),
                    ("4. Missing Material Protocol on Arrival:", True),
                    ("If a crew arrives at 6:30 AM and primary materials (e.g., LVL beams, 200A panels, custom windows) are missing or partially backordered, the Foreman calls Purchasing after 7:30 AM when supply houses open.", False),
                    ("", False),
                    ("5. Crew Standby Cost Impact:", True),
                    ("While waiting for vendor trace calls or hot-shot courier runs, crew labor is billed to Cost Code 99-STANDBY at an average fully burdened rate of $310/hour per crew. Unplanned standby cannot be billed to fixed-bid commercial clients.", False),
                    ("", False),
                    ("6. Open Audit Note (Q3 Review):", True),
                    ("Neither Purchasing (SOP-PUR-04 Sec 4.3 & 5) nor Field Superintendents (SOP-OPS-09 Sec 3.4) currently own physical pre-dispatch site verification or photo proof of delivery 24 hours before crew mobilization.", False),
                ],
            ]
        )
        job_cost_xlsx = build_clean_xlsx(
            [
                (
                    "Job Margin Summary",
                    [
                        ["Job ID", "Project Name", "Contract Type", "Bid Gross Margin %", "Actual Gross Margin %", "Margin Slip ($)", "Primary Variance Driver"],
                        ["JB-204", "Oakridge Dental Clinic", "Fixed Bid ($420,000)", "22.0%", "16.4%", "-$23,520", "38 hrs crew standby + 6 rush MEP supply runs (partial switchgear shipment)"],
                        ["JB-209", " Mercer Warehouse TI", "Fixed Bid ($610,000)", "19.5%", "14.7%", "-$29,280", "LVL headers sat at Ridgeway Yard unscheduled; framing crew waited 2 mornings"],
                        ["JB-212", " Maple St. Townhomes", "Fixed Bid ($340,000)", "21.0%", "20.6%", "-$1,360", "Foreman called vendor 24h early on own initiative; 0 standby hours"],
                        ["JB-215", "Harbor Vet Hospital", "Fixed Bid ($285,000)", "23.0%", "17.9%", "-$14,535", "22 hrs crew standby + lost 14% trade discount on emergency drywall/stud order"],
                    ],
                ),
                (
                    "Standby and Rush Breakdown",
                    [
                        ["Quarter", "Cost Category", "Budgeted ($)", "Actual Q3 ($)", "Overrun ($)", "Notes (Confidential - EIN: 84-3920144)"],
                        ["Q3 2026", "Code 99-STANDBY Crew Idle Labor", "$3,000", "$34,720", "+$31,720", "112 total crew-hours waiting between 6:30 AM and 10:00 AM across 9 dispatches"],
                        ["Q3 2026", "Emergency Will-Call & Hot-Shot Fees", "$1,500", "$11,840", "+$10,340", "31 rush courier runs + forfeited 14% trade discounts on local re-buys"],
                        ["Q3 2026", "Total Unrecovered Margin Leak", "$4,500", "$46,560", "+$42,060", "Concentrated on phases dispatched when ERP showed RELEASED without delivery proof"],
                    ],
                ),
            ]
        )
        return [
            ("Purchasing-SOP.docx", purchasing_docx),
            ("Job-Start-Procedure.pdf", job_start_pdf),
            ("Q3-Job-Cost-Report.xlsx", job_cost_xlsx),
        ]

    if pack_id == "law-school-tutor":
        cases_pdf = build_clean_pdf(
            [
                [
                    ("CONTRACTS I - REMEDIES & EXPECTATION DAMAGES CASE BRIEFS (FALL SEMESTER)", True),
                    ("", False),
                    ("CASE 1: Hadley v. Baxendale (Court of Exchequer, 1854)", True),
                    ("Facts: Millers' crankshaft broke, halting the steam mill. Carrier delayed delivery by 5 days due to neglect, unaware the mill had no spare shaft and stood completely idle.", False),
                    ("Rule (Consequential Damages Foreseeability): Contract damages are limited to those arising naturally (general damages) OR reasonably within the contemplation of BOTH parties at the time of contracting as the probable result of breach.", False),
                    ("Exam Trigger: Unless the breaching party had notice of special circumstances at contract formation, lost operating profits from special vulnerability are unrecoverable.", False),
                    ("", False),
                    ("CASE 2: Jacob & Youngs, Inc. v. Kent (N.Y. Court of Appeals, 1921 - Cardozo, J.)", True),
                    ("Facts: Builder constructed a country residence specifying 'Reading manufacture' wrought-iron pipe. Through inadvertent oversight (neither fraudulent nor willful), builder installed Cohoes pipe of identical quality, weight, and market value, encased inside finished walls.", False),
                    ("Rule (Substantial Performance & Economic Waste): Where a defect is trivial, innocent, and does not frustrate the contract's purpose, and tearing down completed work would cause grossly disproportionate economic waste, the measure of damages is Diminution in Value ($0 here), NOT Cost of Completion.", False),
                ],
                [
                    ("CONTRACTS I CASE BRIEFS (Page 2) - Aesthetic Specifications & Incidental Promises", True),
                    ("", False),
                    ("Jacob & Youngs Caveat (Cardozo's Dictum on Express Conditions & Aesthetics):", True),
                    ("Cardozo emphasized that an owner CAN make exact brand compliance an express condition precedent requiring literal fulfillment, or where idiosyncratic personal taste / art is the very object of the work, substantial performance will not excuse substitution.", False),
                    ("", False),
                    ("CASE 3: Peevyhouse v. Garland Coal & Mining Co. (Okla. Supreme Court, 1962)", True),
                    ("Facts: Farmers leased land for strip-mining only after insisting on a specific negotiated remedial clause requiring the coal company to restore the pitted farmland at lease end (skipping a standard $3,000 per-acre cash payment). Restoration would cost $29,000, but would increase the land's market value by only $300.", False),
                    ("Majority Holding: Awarded only $300 (diminution in market value). Because the remedial restoration clause was deemed 'merely incidental' to the main purpose of the coal lease and $29,000 was grossly disproportionate to the $300 economic gain, awarding cost of completion would yield an unconscionable windfall.", False),
                    ("Dissent & Modern Restatement (Second) Sec. 348(2) Critique:", True),
                    ("The dissent argued the Peevyhouses explicitly bargained for restoration of their family homestead (subjective/non-market value) and the breach was willful! Under modern Restatement Sec. 348(2), courts scrutinize whether subjective value to the promisee is genuine—if the owner truly intends to restore rather than pocket a windfall, cost of completion is favored unless clearly disproportionate to the owner's actual loss in value.", False),
                ],
            ]
        )
        notes_docx = build_clean_docx(
            [
                [
                    "PROF. CHEN - LECTURE 19 NOTES: COST OF COMPLETION vs. DIMINUTION IN VALUE FRAMEWORK",
                    "1. Default Expectation Baseline: Normally, an injured owner gets Cost of Completion / Repair so they receive the exact performance promised.",
                    "2. When Breaching Builders Win Diminution in Value (The 4-Factor Test):",
                    "   (a) Innocence vs. Willfulness: Was the departure inadvertent oversight (Jacob & Youngs) or deliberate corner-cutting to save money (Peevyhouse coal company)? Willful breach weighs heavily AGAINST capping damages at diminution.",
                    "   (b) Structural / Physical Destruction ('Economic Waste'): Does fixing the defect require demolishing sound, completed structure (tearing open finished masonry walls in Jacob & Youngs) vs. unperformed grading work on open land (Peevyhouse)?",
                ],
                [
                    "PROF. CHEN - LECTURE 19 NOTES (Section 2: Exam Traps & Fact-Pattern Checklist)",
                    "   (c) Incidental vs. Central Bargained-For Purpose: Was the clause boilerplate, or did the promisee trade away price/royalties specifically for that exact promise?",
                    "   (d) Commercial Property vs. Personal Homestead / Aesthetic Purpose: A commercial investor holding land purely for resale cares only about market value (windfall risk is high). A homeowner commissioning a custom heirloom fountain or restoring a family farm has genuine subjective value not captured by market appraisals.",
                    "3. EXAM TRAP TO WATCH: Do NOT jump straight to 'economic waste' just because Cost ($40,000) > Market Value Change ($2,000)! Always check: (1) Was there an express condition ('strictly conditioned upon...')? (2) Was the breach willful cost-saving? (3) Does fixing it destroy existing structure or merely finish omitted work? (4) Is the plaintiff's purpose personal/aesthetic or purely commercial?",
                ],
            ]
        )
        return [
            ("Contracts-Case-Briefs.pdf", cases_pdf),
            ("Remedies-Class-Notes.docx", notes_docx),
        ]

    if pack_id == "retirement-prep":
        benefits_pdf = build_clean_pdf(
            [
                [
                    ("2027 RETIREE HEALTH & SUPPLEMENTAL BENEFITS PACKET - SUMMARY OF COVERAGE", True),
                    ("", False),
                    ("Prepared for: Arthur Pendelton | DOB: 11/14/1961 | SSN: 412-58-9034 | Member ID: HBP-884920-A", False),
                    ("Contact Email: a.pendelton61@example.org | Phone: (503) 555-0194 | Plan Group #: GRP-77410", False),
                    ("", False),
                    ("1. Retiree Bridge Plan vs. Medicare Coordination (Section 1.2):", True),
                    ("Retirees aged 65+ MUST enroll in Medicare Part A and Part B within 60 days of their 65th birthday month. CRITICAL CLAUSE: Beginning the month you turn 65, this Retiree Plan pays SECONDARY to Medicare Part B—even if you did not actually enroll in Part B ('deemed Part B coordination', meaning the plan deducts the 80% Medicare share before paying!).", False),
                    ("", False),
                    ("2. Annual Deductible & Out-of-Pocket Maximum (2027 Plan Year):", True),
                    ("In-Network Deductible: $1,400 individual ($2,800 spouse + retiree). In-Network Out-of-Pocket Maximum: $4,500 individual.", False),
                    ("Out-of-Network Specialist Trap (Section 2.4): Out-of-network charges do NOT cross-accumulate toward your $4,500 in-network maximum, and balance billing above the 'Recognized Charge Schedule' has NO annual cap.", False),
                ],
                [
                    ("2027 RETIREE BENEFITS PACKET (Page 2) - Prior Authorization & Dental/Hearing Rider", True),
                    ("", False),
                    ("3. Imaging & Outpatient Procedure Prior Authorization (Section 4.1):", True),
                    ("Outpatient MRI, CT, PET scans, and joint injections require written pre-certification at least 5 business days in advance. Retroactive authorization is permitted ONLY for emergency room admissions—otherwise a $500 penalty applies and coinsurance drops from 80% to 50%.", False),
                    ("", False),
                    ("4. Optional Retiree Dental & Hearing Aid Rider (Election Deadline: December 18, 2026):", True),
                    ("Monthly Premium: $68/person. Covers $2,000/year dental + $2,500 hearing aid allowance every 36 months. ONE-TIME RULE (Section 5.3): If you waive the Dental & Hearing Rider during initial retirement election, you CANNOT re-enroll during future annual open enrollments.", False),
                ],
            ]
        )
        accounts_xlsx = build_clean_xlsx(
            [
                (
                    "Retirement Accounts",
                    [
                        ["Institution & Account", "Account Number", "Tax Treatment", "Current Balance", "Asset Allocation", "Notes / Upcoming Decisions"],
                        ["Vanguard Employer 401(k)", "Acct: 7749-2201-883", "Pre-Tax Traditional", "$684,500", "60% US Equity / 40% Total Bond", "0.06% expense ratio; allows Rule-of-55 / partial withdrawals or rollover to IRA"],
                        ["Fidelity Rollover IRA", "Acct: 9104-5528-119", "Pre-Tax Traditional", "$218,000", "55% Global Equity / 45% Treasury Ladder", "RMD begins at age 75 under SECURE 2.0 (born 1960 or later)"],
                        ["Fidelity Roth IRA", "Acct: 9104-5528-904", "Tax-Free Roth", "$142,300", "85% S&P 500 Index / 15% Cash", "No lifetime RMDs; ideal bucket for Roth conversion staging before Medicare IRMAA brackets"],
                        ["High-Yield Savings Reserve", "Acct: 4401-8832-012", "Taxable Cash", "$78,000", "4.35% APY Money Market", "18 months core living expense buffer"],
                    ],
                ),
                (
                    "Pension Election Options",
                    [
                        ["Pension Option (Irrevocable at Commencement)", "Monthly Benefit", "Spousal Survivor Benefit", "Break-Even / Risk Notes"],
                        ["Option A: Single-Life Annuity", "$2,480 / month", "$0 after retiree death", "Highest monthly check, but leaves spouse (Elena, age 62) with zero pension income"],
                        ["Option B: 50% Joint & Survivor", "$2,210 / month", "$1,105 / month for spouse's life", "Costs $270/mo ($3,240/yr) compared to Single-Life"],
                        ["Option C: 100% Joint & Survivor w/ Pop-Up", "$1,985 / month", "$1,985 / month for spouse's life", "Includes 'Pop-Up': if spouse predeceases retiree, benefit pops back up to $2,480/mo"],
                        ["Option D: Lump-Sum Cashout Offer", "$412,000 one-time", "Rollover to IRA (inheritable)", "Requires ~6.5%+ net return to match Option C guaranteed lifetime payout; election due Jan 15, 2027"],
                    ],
                ),
            ]
        )
        estate_docx = build_clean_docx(
            [
                [
                    "DRAFT SUMMARY MEMO - PENDELTON REVOCABLE LIVING TRUST & POWERS OF ATTORNEY",
                    "Attorney: Lauren Sato, Esq. (lsato@satoestatelaw.example) | Client File #: EST-2026-1108",
                    "1. Revocable Living Trust Funding Gap: The draft trust transfers the primary residence, but the Vanguard 401(k) and Fidelity IRAs still list an outdated 2009 beneficiary designation naming 'My Estate' as contingent beneficiary instead of individual children or a see-through conduit/accumulation sub-trust (risking an accelerated 5-year payout tax hit!).",
                    "2. Healthcare & Financial Power of Attorney 'Springing' Ambiguity (Clause 7.2): The draft Durable Financial Power of Attorney is written as a 'Springing POA' requiring written incapacity certificates from TWO independent licensed physicians (including 'the attending neurologist') before Elena Pendelton can pay bills or manage accounts.",
                    "3. Question Flagged in Margin: Ask Lauren whether two-physician springing certification causes 3-to-6 week delays with banks during a sudden hospitalization, versus an immediately effective POA between spouses.",
                ]
            ]
        )
        return [
            ("Health-Benefits-Summary.pdf", benefits_pdf),
            ("Retirement-Accounts-Overview.xlsx", accounts_xlsx),
            ("Revocable-Trust-Draft-Notes.docx", estate_docx),
        ]

    raise ValueError(f"Unknown sample pack '{pack_id}'.")


def instantiate_sample_space(pack_id: str, base_dir: Path | None = None) -> dict[str, Any]:
    """Create a fresh Private Space populated with all documents from `pack_id`."""
    meta = next((m for m in get_sample_packs_metadata() if m["id"] == pack_id), None)
    if not meta:
        raise ValueError(f"Unknown sample pack '{pack_id}'.")
    space = create_or_update_space(
        name=meta["space_name"],
        description=meta["description"],
        default_mode=meta["default_mode"],
        base_dir=base_dir,
    )
    for fname, raw_bytes in build_sample_pack_files(pack_id):
        space = add_source_to_space(space["id"], name=fname, raw_bytes=raw_bytes, base_dir=base_dir)
    if meta.get("staff_private"):
        from vulcaris.staff_copy import act
        space = act(space["id"], "private", {"names": meta["staff_private"]}, base_dir=base_dir)
    return {
        "space": space,
        "starter_prompt": meta["starter_prompt"],
        "default_mode": meta["default_mode"],
    }


def export_sample_packs_to_directory(examples_root: Path) -> list[Path]:
    """Write all built-in sample packs as real .pdf, .docx, and .xlsx files under `examples/`."""
    written: list[Path] = []
    for meta in get_sample_packs_metadata():
        folder = examples_root / meta["id"]
        folder.mkdir(parents=True, exist_ok=True)
        for fname, data in build_sample_pack_files(meta["id"]):
            fp = folder / fname
            fp.write_bytes(data)
            written.append(fp)
    return written
