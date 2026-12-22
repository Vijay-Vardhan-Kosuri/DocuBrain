"""Tests for regenerating the last assistant response in a conversation."""
import pytest
from django.urls import reverse

from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_conversation_regenerate_produces_new_assistant_message(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    up = api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("regen.txt", b"Warranty period is 24 months.")},
        format="multipart",
    )
    conv = api_client.post(reverse("conversations-list"), {"document_ids": [up.data["id"]]}, format="json")
    api_client.post(
        reverse("conversations-ask", args=[conv.data["id"]]),
        {"question": "How long is the warranty period?"},
        format="json",
    )
    regen = api_client.post(reverse("conversations-regenerate", args=[conv.data["id"]]))
    assert regen.status_code == 200
    assert "24 months" in regen.data["content"]
