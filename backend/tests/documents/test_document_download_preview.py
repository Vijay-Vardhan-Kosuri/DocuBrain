"""Tests for downloading and previewing an authorized document."""
import pytest
from django.urls import reverse

from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_download_and_preview_document(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    up = api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("dl.txt", b"Downloadable content")},
        format="multipart",
    )
    doc_id = up.data["id"]

    dl = api_client.get(reverse("documents-download", args=[doc_id]))
    assert dl.status_code == 200
    assert b"Downloadable content" in dl.content

    prev = api_client.get(reverse("documents-preview", args=[doc_id]))
    assert prev.status_code == 200
