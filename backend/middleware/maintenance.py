"""Middleware to enforce system-wide maintenance mode while allowing Super Admins."""
from django.http import JsonResponse


class MaintenanceModeMiddleware:
    EXEMPT_PREFIXES = ("/api/v1/health/", "/api/v1/auth/", "/api/v1/admin-panel/", "/django-admin/")

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not any(request.path.startswith(p) for p in self.EXEMPT_PREFIXES):
            try:
                from apps.administration.models import SystemConfiguration

                config = SystemConfiguration.objects.filter(key="maintenance_mode").first()
                if config and str(config.value).lower() == "true":
                    user = getattr(request, "user", None)
                    is_super = bool(user and user.is_authenticated and getattr(user, "is_super_admin", False))
                    if not is_super:
                        return JsonResponse(
                            {
                                "error": {
                                    "code": "maintenance_mode",
                                    "message": "DocuBrain is currently undergoing scheduled maintenance.",
                                }
                            },
                            status=503,
                        )
            except Exception:
                # Database may not be migrated yet during startup/tests
                pass
        return self.get_response(request)
