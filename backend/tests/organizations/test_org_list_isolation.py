"""Tests for organization listing isolation."""
import pytest
from django.urls import reverse

from apps.rbac.models import UserRole
from tests.factories import OrganizationFactory, UserFactory


@pytest.mark.django_db
def test_user_only_sees_their_own_organizations(api_client, seeded_roles):
    u1 = UserFactory(email="o1@example.com")
    u2 = UserFactory(email="o2@example.com")
    org1 = OrganizationFactory(owner=u1, name="Alpha Org")
    OrganizationFactory(owner=u2, name="Beta Org")
    UserRole.objects.create(user=u1, role=seeded_roles["organization_admin"], organization=org1)

    api_client.force_authenticate(user=u1)
    res = api_client.get(reverse("organizations-list"))
    assert res.status_code == 200
    names = [o["name"] for o in res.data["results"]]
    assert names == ["Alpha Org"]
