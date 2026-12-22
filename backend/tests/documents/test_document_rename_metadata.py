"""Tests for renaming a document and updating its category."""
import pytest
from django.urls import reverse

from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_rename_and_categorize_document(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    up = api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("old.txt", b"Rename test")},
        format="multipart",
    )
    doc_id = up.data["id"]

    patch = api_client.patch(
        reverse("documents-detail", args=[doc_id]),
        {"title": "Renamed Agreement", "category": "Contracts"},
        format="json",
    )
    assert patch.status_code == 200
    assert patch.data["title"] == "Renamed Agreement"
    assert patch.data["category"] == "Contracts"
