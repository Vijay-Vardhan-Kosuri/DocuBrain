"""Workspace, WorkspaceMembership, and WorkspaceInvitation models."""
import secrets

from django.conf import settings
from django.db import models

from common.models import UUIDModel


class Workspace(UUIDModel):
    """Logical workspace isolating documents, members, and AI conversations."""

    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.CASCADE, related_name="workspaces"
    )
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True, default="")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        on_delete=models.SET_NULL,
        related_name="created_workspaces",
    )
    duplicate_policy = models.CharField(
        max_length=32,
        choices=[("allow", "Allow"), ("warn", "Warn"), ("reject", "Reject"), ("version", "New Version")],
        default="version",
    )
    retention_days = models.PositiveIntegerField(default=365)
    is_archived = models.BooleanField(default=False)

    class Meta:
        db_table = "workspaces_workspace"
        unique_together = [("organization", "name")]
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.organization.name} / {self.name}"


class WorkspaceMembership(UUIDModel):
    """Associates a user with a workspace and a workspace-level role label."""

    workspace = models.ForeignKey(Workspace, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="workspace_memberships"
    )
    role_label = models.CharField(max_length=64, default="member")

    class Meta:
        db_table = "workspaces_membership"
        unique_together = [("workspace", "user")]


class WorkspaceInvitation(UUIDModel):
    """Invitation to join a workspace."""

    STATUS_CHOICES = [("pending", "Pending"), ("accepted", "Accepted"), ("revoked", "Revoked")]

    workspace = models.ForeignKey(Workspace, on_delete=models.CASCADE, related_name="invitations")
    email = models.EmailField()
    role_label = models.CharField(max_length=64, default="member")
    token = models.CharField(max_length=128, unique=True, default=secrets.token_urlsafe)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    invited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="workspace_invitations_sent"
    )

    class Meta:
        db_table = "workspaces_invitation"
        ordering = ["-created_at"]
