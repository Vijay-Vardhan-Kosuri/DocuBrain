"""Tests that revoking a document share immediately blocks recipient access."""
import pytest
from django.urls import reverse

from apps.rbac.models import UserRole
from tests.factories import UserFactory, make_uploaded_file


@pytest.mark.django_db
def test_revoke_share_immediately_blocks_access(api_client, org_and_workspace, seeded_roles):
    _, ws, owner = org_and_workspace
    recipient = UserFactory(email="revrec@example.com")
    UserRole.objects.create(user=recipient, role=seeded_roles["standard_user"])

    api_client.force_authenticate(user=owner)
    up = api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("rev.txt", b"Revoke test.")},
        format="multipart",
    )
    doc_id = up.data["id"]
    share = api_client.post(
        reverse("document-shares-list"),
        {"document": doc_id, "email": recipient.email, "permission": "view"},
        format="json",
    )
    api_client.post(reverse("document-shares-revoke", args=[share.data["id"]]))

    api_client.force_authenticate(user=recipient)
    assert api_client.get(reverse("documents-detail", args=[doc_id])).status_code == 404
