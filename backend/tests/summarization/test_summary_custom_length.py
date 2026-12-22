"""Tests for custom-length summarization."""
import pytest
from django.urls import reverse

from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_custom_length_summary_respects_target_word_count(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    long_text = " ".join(f"sentence{i}." for i in range(150))
    up = api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("custom.txt", long_text.encode())},
        format="multipart",
    )
    res = api_client.post(
        reverse("summaries-list"),
        {"document": up.data["id"], "mode": "custom_length", "target_word_count": 30},
        format="json",
    )
    assert res.status_code == 201
    assert len(res.data["content"].split()) <= 35
