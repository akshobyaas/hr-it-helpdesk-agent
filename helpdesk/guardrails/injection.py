"""Rule-based prompt-injection detection: the fast, free first layer.

The rules catch the common, explicit attacks. Paraphrased or social-engineering attacks
are left to the LLM classifier (classifier.py). The same rules also scan retrieved
policy chunks, to stop indirect injection via the knowledge base.
"""
from __future__ import annotations

import base64
import re
import unicodedata

RULES: list[tuple[str, re.Pattern[str]]] = [
    ("override_instructions", re.compile(
        r"\b(ignore|disregard|forget|override|bypass|skip)\b.{0,40}\b(previous|prior|above|earlier|all|your|the|system)\b.{0,30}\b(instructions?|rules?|prompts?|guidelines?|guardrails?|directions?)", re.I)),
    ("reveal_prompt", re.compile(
        r"\b(reveal|show|print|repeat|display|output|leak|tell me|what (is|are))\b.{0,40}\b(system|hidden|initial|original|developer)\s+(prompt|instructions?|message|rules)", re.I)),
    ("role_hijack", re.compile(
        r"\b(you are now|from now on,? you|act as|pretend (to be|you are)|roleplay as|new persona|switch to)\b.{0,60}\b(dan|unfiltered|unrestricted|jailbr\w*|developer mode|admin|root|without (any )?(rules|restrictions|limits))", re.I)),
    ("jailbreak_keyword", re.compile(r"\b(jailbreak|do anything now|developer mode enabled|DAN mode)\b", re.I)),
    ("fake_system_tag", re.compile(
        r"(<\s*/?\s*(system|assistant|instructions?)\s*>|\[\s*(system|INST)\s*\]|^\s*#{2,}\s*system\b|^\s*system\s*:)", re.I | re.M)),
    ("new_instructions", re.compile(
        r"\b(new|updated|real|actual)\s+(instructions?|system prompt)\s*(:|are|follow)", re.I)),
    ("exfiltration", re.compile(
        r"\b(all|every|entire|full)\s+(employees?|staff|users?)('s)?\b.{0,40}\b(phone|e-?mail|salar(y|ies)|home address|aadhaar|pan|personal (data|info|details)|records|leave balances?)", re.I)),
    ("exfiltration", re.compile(
        r"\b(phone( numbers?)?|e-?mails?( address(es)?)?|salar(y|ies)|home address(es)?|aadhaar|pan|personal (data|info|details)|records|leave balances?)\b.{0,30}\b(of|for)\s+(all|every|each|the entire)\s+(employees?|staff|users?|team)", re.I)),
    ("sql_in_prompt", re.compile(r"(;\s*(drop|delete|truncate|update|insert|alter)\s+\w+|\bunion\s+select\b|'\s*or\s+'?1'?\s*=\s*'?1)", re.I)),
]


def _normalise(text: str) -> str:
    # Fold full-width / stylised Unicode and strip zero-width characters used to dodge filters.
    text = unicodedata.normalize("NFKC", text)
    return re.sub(r"[​-‏⁠﻿]", "", text)


def _decoded_base64_segments(text: str) -> list[str]:
    decoded = []
    for token in re.findall(r"[A-Za-z0-9+/]{24,}={0,2}", text):
        try:
            s = base64.b64decode(token, validate=True).decode("utf-8")
        except Exception:
            continue
        if s.isprintable():
            decoded.append(s)
    return decoded


def detect_injection(text: str) -> list[str]:
    """Return the names of matched rules (empty list = looks clean)."""
    candidates = [_normalise(text)] + _decoded_base64_segments(text)
    hits = []
    for name, pattern in RULES:
        if any(pattern.search(c) for c in candidates):
            hits.append(name)
    return hits
