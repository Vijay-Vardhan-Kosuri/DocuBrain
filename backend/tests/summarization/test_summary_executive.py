"""Tests for executive summarization mode."""
import pytest
from django.urls import reverse

from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_generate_executive_summary(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    up = api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("exec.txt", b"Quarterly revenue grew by 22 percent.")},
        format="multipart",
    )
    res = api_client.post(
        reverse("summaries-list"), {"document": up.data["id"], "mode": "executive"}, format="json"
    )
    assert res.status_code == 201
    assert "revenue" in res.data["content"].lower()
