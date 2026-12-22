"""Tests for keyword search across documents and snippets."""
import pytest
from django.urls import reverse

from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_keyword_search_returns_highlighted_snippet(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("kw.txt", b"Kubernetes cluster autoscaling policy.")},
        format="multipart",
    )
    res = api_client.get(reverse("search-query"), {"q": "autoscaling", "mode": "keyword"})
    assert res.status_code == 200
    assert res.data["count"] >= 1
    assert "<mark>autoscaling</mark>" in res.data["results"][0]["snippet"]
