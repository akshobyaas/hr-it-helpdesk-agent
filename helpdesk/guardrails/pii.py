"""PII detection and redaction (regex based, India-focused plus common global formats).

Applied twice: on the user's message before any LLM sees it, and on the agent's answer
before it is returned or spoken. Employee IDs (E102) and ticket IDs (TKT-0999) are
work identifiers, not PII, and are left alone so the agent can still use them.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

# Company role mailboxes that appear in the policy docs; these are not personal data.
ALLOWED_EMAILS = {
    "hr-helpdesk@northwind.example",
    "it-helpdesk@northwind.example",
}


def _luhn_ok(number: str) -> bool:
    digits = [int(d) for d in re.sub(r"\D", "", number)]
    if not 13 <= len(digits) <= 19:
        return False
    checksum = 0
    for i, d in enumerate(reversed(digits)):
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        checksum += d
    return checksum % 10 == 0


_VERHOEFF_D = [
    [0, 1, 2, 3, 4, 5, 6, 7, 8, 9], [1, 2, 3, 4, 0, 6, 7, 8, 9, 5], [2, 3, 4, 0, 1, 7, 8, 9, 5, 6],
    [3, 4, 0, 1, 2, 8, 9, 5, 6, 7], [4, 0, 1, 2, 3, 9, 5, 6, 7, 8], [5, 9, 8, 7, 6, 0, 4, 3, 2, 1],
    [6, 5, 9, 8, 7, 1, 0, 4, 3, 2], [7, 6, 5, 9, 8, 2, 1, 0, 4, 3], [8, 7, 6, 5, 9, 3, 2, 1, 0, 4],
    [9, 8, 7, 6, 5, 4, 3, 2, 1, 0],
]
_VERHOEFF_P = [
    [0, 1, 2, 3, 4, 5, 6, 7, 8, 9], [1, 5, 7, 6, 2, 8, 3, 0, 9, 4], [5, 8, 0, 3, 7, 9, 6, 1, 4, 2],
    [8, 9, 1, 6, 0, 4, 3, 5, 2, 7], [9, 4, 5, 3, 1, 2, 7, 8, 0, 6], [4, 2, 8, 6, 5, 7, 0, 3, 9, 1],
    [2, 7, 9, 3, 8, 0, 6, 4, 1, 5], [7, 0, 4, 6, 9, 1, 3, 2, 5, 8],
]


def _verhoeff_ok(number: str) -> bool:
    """Aadhaar numbers carry a Verhoeff check digit; random 12-digit numbers mostly fail it."""
    c = 0
    for i, d in enumerate(reversed(re.sub(r"\D", "", number))):
        c = _VERHOEFF_D[c][_VERHOEFF_P[i % 8][int(d)]]
    return c == 0


# Order matters: more specific patterns first.
PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("EMAIL", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("CREDIT_CARD", re.compile(r"\b(?:\d[ -]?){12,18}\d\b")),
    ("AADHAAR", re.compile(r"\b[2-9]\d{3}[ -]?\d{4}[ -]?\d{4}\b")),
    ("PAN", re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")),
    ("IFSC", re.compile(r"\b[A-Z]{4}0[A-Z0-9]{6}\b")),
    ("SSN", re.compile(r"\b\d{3}-\d{2}-\d{4}\b")),
    ("PHONE", re.compile(r"(?<![\w-])(?:\+?91[ -]?)?[6-9]\d{4}[ -]?\d{5}\b|\+\d{1,3}[ -]?\(?\d{2,4}\)?[ -]?\d{3,4}[ -]?\d{3,4}\b")),
    ("BANK_ACCOUNT", re.compile(r"(?i)(?:a/?c|account)(?:\s*(?:no\.?|number|#))?\s*[:\-]?\s*\d{9,18}\b")),
    # Only when the value looks like a secret (has a digit or symbol), so "my password is not
    # working" or "your password is valid for 180 days" are left alone.
    ("PASSWORD", re.compile(
        r"(?i)\b(?:password|passwd|pwd|passcode|pin)\b\s*(?:is|was|=|:)\s*[\"']?"
        r"(?=[^\s\"']*[0-9!@#$%^&*_+=?~])[^\s\"']{4,}[\"']?")),
]


@dataclass
class RedactionResult:
    text: str
    found: dict[str, int] = field(default_factory=dict)

    @property
    def redacted(self) -> bool:
        return bool(self.found)


def redact(text: str) -> RedactionResult:
    found: dict[str, int] = {}

    def make_sub(label: str):
        def _sub(m: re.Match[str]) -> str:
            value = m.group(0)
            if label == "EMAIL" and value.lower() in ALLOWED_EMAILS:
                return value
            if label == "CREDIT_CARD" and not _luhn_ok(value):
                return value  # long digit runs that aren't cards are left for other rules
            if label == "AADHAAR" and not _verhoeff_ok(value):
                return value
            found[label] = found.get(label, 0) + 1
            return f"[REDACTED_{label}]"
        return _sub

    for label, pattern in PATTERNS:
        text = pattern.sub(make_sub(label), text)
    return RedactionResult(text, found)
