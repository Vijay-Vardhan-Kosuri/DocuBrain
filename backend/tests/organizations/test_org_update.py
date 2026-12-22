"""Tests for updating organization profile."""
import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_org_admin_can_update_organization(api_client, org_and_workspace):
    org, _, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    res = api_client.patch(
        reverse("organizations-detail", args=[org.id]),
        {"industry": "LegalTech", "storage_quota_mb": 20480},
        format="json",
    )
    assert res.status_code == 200
    assert res.data["industry"] == "LegalTech"
