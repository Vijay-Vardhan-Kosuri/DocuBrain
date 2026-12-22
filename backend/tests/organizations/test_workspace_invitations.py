"""Tests for workspace invitation creation and acceptance."""
import pytest
from django.urls import reverse

from tests.factories import UserFactory


@pytest.mark.django_db
def test_workspace_invite_and_accept(api_client, org_and_workspace, seeded_roles):
    _, ws, owner = org_and_workspace
    invitee = UserFactory(email="invitee@example.com")
    from apps.rbac.models import UserRole

    UserRole.objects.create(user=invitee, role=seeded_roles["standard_user"])
    api_client.force_authenticate(user=owner)

    inv = api_client.post(
        reverse("workspaces-invite", args=[ws.id]),
        {"email": invitee.email, "role_label": "member"},
        format="json",
    )
    assert inv.status_code == 201
    token = inv.data["token"]

    api_client.force_authenticate(user=invitee)
    acc = api_client.post(reverse("workspaces-accept-invitation"), {"token": token}, format="json")
    assert acc.status_code == 200
    assert acc.data["id"] == str(ws.id)
