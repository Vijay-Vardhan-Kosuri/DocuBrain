"""RBAC models: Permission, Role, RolePermission, UserRole, and RoleAssignmentHistory."""
from django.conf import settings
from django.db import models

from common.models import UUIDModel


class Permission(UUIDModel):
    """Granular capability permission across DocuBrain modules."""

    code = models.CharField(max_length=100, unique=True, db_index=True)
    name = models.CharField(max_length=150)
    category = models.CharField(max_length=80, db_index=True)
    description = models.TextField(blank=True, default="")

    class Meta:
        db_table = "rbac_permission"
        ordering = ["category", "code"]

    def __str__(self) -> str:
        return self.code


class Role(UUIDModel):
    """System or custom role supporting optional parent inheritance."""

    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=120, unique=True, db_index=True)
    description = models.TextField(blank=True, default="")
    is_system = models.BooleanField(default=False)
    hierarchy_level = models.PositiveIntegerField(default=10)
    parent_role = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.SET_NULL, related_name="child_roles"
    )
    organization = models.ForeignKey(
        "organizations.Organization",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="custom_roles",
    )

    class Meta:
        db_table = "rbac_role"
        ordering = ["-hierarchy_level", "name"]

    def __str__(self) -> str:
        return self.name


class RolePermission(UUIDModel):
    """Mapping between a Role and a Permission."""

    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name="role_permissions")
    permission = models.ForeignKey(Permission, on_delete=models.CASCADE, related_name="permission_roles")

    class Meta:
        db_table = "rbac_role_permission"
        unique_together = [("role", "permission")]


class UserRole(UUIDModel):
    """Assignment of a Role to a User, scoped globally, per-organization, or per-workspace."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="user_roles")
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name="user_assignments")
    organization = models.ForeignKey(
        "organizations.Organization",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="user_roles",
    )
    workspace = models.ForeignKey(
        "workspaces.Workspace",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="user_roles",
    )
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="assigned_roles",
    )

    class Meta:
        db_table = "rbac_user_role"
        unique_together = [("user", "role", "organization", "workspace")]


class RoleAssignmentHistory(UUIDModel):
    """Immutable history of role assignments and revocations."""

    ACTION_CHOICES = [("assigned", "Assigned"), ("revoked", "Revoked")]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="role_history"
    )
    role = models.ForeignKey(Role, on_delete=models.SET_NULL, null=True)
    role_name = models.CharField(max_length=120)
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    organization_id = models.UUIDField(null=True, blank=True)
    workspace_id = models.UUIDField(null=True, blank=True)
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="performed_role_changes",
    )
    reason = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        db_table = "rbac_role_assignment_history"
        ordering = ["-created_at"]
