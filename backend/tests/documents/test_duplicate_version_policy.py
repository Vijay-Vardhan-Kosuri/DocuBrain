"""Tests for duplicate upload creating a new document version."""
import pytest
from django.urls import reverse

from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_duplicate_upload_increments_version_under_version_policy(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    ws.duplicate_policy = "version"
    ws.save()
    api_client.force_authenticate(user=owner)

    r1 = api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("dup.txt", b"Identical content")},
        format="multipart",
    )
    assert r1.status_code == 201

    r2 = api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("dup.txt", b"Identical content")},
        format="multipart",
    )
    assert r2.status_code == 200
    assert r2.data["current_version"] == 2
