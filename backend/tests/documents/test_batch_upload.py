"""Tests for multi-file batch upload endpoint."""
import pytest
from django.urls import reverse

from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_batch_upload_multiple_files(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    f1 = make_uploaded_file("doc1.txt", b"First document content")
    f2 = make_uploaded_file("doc2.txt", b"Second document content")

    res = api_client.post(
        reverse("documents-batch-upload"),
        {"workspace": str(ws.id), "files": [f1, f2]},
        format="multipart",
    )
    assert res.status_code == 201
    assert len(res.data["uploaded"]) == 2
    assert res.data["errors"] == []
