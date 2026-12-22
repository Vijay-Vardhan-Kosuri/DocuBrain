"""Tests for validating an extracted field."""
import pytest
from django.urls import reverse

from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_validate_extracted_field_marks_validated(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    up = api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("val.txt", b"Total: $9,000")},
        format="multipart",
    )
    job = api_client.post(reverse("extraction-list"), {"document": up.data["id"]}, format="json").data
    fid = job["fields"][0]["id"]
    val_res = api_client.post(
        reverse("extraction-validate-field", args=[job["id"]]),
        {"field_id": fid, "is_validated": True},
        format="json",
    )
    assert val_res.status_code == 200
    assert val_res.data["is_validated"] is True
