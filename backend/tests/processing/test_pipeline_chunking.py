"""Tests for text chunking preserving page numbers and overlap."""
from apps.document_processing.extractors import ExtractedPage, chunk_pages


def test_chunk_pages_splits_long_text_with_page_numbers():
    long_text = " ".join(f"word{i}" for i in range(400))
    pages = [ExtractedPage(page_number=1, text=long_text, heading="Intro")]
    chunks = chunk_pages(pages, chunk_size=200, overlap=40)
    assert len(chunks) > 2
    assert all(c["page_number"] == 1 for c in chunks)
    assert chunks[0]["section_heading"] == "Intro"
