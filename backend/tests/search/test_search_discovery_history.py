"""Tests for search history, recent documents, and discovery endpoint."""
import pytest
from django.urls import reverse

from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_search_discovery_returns_history_and_recent_docs(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("disc.txt", b"Discovery document.")},
        format="multipart",
    )
    api_client.get(reverse("search-query"), {"q": "Discovery"})

    disc = api_client.get(reverse("search-discovery"))
    assert disc.status_code == 200
    assert len(disc.data["recent_documents"]) == 1
    assert len(disc.data["search_history"]) == 1
