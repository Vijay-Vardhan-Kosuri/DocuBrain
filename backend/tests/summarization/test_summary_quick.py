"""Tests for quick summarization mode."""
import pytest
from django.urls import reverse

from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_generate_quick_summary(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    up = api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("quick.txt", b"Quick summary verification text.")},
        format="multipart",
    )
    res = api_client.post(reverse("summaries-list"), {"document": up.data["id"], "mode": "quick"}, format="json")
    assert res.status_code == 201
    assert res.data["mode"] == "quick"
