"""Shared file, filename, and input validators for DocuBrain."""
import os
import re
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError

SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


def sanitize_filename(filename: str) -> str:
    """Return a filesystem-safe basename without path traversal characters."""
    base = Path(filename).name
    cleaned = SAFE_FILENAME_RE.sub("_", base).strip("._")
    return cleaned or "document"


def validate_upload_file(file_obj) -> tuple[str, int]:
    """Validate uploaded file extension and size against configured limits."""
    filename = getattr(file_obj, "name", "")
    ext = os.path.splitext(filename)[1].lower().lstrip(".")
    allowed = [e.lower() for e in settings.ALLOWED_UPLOAD_EXTENSIONS]
    if not ext or ext not in allowed:
        raise ValidationError(
            f"Unsupported file type '.{ext}'. Allowed types: {', '.join(allowed)}."
        )

    size = getattr(file_obj, "size", 0)
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if size <= 0:
        raise ValidationError("Uploaded file is empty.")
    if size > max_bytes:
        raise ValidationError(
            f"File size ({size} bytes) exceeds maximum allowed ({settings.MAX_UPLOAD_SIZE_MB} MB)."
        )
    return ext, size


def validate_image_upload(file_obj, max_mb: int = 5) -> None:
    """Validate profile avatar or organization logo image uploads."""
    filename = getattr(file_obj, "name", "")
    ext = os.path.splitext(filename)[1].lower().lstrip(".")
    if ext not in ("png", "jpg", "jpeg", "webp"):
        raise ValidationError("Profile image must be PNG, JPG, JPEG, or WEBP.")
    size = getattr(file_obj, "size", 0)
    if size <= 0 or size > max_mb * 1024 * 1024:
        raise ValidationError(f"Image size must be between 1 byte and {max_mb} MB.")
