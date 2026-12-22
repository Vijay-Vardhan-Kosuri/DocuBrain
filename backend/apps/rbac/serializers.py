"""Serializers for RBAC roles, permissions, assignments, and history."""
from rest_framework import serializers

from apps.rbac.models import Permission, Role, RoleAssignmentHistory, RolePermission, UserRole
from apps.rbac.services import get_role_effective_permissions


class PermissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Permission
        fields = ["id", "code", "name", "category", "description"]


class RoleSerializer(serializers.ModelSerializer):
    permissions = serializers.SerializerMethodField()
    permission_ids = serializers.ListField(
        child=serializers.UUIDField(), write_only=True, required=False
    )

    class Meta:
        model = Role
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "is_system",
            "hierarchy_level",
            "parent_role",
            "organization",
            "permissions",
            "permission_ids",
            "created_at",
        ]
        read_only_fields = ["id", "is_system", "created_at"]

    def get_permissions(self, obj):
        return sorted(get_role_effective_permissions(obj))

    def create(self, validated_data):
        perm_ids = validated_data.pop("permission_ids", [])
        role = super().create(validated_data)
        for pid in perm_ids:
            perm = Permission.objects.filter(id=pid).first()
            if perm:
                RolePermission.objects.get_or_create(role=role, permission=perm)
        return role

    def update(self, instance, validated_data):
        perm_ids = validated_data.pop("permission_ids", None)
        role = super().update(instance, validated_data)
        if perm_ids is not None:
            RolePermission.objects.filter(role=role).delete()
            for pid in perm_ids:
                perm = Permission.objects.filter(id=pid).first()
                if perm:
                    RolePermission.objects.get_or_create(role=role, permission=perm)
        return role


class UserRoleSerializer(serializers.ModelSerializer):
    role_name = serializers.CharField(source="role.name", read_only=True)
    role_slug = serializers.CharField(source="role.slug", read_only=True)
    user_email = serializers.CharField(source="user.email", read_only=True)

    class Meta:
        model = UserRole
        fields = [
            "id",
            "user",
            "user_email",
            "role",
            "role_name",
            "role_slug",
            "organization",
            "workspace",
            "assigned_by",
            "created_at",
        ]
        read_only_fields = ["id", "assigned_by", "created_at"]
        extra_kwargs = {
            "organization": {"required": False, "allow_null": True, "default": None},
            "workspace": {"required": False, "allow_null": True, "default": None},
        }


class RoleAssignmentHistorySerializer(serializers.ModelSerializer):
    user_email = serializers.CharField(source="user.email", read_only=True)
    performed_by_email = serializers.CharField(source="performed_by.email", read_only=True, default="")

    class Meta:
        model = RoleAssignmentHistory
        fields = [
            "id",
            "user",
            "user_email",
            "role",
            "role_name",
            "action",
            "organization_id",
            "workspace_id",
            "performed_by",
            "performed_by_email",
            "reason",
            "created_at",
        ]
