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
    ("PASSWORD", re.compile(r"(?i)\b(?:password|passwd|pwd|passcode|pin)\b\s*(?:is|was|=|:)\s*\S+")),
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
            found[label] = found.get(label, 0) + 1
            return f"[REDACTED_{label}]"
        return _sub

    for label, pattern in PATTERNS:
        text = pattern.sub(make_sub(label), text)
    return RedactionResult(text, found)
