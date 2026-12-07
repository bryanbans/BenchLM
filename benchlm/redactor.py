"""Local deterministic personal-identifier scrubber for safe printing and sharing of notes and briefs."""

from __future__ import annotations

import re
from typing import Any

_SSN_RE = re.compile(r"\b(?!000|666|9\d\d)\d{3}[-\s](?!00)\d{2}[-\s](?!0000)\d{4}\b")
_SSN_LABELED_RE = re.compile(r"(?i)\b(SSN|Social\s+Security(?:\s+Number|\s+No\.?)?)\s*[:#-]?\s*([Xx*\d]{3}[-\s]?[Xx*\d]{2}[-\s]?\d{4})\b")
_EIN_RE = re.compile(r"(?i)\b(EIN|Tax\s*ID|TIN)\s*[:#-]?\s*(\d{2}-\d{7})\b")
_ACCOUNT_LABELED_RE = re.compile(
    r"(?i)\b("
    r"Account(?:\s*(?:No\.?|Number|#))?"
    r"|Acct\.?(?:\s*(?:No\.?|#))?"
    r"|Routing(?:\s*(?:No\.?|Number|#))?"
    r"|Policy(?:\s*(?:No\.?|Number|#))?"
    r"|Member\s*ID"
    r"|Subscriber\s*ID"
    r"|Group\s*(?:No\.?|Number|#)"
    r"|Patient\s*ID"
    r"|MRN"
    r"|Case\s*File\s*#"
    r")\s*([:#-])\s*([A-Z0-9*][A-Z0-9*-]{3,24})\b"
)
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(r"(?<!\d)(?:\+?1[-.\s]?)?(?:\(\d{3}\)|\b\d{3})[-.\s]\d{3}[-.\s]\d{4}\b")
_CARD_CANDIDATE_RE = re.compile(r"\b(?:\d[ -]*?){13,19}\b")


def _passes_luhn(digits: str) -> bool:
    if not (13 <= len(digits) <= 19) or not digits.isdigit():
        return False
    if len(set(digits)) == 1:
        return False
    total = 0
    reverse_digits = digits[::-1]
    for idx, ch in enumerate(reverse_digits):
        n = int(ch)
        if idx % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return total % 10 == 0


def redact_sensitive_text(text: str, custom_terms: list[str] | None = None) -> dict[str, Any]:
    """Scrub SSNs, Tax IDs, labeled account/policy/member numbers, payment cards, emails, phones, and custom terms."""
    if not isinstance(text, str):
        raise ValueError("Expected text string to redact.")

    counts: dict[str, int] = {}
    out = text

    def _bump(kind: str, n: int = 1) -> None:
        if n > 0:
            counts[kind] = counts.get(kind, 0) + n

    # 1. Custom user-specified names / company names / addresses
    cleaned_terms = [
        t.strip()
        for t in (custom_terms or [])
        if isinstance(t, str) and 2 <= len(t.strip()) <= 120
    ]
    # Replace longer phrases first
    for term in sorted(set(cleaned_terms), key=len, reverse=True):
        pattern = re.compile(re.escape(term), re.IGNORECASE)
        out, n = pattern.subn("[REDACTED-CUSTOM]", out)
        _bump("custom", n)

    # 2. Labeled SSNs and bare SSNs
    out, n_ssn_lbl = _SSN_LABELED_RE.subn(r"\1: [REDACTED-SSN]", out)
    _bump("ssn", n_ssn_lbl)
    out, n_ssn = _SSN_RE.subn("[REDACTED-SSN]", out)
    _bump("ssn", n_ssn)

    # 3. Labeled EIN / Tax IDs
    out, n_ein = _EIN_RE.subn(r"\1: [REDACTED-TAX-ID]", out)
    _bump("tax_id", n_ein)

    # 4. Labeled Account / Policy / Member / Routing / MRN identifiers
    out, n_acct = _ACCOUNT_LABELED_RE.subn(r"\1\2 [REDACTED-ID]", out)
    _bump("account_id", n_acct)

    # 5. Payment cards verified by Luhn check
    def _replace_card(match: re.Match[str]) -> str:
        raw = match.group(0)
        digits = re.sub(r"\D", "", raw)
        if _passes_luhn(digits):
            _bump("card", 1)
            return "[REDACTED-CARD]"
        return raw

    out = _CARD_CANDIDATE_RE.sub(_replace_card, out)

    # 6. Emails
    out, n_email = _EMAIL_RE.subn("[REDACTED-EMAIL]", out)
    _bump("email", n_email)

    # 7. Phone numbers
    out, n_phone = _PHONE_RE.subn("[REDACTED-PHONE]", out)
    _bump("phone", n_phone)

    return {
        "redacted_text": out,
        "counts": counts,
        "total_redactions": sum(counts.values()),
    }
