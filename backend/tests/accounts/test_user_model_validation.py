"""Tests for User model creation and email normalization."""
import pytest

from apps.accounts.models import User


@pytest.mark.django_db
def test_create_user_requires_email_and_normalizes():
    with pytest.raises(ValueError):
        User.objects.create_user(email="", password="Password123!")

    u = User.objects.create_user(email="Test@EXAMPLE.COM", full_name="Test", password="Password123!")
    assert u.email == "Test@example.com"
    assert u.check_password("Password123!")
