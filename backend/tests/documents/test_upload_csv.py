"""Tests for uploading a CSV document."""
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse


@pytest.mark.django_db
def test_upload_csv_document_succeeds(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    csv_file = SimpleUploadedFile("metrics.csv", b"Name,Revenue\nAcme,120000\nBeta,85000\n", content_type="text/csv")
    res = api_client.post(
        reverse("documents-list"), {"workspace": str(ws.id), "file": csv_file}, format="multipart"
    )
    assert res.status_code == 201
    assert res.data["file_type"] == "csv"
