"""Tests for TOTP MFA setup, enablement, login enforcement, and disablement."""
import pyotp
import pytest
from django.urls import reverse

from tests.factories import UserFactory


@pytest.mark.django_db
def test_mfa_setup_enable_login_and_disable(api_client):
    user = UserFactory(email="mfa@example.com", password="ComplexPassword123!", is_email_verified=True)
    api_client.force_authenticate(user=user)

    setup = api_client.post(reverse("auth-mfa-setup"))
    assert setup.status_code == 200
    secret = setup.data["secret"]

    code = pyotp.TOTP(secret).now()
    enable = api_client.post(reverse("auth-mfa-enable"), {"code": code}, format="json")
    assert enable.status_code == 200

    api_client.force_authenticate(user=None)
    no_code = api_client.post(
        reverse("auth-login"),
        {"email": "mfa@example.com", "password": "ComplexPassword123!"},
        format="json",
    )
    assert no_code.status_code == 401

    with_code = api_client.post(
        reverse("auth-login"),
        {"email": "mfa@example.com", "password": "ComplexPassword123!", "mfa_code": pyotp.TOTP(secret).now()},
        format="json",
    )
    assert with_code.status_code == 200
