"""Tests for forgot password and reset password flows."""
import pytest
from django.urls import reverse

from apps.accounts.models import User
from tests.factories import UserFactory


@pytest.mark.django_db
def test_forgot_and_reset_password_flow(api_client):
    UserFactory(email="reset@example.com", password="OldPassword123!")
    forgot = api_client.post(
        reverse("auth-forgot-password"), {"email": "reset@example.com"}, format="json"
    )
    assert forgot.status_code == 200
    token = forgot.data["reset_token"]

    reset = api_client.post(
        reverse("auth-reset-password"),
        {"token": token, "new_password": "NewStrongPassword456!"},
        format="json",
    )
    assert reset.status_code == 200

    user = User.objects.get(email="reset@example.com")
    assert user.check_password("NewStrongPassword456!") is True

    # Token cannot be reused
    reuse = api_client.post(
        reverse("auth-reset-password"),
        {"token": token, "new_password": "AnotherPassword789!"},
        format="json",
    )
    assert reuse.status_code == 400
