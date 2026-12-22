"""Tests for role assignment and revocation history tracking."""
import pytest
from django.urls import reverse

from apps.rbac.models import RoleAssignmentHistory
from tests.factories import UserFactory


@pytest.mark.django_db
def test_role_assignment_and_revocation_logged_in_history(api_client, super_admin, seeded_roles):
    user = UserFactory(email="rolehist@example.com")
    api_client.force_authenticate(user=super_admin)

    assign = api_client.post(
        reverse("rbac-assignments-list"),
        {"user": str(user.id), "role": str(seeded_roles["ai_analyst"].id), "reason": "Project need"},
        format="json",
    )
    assert assign.status_code == 201
    assert RoleAssignmentHistory.objects.filter(user=user, action="assigned").exists()

    revoke = api_client.delete(reverse("rbac-assignments-detail", args=[assign.data["id"]]))
    assert revoke.status_code == 204
    assert RoleAssignmentHistory.objects.filter(user=user, action="revoked").exists()
