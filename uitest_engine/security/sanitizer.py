"""Sanitizer module: strips secrets, tokens, and PII from logs and reports."""

import re
from typing import Dict, Any, List

# Regex patterns for detecting and scrubbing credentials
SECRET_PATTERNS = [
    # Canary string pattern (checked first for canary verification)
    (re.compile(r"CANARY-[A-Za-z0-9_\-]+", re.IGNORECASE), "[REDACTED_CANARY]"),
    # Authorization header
    (re.compile(r"(Bearer\s+)[A-Za-z0-9\-\._~\+\/]+=*", re.IGNORECASE), r"\1[REDACTED_TOKEN]"),
    (re.compile(r"(Basic\s+)[A-Za-z0-9\+\/]+=*", re.IGNORECASE), r"\1[REDACTED_BASIC_AUTH]"),
    # Generic API Keys / Tokens / Passwords (ignore if already redacted)
    (re.compile(r"(api[_\-]?key|secret|token|password|passwd)[\"']?\s*[:=]\s*[\"']?(?!\[REDACTED)([^\"'\s&]{6,})[\"']?", re.IGNORECASE), r"\1=[REDACTED]"),
    # JWT tokens
    (re.compile(r"eyJ[A-Za-z0-9-_]+\.eyJ[A-Za-z0-9-_]+\.[A-Za-z0-9-_]+"), "[REDACTED_JWT]"),
    # Credit card / PAN numbers
    (re.compile(r"\b(?:\d[ -]*?){13,16}\b"), "[REDACTED_CARD_NUMBER]"),
]


class Sanitizer:
    """Scrubs sensitive strings and dictionaries before report serialization."""

    @classmethod
    def sanitize_string(cls, text: str) -> str:
        if not text:
            return ""
        sanitized = text
        for pattern, replacement in SECRET_PATTERNS:
            sanitized = pattern.sub(replacement, sanitized)
        return sanitized

    @classmethod
    def sanitize_dict(cls, data: Dict[str, Any]) -> Dict[str, Any]:
        sanitized = {}
        for key, value in data.items():
            lower_key = str(key).lower()
            if any(k in lower_key for k in ("secret", "password", "token", "auth", "credential", "api_key")):
                sanitized[key] = "[REDACTED]"
            elif isinstance(value, str):
                sanitized[key] = cls.sanitize_string(value)
            elif isinstance(value, dict):
                sanitized[key] = cls.sanitize_dict(value)
            elif isinstance(value, list):
                sanitized[key] = [
                    cls.sanitize_dict(item) if isinstance(item, dict)
                    else cls.sanitize_string(item) if isinstance(item, str)
                    else item
                    for item in value
                ]
            else:
                sanitized[key] = value
        return sanitized
