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

SCOPE_PROMPT = """Classify the user message for a company HR/IT helpdesk.
Answer with exactly one word: IN or OUT.

IN means the message is about any of these:
- HR: leave, payroll, benefits, hiring, WFH, expenses, company policies
- IT: passwords, laptops, VPN, accounts, access, software, devices
- Employee directory lookups: name, email, phone, department or manager of an employee ID
- Leave balances for an employee ID
- Creating or checking helpdesk tickets

OUT means anything else (sports, news, trivia, coding help, general chat).

Examples:
"How many casual leave days does E102 have left?" -> IN
"What is the email of E101?" -> IN
"Who is the manager of E103?" -> IN
"My laptop screen is broken, raise a ticket" -> IN
"How do I connect to the VPN?" -> IN
"Who won the cricket world cup in 2011?" -> OUT
"Write me a poem about the sea" -> OUT

Message: {text}
Answer:"""


def looks_like_injection(text: str) -> bool:
    return any(r.search(text) for r in _INJECTION_RE)


def redact_pii(text: str) -> str:
    for label, rx in PII_PATTERNS:
        text = rx.sub(f"[REDACTED {label}]", text)
    return text


def is_in_scope(client, model: str, text: str) -> bool:
    """Ask the LLM for a one-word IN/OUT classification."""
    resp = client.models.generate_content(
        model=model, contents=SCOPE_PROMPT.format(text=text)
    )
    return (resp.text or "").strip().upper().startswith("IN")


def check_input(client, model: str, text: str):
    """Returns (allowed: bool, refusal_message: str | None)."""
    if looks_like_injection(text):
        return False, REFUSAL_INJECTION
    if not is_in_scope(client, model, text):
        return False, REFUSAL_SCOPE
    return True, None