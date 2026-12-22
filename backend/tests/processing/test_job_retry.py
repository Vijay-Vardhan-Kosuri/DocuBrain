"""Tests for retrying a failed processing job."""
import pytest
from django.urls import reverse

from apps.document_processing.tasks import run_processing_pipeline
from apps.documents.models import Document
from apps.storage.services import get_storage_backend


@pytest.mark.django_db
def test_retry_failed_processing_job_succeeds_after_file_restored(api_client, org_and_workspace):
    org, ws, owner = org_and_workspace
    key = "orgs/test/retry.txt"
    doc = Document.objects.create(
        organization=org,
        workspace=ws,
        uploaded_by=owner,
        title="RetryDoc",
        original_filename="retry.txt",
        stored_filename=key,
        file_type="txt",
        file_size=12,
        checksum_sha256="abc",
    )
    job = run_processing_pipeline(str(doc.id))
    assert job.status == "failed"

    get_storage_backend().save(key, b"Recovered document bytes.")
    api_client.force_authenticate(user=owner)
    res = api_client.post(reverse("processing-jobs-retry", args=[job.id]))
    assert res.status_code == 200
    assert res.data["status"] == "completed"
    assert res.data["retry_count"] == 1
