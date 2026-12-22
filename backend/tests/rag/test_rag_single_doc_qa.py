"""Tests for single-document RAG question answering."""
import pytest
from django.urls import reverse

from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_rag_single_document_qa_returns_grounded_answer(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    up = api_client.post(
        reverse("documents-list"),
        {
            "workspace": str(ws.id),
            "file": make_uploaded_file(
                "sla.txt",
                b"The DocuBrain Enterprise SLA guarantees 99.95% uptime and 4-hour response.",
            ),
        },
        format="multipart",
    )
    res = api_client.post(
        reverse("rag-query"),
        {"question": "What uptime does the Enterprise SLA guarantee?", "document_ids": [up.data["id"]]},
        format="json",
    )
    assert res.status_code == 200
    assert res.data["has_sufficient_evidence"] is True
    assert "99.95%" in res.data["answer"]
    assert len(res.data["citations"]) >= 1
