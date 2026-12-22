"""DocumentEmbeddingReference model storing vector references and local cosine vectors."""
from django.db import models

from common.models import UUIDModel


class DocumentEmbeddingReference(UUIDModel):
    """Links a DocumentChunk to its vector representation in Qdrant or local vector store."""

    chunk = models.OneToOneField(
        "documents.DocumentChunk", on_delete=models.CASCADE, related_name="embedding_ref"
    )
    document = models.ForeignKey(
        "documents.Document", on_delete=models.CASCADE, related_name="embedding_refs"
    )
    vector_id = models.CharField(max_length=128, db_index=True)
    provider = models.CharField(max_length=64, default="local_tfidf")
    model_name = models.CharField(max_length=120, default="hash-128d")
    dimensions = models.PositiveIntegerField(default=128)
    vector = models.JSONField(default=list)

    class Meta:
        db_table = "embeddings_reference"
        indexes = [models.Index(fields=["document", "vector_id"])]
