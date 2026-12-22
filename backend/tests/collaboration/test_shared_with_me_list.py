"""Tests for listing documents shared with the current user."""
import pytest
from django.urls import reverse

from apps.rbac.models import UserRole
from tests.factories import UserFactory, make_uploaded_file


@pytest.mark.django_db
def test_shared_with_me_endpoint_lists_active_shares(api_client, org_and_workspace, seeded_roles):
    _, ws, owner = org_and_workspace
    recipient = UserFactory(email="swm@example.com")
    UserRole.objects.create(user=recipient, role=seeded_roles["standard_user"])

    api_client.force_authenticate(user=owner)
    up = api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("swm.txt", b"Shared with me.")},
        format="multipart",
    )
    api_client.post(
        reverse("document-shares-list"),
        {"document": up.data["id"], "email": recipient.email, "permission": "edit"},
        format="json",
    )

    api_client.force_authenticate(user=recipient)
    res = api_client.get(reverse("document-shares-shared-with-me"))
    assert res.status_code == 200
    assert len(res.data) == 1
