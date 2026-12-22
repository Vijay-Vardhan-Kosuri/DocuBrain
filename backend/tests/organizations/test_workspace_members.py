"""Tests for workspace member addition and removal."""
import pytest
from django.urls import reverse

from tests.factories import UserFactory


@pytest.mark.django_db
def test_workspace_add_and_remove_member(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    colleague = UserFactory(email="colleague@example.com")
    api_client.force_authenticate(user=owner)

    add = api_client.post(
        reverse("workspaces-add-member", args=[ws.id]),
        {"email": colleague.email, "role_label": "editor"},
        format="json",
    )
    assert add.status_code == 201

    members = api_client.get(reverse("workspaces-members", args=[ws.id]))
    assert len(members.data) == 2

    rem = api_client.post(
        reverse("workspaces-remove-member", args=[ws.id]),
        {"user_id": str(colleague.id)},
        format="json",
    )
    assert rem.status_code == 200
