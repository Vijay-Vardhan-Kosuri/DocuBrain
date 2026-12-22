"""Tests for workspace statistics and activity endpoints."""
import pytest
from django.urls import reverse

from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_workspace_stats_and_activity_reflect_uploads(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("ws_doc.txt", b"Workspace stats test")},
        format="multipart",
    )

    stats = api_client.get(reverse("workspaces-stats", args=[ws.id]))
    assert stats.status_code == 200
    assert stats.data["total_documents"] == 1

    act = api_client.get(reverse("workspaces-activity", args=[ws.id]))
    assert act.status_code == 200
    assert len(act.data) >= 1
