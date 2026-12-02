"""Deterministic PII redaction layer executed BEFORE prompts reach Ollama or logs.

Using SHA-256 short hashes inside replacement tokens (e.g. [REDACTED_EMAIL:a1b2c3d4])
preserves referential correlation across logs without ever storing raw sensitive data.
"""

import hashlib
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class RedactionResult:
    """Immutable summary of sanitized text and per-category redaction counts."""

    sanitized_text: str
    redacted_counts: dict[str, int]

    @property
    def total_redactions(self) -> int:
        return sum(self.redacted_counts.values())


class PIIRedactor:
    """Regex-based high-precision scrubber for secrets, financial IDs, and contact PII."""

    _PATTERNS: dict[str, re.Pattern[str]] = {
        "API_KEY": re.compile(r"\b(?:sk|pk|ghp|xoxb|AIza)[-_A-Za-z0-9]{16,}\b"),
        "JWT": re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"),
        "EMAIL": re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
        "SSN": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
        "IBAN": re.compile(r"\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b"),
        "CREDIT_CARD": re.compile(r"\b(?:\d[ -]*?){13,16}\b"),
        "PHONE": re.compile(r"(?<!\w)(?:\+?\d{1,3}[\s.-]?)?\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}\b"),
    }

    def redact(self, text: str) -> RedactionResult:
        """Scan `text` and replace sensitive tokens with deterministic hashed placeholders."""
        counts: dict[str, int] = {}
        sanitized = text

        for label, pattern in self._PATTERNS.items():
            def _replace(match: re.Match[str], tag: str = label) -> str:
                counts[tag] = counts.get(tag, 0) + 1
                # Deterministic 8-char hash lets engineers trace repeated occurrences safely
                digest = hashlib.sha256(match.group(0).encode("utf-8")).hexdigest()[:8]
                return f"[REDACTED_{tag}:{digest}]"

            sanitized = pattern.sub(_replace, sanitized)

        return RedactionResult(sanitized_text=sanitized, redacted_counts=counts)
