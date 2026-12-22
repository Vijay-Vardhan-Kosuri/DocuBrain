"""End-to-end backend workflow test covering registration through AI QA, extraction, sharing, and deletion."""
import pytest
from django.urls import reverse

from tests.factories import UserFactory, make_uploaded_file


@pytest.mark.django_db
def test_full_end_to_end_document_intelligence_workflow(api_client, seeded_roles):
    # 1. Register & Verify
    reg = api_client.post(
        reverse("auth-register"),
        {
            "email": "e2e_owner@example.com",
            "full_name": "E2E Owner",
            "password": "ComplexPassword123!",
            "organization_name": "E2E Corp",
        },
        format="json",
    )
    assert reg.status_code == 201
    api_client.post(reverse("auth-verify-email"), {"token": reg.data["verification_token"]}, format="json")

    # 2. Login
    login = api_client.post(
        reverse("auth-login"),
        {"email": "e2e_owner@example.com", "password": "ComplexPassword123!"},
        format="json",
    )
    assert login.status_code == 200
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")

    # 3. Get Workspace & Upload Document
    ws_id = api_client.get(reverse("workspaces-list")).data["results"][0]["id"]
    up = api_client.post(
        reverse("documents-list"),
        {
            "workspace": ws_id,
            "file": make_uploaded_file(
                "e2e_contract.txt",
                b"Master Services Agreement signed on 2026-06-01.\nTotal Fee: $75,000.\n",
            ),
        },
        format="multipart",
    )
    assert up.status_code == 201
    doc_id = up.data["id"]

    # 4. Ask AI Question with Citations
    qa = api_client.post(
        reverse("rag-query"),
        {"question": "What is the Total Fee in the Master Services Agreement?", "document_ids": [doc_id]},
        format="json",
    )
    assert qa.status_code == 200
    assert "$75,000" in qa.data["answer"]
    assert len(qa.data["citations"]) >= 1

    # 5. Summarize & Extract
    summ = api_client.post(reverse("summaries-list"), {"document": doc_id, "mode": "executive"}, format="json")
    assert summ.status_code == 201
    ext = api_client.post(reverse("extraction-list"), {"document": doc_id}, format="json")
    assert ext.status_code == 201
    assert ext.data["field_count"] >= 2

    # 6. Share, Revoke, and Delete
    colleague = UserFactory(email="e2e_peer@example.com")
    share = api_client.post(
        reverse("document-shares-list"),
        {"document": doc_id, "email": colleague.email, "permission": "view"},
        format="json",
    )
    assert share.status_code == 201
    assert api_client.post(reverse("document-shares-revoke", args=[share.data["id"]])).status_code == 200
    assert api_client.delete(reverse("documents-detail", args=[doc_id])).status_code == 204
