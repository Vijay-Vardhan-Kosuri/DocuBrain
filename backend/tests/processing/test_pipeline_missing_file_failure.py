"""Tests for failed processing job when stored file is missing."""
import pytest

from apps.document_processing.tasks import run_processing_pipeline
from apps.documents.models import Document


@pytest.mark.django_db
def test_missing_stored_file_records_failed_job(org_and_workspace):
    org, ws, owner = org_and_workspace
    doc = Document.objects.create(
        organization=org,
        workspace=ws,
        uploaded_by=owner,
        title="Missing",
        original_filename="missing.txt",
        stored_filename="orgs/missing/file.txt",
        file_type="txt",
        file_size=10,
        checksum_sha256="abc",
    )
    job = run_processing_pipeline(str(doc.id))
    assert job.status == "failed"
    assert "not found" in job.error_message
