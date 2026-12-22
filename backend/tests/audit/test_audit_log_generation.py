"""Tests for audit log generation on security and document events."""
import pytest
from django.urls import reverse

from apps.audit.models import AuditLog
from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_document_upload_generates_audit_log_entry(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("audit.txt", b"Audit test.")},
        format="multipart",
    )
    assert AuditLog.objects.filter(action="document.uploaded", actor=owner).exists()
