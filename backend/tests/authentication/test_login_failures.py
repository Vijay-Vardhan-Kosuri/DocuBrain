"""Tests for login rejection on invalid credentials, unverified email, and deactivated accounts."""
import pytest
from django.urls import reverse

from apps.accounts.models import LoginHistory
from tests.factories import UserFactory


@pytest.mark.django_db
def test_login_wrong_password_rejected(api_client):
    UserFactory(email="badpass@example.com", password="ComplexPassword123!", is_email_verified=True)
    res = api_client.post(
        reverse("auth-login"),
        {"email": "badpass@example.com", "password": "WrongPassword!"},
        format="json",
    )
    assert res.status_code == 401
    assert LoginHistory.objects.filter(email_attempted="badpass@example.com", succeeded=False).exists()


@pytest.mark.django_db
def test_login_unverified_account_rejected(api_client):
    UserFactory(email="noverify@example.com", password="ComplexPassword123!", is_email_verified=False)
    res = api_client.post(
        reverse("auth-login"),
        {"email": "noverify@example.com", "password": "ComplexPassword123!"},
        format="json",
    )
    assert res.status_code in (401, 403)


@pytest.mark.django_db
def test_login_deactivated_account_rejected(api_client):
    UserFactory(
        email="inactive@example.com",
        password="ComplexPassword123!",
        is_email_verified=True,
        is_active=False,
    )
    res = api_client.post(
        reverse("auth-login"),
        {"email": "inactive@example.com", "password": "ComplexPassword123!"},
        format="json",
    )
    assert res.status_code in (401, 403)
