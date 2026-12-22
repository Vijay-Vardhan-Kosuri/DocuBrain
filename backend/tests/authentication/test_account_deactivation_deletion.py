"""Tests for self-service account deactivation and deletion."""
import pytest
from django.urls import reverse

from apps.accounts.models import User
from tests.factories import UserFactory


@pytest.mark.django_db
def test_deactivate_and_delete_own_account(api_client):
    user = UserFactory(email="selfdel@example.com")
    api_client.force_authenticate(user=user)

    deact = api_client.post(reverse("auth-deactivate"))
    assert deact.status_code == 200
    user.refresh_from_db()
    assert user.is_active is False

    delete_res = api_client.delete(reverse("auth-delete"))
    assert delete_res.status_code == 204
    assert not User.objects.filter(email="selfdel@example.com").exists()
