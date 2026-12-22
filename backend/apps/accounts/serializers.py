"""Serializers for user accounts, profiles, sessions, and login history."""
from rest_framework import serializers

from apps.accounts.models import LoginHistory, User, UserProfile, UserSession
from common.validators import validate_image_upload


class UserProfileSerializer(serializers.ModelSerializer):
    avatar_url = serializers.SerializerMethodField()

    class Meta:
        model = UserProfile
        fields = [
            "id",
            "job_title",
            "department",
            "phone_number",
            "bio",
            "timezone",
            "language",
            "avatar",
            "avatar_url",
            "updated_at",
        ]
        read_only_fields = ["id", "updated_at", "avatar_url"]

    def get_avatar_url(self, obj):
        if obj.avatar:
            request = self.context.get("request")
            if request:
                return request.build_absolute_uri(obj.avatar.url)
            return obj.avatar.url
        return None

    def validate_avatar(self, value):
        if value:
            validate_image_upload(value)
        return value


class UserSerializer(serializers.ModelSerializer):
    profile = UserProfileSerializer(read_only=True)
    roles = serializers.SerializerMethodField()
    permissions = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "full_name",
            "is_active",
            "is_super_admin",
            "is_email_verified",
            "mfa_enabled",
            "created_at",
            "profile",
            "roles",
            "permissions",
        ]
        read_only_fields = [
            "id",
            "email",
            "is_super_admin",
            "is_email_verified",
            "mfa_enabled",
            "created_at",
        ]

    def get_roles(self, obj):
        from apps.rbac.services import get_user_roles

        return [
            {
                "id": str(ur.role.id),
                "name": ur.role.name,
                "slug": ur.role.slug,
                "organization_id": str(ur.organization_id) if ur.organization_id else None,
                "workspace_id": str(ur.workspace_id) if ur.workspace_id else None,
            }
            for ur in get_user_roles(obj)
        ]

    def get_permissions(self, obj):
        from apps.rbac.services import get_user_permission_codes

        return sorted(get_user_permission_codes(obj))


class UserSessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserSession
        fields = [
            "id",
            "ip_address",
            "user_agent",
            "device_label",
            "is_active",
            "last_activity_at",
            "expires_at",
            "created_at",
        ]


class LoginHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = LoginHistory
        fields = [
            "id",
            "email_attempted",
            "ip_address",
            "user_agent",
            "succeeded",
            "failure_reason",
            "created_at",
        ]
