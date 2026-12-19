"""Page-aware attachment extraction for PDF, Word (.docx), Excel (.xlsx), Email (.eml), CSV, and text. All text stays local."""

from __future__ import annotations

import base64
import email
import email.policy
import html
import math
import re
import threading
import xml.etree.ElementTree as ET
import zipfile
from collections.abc import Callable
from io import BytesIO

import pypdfium2 as pdfium
from pypdf import PdfReader

MAX_FILE_BYTES = 20 * 1024 * 1024
MAX_TEXT = 400_000
MAX_SCAN_PAGES = 8


class ScanNeedsVision(ValueError):
    """OCR requires a ready local vision model."""

MAX_UNZIPPED_BYTES = 48 * 1024 * 1024
_DOCX_PAGE_CHARS = 3200
_XLSX_ROWS_PER_PAGE = 90

_W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_SS_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
_REL_NS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


def _guard_zip_budget(zf: zipfile.ZipFile) -> None:
    total = 0
    for info in zf.infolist():
        if info.file_size > MAX_UNZIPPED_BYTES:
            raise ValueError("Archive entry inside this document is too large.")
        total += info.file_size
        if total > MAX_UNZIPPED_BYTES:
            raise ValueError("Uncompressed document size exceeds safety limit.")


def _extract_docx_pages(data: bytes) -> list[str]:
    try:
        zf = zipfile.ZipFile(BytesIO(data))
    except zipfile.BadZipFile as exc:
        raise ValueError("This .docx file could not be read. Make sure it is a modern Word (.docx) document.") from exc

    with zf:
        _guard_zip_budget(zf)
        if "word/document.xml" not in zf.namelist():
            raise ValueError("This .docx file does not contain readable Word text.")
        xml_bytes = zf.read("word/document.xml")

    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as exc:
        raise ValueError("Could not parse Word document XML.") from exc

    body = root.find(f"{_W_NS}body")
    if body is None:
        raise ValueError("This Word document is empty.")

    pages: list[str] = []
    cur_blocks: list[str] = []
    cur_len = 0

    def _flush() -> None:
        nonlocal cur_blocks, cur_len
        chunk = "\n".join(b for b in cur_blocks if b.strip()).strip()
        if chunk:
            pages.append(chunk)
        cur_blocks = []
        cur_len = 0

    def _para_text_and_breaks(p_elem: ET.Element) -> list[str]:
        """Extract paragraph text segments split on explicit Word page breaks."""
        segments: list[str] = []
        buf: list[str] = []
        for elem in p_elem.iter():
            tag = elem.tag
            if tag == f"{_W_NS}t" and elem.text:
                buf.append(elem.text)
            elif tag == f"{_W_NS}tab":
                buf.append("\t")
            elif tag == f"{_W_NS}br":
                br_type = elem.attrib.get(f"{_W_NS}type") or elem.attrib.get("type")
                if br_type == "page":
                    segments.append("".join(buf).strip())
                    buf = []
                else:
                    buf.append("\n")
            elif tag == f"{_W_NS}lastRenderedPageBreak":
                if buf:
                    segments.append("".join(buf).strip())
                    buf = []
        segments.append("".join(buf).strip())
        return segments

    for child in body:
        if child.tag == f"{_W_NS}p":
            segs = _para_text_and_breaks(child)
            for idx, seg in enumerate(segs):
                if idx > 0:
                    _flush()
                if seg:
                    if cur_len + len(seg) > _DOCX_PAGE_CHARS and cur_blocks:
                        _flush()
                    cur_blocks.append(seg)
                    cur_len += len(seg) + 1
        elif child.tag == f"{_W_NS}tbl":
            rows_txt: list[str] = []
            for tr in child.findall(f"{_W_NS}tr"):
                cells: list[str] = []
                for tc in tr.findall(f"{_W_NS}tc"):
                    cell_paras = [
                        " ".join(_para_text_and_breaks(p)).strip()
                        for p in tc.findall(f".//{_W_NS}p")
                    ]
                    cells.append(" ".join(cp for cp in cell_paras if cp))
                if any(cells):
                    rows_txt.append(" | ".join(cells))
            if rows_txt:
                tbl_block = "\n".join(rows_txt)
                if cur_len + len(tbl_block) > _DOCX_PAGE_CHARS and cur_blocks:
                    _flush()
                cur_blocks.append(tbl_block)
                cur_len += len(tbl_block) + 1

    _flush()
    if not pages:
        raise ValueError("This Word document has no readable text.")
    return pages


def _col_letters_to_index(cell_ref: str) -> int:
    letters = "".join(ch for ch in cell_ref if ch.isalpha()).upper()
    idx = 0
    for ch in letters:
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return max(0, idx - 1)


def _extract_xlsx_pages(data: bytes) -> list[str]:
    try:
        zf = zipfile.ZipFile(BytesIO(data))
    except zipfile.BadZipFile as exc:
        raise ValueError("This .xlsx file could not be read. Make sure it is an Excel (.xlsx) workbook.") from exc

    with zf:
        _guard_zip_budget(zf)
        names = set(zf.namelist())
        if "xl/workbook.xml" not in names:
            raise ValueError("This .xlsx workbook is missing worksheet metadata.")

        shared_strings: list[str] = []
        if "xl/sharedStrings.xml" in names:
            ss_root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in ss_root.findall(f"{_SS_NS}si"):
                parts = [t.text or "" for t in si.findall(f".//{_SS_NS}t")]
                shared_strings.append("".join(parts))

        rels_map: dict[str, str] = {}
        if "xl/_rels/workbook.xml.rels" in names:
            rels_root = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
            for rel in rels_root:
                rid = rel.attrib.get("Id", "")
                target = rel.attrib.get("Target", "").lstrip("/")
                if not target.startswith("xl/"):
                    target = f"xl/{target}"
                rels_map[rid] = target

        wb_root = ET.fromstring(zf.read("xl/workbook.xml"))
        sheet_entries: list[tuple[str, str]] = []
        for idx, sh in enumerate(wb_root.findall(f".//{_SS_NS}sheet"), start=1):
            sh_name = sh.attrib.get("name") or f"Sheet {idx}"
            rid = sh.attrib.get(f"{_REL_NS}id") or ""
            target = rels_map.get(rid) or f"xl/worksheets/sheet{idx}.xml"
            if target in names:
                sheet_entries.append((sh_name, target))

        if not sheet_entries:
            for nm in sorted(names):
                if nm.startswith("xl/worksheets/sheet") and nm.endswith(".xml"):
                    sheet_entries.append((PathLikeStem(nm), nm))

        pages: list[str] = []
        for sh_name, target in sheet_entries:
            ws_root = ET.fromstring(zf.read(target))
            rendered_rows: list[str] = []
            for row_el in ws_root.findall(f".//{_SS_NS}row"):
                vals_by_col: dict[int, str] = {}
                next_col = 0
                for c_el in row_el.findall(f"{_SS_NS}c"):
                    ref = c_el.attrib.get("r", "")
                    col_idx = _col_letters_to_index(ref) if ref else next_col
                    next_col = col_idx + 1
                    c_type = c_el.attrib.get("t", "")
                    v_el = c_el.find(f"{_SS_NS}v")
                    is_el = c_el.find(f"{_SS_NS}is")
                    val = ""
                    if c_type == "s" and v_el is not None and v_el.text is not None:
                        try:
                            s_idx = int(v_el.text)
                            val = shared_strings[s_idx] if 0 <= s_idx < len(shared_strings) else v_el.text
                        except ValueError:
                            val = v_el.text
                    elif c_type == "inlineStr" and is_el is not None:
                        val = "".join(t.text or "" for t in is_el.findall(f".//{_SS_NS}t"))
                    elif c_type == "b" and v_el is not None:
                        val = "TRUE" if v_el.text == "1" else "FALSE"
                    elif v_el is not None and v_el.text is not None:
                        val = v_el.text
                    val = " ".join(val.split())
                    if val:
                        vals_by_col[col_idx] = val
                if vals_by_col:
                    max_c = min(40, max(vals_by_col.keys()))
                    row_cells = [vals_by_col.get(i, "") for i in range(max_c + 1)]
                    rendered_rows.append(" | ".join(row_cells).rstrip(" |"))

            if not rendered_rows:
                continue

            total_parts = math.ceil(len(rendered_rows) / _XLSX_ROWS_PER_PAGE)
            header_row = rendered_rows[0]
            for part_idx in range(total_parts):
                start = part_idx * _XLSX_ROWS_PER_PAGE
                slice_rows = rendered_rows[start : start + _XLSX_ROWS_PER_PAGE]
                if part_idx > 0 and header_row not in slice_rows[:1]:
                    slice_rows = [header_row, *slice_rows]
                part_suffix = f" (Part {part_idx + 1}/{total_parts})" if total_parts > 1 else ""
                pages.append(f"Worksheet: {sh_name}{part_suffix}\n" + "\n".join(slice_rows))

    if not pages:
        raise ValueError("This Excel workbook has no readable cells.")
    return pages


def PathLikeStem(path_str: str) -> str:
    base = path_str.rsplit("/", 1)[-1]
    return base[:-4] if base.endswith(".xml") else base


def _strip_html(raw_html: str) -> str:
    cleaned = re.sub(r"(?is)<(script|style).*?>.*?</\1>", " ", raw_html)
    cleaned = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</tr>|</li>", "\n", cleaned)
    cleaned = re.sub(r"<[^>]+>", " ", cleaned)
    cleaned = html.unescape(cleaned)
    lines = [" ".join(ln.split()) for ln in cleaned.splitlines()]
    return "\n".join(ln for ln in lines if ln)


def _extract_eml_pages(data: bytes) -> list[str]:
    msg = email.message_from_bytes(data, policy=email.policy.default)
    headers: list[str] = []
    for hdr in ("Subject", "From", "To", "Cc", "Date"):
        val = msg.get(hdr)
        if val:
            headers.append(f"{hdr}: {val}")

    body_parts: list[str] = []
    html_fallback: list[str] = []

    if msg.is_multipart():
        for part in msg.walk():
            ctype = part.get_content_type()
            disp = str(part.get_content_disposition() or "")
            fname = part.get_filename()
            if ctype == "text/plain" and disp != "attachment":
                try:
                    body_parts.append(str(part.get_content()).strip())
                except Exception:
                    pass
            elif ctype == "text/html" and disp != "attachment":
                try:
                    html_fallback.append(_strip_html(str(part.get_content())))
                except Exception:
                    pass
            elif fname and ctype in ("text/plain", "text/csv"):
                try:
                    att_txt = str(part.get_content()).strip()
                    if att_txt:
                        body_parts.append(f"--- Email Attachment: {fname} ---\n{att_txt}")
                except Exception:
                    pass
    else:
        ctype = msg.get_content_type()
        try:
            raw_content = str(msg.get_content())
        except Exception:
            raw_content = data.decode("utf-8", errors="replace")
        if ctype == "text/html":
            html_fallback.append(_strip_html(raw_content))
        else:
            body_parts.append(raw_content.strip())

    chosen_body = "\n\n".join(p for p in body_parts if p) or "\n\n".join(p for p in html_fallback if p)
    full_text = ("\n".join(headers) + "\n\n" + chosen_body).strip()
    if not full_text:
        raise ValueError("This email file (.eml) has no readable text.")

    # Split very long email threads into ~3,500-char pages
    pages: list[str] = []
    cur: list[str] = []
    cur_len = 0
    for para in full_text.split("\n\n"):
        p = para.strip()
        if not p:
            continue
        if cur_len + len(p) > 3500 and cur:
            pages.append("\n\n".join(cur))
            cur = []
            cur_len = 0
        cur.append(p)
        cur_len += len(p) + 2
    if cur:
        pages.append("\n\n".join(cur))
    return pages or [full_text]


def extract_document(
    name: str, data: bytes, *, transcribe_page: Callable[[str], str] | None = None,
) -> dict:
    if len(data) > MAX_FILE_BYTES:
        raise ValueError("Choose a file smaller than 20 MiB.")
    low = name.lower()
    pages: list[str] = []
    ocr_pages = []
    scan_notice = ""
    needs_vision = False

    if low.endswith(".pdf"):
        try:
            reader = PdfReader(BytesIO(data))
            if reader.is_encrypted:
                raise ValueError("Unlock this PDF before attaching it.")
            if len(reader.pages) > 300:
                raise ValueError("Split this PDF into sections of 300 pages or fewer.")
            length = 0
            for page in reader.pages:
                text = (page.extract_text() or "").strip()
                length += len(text)
                if length > MAX_TEXT:
                    raise ValueError("Attach a shorter section of the document.")
                pages.append(text)
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError("This PDF could not be read. Try a fresh copy.") from exc
        missing = [index for index, text in enumerate(pages) if not text]
        if len(missing) > MAX_SCAN_PAGES:
            scan_notice = f"Split the PDF into sections with at most {MAX_SCAN_PAGES} pages without selectable text."
        elif missing and transcribe_page is None:
            needs_vision = True
            scan_notice = "Start a local vision model, then attach the PDF again."
        elif missing:
            for index in missing:
                try:
                    transcription = transcribe_page(_render_pdf_page(data, index + 1, 1900, 3)).strip()
                except ValueError as exc:
                    needs_vision = isinstance(exc, ScanNeedsVision)
                    scan_notice = str(exc)
                    break
                if transcription:
                    pages[index] = transcription
                    ocr_pages.append(index + 1)
        unread = sum(not page for page in pages)
        if not any(pages):
            if needs_vision:
                raise ScanNeedsVision(scan_notice)
            raise ValueError(scan_notice or "No readable text was found. Try a clearer scan.")
        if unread:
            scan_notice = (
                f"{unread} of {len(pages)} pages have no readable text. "
                + (scan_notice or "Check the original pages.")
            )
    elif low.endswith(".docx"):
        pages = _extract_docx_pages(data)
    elif low.endswith(".xlsx"):
        pages = _extract_xlsx_pages(data)
    elif low.endswith(".eml"):
        pages = _extract_eml_pages(data)
    else:
        try:
            text = data.decode("utf-8-sig").strip()
        except UnicodeDecodeError as exc:
            raise ValueError("Choose a UTF-8 text file, PDF, Word (.docx), Excel (.xlsx), Email (.eml), or image.") from exc
        if not text or "\x00" in text or len(text) > MAX_TEXT:
            raise ValueError(f"Choose a nonempty text file under {MAX_TEXT:,} characters.")
        # Split large text/CSV/Markdown files (>6,000 chars) into logical sections so page retrieval works smoothly
        if len(text) <= 6000:
            pages.append(text)
        else:
            chunk_lines: list[str] = []
            chunk_len = 0
            for ln in text.splitlines():
                if chunk_len + len(ln) > 3600 and chunk_lines:
                    pages.append("\n".join(chunk_lines))
                    chunk_lines = []
                    chunk_len = 0
                chunk_lines.append(ln)
                chunk_len += len(ln) + 1
            if chunk_lines:
                pages.append("\n".join(chunk_lines))

    total_chars = sum(len(p) for p in pages)
    if total_chars > MAX_TEXT:
        raise ValueError("Document text exceeds the maximum local extraction size.")

    return {
        "kind": "document",
        "name": name,
        "pages": pages,
        "estimated_tokens": math.ceil(total_chars / 4),
        **({"ocr_pages": ocr_pages} if ocr_pages else {}),
        **({"scan_notice": scan_notice} if scan_notice else {}),
        **({"needs_vision": True} if needs_vision else {}),
    }


# PDFium requires serialized native calls within a process.
_render_lock = threading.Lock()


def page_preview(data: bytes, page_number: int) -> str:
    return _render_pdf_page(data, page_number, 1200, 2)


def _render_pdf_page(data: bytes, page_number: int, max_side: int, max_scale: int) -> str:
    if not 0 < len(data) <= MAX_FILE_BYTES:
        raise ValueError("Invalid PDF size.")
    with _render_lock:
        try:
            with pdfium.PdfDocument(data) as pdf:
                if not 1 <= page_number <= len(pdf):
                    raise ValueError("Page is outside this document.")
                page = pdf[page_number - 1]
                try:
                    scale = min(max_scale, max_side / max(page.get_size()))
                    bitmap = page.render(scale=scale)
                    try:
                        buffer = BytesIO()
                        bitmap.to_pil().save(buffer, format="PNG")
                    finally:
                        bitmap.close()
                finally:
                    page.close()
        except Exception as exc:
            raise ValueError("Could not render this PDF page.") from exc
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()
