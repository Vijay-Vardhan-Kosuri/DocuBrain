"""Tests for CSV processing pipeline."""
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from apps.documents.models import Document


@pytest.mark.django_db
def test_csv_pipeline_extracts_rows_and_completes(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    f = SimpleUploadedFile("data.csv", b"ColA,ColB\n1,2\n3,4\n", content_type="text/csv")
    res = api_client.post(reverse("documents-list"), {"workspace": str(ws.id), "file": f}, format="multipart")
    doc = Document.objects.get(id=res.data["id"])
    assert doc.status == "completed"
    assert doc.word_count > 0
