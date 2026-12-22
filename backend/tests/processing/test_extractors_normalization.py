"""Tests for text normalization utility."""
from apps.document_processing.extractors import normalize_text


def test_normalize_text_collapses_extra_spaces_and_crlf():
    raw = "Hello   world\r\n\r\n\r\nNext\t\tline"
    assert normalize_text(raw) == "Hello world\n\nNext line"
