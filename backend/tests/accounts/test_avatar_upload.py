"""Tests for uploading a user profile avatar image."""
import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from PIL import Image

from tests.factories import UserFactory


@pytest.mark.django_db
def test_avatar_upload_accepts_valid_png(api_client, settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    user = UserFactory(email="avatar@example.com")
    api_client.force_authenticate(user=user)

    buf = io.BytesIO()
    Image.new("RGB", (32, 32), color="blue").save(buf, format="PNG")
    img_file = SimpleUploadedFile("avatar.png", buf.getvalue(), content_type="image/png")

    res = api_client.post(reverse("accounts-avatar"), {"avatar": img_file}, format="multipart")
    assert res.status_code == 200
    assert res.data["avatar_url"] is not None
