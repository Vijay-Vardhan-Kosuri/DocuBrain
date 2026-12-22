"""Tests for document comments and internal notes."""
import pytest
from django.urls import reverse

from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_create_and_list_document_comments(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    up = api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("comm.txt", b"Commentable doc.")},
        format="multipart",
    )
    res = api_client.post(
        reverse("document-comments-list"),
        {"document": up.data["id"], "content": "Review section 2.", "page_number": 1, "is_internal_note": True},
        format="json",
    )
    assert res.status_code == 201
    assert res.data["is_internal_note"] is True
