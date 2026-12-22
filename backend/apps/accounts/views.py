"""Views for user profile, sessions, login history, and user directory."""
from django.utils import timezone
from rest_framework import generics, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import LoginHistory, User, UserProfile, UserSession
from apps.accounts.serializers import (
    LoginHistorySerializer,
    UserProfileSerializer,
    UserSerializer,
    UserSessionSerializer,
)
from apps.audit.services import log_audit_event
from permissions.base import HasRBACPermission


class MeView(APIView):
    """Retrieve or update the authenticated user's account and profile."""

    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get(self, request):
        UserProfile.objects.get_or_create(user=request.user)
        return Response(UserSerializer(request.user, context={"request": request}).data)

    def patch(self, request):
        user = request.user
        profile, _ = UserProfile.objects.get_or_create(user=user)
        if "full_name" in request.data:
            user.full_name = str(request.data["full_name"]).strip()
            user.save(update_fields=["full_name", "updated_at"])

        profile_serializer = UserProfileSerializer(
            profile, data=request.data, partial=True, context={"request": request}
        )
        profile_serializer.is_valid(raise_exception=True)
        profile_serializer.save()
        user.refresh_from_db()
        log_audit_event(user=user, action="user.profile_updated", resource_type="User", resource_id=str(user.id))
        return Response(UserSerializer(user, context={"request": request}).data)


class AvatarUploadView(APIView):
    """Dedicated endpoint for uploading a user profile image."""

    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        serializer = UserProfileSerializer(
            profile, data={"avatar": request.FILES.get("avatar")}, partial=True, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)


class ActiveSessionsView(generics.ListAPIView):
    """List active sessions for the current user."""

    permission_classes = [permissions.IsAuthenticated]
    serializer_class = UserSessionSerializer

    def get_queryset(self):
        return UserSession.objects.filter(user=self.request.user, is_active=True)


class RevokeSessionView(APIView):
    """Revoke a specific active session."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, session_id):
        session = UserSession.objects.filter(id=session_id, user=request.user, is_active=True).first()
        if not session:
            return Response({"detail": "Session not found."}, status=status.HTTP_404_NOT_FOUND)
        session.is_active = False
        session.revoked_at = timezone.now()
        session.save(update_fields=["is_active", "revoked_at"])
        log_audit_event(
            user=request.user,
            action="auth.session_revoked",
            resource_type="UserSession",
            resource_id=str(session.id),
        )
        return Response({"status": "revoked"})


class LoginHistoryListView(generics.ListAPIView):
    """List login history for the authenticated user."""

    permission_classes = [permissions.IsAuthenticated]
    serializer_class = LoginHistorySerializer

    def get_queryset(self):
        return LoginHistory.objects.filter(user=self.request.user)


class UserManagementViewSet(viewsets.ModelViewSet):
    """RBAC-protected user directory and management."""

    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated, HasRBACPermission]
    permission_map = {
        "list": "users.view",
        "retrieve": "users.view",
        "create": "users.manage",
        "update": "users.manage",
        "partial_update": "users.manage",
        "destroy": "users.manage",
        "deactivate": "users.manage",
        "activate": "users.manage",
    }
    search_fields = ["email", "full_name"]
    ordering_fields = ["created_at", "email", "full_name"]

    def get_queryset(self):
        user = self.request.user
        if user.is_super_admin:
            return User.objects.all().select_related("profile")
        org_ids = user.organization_memberships.values_list("organization_id", flat=True)
        return User.objects.filter(organization_memberships__organization_id__in=org_ids).distinct().select_related("profile")

    @action(detail=True, methods=["post"])
    def deactivate(self, request, pk=None):
        target = self.get_object()
        if target.id == request.user.id:
            return Response({"detail": "You cannot deactivate your own account here."}, status=status.HTTP_400_BAD_REQUEST)
        target.is_active = False
        target.deactivated_at = timezone.now()
        target.save(update_fields=["is_active", "deactivated_at"])
        log_audit_event(user=request.user, action="user.deactivated", resource_type="User", resource_id=str(target.id))
        return Response({"status": "deactivated"})

    @action(detail=True, methods=["post"])
    def activate(self, request, pk=None):
        target = self.get_object()
        target.is_active = True
        target.deactivated_at = None
        target.save(update_fields=["is_active", "deactivated_at"])
        log_audit_event(user=request.user, action="user.activated", resource_type="User", resource_id=str(target.id))
        return Response({"status": "activated"})
