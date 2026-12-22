"""Tests for page-wise summarization mode."""
import pytest
from django.urls import reverse

from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_generate_page_wise_summary_includes_page_headings(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    up = api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("pw.txt", b"Section One\nDetails on page one.")},
        format="multipart",
    )
    res = api_client.post(
        reverse("summaries-list"), {"document": up.data["id"], "mode": "page_wise"}, format="json"
    )
    assert res.status_code == 201
    assert "Page 1" in res.data["content"]
