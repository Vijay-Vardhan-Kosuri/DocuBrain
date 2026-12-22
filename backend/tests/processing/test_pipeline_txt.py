"""Tests for TXT processing pipeline completion."""
import pytest
from django.urls import reverse

from apps.documents.models import Document, DocumentPage
from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_txt_pipeline_extracts_pages_and_marks_completed(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    res = api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("proc.txt", b"Line one.\nLine two.")},
        format="multipart",
    )
    doc = Document.objects.get(id=res.data["id"])
    assert doc.status == "completed"
    assert DocumentPage.objects.filter(document=doc).count() == 1
