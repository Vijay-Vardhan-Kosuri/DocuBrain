"""Tests for admin activation and deactivation of user accounts."""
import pytest
from django.urls import reverse

from tests.factories import UserFactory


@pytest.mark.django_db
def test_admin_can_deactivate_and_reactivate_user(api_client, super_admin):
    target = UserFactory(email="target@example.com", is_active=True)
    api_client.force_authenticate(user=super_admin)

    deact = api_client.post(reverse("users-deactivate", args=[target.id]))
    assert deact.status_code == 200
    target.refresh_from_db()
    assert target.is_active is False

    act = api_client.post(reverse("users-activate", args=[target.id]))
    assert act.status_code == 200
    target.refresh_from_db()
    assert target.is_active is True
