"""Tests that RAG never retrieves documents from unauthorized organizations."""
import pytest
from django.urls import reverse

from apps.rbac.models import UserRole
from tests.factories import OrganizationFactory, UserFactory, WorkspaceFactory, make_uploaded_file


@pytest.mark.django_db
def test_rag_blocks_cross_organization_retrieval(api_client, seeded_roles):
    u1 = UserFactory(email="rag1@example.com")
    org1 = OrganizationFactory(owner=u1, name="RAG Org 1")
    ws1 = WorkspaceFactory(organization=org1, created_by=u1)
    UserRole.objects.create(user=u1, role=seeded_roles["organization_admin"], organization=org1)

    u2 = UserFactory(email="rag2@example.com")
    org2 = OrganizationFactory(owner=u2, name="RAG Org 2")
    WorkspaceFactory(organization=org2, created_by=u2)
    UserRole.objects.create(user=u2, role=seeded_roles["organization_admin"], organization=org2)

    api_client.force_authenticate(user=u1)
    api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws1.id), "file": make_uploaded_file("secret_rag.txt", b"Project Phoenix code is 998877.")},
        format="multipart",
    )

    api_client.force_authenticate(user=u2)
    res = api_client.post(
        reverse("rag-query"),
        {"question": "What is the Project Phoenix code?"},
        format="json",
    )
    assert res.status_code == 200
    assert "998877" not in res.data["answer"]
    assert res.data["has_sufficient_evidence"] is False
