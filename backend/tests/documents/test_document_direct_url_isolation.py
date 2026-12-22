"""Tests that unauthorized users cannot download or preview documents via direct URLs."""
import pytest
from django.urls import reverse

from tests.factories import UserFactory, make_uploaded_file


@pytest.mark.django_db
def test_unauthorized_user_cannot_access_direct_download_url(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    outsider = UserFactory(email="outsider@example.com")

    api_client.force_authenticate(user=owner)
    up = api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("priv.txt", b"Private")},
        format="multipart",
    )
    doc_id = up.data["id"]

    api_client.force_authenticate(user=outsider)
    assert api_client.get(reverse("documents-download", args=[doc_id])).status_code in (403, 404)
    assert api_client.get(reverse("documents-preview", args=[doc_id])).status_code in (403, 404)
