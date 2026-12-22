"""Base DRF permission classes backed by the DocuBrain RBAC service."""
from rest_framework.permissions import BasePermission


class HasRBACPermission(BasePermission):
    """
    Checks `view.required_permission` (or `view.permission_map[action]`)
    against the user's effective RBAC permissions.
    """

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False

        if getattr(user, "is_super_admin", False):
            return True

        perm_map = getattr(view, "permission_map", None)
        action = getattr(view, "action", None)
        required_perm = None
        if perm_map and action and action in perm_map:
            required_perm = perm_map[action]
        else:
            required_perm = getattr(view, "required_permission", None)

        if not required_perm:
            return True

        org_id = (
            request.headers.get("X-Organization-ID")
            or request.query_params.get("organization_id")
            or getattr(view, "get_organization_id", lambda r: None)(request)
        )
        workspace_id = (
            request.headers.get("X-Workspace-ID")
            or request.query_params.get("workspace_id")
        )

        from apps.rbac.services import user_has_permission

        return user_has_permission(
            user=user,
            permission_code=required_perm,
            organization_id=org_id,
            workspace_id=workspace_id,
        )


class IsSuperAdmin(BasePermission):
    """Restrict access strictly to Super Admin users."""

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and getattr(user, "is_super_admin", False))


class IsVerifiedUser(BasePermission):
    """Require that the authenticated user has verified their email address."""

    message = "Email verification is required to access this resource."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and getattr(user, "is_email_verified", False))
