"""Tests for document annotations."""
import pytest
from django.urls import reverse

from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_create_document_annotation(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    up = api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("ann.txt", b"Annotated text.")},
        format="multipart",
    )
    res = api_client.post(
        reverse("document-annotations-list"),
        {"document": up.data["id"], "page_number": 1, "selected_text": "Annotated", "note": "Key term"},
        format="json",
    )
    assert res.status_code == 201
    assert res.data["note"] == "Key term"
