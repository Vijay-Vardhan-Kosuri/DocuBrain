"""Tests for extracting dates, amounts, percentages, emails, and action items."""
import pytest
from django.urls import reverse

from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_extract_structured_entities(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    text = (
        b"Contract signed on 2026-05-01 with Acme Technologies.\n"
        b"Total value is $45,000 with a 15% discount.\n"
        b"Contact billing@acme.test. Action item: Deliver report by Friday.\n"
    )
    up = api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("entities.txt", text)},
        format="multipart",
    )
    res = api_client.post(reverse("extraction-list"), {"document": up.data["id"]}, format="json")
    assert res.status_code == 201
    types = {f["field_type"] for f in res.data["fields"]}
    assert "date" in types
    assert "financial_amount" in types
    assert "percentage" in types
    assert "contact_email" in types
