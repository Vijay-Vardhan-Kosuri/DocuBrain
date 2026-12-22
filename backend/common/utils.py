"""Shared helper utilities for hashing, client IP extraction, and text processing."""
import hashlib
from typing import Optional


def compute_sha256(file_obj) -> str:
    """Compute SHA-256 hex digest of a file-like object and rewind."""
    hasher = hashlib.sha256()
    if hasattr(file_obj, "seek"):
        file_obj.seek(0)
    while True:
        chunk = file_obj.read(65536)
        if not chunk:
            break
        hasher.update(chunk)
    if hasattr(file_obj, "seek"):
        file_obj.seek(0)
    return hasher.hexdigest()


def get_client_ip(request) -> Optional[str]:
    """Extract client IP address respecting X-Forwarded-For."""
    if request is None:
        return None
    xff = request.META.get("HTTP_X_FORWARDED_FOR")
    if xff:
        return xff.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def get_user_agent(request) -> str:
    """Return truncated user-agent header."""
    if request is None:
        return ""
    return (request.META.get("HTTP_USER_AGENT") or "")[:512]
