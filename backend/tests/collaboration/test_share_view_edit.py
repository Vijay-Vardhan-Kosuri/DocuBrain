"""Tests for sharing a document with view and edit permissions."""
import pytest
from django.urls import reverse

from tests.factories import UserFactory, make_uploaded_file


@pytest.mark.django_db
def test_share_document_allows_recipient_access(api_client, org_and_workspace, seeded_roles):
    _, ws, owner = org_and_workspace
    recipient = UserFactory(email="recipient@example.com")
    from apps.rbac.models import UserRole

    UserRole.objects.create(user=recipient, role=seeded_roles["standard_user"])

    api_client.force_authenticate(user=owner)
    up = api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("shared.txt", b"Shared doc content.")},
        format="multipart",
    )
    doc_id = up.data["id"]
    share = api_client.post(
        reverse("document-shares-list"),
        {"document": doc_id, "email": recipient.email, "permission": "view"},
        format="json",
    )
    assert share.status_code == 201

    api_client.force_authenticate(user=recipient)
    assert api_client.get(reverse("documents-detail", args=[doc_id])).status_code == 200
