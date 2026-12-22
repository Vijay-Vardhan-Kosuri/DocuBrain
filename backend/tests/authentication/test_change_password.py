"""Tests for authenticated password change."""
import pytest
from django.urls import reverse

from tests.factories import UserFactory


@pytest.mark.django_db
def test_change_password_success_and_wrong_current(api_client):
    user = UserFactory(email="changepw@example.com", password="OldPassword123!")
    api_client.force_authenticate(user=user)

    bad = api_client.post(
        reverse("auth-change-password"),
        {"current_password": "WrongPassword", "new_password": "NewPassword123!"},
        format="json",
    )
    assert bad.status_code == 400

    ok = api_client.post(
        reverse("auth-change-password"),
        {"current_password": "OldPassword123!", "new_password": "NewPassword123!"},
        format="json",
    )
    assert ok.status_code == 200
    user.refresh_from_db()
    assert user.check_password("NewPassword123!") is True
