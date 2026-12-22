"""Tests for suggested questions endpoint."""
import pytest
from django.urls import reverse

from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_suggested_questions_returns_list(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    up = api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("guide.txt", b"Onboarding guide content.")},
        format="multipart",
    )
    res = api_client.get(reverse("rag-suggestions"), {"document_id": up.data["id"]})
    assert res.status_code == 200
    assert len(res.data["questions"]) >= 2
