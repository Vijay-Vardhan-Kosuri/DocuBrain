"""Tests for reprocessing a completed document."""
import pytest
from django.urls import reverse

from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_reprocess_document_creates_new_job(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    up = api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("reproc.txt", b"Reprocess me.")},
        format="multipart",
    )
    res = api_client.post(reverse("documents-reprocess", args=[up.data["id"]]))
    assert res.status_code == 200
    assert res.data["status"] == "reprocessing"
