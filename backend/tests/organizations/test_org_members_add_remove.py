"""Tests for adding and removing organization members."""
import pytest
from django.urls import reverse

from tests.factories import UserFactory


@pytest.mark.django_db
def test_add_and_remove_organization_member(api_client, org_and_workspace):
    org, _, owner = org_and_workspace
    member = UserFactory(email="newmember@example.com")
    api_client.force_authenticate(user=owner)

    add_res = api_client.post(
        reverse("organizations-add-member", args=[org.id]),
        {"email": member.email, "is_admin": False},
        format="json",
    )
    assert add_res.status_code == 201

    rem_res = api_client.post(
        reverse("organizations-remove-member", args=[org.id]),
        {"user_id": str(member.id)},
        format="json",
    )
    assert rem_res.status_code == 200
