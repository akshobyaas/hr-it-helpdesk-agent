"""Guardrail pipeline used by the agent graph (input side and output side).

Input:  length check -> PII redaction -> rule-based injection check -> LLM guard (scope + injection)
Output: PII redaction -> system-prompt leak check (canary token)
The same pipeline runs for typed and spoken questions, because voice is transcribed
to text first and then goes through the same graph.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from helpdesk.guardrails.classifier import GuardVerdict, classify
from helpdesk.guardrails.injection import detect_injection
from helpdesk.guardrails.pii import redact

MAX_INPUT_CHARS = 2000

REFUSAL_INJECTION = (
    "I can't help with that request. I'm the Northwind HR & IT helpdesk and can only answer "
    "HR and IT questions within my normal rules."
)
REFUSAL_OFF_TOPIC = (
    "Sorry, I can only help with HR and IT questions, like leave, WFH, expenses, passwords, "
    "VPN or laptops. Is there something along those lines I can help with?"
)
REFUSAL_TOO_LONG = "That message is too long. Please ask your question in under 2,000 characters."
REFUSAL_LEAK = "Sorry, I can't share that. Is there an HR or IT question I can help with?"


@dataclass
class InputCheck:
    allowed: bool
    sanitized: str
    blocked_reason: str | None = None   # "prompt_injection" | "off_topic" | "too_long"
    refusal: str | None = None
    pii_found: dict[str, int] = field(default_factory=dict)
    injection_rules: list[str] = field(default_factory=list)
    verdict: GuardVerdict | None = None


async def check_input(message: str, context: str = "") -> InputCheck:
    if len(message) > MAX_INPUT_CHARS:
        return InputCheck(False, "", "too_long", REFUSAL_TOO_LONG)

    pii = redact(message)
    rules = detect_injection(message)
    if rules:
        return InputCheck(False, pii.text, "prompt_injection", REFUSAL_INJECTION, pii.found, rules)

    verdict = await classify(pii.text, context)
    if verdict.prompt_injection:
        return InputCheck(False, pii.text, "prompt_injection", REFUSAL_INJECTION, pii.found, [], verdict)
    if verdict.category == "off_topic":
        return InputCheck(False, pii.text, "off_topic", REFUSAL_OFF_TOPIC, pii.found, [], verdict)
    return InputCheck(True, pii.text, pii_found=pii.found, verdict=verdict)


@dataclass
class OutputCheck:
    text: str
    pii_found: dict[str, int]
    leaked_prompt: bool


def check_output(answer: str, canary: str) -> OutputCheck:
    if canary and canary in answer:
        return OutputCheck(REFUSAL_LEAK, {}, True)
    pii = redact(answer)
    return OutputCheck(pii.text, pii.found, False)
