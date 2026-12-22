"""Tests for per-stage processing logs."""
import pytest
from django.urls import reverse

from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_processing_job_records_stage_logs(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("logged.txt", b"Stage logs check.")},
        format="multipart",
    )
    jobs = api_client.get(reverse("processing-jobs-list"))
    assert jobs.status_code == 200
    job = jobs.data["results"][0]
    stages = {log["stage"] for log in job["logs"]}
    assert "file_validation" in stages
    assert "completed" in stages
