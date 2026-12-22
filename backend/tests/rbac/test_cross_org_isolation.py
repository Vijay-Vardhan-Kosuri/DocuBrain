"""Tests for strict cross-organization tenant isolation."""
import pytest
from django.urls import reverse

from apps.rbac.models import UserRole
from tests.factories import OrganizationFactory, UserFactory, WorkspaceFactory, make_uploaded_file


@pytest.mark.django_db
def test_cross_organization_document_access_is_isolated(api_client, seeded_roles):
    u1 = UserFactory(email="org1@example.com")
    org1 = OrganizationFactory(owner=u1, name="Org One")
    ws1 = WorkspaceFactory(organization=org1, created_by=u1, name="WS1")
    UserRole.objects.create(user=u1, role=seeded_roles["organization_admin"], organization=org1)

    u2 = UserFactory(email="org2@example.com")
    org2 = OrganizationFactory(owner=u2, name="Org Two")
    WorkspaceFactory(organization=org2, created_by=u2, name="WS2")
    UserRole.objects.create(user=u2, role=seeded_roles["organization_admin"], organization=org2)

    api_client.force_authenticate(user=u1)
    up = api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws1.id), "file": make_uploaded_file("secret.txt", b"Org1 confidential")},
        format="multipart",
    )
    doc_id = up.data["id"]

    api_client.force_authenticate(user=u2)
    assert api_client.get(reverse("documents-detail", args=[doc_id])).status_code == 404
    assert api_client.get(reverse("documents-download", args=[doc_id])).status_code == 404
