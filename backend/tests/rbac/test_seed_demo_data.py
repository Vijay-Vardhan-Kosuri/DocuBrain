"""Tests for the seed_demo_data management command."""
import pytest
from django.core.management import call_command

from apps.accounts.models import User
from apps.documents.models import Document


@pytest.mark.django_db
def test_seed_demo_data_is_idempotent_and_creates_users_and_docs():
    call_command("seed_demo_data")
    call_command("seed_demo_data")

    assert User.objects.filter(email="superadmin@docubrain.local", is_super_admin=True).exists()
    assert User.objects.filter(email="admin@docubrain.local", is_email_verified=True).exists()
    assert User.objects.filter(email="viewer@docubrain.local", is_email_verified=True).exists()
    assert Document.objects.filter(status="completed").count() >= 3
