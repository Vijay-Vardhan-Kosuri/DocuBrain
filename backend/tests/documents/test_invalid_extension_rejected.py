"""Tests for rejecting unsupported file extensions."""
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse


@pytest.mark.django_db
def test_executable_extension_rejected(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    bad = SimpleUploadedFile("payload.exe", b"MZ...", content_type="application/octet-stream")
    res = api_client.post(
        reverse("documents-list"), {"workspace": str(ws.id), "file": bad}, format="multipart"
    )
    assert res.status_code == 400
