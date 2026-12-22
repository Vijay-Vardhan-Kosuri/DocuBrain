"""Tests for no-answer handling when supporting evidence is insufficient."""
import pytest
from django.urls import reverse

from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_rag_returns_insufficient_evidence_for_unrelated_query(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("garden.txt", b"Tomatoes need sunlight.")},
        format="multipart",
    )
    res = api_client.post(
        reverse("rag-query"),
        {"question": "What is the quantum cryptography key rotation schedule?"},
        format="json",
    )
    assert res.status_code == 200
    assert res.data["has_sufficient_evidence"] is False
    assert res.data["citations"] == []
