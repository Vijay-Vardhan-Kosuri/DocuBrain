"""Tests for hybrid search with file_type and workspace filters."""
import pytest
from django.urls import reverse

from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_hybrid_search_respects_file_type_filter(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("filt.txt", b"Quarterly compliance review.")},
        format="multipart",
    )
    res_txt = api_client.get(reverse("search-query"), {"q": "compliance", "file_type": "txt"})
    assert res_txt.data["count"] >= 1

    res_pdf = api_client.get(reverse("search-query"), {"q": "compliance", "file_type": "pdf"})
    assert res_pdf.data["count"] == 0
