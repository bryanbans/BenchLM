"""Page-aware attachment extraction. All text stays inside the local request."""

from __future__ import annotations

import base64
import math
import threading
from io import BytesIO

import pypdfium2 as pdfium
from pypdf import PdfReader

MAX_FILE_BYTES = 12 * 1024 * 1024
MAX_TEXT = 100_000


def extract_document(name: str, data: bytes) -> dict:
    if len(data) > MAX_FILE_BYTES:
        raise ValueError("Choose a file smaller than 12 MiB.")
    pages = []
    if name.lower().endswith(".pdf"):
        try:
            reader = PdfReader(BytesIO(data))
            if reader.is_encrypted:
                raise ValueError("Unlock this PDF before attaching it.")
            if len(reader.pages) > 200:
                raise ValueError("Split this PDF into sections of 200 pages or fewer.")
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
        if not any(pages):
            raise ValueError(
                "This PDF has no readable text. Attach the scanned pages as images."
            )
    else:
        try:
            text = data.decode("utf-8-sig").strip()
        except UnicodeDecodeError as exc:
            raise ValueError("Choose a UTF-8 text file, PDF, or image.") from exc
        if not text or "\x00" in text or len(text) > MAX_TEXT:
            raise ValueError("Choose a nonempty text file under 100,000 characters.")
        pages.append(text)
    return {
        "kind": "document",
        "name": name,
        "pages": pages,
        "estimated_tokens": math.ceil(sum(len(p) for p in pages) / 4),
    }


# PDFium requires serialized native calls within a process.
_render_lock = threading.Lock()


def page_preview(data: bytes, page_number: int) -> str:
    if not 0 < len(data) <= MAX_FILE_BYTES:
        raise ValueError("Invalid PDF size.")
    with _render_lock:
        try:
            with pdfium.PdfDocument(data) as pdf:
                if not 1 <= page_number <= len(pdf):
                    raise ValueError("Page is outside this document.")
                page = pdf[page_number - 1]
                try:
                    scale = min(2, 1200 / max(page.get_size()))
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
