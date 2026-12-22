"""Tests for asking follow-up questions inside a persistent conversation."""
import pytest
from django.urls import reverse

from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_conversation_ask_persists_messages_and_citations(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    up = api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("fup.txt", b"The renewal fee is $1,200 annually.")},
        format="multipart",
    )
    conv = api_client.post(
        reverse("conversations-list"),
        {"document_ids": [up.data["id"]]},
        format="json",
    )
    ask = api_client.post(
        reverse("conversations-ask", args=[conv.data["id"]]),
        {"question": "What is the renewal fee?"},
        format="json",
    )
    assert ask.status_code == 200
    assert "$1,200" in ask.data["assistant_message"]["content"]
    assert len(ask.data["assistant_message"]["citations"]) >= 1
