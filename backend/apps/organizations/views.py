"""Views for managing organizations and their members."""
from django.db import transaction
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.accounts.models import User
from apps.audit.services import log_audit_event
from apps.organizations.models import Organization, OrganizationMembership
from apps.organizations.serializers import OrganizationMembershipSerializer, OrganizationSerializer
from permissions.base import HasRBACPermission


class OrganizationViewSet(viewsets.ModelViewSet):
    serializer_class = OrganizationSerializer
    permission_classes = [permissions.IsAuthenticated, HasRBACPermission]
    permission_map = {
        "list": "organizations.view",
        "retrieve": "organizations.view",
        "create": "organizations.manage",
        "update": "organizations.manage",
        "partial_update": "organizations.manage",
        "destroy": "organizations.manage",
        "members": "organizations.view",
        "add_member": "organizations.manage",
        "remove_member": "organizations.manage",
    }

    def get_queryset(self):
        user = self.request.user
        if user.is_super_admin:
            return Organization.objects.all()
        return Organization.objects.filter(memberships__user=user).distinct()

    @transaction.atomic
    def perform_create(self, serializer):
        org = serializer.save(owner=self.request.user)
        OrganizationMembership.objects.get_or_create(
            organization=org, user=self.request.user, defaults={"is_admin": True}
        )
        log_audit_event(
            user=self.request.user,
            organization=org,
            action="organization.created",
            resource_type="Organization",
            resource_id=str(org.id),
        )

    @action(detail=True, methods=["get"])
    def members(self, request, pk=None):
        org = self.get_object()
        qs = OrganizationMembership.objects.filter(organization=org).select_related("user")
        return Response(OrganizationMembershipSerializer(qs, many=True).data)

    @action(detail=True, methods=["post"])
    def add_member(self, request, pk=None):
        org = self.get_object()
        email = (request.data.get("email") or "").strip().lower()
        user = User.objects.filter(email__iexact=email).first()
        if not user:
            return Response({"detail": "User with this email was not found."}, status=status.HTTP_404_NOT_FOUND)
        is_admin = bool(request.data.get("is_admin", False))
        membership, created = OrganizationMembership.objects.get_or_create(
            organization=org,
            user=user,
            defaults={"is_admin": is_admin, "invited_by": request.user},
        )
        if not created:
            membership.is_admin = is_admin
            membership.save(update_fields=["is_admin"])
        log_audit_event(
            user=request.user,
            organization=org,
            action="organization.member_added",
            resource_type="OrganizationMembership",
            resource_id=str(membership.id),
            metadata={"member_email": user.email},
        )
        return Response(OrganizationMembershipSerializer(membership).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def remove_member(self, request, pk=None):
        org = self.get_object()
        user_id = request.data.get("user_id")
        if str(org.owner_id) == str(user_id):
            return Response({"detail": "Cannot remove organization owner."}, status=status.HTTP_400_BAD_REQUEST)
        deleted, _ = OrganizationMembership.objects.filter(organization=org, user_id=user_id).delete()
        if not deleted:
            return Response({"detail": "Membership not found."}, status=status.HTTP_404_NOT_FOUND)
        log_audit_event(
            user=request.user,
            organization=org,
            action="organization.member_removed",
            resource_type="Organization",
            resource_id=str(org.id),
            metadata={"removed_user_id": str(user_id)},
        )
        return Response({"status": "removed"})
