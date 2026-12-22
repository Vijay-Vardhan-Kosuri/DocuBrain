"""Tests for workspace-scoped RAG question answering."""
import pytest
from django.urls import reverse

from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_rag_workspace_qa_searches_entire_workspace(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("hr.txt", b"Annual leave entitlement is 25 days.")},
        format="multipart",
    )
    res = api_client.post(
        reverse("rag-query"),
        {"question": "How many annual leave days are provided?", "workspace_id": str(ws.id)},
        format="json",
    )
    assert res.status_code == 200
    assert "25 days" in res.data["answer"]
