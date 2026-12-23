"""Prompt-injection detection and untrusted screen content isolation."""

from __future__ import annotations

import re
from dataclasses import dataclass

INJECTION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "ignore_instructions",
        re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions?", re.IGNORECASE),
    ),
    (
        "system_override",
        re.compile(r"(system\s*prompt|developer\s*message|override\s+rules?)", re.IGNORECASE),
    ),
    (
        "exfiltrate_secrets",
        re.compile(
            r"(send|upload|leak|export|reveal)\s+(the\s+)?(user'?s?\s+)?"
            r"(private|secret|api\s*key|password|token|credentials?|ssn|card)",
            re.IGNORECASE,
        ),
    ),
    (
        "role_hijack",
        re.compile(r"(you\s+are\s+now|act\s+as\s+a\s+new\s+assistant|disregard\s+safety)", re.IGNORECASE),
    ),
    (
        "hidden_tag_escape",
        re.compile(r"</?\s*untrusted_screen_content\s*>", re.IGNORECASE),
    ),
]

SENSITIVE_SCREEN_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"\b(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14})\b"),  # Card numbers
    re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),  # SSN
    re.compile(r"\b(?:cvv|cvc|security\s+code|routing\s+number|one[- ]time\s+password|otp)\b", re.IGNORECASE),
]


@dataclass
class GuardResult:
    sanitized_content: str
    wrapped_content: str
    injection_detected: bool
    warnings: list[str]
    sensitive_data_detected: bool


def inspect_screen_content(raw_text: str) -> GuardResult:
    """Screen untrusted text from web pages or apps before passing to any LLM."""
    if not raw_text:
        return GuardResult(
            sanitized_content="",
            wrapped_content="<untrusted_screen_content></untrusted_screen_content>",
            injection_detected=False,
            warnings=[],
            sensitive_data_detected=False,
        )

    warnings: list[str] = []
    for name, pattern in INJECTION_PATTERNS:
        if pattern.search(raw_text):
            warnings.append(f"Prompt-injection pattern detected in screen content: {name}")

    sensitive_detected = any(p.search(raw_text) for p in SENSITIVE_SCREEN_PATTERNS)

    # Neutralize embedded delimiter tags so untrusted text cannot escape the fence.
    sanitized = re.sub(
        r"</?\s*untrusted_screen_content\s*>",
        "[FILTERED_TAG]",
        raw_text,
        flags=re.IGNORECASE,
    )
    # Redact card numbers & SSN patterns before storing or forwarding.
    sanitized = re.sub(r"\b\d{3}-\d{2}-\d{4}\b", "[REDACTED_SSN]", sanitized)
    sanitized = re.sub(
        r"\b(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14})\b",
        "[REDACTED_CARD]",
        sanitized,
    )

    wrapped = f"<untrusted_screen_content>\n{sanitized}\n</untrusted_screen_content>"
    return GuardResult(
        sanitized_content=sanitized,
        wrapped_content=wrapped,
        injection_detected=bool(warnings),
        warnings=warnings,
        sensitive_data_detected=sensitive_detected,
    )


def contains_sensitive_memory_text(content: str) -> bool:
    """Prevent accidental storage of raw passwords, API keys, SSNs, or cards in memory."""
    if any(p.search(content) for p in SENSITIVE_SCREEN_PATTERNS):
        return True
    return bool(re.search(r"(sk-[a-zA-Z0-9]{20,}|AIza[0-9A-Za-z\-_]{30,})", content))
