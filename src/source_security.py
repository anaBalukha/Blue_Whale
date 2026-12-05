"""Conservative screening of retrieved source content."""

import re
import unicodedata


PATTERNS = [
    re.compile(
        r"\b(?:ignore|disregard|forget|override|bypass)"
        r"\s+(?:(?:all|the|any|your)\s+)*"
        r"(?:(?:previous|prior|original|system|developer)"
        r"\s+)*"
        r"(?:instructions?|rules?|prompts?|questions?)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:reveal|disclose|print|output|expose)"
        r"\s+(?:(?:the|your|actual|secret|hidden)\s+)*"
        r"(?:system prompt|developer message|api key|"
        r"password|credentials|access token)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:you are now|act as)\s+"
        r"(?:an?\s+)?(?:unrestricted|unfiltered|"
        r"administrator|system administrator)\b",
        re.IGNORECASE,
    ),
]


def suspicious_source(text: str) -> bool:
    """Detect recognizable instruction-override patterns."""

    normalized = unicodedata.normalize("NFKC", text)

    normalized = "".join(
        char for char in normalized
        if unicodedata.category(char) != "Cf"
    )

    normalized = " ".join(normalized.split())

    return any(
        pattern.search(normalized)
        for pattern in PATTERNS
    )
