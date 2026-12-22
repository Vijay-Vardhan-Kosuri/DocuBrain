"""Tests for regenerating and exporting a summary."""
import pytest
from django.urls import reverse

from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_summary_regenerate_and_export_markdown(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    up = api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("sumexp.txt", b"Summary export test content.")},
        format="multipart",
    )
    s = api_client.post(reverse("summaries-list"), {"document": up.data["id"], "mode": "executive"}, format="json")
    sid = s.data["id"]

    regen = api_client.post(reverse("summaries-regenerate", args=[sid]), {"mode": "quick"}, format="json")
    assert regen.status_code == 201

    exp = api_client.get(reverse("summaries-export", args=[sid]))
    assert exp.status_code == 200
    assert b"# Summary" in exp.content
