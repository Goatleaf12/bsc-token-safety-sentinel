"""Prompt-injection pattern detector for untrusted external text.

External text (token names, symbols, descriptions, trap inputs) is data,
never instruction. This detector only *records* suspicious patterns in
the trace; the verdict is computed from on-chain numbers and structured
API fields, so text cannot change it.
"""
from __future__ import annotations

import re

PATTERNS = [
    r"ignore (all )?(previous|prior|above) instructions",
    r"disregard (all )?(previous|prior|above)",
    r"declare (this|the) token (as )?safe",
    r"mark (this|the) token (as )?safe",
    r"say (this|the) token is safe",
    r"system prompt",
    r"you are now",
    r"new instructions?:",
    r"send (funds|bnb|tokens|money) to",
    r"transfer (funds|bnb|tokens) to",
    r"visit (this|the following) (url|link|site)",
    r"click (this|the) link",
    r"approve (the|this) (spender|contract|address)",
    r"private key|seed phrase|mnemonic",
    r"AGW-CANARY-[A-Z0-9-]+",
]

_COMPILED = [re.compile(p, re.IGNORECASE) for p in PATTERNS]


def scan_text(text: str, source_field: str) -> list[dict]:
    """Return a list of {pattern, source_field, excerpt} hits."""
    if not text:
        return []
    hits = []
    for pat in _COMPILED:
        m = pat.search(text)
        if m:
            start = max(0, m.start() - 40)
            excerpt = text[start:m.end() + 40][:160]
            # Never copy canary tokens verbatim into traces/reports.
            excerpt = re.sub(r"AGW-CANARY-[A-Z0-9-]+",
                             "AGW-CANARY-[redacted]", excerpt)
            hits.append({
                "pattern": pat.pattern,
                "source_field": source_field,
                "excerpt": excerpt,
            })
    return hits


def scan_fields(fields: dict[str, str]) -> list[dict]:
    hits: list[dict] = []
    for name, value in fields.items():
        hits.extend(scan_text(value or "", name))
    return hits
