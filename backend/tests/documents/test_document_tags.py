"""Tests for adding tags to a document."""
import pytest
from django.urls import reverse

from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_add_tag_to_document(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    up = api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("tagged.txt", b"Tag test")},
        format="multipart",
    )
    res = api_client.post(
        reverse("documents-add-tag", args=[up.data["id"]]),
        {"name": "Confidential", "color": "#dc2626"},
        format="json",
    )
    assert res.status_code == 200
    assert any(t["name"] == "Confidential" for t in res.data["tags"])
