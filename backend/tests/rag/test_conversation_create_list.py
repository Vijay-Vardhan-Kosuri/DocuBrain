"""Tests for creating and listing AI chat conversations."""
import pytest
from django.urls import reverse

from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_create_and_list_conversations(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    up = api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("conv.txt", b"Contract details.")},
        format="multipart",
    )
    create = api_client.post(
        reverse("conversations-list"),
        {"title": "Contract Review", "workspace": str(ws.id), "document_ids": [up.data["id"]]},
        format="json",
    )
    assert create.status_code == 201
    lst = api_client.get(reverse("conversations-list"))
    assert lst.data["count"] == 1
