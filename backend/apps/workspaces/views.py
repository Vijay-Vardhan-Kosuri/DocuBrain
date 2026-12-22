"""Views for workspace CRUD, member management, invitations, activity, and stats."""
from django.db import transaction
from django.db.models import Count, Sum
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.accounts.models import User
from apps.audit.models import AuditLog
from apps.audit.services import log_audit_event
from apps.notifications.services import create_notification
from apps.organizations.models import OrganizationMembership
from apps.workspaces.models import Workspace, WorkspaceInvitation, WorkspaceMembership
from apps.workspaces.serializers import (
    WorkspaceInvitationSerializer,
    WorkspaceMembershipSerializer,
    WorkspaceSerializer,
)
from permissions.base import HasRBACPermission


class WorkspaceViewSet(viewsets.ModelViewSet):
    serializer_class = WorkspaceSerializer
    permission_classes = [permissions.IsAuthenticated, HasRBACPermission]
    permission_map = {
        "list": "workspaces.view",
        "retrieve": "workspaces.view",
        "create": "workspaces.manage",
        "update": "workspaces.manage",
        "partial_update": "workspaces.manage",
        "destroy": "workspaces.manage",
        "members": "workspaces.view",
        "add_member": "workspaces.manage",
        "remove_member": "workspaces.manage",
        "invite": "workspaces.manage",
        "accept_invitation": "workspaces.view",
        "activity": "workspaces.view",
        "stats": "workspaces.view",
    }
    search_fields = ["name", "description"]

    def get_queryset(self):
        user = self.request.user
        qs = Workspace.objects.select_related("organization")
        if user.is_super_admin:
            return qs
        return qs.filter(memberships__user=user).distinct()

    @transaction.atomic
    def perform_create(self, serializer):
        workspace = serializer.save(created_by=self.request.user)
        OrganizationMembership.objects.get_or_create(
            organization=workspace.organization, user=self.request.user
        )
        WorkspaceMembership.objects.get_or_create(
            workspace=workspace, user=self.request.user, defaults={"role_label": "manager"}
        )
        log_audit_event(
            user=self.request.user,
            organization=workspace.organization,
            action="workspace.created",
            resource_type="Workspace",
            resource_id=str(workspace.id),
        )

    @action(detail=True, methods=["get"])
    def members(self, request, pk=None):
        ws = self.get_object()
        qs = WorkspaceMembership.objects.filter(workspace=ws).select_related("user")
        return Response(WorkspaceMembershipSerializer(qs, many=True).data)

    @action(detail=True, methods=["post"])
    def add_member(self, request, pk=None):
        ws = self.get_object()
        email = (request.data.get("email") or "").strip().lower()
        role_label = request.data.get("role_label", "member")
        user = User.objects.filter(email__iexact=email).first()
        if not user:
            return Response({"detail": "User not found."}, status=status.HTTP_404_NOT_FOUND)
        OrganizationMembership.objects.get_or_create(organization=ws.organization, user=user)
        membership, _ = WorkspaceMembership.objects.update_or_create(
            workspace=ws, user=user, defaults={"role_label": role_label}
        )
        create_notification(
            user=user,
            title="Added to Workspace",
            message=f"You have been added to workspace '{ws.name}'.",
            category="workspace",
            link=f"/workspaces/{ws.id}",
        )
        log_audit_event(
            user=request.user,
            organization=ws.organization,
            action="workspace.member_added",
            resource_type="Workspace",
            resource_id=str(ws.id),
            metadata={"member_email": user.email, "role_label": role_label},
        )
        return Response(WorkspaceMembershipSerializer(membership).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def remove_member(self, request, pk=None):
        ws = self.get_object()
        user_id = request.data.get("user_id")
        deleted, _ = WorkspaceMembership.objects.filter(workspace=ws, user_id=user_id).delete()
        if not deleted:
            return Response({"detail": "Member not found."}, status=status.HTTP_404_NOT_FOUND)
        log_audit_event(
            user=request.user,
            organization=ws.organization,
            action="workspace.member_removed",
            resource_type="Workspace",
            resource_id=str(ws.id),
            metadata={"removed_user_id": str(user_id)},
        )
        return Response({"status": "removed"})

    @action(detail=True, methods=["post"])
    def invite(self, request, pk=None):
        ws = self.get_object()
        email = (request.data.get("email") or "").strip().lower()
        role_label = request.data.get("role_label", "member")
        if not email:
            return Response({"detail": "Email is required."}, status=status.HTTP_400_BAD_REQUEST)
        inv = WorkspaceInvitation.objects.create(
            workspace=ws, email=email, role_label=role_label, invited_by=request.user
        )
        invited_user = User.objects.filter(email__iexact=email).first()
        if invited_user:
            create_notification(
                user=invited_user,
                title="Workspace Invitation",
                message=f"You were invited to join '{ws.name}'.",
                category="workspace",
            )
        return Response(WorkspaceInvitationSerializer(inv).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["post"])
    def accept_invitation(self, request):
        token = request.data.get("token", "")
        inv = WorkspaceInvitation.objects.filter(token=token, status="pending").first()
        if not inv:
            return Response({"detail": "Invalid or expired invitation."}, status=status.HTTP_400_BAD_REQUEST)
        OrganizationMembership.objects.get_or_create(
            organization=inv.workspace.organization, user=request.user
        )
        WorkspaceMembership.objects.get_or_create(
            workspace=inv.workspace, user=request.user, defaults={"role_label": inv.role_label}
        )
        inv.status = "accepted"
        inv.save(update_fields=["status"])
        return Response(WorkspaceSerializer(inv.workspace).data)

    @action(detail=True, methods=["get"])
    def activity(self, request, pk=None):
        ws = self.get_object()
        logs = AuditLog.objects.filter(organization=ws.organization).order_by("-created_at")[:50]
        return Response(
            [
                {
                    "id": str(log.id),
                    "action": log.action,
                    "actor_email": log.actor_email,
                    "resource_type": log.resource_type,
                    "resource_id": log.resource_id,
                    "created_at": log.created_at,
                }
                for log in logs
            ]
        )

    @action(detail=True, methods=["get"])
    def stats(self, request, pk=None):
        ws = self.get_object()
        docs = ws.documents.filter(is_deleted=False)
        agg = docs.aggregate(total_size=Sum("file_size"), total_docs=Count("id"))
        by_status = dict(docs.values_list("status").annotate(c=Count("id")))
        return Response(
            {
                "workspace_id": str(ws.id),
                "total_documents": agg["total_docs"] or 0,
                "total_storage_bytes": agg["total_size"] or 0,
                "status_breakdown": by_status,
                "member_count": ws.memberships.count(),
            }
        )
