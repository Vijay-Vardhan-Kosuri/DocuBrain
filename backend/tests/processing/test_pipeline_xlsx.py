"""Tests for XLSX processing pipeline."""
import io

import openpyxl
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from apps.documents.models import Document


@pytest.mark.django_db
def test_xlsx_pipeline_extracts_multi_sheet_pages(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    wb = openpyxl.Workbook()
    wb.active.title = "Summary"
    wb.active.append(["Metric", "Value"])
    wb.active.append(["ARR", "1000000"])
    s2 = wb.create_sheet("Details")
    s2.append(["Region", "Sales"])
    buf = io.BytesIO()
    wb.save(buf)

    api_client.force_authenticate(user=owner)
    f = SimpleUploadedFile("report.xlsx", buf.getvalue(), content_type="application/octet-stream")
    res = api_client.post(reverse("documents-list"), {"workspace": str(ws.id), "file": f}, format="multipart")
    doc = Document.objects.get(id=res.data["id"])
    assert doc.status == "completed"
    assert doc.page_count == 2
