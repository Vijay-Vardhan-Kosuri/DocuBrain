"""Tests for embedding generation and vector indexing."""
import pytest
from django.urls import reverse

from apps.embeddings.models import DocumentEmbeddingReference
from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_pipeline_creates_embedding_references_for_chunks(api_client, org_and_workspace):
    _, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    res = api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("vec.txt", b"Vector indexing test content.")},
        format="multipart",
    )
    refs = DocumentEmbeddingReference.objects.filter(document_id=res.data["id"])
    assert refs.count() >= 1
    assert refs.first().dimensions == 128
