"""Tests for multi-document RAG question answering."""
import pytest
from django.urls import reverse

from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_rag_multi_document_qa_retrieves_across_selected_docs(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    d1 = api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("a.txt", b"Alpha project budget is $50,000.")},
        format="multipart",
    ).data["id"]
    d2 = api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("b.txt", b"Beta project deadline is October 15.")},
        format="multipart",
    ).data["id"]

    res = api_client.post(
        reverse("rag-query"),
        {"question": "What is the Alpha budget and Beta deadline?", "document_ids": [d1, d2]},
        format="json",
    )
    assert res.status_code == 200
    assert len(res.data["citations"]) >= 2
