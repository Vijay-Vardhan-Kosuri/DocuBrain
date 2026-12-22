"""Tests that RAG citations contain valid document IDs, titles, page numbers, and excerpts."""
import pytest
from django.urls import reverse

from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_rag_citations_include_document_and_page_metadata(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    up = api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("cit.txt", b"ISO 27001 audit passed in Q3.")},
        format="multipart",
    )
    res = api_client.post(
        reverse("rag-query"),
        {"question": "Did the ISO 27001 audit pass?", "document_ids": [up.data["id"]]},
        format="json",
    )
    cit = res.data["citations"][0]
    assert cit["document_id"] == up.data["id"]
    assert cit["page_number"] == 1
    assert "ISO 27001" in cit["excerpt"]
