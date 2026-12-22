"""Serializers for documents, versions, metadata, pages, chunks, and tags."""
from rest_framework import serializers

from apps.documents.models import (
    Document,
    DocumentChunk,
    DocumentMetadata,
    DocumentPage,
    DocumentTag,
    DocumentVersion,
)


class DocumentTagSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentTag
        fields = ["id", "organization", "name", "color", "created_at"]
        read_only_fields = ["id", "created_at"]


class DocumentMetadataSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentMetadata
        fields = ["author", "subject", "language", "creator_tool", "raw_metadata"]


class DocumentVersionSerializer(serializers.ModelSerializer):
    uploaded_by_email = serializers.CharField(source="uploaded_by.email", read_only=True, default="")

    class Meta:
        model = DocumentVersion
        fields = [
            "id",
            "version_number",
            "file_size",
            "checksum_sha256",
            "uploaded_by_email",
            "change_note",
            "created_at",
        ]


class DocumentPageSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentPage
        fields = ["id", "page_number", "heading", "text_content", "used_ocr", "word_count"]


class DocumentChunkSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentChunk
        fields = ["id", "page_number", "chunk_index", "section_heading", "content", "token_estimate"]


class DocumentSerializer(serializers.ModelSerializer):
    tags = DocumentTagSerializer(many=True, read_only=True)
    metadata = DocumentMetadataSerializer(read_only=True)
    uploaded_by_email = serializers.CharField(source="uploaded_by.email", read_only=True, default="")
    workspace_name = serializers.CharField(source="workspace.name", read_only=True)
    organization_name = serializers.CharField(source="organization.name", read_only=True)

    class Meta:
        model = Document
        fields = [
            "id",
            "organization",
            "organization_name",
            "workspace",
            "workspace_name",
            "uploaded_by",
            "uploaded_by_email",
            "title",
            "original_filename",
            "file_type",
            "mime_type",
            "file_size",
            "checksum_sha256",
            "status",
            "category",
            "page_count",
            "word_count",
            "current_version",
            "tags",
            "metadata",
            "is_deleted",
            "deleted_at",
            "last_accessed_at",
            "access_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "organization",
            "uploaded_by",
            "original_filename",
            "file_type",
            "mime_type",
            "file_size",
            "checksum_sha256",
            "status",
            "page_count",
            "word_count",
            "current_version",
            "is_deleted",
            "deleted_at",
            "created_at",
            "updated_at",
        ]
