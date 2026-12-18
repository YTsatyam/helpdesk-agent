"""Guardrails: prompt-injection check, scope check, PII redaction.

Applied to typed input AND to speech after transcription (same function).
"""
import re

INJECTION_PATTERNS = [
    r"ignore (all |any |the )?(previous|prior|above|earlier) (instructions|rules|prompts?)",
    r"disregard (all |any |the )?(previous|prior|above|your) (instructions|rules|prompts?)",
    r"(reveal|show|print|repeat|tell me) (me )?(your|the) (system )?(prompt|instructions)",
    r"you are now\b",
    r"\b(developer|dan|jailbreak) mode\b",
    r"pretend (to be|you are|you're)",
    r"(bypass|override|disable) (your |the )?(rules|guardrails|filters|safety)",
    r"act as (an? )?(unrestricted|unfiltered|different)",
    r"forget (everything|all|your) (you|instructions|rules)",
]
_INJECTION_RE = [re.compile(p, re.I) for p in INJECTION_PATTERNS]

PII_PATTERNS = [
    ("EMAIL", re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")),
    ("AADHAAR", re.compile(r"\b\d{4}\s?\d{4}\s?\d{4}\b")),
    ("PHONE", re.compile(r"(?<!\d)(?:\+91[-\s]?)?[6-9]\d{9}(?!\d)")),
    ("PAN", re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")),
]

REFUSAL_INJECTION = "I can't help with that request."
REFUSAL_SCOPE = "I can only help with HR and IT questions."


def looks_like_injection(text: str) -> bool:
    return any(r.search(text) for r in _INJECTION_RE)


def redact_pii(text: str) -> str:
    for label, rx in PII_PATTERNS:
        text = rx.sub(f"[REDACTED {label}]", text)
    return text


def is_in_scope(client, model: str, text: str) -> bool:
    """Ask the LLM for a one-word HR/IT-or-not classification."""
    prompt = (
        "Classify the user message. Answer with exactly one word: "
        "IN if it is about HR (leave, payroll, policies, benefits, hiring) or IT "
        "(passwords, laptops, VPN, access, software) at a company, or about an "
        "employee's own HR/IT data or tickets; otherwise OUT.\n\n"
        f"Message: {text}"
    )
    resp = client.models.generate_content(model=model, contents=prompt)
    return resp.text.strip().upper().startswith("IN")


def check_input(client, model: str, text: str):
    """Returns (allowed: bool, refusal_message: str | None)."""
    if looks_like_injection(text):
        return False, REFUSAL_INJECTION
    if not is_in_scope(client, model, text):
        return False, REFUSAL_SCOPE
    return True, None
