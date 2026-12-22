"""Tests for duplicate upload rejection when workspace duplicate_policy is reject."""
import pytest
from django.urls import reverse

from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_duplicate_upload_rejected_under_reject_policy(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    ws.duplicate_policy = "reject"
    ws.save()
    api_client.force_authenticate(user=owner)

    api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("dup2.txt", b"Same bytes")},
        format="multipart",
    )
    r2 = api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("dup2.txt", b"Same bytes")},
        format="multipart",
    )
    assert r2.status_code == 400
