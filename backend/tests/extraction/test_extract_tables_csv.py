"""Tests for extracting tables from CSV documents."""
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse


@pytest.mark.django_db
def test_extract_tables_from_csv(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    f = SimpleUploadedFile("tbl.csv", b"Product,Price\nWidget,19.99\nGadget,49.99\n", content_type="text/csv")
    up = api_client.post(reverse("documents-list"), {"workspace": str(ws.id), "file": f}, format="multipart")
    res = api_client.post(reverse("extraction-list"), {"document": up.data["id"]}, format="json")
    assert res.status_code == 201
    assert res.data["table_count"] == 1
    assert res.data["tables"][0]["headers"] == ["Product", "Price"]
