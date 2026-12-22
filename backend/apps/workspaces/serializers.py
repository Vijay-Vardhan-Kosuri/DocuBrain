"""Serializers for workspaces, memberships, and invitations."""
from django.db.models import Sum
from rest_framework import serializers

from apps.workspaces.models import Workspace, WorkspaceInvitation, WorkspaceMembership


class WorkspaceMembershipSerializer(serializers.ModelSerializer):
    user_email = serializers.CharField(source="user.email", read_only=True)
    user_name = serializers.CharField(source="user.full_name", read_only=True)

    class Meta:
        model = WorkspaceMembership
        fields = ["id", "workspace", "user", "user_email", "user_name", "role_label", "created_at"]
        read_only_fields = ["id", "created_at"]


class WorkspaceInvitationSerializer(serializers.ModelSerializer):
    workspace_name = serializers.CharField(source="workspace.name", read_only=True)

    class Meta:
        model = WorkspaceInvitation
        fields = ["id", "workspace", "workspace_name", "email", "role_label", "token", "status", "created_at"]
        read_only_fields = ["id", "token", "status", "created_at"]


class WorkspaceSerializer(serializers.ModelSerializer):
    organization_name = serializers.CharField(source="organization.name", read_only=True)
    member_count = serializers.IntegerField(source="memberships.count", read_only=True)
    document_count = serializers.SerializerMethodField()
    storage_bytes = serializers.SerializerMethodField()

    class Meta:
        model = Workspace
        fields = [
            "id",
            "organization",
            "organization_name",
            "name",
            "description",
            "created_by",
            "duplicate_policy",
            "retention_days",
            "is_archived",
            "member_count",
            "document_count",
            "storage_bytes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_by", "created_at", "updated_at"]

    def get_document_count(self, obj):
        return obj.documents.filter(is_deleted=False).count()

    def get_storage_bytes(self, obj):
        return obj.documents.filter(is_deleted=False).aggregate(total=Sum("file_size"))["total"] or 0
