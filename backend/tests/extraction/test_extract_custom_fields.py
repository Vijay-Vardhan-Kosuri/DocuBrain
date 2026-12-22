"""Tests for extracting user-defined custom fields."""
import pytest
from django.urls import reverse

from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_extract_custom_user_defined_fields(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    up = api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("inv.txt", b"Invoice Number: INV-2026-009\nVendor: Northwind")},
        format="multipart",
    )
    res = api_client.post(
        reverse("extraction-list"),
        {"document": up.data["id"], "custom_fields": ["Invoice Number", "Vendor"]},
        format="json",
    )
    assert res.status_code == 201
    values = {f["field_name"]: f["value"] for f in res.data["fields"]}
    assert values.get("Invoice Number") == "INV-2026-009"
    assert values.get("Vendor") == "Northwind"
