"""Tests for exporting extracted data in CSV, XLSX, and JSON formats."""
import pytest
from django.urls import reverse

from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_export_extraction_csv_xlsx_json(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    up = api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("exp_ext.txt", b"Amount: $500 on 2026-01-15")},
        format="multipart",
    )
    job = api_client.post(reverse("extraction-list"), {"document": up.data["id"]}, format="json").data["id"]

    for fmt in ("csv", "xlsx", "json"):
        res = api_client.get(reverse("extraction-export", args=[job]), {"export_format": fmt})
        assert res.status_code == 200
