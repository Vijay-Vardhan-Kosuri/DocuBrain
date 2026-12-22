"""Tests for extracting pipe-delimited tables from text documents."""
import pytest
from django.urls import reverse

from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_extract_markdown_table_from_txt(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    content = b"| Quarter | Revenue |\n|---|---|\n| Q1 | $100,000 |\n| Q2 | $150,000 |\n"
    up = api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("mdtbl.txt", content)},
        format="multipart",
    )
    res = api_client.post(reverse("extraction-list"), {"document": up.data["id"]}, format="json")
    assert res.status_code == 201
    assert res.data["table_count"] == 1
    assert res.data["tables"][0]["row_count"] == 2
