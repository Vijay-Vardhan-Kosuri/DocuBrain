"""Conversation, ConversationMessage, and MessageSourceReference models."""
from django.conf import settings
from django.db import models

from common.models import UUIDModel


class Conversation(UUIDModel):
    """Persistent AI chat conversation bound to a user, workspace, and attached documents."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="conversations"
    )
    workspace = models.ForeignKey(
        "workspaces.Workspace", null=True, blank=True, on_delete=models.SET_NULL, related_name="conversations"
    )
    title = models.CharField(max_length=255, default="New Conversation")
    documents = models.ManyToManyField("documents.Document", blank=True, related_name="conversations")
    is_deleted = models.BooleanField(default=False, db_index=True)

    class Meta:
        db_table = "conversations_conversation"
        ordering = ["-updated_at"]


class ConversationMessage(UUIDModel):
    """Single user or assistant turn in a Conversation."""

    ROLE_CHOICES = [("user", "User"), ("assistant", "Assistant"), ("system", "System")]

    conversation = models.ForeignKey(
        Conversation, on_delete=models.CASCADE, related_name="messages"
    )
    role = models.CharField(max_length=16, choices=ROLE_CHOICES)
    content = models.TextField()
    confidence = models.FloatField(null=True, blank=True)
    has_sufficient_evidence = models.BooleanField(default=True)
    model_name = models.CharField(max_length=120, blank=True, default="")

    class Meta:
        db_table = "conversations_message"
        ordering = ["created_at"]


class MessageSourceReference(UUIDModel):
    """Source citation linked to an assistant message."""

    message = models.ForeignKey(
        ConversationMessage, on_delete=models.CASCADE, related_name="citations"
    )
    source_ref = models.CharField(max_length=32, default="Source 1")
    document = models.ForeignKey(
        "documents.Document", on_delete=models.CASCADE, related_name="message_citations"
    )
    chunk = models.ForeignKey(
        "documents.DocumentChunk", null=True, blank=True, on_delete=models.SET_NULL
    )
    document_title = models.CharField(max_length=255)
    page_number = models.PositiveIntegerField(default=1)
    section_heading = models.CharField(max_length=255, blank=True, default="")
    excerpt = models.TextField()
    relevance_score = models.FloatField(default=0.0)

    class Meta:
        db_table = "conversations_message_citation"
