"""Tests for dashboard analytics calculated from live database records."""
import pytest
from django.urls import reverse

from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_dashboard_analytics_reflects_uploaded_documents(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("ana.txt", b"Analytics doc.")},
        format="multipart",
    )
    res = api_client.get(reverse("analytics-dashboard"))
    assert res.status_code == 200
    assert res.data["total_documents"] == 1
    assert res.data["processed_documents"] == 1
