"""Tests for soft-deleting and restoring a document."""
import pytest
from django.urls import reverse

from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_soft_delete_and_restore_document(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    up = api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("trash.txt", b"Trash me")},
        format="multipart",
    )
    doc_id = up.data["id"]

    assert api_client.delete(reverse("documents-detail", args=[doc_id])).status_code == 204
    assert api_client.get(reverse("documents-detail", args=[doc_id])).status_code == 404

    restored = api_client.post(reverse("documents-restore", args=[doc_id]))
    assert restored.status_code == 200
    assert restored.data["is_deleted"] is False
