"""Tests that search results respect document and organization permissions."""
import pytest
from django.urls import reverse

from apps.rbac.models import UserRole
from tests.factories import OrganizationFactory, UserFactory, WorkspaceFactory, make_uploaded_file


@pytest.mark.django_db
def test_search_does_not_leak_unauthorized_org_documents(api_client, seeded_roles):
    u1 = UserFactory(email="s1@example.com")
    org1 = OrganizationFactory(owner=u1, name="Search Org 1")
    ws1 = WorkspaceFactory(organization=org1, created_by=u1)
    UserRole.objects.create(user=u1, role=seeded_roles["organization_admin"], organization=org1)

    u2 = UserFactory(email="s2@example.com")
    org2 = OrganizationFactory(owner=u2, name="Search Org 2")
    WorkspaceFactory(organization=org2, created_by=u2)
    UserRole.objects.create(user=u2, role=seeded_roles["organization_admin"], organization=org2)

    api_client.force_authenticate(user=u1)
    api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws1.id), "file": make_uploaded_file("priv_s.txt", b"Zirconium secret formula.")},
        format="multipart",
    )

    api_client.force_authenticate(user=u2)
    res = api_client.get(reverse("search-query"), {"q": "Zirconium"})
    assert res.status_code == 200
    assert res.data["count"] == 0
