"""RBAC API views for roles, permissions, role assignments, and assignment history."""
from rest_framework import generics, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.audit.services import log_audit_event
from apps.rbac.models import Permission, Role, RoleAssignmentHistory, RolePermission, UserRole
from apps.rbac.serializers import (
    PermissionSerializer,
    RoleAssignmentHistorySerializer,
    RoleSerializer,
    UserRoleSerializer,
)
from permissions.base import HasRBACPermission


class PermissionViewSet(viewsets.ModelViewSet):
    queryset = Permission.objects.all()
    serializer_class = PermissionSerializer
    permission_classes = [permissions.IsAuthenticated, HasRBACPermission]
    permission_map = {
        "list": "rbac.view",
        "retrieve": "rbac.view",
        "create": "rbac.manage",
        "update": "rbac.manage",
        "partial_update": "rbac.manage",
        "destroy": "rbac.manage",
    }
    search_fields = ["code", "name", "category"]


class RoleViewSet(viewsets.ModelViewSet):
    queryset = Role.objects.all()
    serializer_class = RoleSerializer
    permission_classes = [permissions.IsAuthenticated, HasRBACPermission]
    permission_map = {
        "list": "rbac.view",
        "retrieve": "rbac.view",
        "create": "rbac.manage",
        "update": "rbac.manage",
        "partial_update": "rbac.manage",
        "destroy": "rbac.manage",
        "set_permissions": "rbac.manage",
    }
    search_fields = ["name", "slug", "description"]

    def perform_create(self, serializer):
        role = serializer.save()
        log_audit_event(
            user=self.request.user,
            action="rbac.role_created",
            resource_type="Role",
            resource_id=str(role.id),
            metadata={"slug": role.slug},
        )

    def perform_update(self, serializer):
        role = serializer.save()
        log_audit_event(
            user=self.request.user,
            action="rbac.role_updated",
            resource_type="Role",
            resource_id=str(role.id),
            metadata={"slug": role.slug},
        )

    def destroy(self, request, *args, **kwargs):
        role = self.get_object()
        if role.is_system:
            return Response(
                {"detail": "System roles cannot be deleted."}, status=status.HTTP_400_BAD_REQUEST
            )
        log_audit_event(
            user=request.user,
            action="rbac.role_deleted",
            resource_type="Role",
            resource_id=str(role.id),
            metadata={"slug": role.slug},
        )
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=["post"])
    def set_permissions(self, request, pk=None):
        role = self.get_object()
        perm_codes = request.data.get("permission_codes", [])
        perms = Permission.objects.filter(code__in=perm_codes)
        RolePermission.objects.filter(role=role).delete()
        for perm in perms:
            RolePermission.objects.create(role=role, permission=perm)
        log_audit_event(
            user=request.user,
            action="rbac.permissions_updated",
            resource_type="Role",
            resource_id=str(role.id),
            metadata={"permission_codes": list(perms.values_list("code", flat=True))},
        )
        return Response(RoleSerializer(role).data)


class UserRoleViewSet(viewsets.ModelViewSet):
    queryset = UserRole.objects.all().select_related("user", "role")
    serializer_class = UserRoleSerializer
    permission_classes = [permissions.IsAuthenticated, HasRBACPermission]
    permission_map = {
        "list": "rbac.view",
        "retrieve": "rbac.view",
        "create": "rbac.manage",
        "destroy": "rbac.manage",
    }

    def perform_create(self, serializer):
        assignment = serializer.save(assigned_by=self.request.user)
        RoleAssignmentHistory.objects.create(
            user=assignment.user,
            role=assignment.role,
            role_name=assignment.role.name,
            action="assigned",
            organization_id=assignment.organization_id,
            workspace_id=assignment.workspace_id,
            performed_by=self.request.user,
            reason=self.request.data.get("reason", ""),
        )
        log_audit_event(
            user=self.request.user,
            action="rbac.role_assigned",
            resource_type="UserRole",
            resource_id=str(assignment.id),
            metadata={"target_user": str(assignment.user_id), "role": assignment.role.slug},
        )

    def perform_destroy(self, instance):
        RoleAssignmentHistory.objects.create(
            user=instance.user,
            role=instance.role,
            role_name=instance.role.name,
            action="revoked",
            organization_id=instance.organization_id,
            workspace_id=instance.workspace_id,
            performed_by=self.request.user,
        )
        log_audit_event(
            user=self.request.user,
            action="rbac.role_revoked",
            resource_type="UserRole",
            resource_id=str(instance.id),
            metadata={"target_user": str(instance.user_id), "role": instance.role.slug},
        )
        instance.delete()


class RoleAssignmentHistoryListView(generics.ListAPIView):
    queryset = RoleAssignmentHistory.objects.all().select_related("user", "performed_by")
    serializer_class = RoleAssignmentHistorySerializer
    permission_classes = [permissions.IsAuthenticated, HasRBACPermission]
    required_permission = "rbac.view"
