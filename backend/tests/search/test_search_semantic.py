"""Tests for semantic search mode."""
import pytest
from django.urls import reverse

from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_semantic_search_returns_matching_chunks(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("sem.txt", b"Encryption at rest uses AES-256 keys.")},
        format="multipart",
    )
    res = api_client.get(reverse("search-query"), {"q": "AES-256 encryption", "mode": "semantic"})
    assert res.status_code == 200
    assert res.data["count"] >= 1
