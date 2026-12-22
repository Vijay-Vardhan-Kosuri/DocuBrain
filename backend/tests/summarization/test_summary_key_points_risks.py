"""Tests for key points and risk identification summarization modes."""
import pytest
from django.urls import reverse

from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_generate_key_points_and_risks_summaries(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    up = api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("risks.txt", b"Supplier delay poses a compliance risk.")},
        format="multipart",
    )
    for mode in ("key_points", "risks", "action_items"):
        res = api_client.post(reverse("summaries-list"), {"document": up.data["id"], "mode": mode}, format="json")
        assert res.status_code == 201
        assert res.data["mode"] == mode
