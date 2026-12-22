"""Tests for uploading an XLSX spreadsheet document."""
import io

import openpyxl
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse


@pytest.mark.django_db
def test_upload_xlsx_document_succeeds(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    wb = openpyxl.Workbook()
    ws_sheet = wb.active
    ws_sheet.append(["Item", "Cost"])
    ws_sheet.append(["Server", 1500])
    buf = io.BytesIO()
    wb.save(buf)

    xlsx_file = SimpleUploadedFile(
        "budget.xlsx",
        buf.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    api_client.force_authenticate(user=owner)
    res = api_client.post(
        reverse("documents-list"), {"workspace": str(ws.id), "file": xlsx_file}, format="multipart"
    )
    assert res.status_code == 201
    assert res.data["file_type"] == "xlsx"
