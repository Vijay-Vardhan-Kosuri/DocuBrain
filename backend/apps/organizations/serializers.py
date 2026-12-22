"""Serializers for organizations and memberships."""
from rest_framework import serializers

from apps.organizations.models import Organization, OrganizationMembership


class OrganizationMembershipSerializer(serializers.ModelSerializer):
    user_email = serializers.CharField(source="user.email", read_only=True)
    user_name = serializers.CharField(source="user.full_name", read_only=True)

    class Meta:
        model = OrganizationMembership
        fields = ["id", "organization", "user", "user_email", "user_name", "is_admin", "created_at"]
        read_only_fields = ["id", "created_at"]


class OrganizationSerializer(serializers.ModelSerializer):
    member_count = serializers.IntegerField(source="memberships.count", read_only=True)
    workspace_count = serializers.IntegerField(source="workspaces.count", read_only=True)

    class Meta:
        model = Organization
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "industry",
            "website",
            "owner",
            "storage_quota_mb",
            "max_workspaces",
            "is_active",
            "member_count",
            "workspace_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "slug", "owner", "created_at", "updated_at"]
