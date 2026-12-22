"""Tests for uploading a TXT document."""
import pytest
from django.urls import reverse

from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_upload_txt_document_succeeds_and_completes(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    res = api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("policy.txt", b"Company data retention policy.")},
        format="multipart",
    )
    assert res.status_code == 201
    assert res.data["file_type"] == "txt"
    assert res.data["original_filename"] == "policy.txt"
