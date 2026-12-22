"""Tests for rejecting empty 0-byte file uploads."""
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse


@pytest.mark.django_db
def test_empty_file_upload_rejected(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    empty = SimpleUploadedFile("empty.txt", b"", content_type="text/plain")
    res = api_client.post(
        reverse("documents-list"), {"workspace": str(ws.id), "file": empty}, format="multipart"
    )
    assert res.status_code == 400
