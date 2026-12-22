"""Tests for Document Manager permissions."""
import pytest
from django.urls import reverse

from tests.conftest import create_user_with_role


@pytest.mark.django_db
def test_document_manager_can_access_documents_not_rbac(api_client, org_and_workspace, seeded_roles):
    org, ws, _ = org_and_workspace
    dm = create_user_with_role("document_manager", org, ws, seeded_roles)
    api_client.force_authenticate(user=dm)
    assert api_client.get(reverse("documents-list")).status_code == 200
    assert api_client.get(reverse("rbac-roles-list")).status_code == 403
