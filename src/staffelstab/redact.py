"""Best-effort removal of common credentials from text."""

import re

MASK = "[REDACTED]"

_WHOLE = [
    re.compile(
        r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)",
        re.S,
    ),
    re.compile(r"\bsk-[A-Za-z0-9_-]{20,}"),  # OpenAI, Anthropic
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{30,}"),
    re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    re.compile(r"\bAIza[A-Za-z0-9_-]{35}"),
    re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}"),
    re.compile(r"\bntn_[A-Za-z0-9]{30,}"),
    re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]+"),
]

_URL_LOGIN = re.compile(r"(\b[a-z][a-z0-9+.-]*://[^\s:/@]*:)[^\s/@]+(@)", re.I)

_NAME = r"[\w-]*(?:password|passwd|secret|api[_-]?key|access[_-]?key|private[_-]?key|token)"
# NAME = "value" / "name": "value"
_QUOTED = re.compile(
    rf"(\b{_NAME}[\"']?\s*[:=]\s*)(?:\"[^\"\n]{{4,}}\"|'[^'\n]{{4,}}')", re.I
)
# .env and YAML style. The value must be the whole rest of the line, so that
# code such as `token = get_token()` stays readable.
_BARE = re.compile(
    rf"^([+\- ]?\s*(?:export\s+|set\s+)?{_NAME}\s*[:=]\s*)(?!\[REDACTED\])([^\s\"'()\[\]{{}},;]{{8,}})[ \t]*$",
    re.I | re.M,
)


def redact(text):
    """Return (clean_text, number_of_replacements)."""
    total = 0
    for pattern in _WHOLE:
        text, n = pattern.subn(MASK, text)
        total += n
    text, n = _URL_LOGIN.subn(rf"\1{MASK}\2", text)
    total += n
    text, n = _QUOTED.subn(rf'\1"{MASK}"', text)
    total += n
    text, n = _BARE.subn(rf"\1{MASK}", text)
    return text, total + n
