"""Logging filter to mask sensitive tokens, passwords, and API keys."""
import logging
import re


class SensitiveDataFilter(logging.Filter):
    """Redacts Bearer tokens, API keys, and passwords from log records."""

    PATTERNS = [
        (re.compile(r"(Bearer\s+)[A-Za-z0-9\-_\.]+", re.IGNORECASE), r"\1***REDACTED***"),
        (re.compile(r"(sk-[A-Za-z0-9]{10,})"), "***REDACTED_KEY***"),
        (re.compile(r"(password['\"]?\s*[:=]\s*['\"]?)[^'\"\s,}]+", re.IGNORECASE), r"\1***REDACTED***"),
        (re.compile(r"(api_key['\"]?\s*[:=]\s*['\"]?)[^'\"\s,}]+", re.IGNORECASE), r"\1***REDACTED***"),
    ]

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            msg = record.msg
            for pattern, replacement in self.PATTERNS:
                msg = pattern.sub(replacement, msg)
            record.msg = msg
        return True
