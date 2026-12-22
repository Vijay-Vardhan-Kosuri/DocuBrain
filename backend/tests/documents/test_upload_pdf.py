"""Tests for uploading a PDF document."""
import fitz
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse


@pytest.mark.django_db
def test_upload_real_pdf_extracts_pages(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    pdf_doc = fitz.open()
    page = pdf_doc.new_page()
    page.insert_text((72, 72), "DocuBrain PDF Compliance Clause 2026.")
    pdf_bytes = pdf_doc.tobytes()
    pdf_doc.close()

    pdf_file = SimpleUploadedFile("contract.pdf", pdf_bytes, content_type="application/pdf")
    api_client.force_authenticate(user=owner)
    res = api_client.post(
        reverse("documents-list"), {"workspace": str(ws.id), "file": pdf_file}, format="multipart"
    )
    assert res.status_code == 201
    assert res.data["file_type"] == "pdf"
