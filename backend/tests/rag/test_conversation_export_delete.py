"""Tests for exporting and deleting a conversation."""
import pytest
from django.urls import reverse

from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_conversation_export_and_soft_delete(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    up = api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("exp.txt", b"Export conversation test.")},
        format="multipart",
    )
    conv = api_client.post(reverse("conversations-list"), {"document_ids": [up.data["id"]]}, format="json")
    cid = conv.data["id"]
    api_client.post(reverse("conversations-ask", args=[cid]), {"question": "What is this test?"}, format="json")

    exp = api_client.get(reverse("conversations-export", args=[cid]))
    assert exp.status_code == 200
    assert b"USER" in exp.content

    del_res = api_client.delete(reverse("conversations-detail", args=[cid]))
    assert del_res.status_code == 204
