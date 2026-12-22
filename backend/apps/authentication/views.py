"""Authentication views: register, verify, login, logout, refresh, password reset, MFA."""

import pyotp
from django.conf import settings
from django.contrib.auth import authenticate
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import LoginHistory, User, UserProfile, UserSession
from apps.accounts.serializers import UserSerializer
from apps.audit.services import log_audit_event
from apps.authentication.models import EmailVerificationToken, PasswordResetToken
from apps.authentication.serializers import (
    ChangePasswordSerializer,
    ForgotPasswordSerializer,
    LoginSerializer,
    MFACodeSerializer,
    RegisterSerializer,
    ResetPasswordSerializer,
    VerifyEmailSerializer,
)
from apps.notifications.services import create_notification
from common.utils import get_client_ip, get_user_agent


class RegisterView(APIView):
    """Register a new user account and optionally bootstrap an organization."""

    permission_classes = [permissions.AllowAny]

    @transaction.atomic
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        user = User.objects.create_user(
            email=data["email"],
            full_name=data["full_name"],
            password=data["password"],
            is_email_verified=False,
        )
        UserProfile.objects.create(user=user)

        # Assign Standard User role by default, or Organization Admin if creating an org
        from apps.organizations.models import Organization, OrganizationMembership
        from apps.rbac.models import Role, UserRole
        from apps.rbac.services import ensure_default_roles_seeded
        from apps.workspaces.models import Workspace, WorkspaceMembership

        ensure_default_roles_seeded()

        org_name = (data.get("organization_name") or "").strip()
        if org_name:
            org = Organization.objects.create(name=org_name, owner=user)
            OrganizationMembership.objects.create(organization=org, user=user, is_admin=True)
            ws = Workspace.objects.create(
                organization=org, name="Default Workspace", description="Primary workspace", created_by=user
            )
            WorkspaceMembership.objects.create(workspace=ws, user=user, role_label="admin")
            admin_role = Role.objects.filter(slug="organization_admin").first()
            if admin_role:
                UserRole.objects.create(user=user, role=admin_role, organization=org, assigned_by=user)
        else:
            std_role = Role.objects.filter(slug="standard_user").first()
            if std_role:
                UserRole.objects.create(user=user, role=std_role, assigned_by=user)

        token_obj = EmailVerificationToken.objects.create(user=user)
        verify_url = f"{settings.FRONTEND_URL}/verify-email?token={token_obj.token}"
        send_mail(
            subject="Verify your DocuBrain account",
            message=f"Welcome to DocuBrain! Verify your email using this link: {verify_url}",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=True,
        )
        log_audit_event(user=user, action="auth.registered", resource_type="User", resource_id=str(user.id))

        payload = {
            "user": UserSerializer(user, context={"request": request}).data,
            "message": "Registration successful. Please verify your email address.",
        }
        if settings.DEBUG:
            payload["verification_token"] = token_obj.token
        return Response(payload, status=status.HTTP_201_CREATED)


class VerifyEmailView(APIView):
    """Verify user email address using a verification token."""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = VerifyEmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        token_obj = EmailVerificationToken.objects.filter(token=serializer.validated_data["token"]).first()
        if not token_obj or not token_obj.is_valid:
            return Response({"detail": "Invalid or expired verification token."}, status=status.HTTP_400_BAD_REQUEST)

        token_obj.used_at = timezone.now()
        token_obj.save(update_fields=["used_at"])
        user = token_obj.user
        user.is_email_verified = True
        user.save(update_fields=["is_email_verified", "updated_at"])

        log_audit_event(user=user, action="auth.email_verified", resource_type="User", resource_id=str(user.id))
        return Response({"status": "verified", "email": user.email})


class ResendVerificationView(APIView):
    """Resend email verification token."""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        email = (request.data.get("email") or "").strip().lower()
        user = User.objects.filter(email__iexact=email).first()
        if user and not user.is_email_verified:
            token_obj = EmailVerificationToken.objects.create(user=user)
            verify_url = f"{settings.FRONTEND_URL}/verify-email?token={token_obj.token}"
            send_mail(
                subject="Verify your DocuBrain account",
                message=f"Verify your email: {verify_url}",
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=True,
            )
            if settings.DEBUG:
                return Response({"status": "sent", "verification_token": token_obj.token})
        return Response({"status": "sent"})


class LoginView(APIView):
    """Authenticate user with email/password (+ optional MFA) and issue JWT tokens."""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].strip().lower()
        password = serializer.validated_data["password"]
        mfa_code = (serializer.validated_data.get("mfa_code") or "").strip()
        ip = get_client_ip(request)
        ua = get_user_agent(request)

        user = authenticate(request, username=email, password=password)
        if not user:
            LoginHistory.objects.create(
                email_attempted=email,
                ip_address=ip,
                user_agent=ua,
                succeeded=False,
                failure_reason="Invalid credentials",
            )
            log_audit_event(
                user=None,
                action="auth.login_failed",
                resource_type="User",
                metadata={"email": email, "ip": ip},
            )
            return Response({"detail": "Invalid email or password."}, status=status.HTTP_401_UNAUTHORIZED)

        if not user.is_active:
            LoginHistory.objects.create(
                user=user,
                email_attempted=email,
                ip_address=ip,
                user_agent=ua,
                succeeded=False,
                failure_reason="Account deactivated",
            )
            return Response({"detail": "Account is deactivated."}, status=status.HTTP_403_FORBIDDEN)

        if not user.is_email_verified:
            LoginHistory.objects.create(
                user=user,
                email_attempted=email,
                ip_address=ip,
                user_agent=ua,
                succeeded=False,
                failure_reason="Email unverified",
            )
            return Response(
                {"detail": "Email address is not verified. Please verify your email before logging in."},
                status=status.HTTP_403_FORBIDDEN,
            )

        if user.mfa_enabled:
            if not mfa_code:
                return Response(
                    {"detail": "MFA code required.", "mfa_required": True},
                    status=status.HTTP_401_UNAUTHORIZED,
                )
            totp = pyotp.TOTP(user.mfa_secret)
            if not totp.verify(mfa_code, valid_window=1):
                LoginHistory.objects.create(
                    user=user,
                    email_attempted=email,
                    ip_address=ip,
                    user_agent=ua,
                    succeeded=False,
                    failure_reason="Invalid MFA code",
                )
                return Response({"detail": "Invalid MFA verification code."}, status=status.HTTP_401_UNAUTHORIZED)

        refresh = RefreshToken.for_user(user)
        jti = str(refresh.get("jti", ""))
        UserSession.objects.create(
            user=user,
            token_jti=jti,
            ip_address=ip,
            user_agent=ua,
            expires_at=timezone.now() + settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"],
        )
        LoginHistory.objects.create(
            user=user,
            email_attempted=email,
            ip_address=ip,
            user_agent=ua,
            succeeded=True,
        )
        log_audit_event(user=user, action="auth.login_success", resource_type="User", resource_id=str(user.id))

        return Response(
            {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "user": UserSerializer(user, context={"request": request}).data,
            }
        )


class LogoutView(APIView):
    """Blacklist refresh token and revoke active session."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get("refresh")
        if refresh_token:
            try:
                token = RefreshToken(refresh_token)
                jti = str(token.get("jti", ""))
                token.blacklist()
                UserSession.objects.filter(user=request.user, token_jti=jti).update(
                    is_active=False, revoked_at=timezone.now()
                )
            except TokenError:
                pass
        log_audit_event(user=request.user, action="auth.logout", resource_type="User", resource_id=str(request.user.id))
        return Response({"status": "logged_out"})


class ForgotPasswordView(APIView):
    """Request a password reset token."""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = ForgotPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].strip().lower()
        user = User.objects.filter(email__iexact=email, is_active=True).first()
        payload = {"status": "if_account_exists_email_sent"}
        if user:
            token_obj = PasswordResetToken.objects.create(user=user)
            reset_url = f"{settings.FRONTEND_URL}/reset-password?token={token_obj.token}"
            send_mail(
                subject="Reset your DocuBrain password",
                message=f"Reset your password using this link: {reset_url}",
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=True,
            )
            log_audit_event(
                user=user, action="auth.password_reset_requested", resource_type="User", resource_id=str(user.id)
            )
            if settings.DEBUG:
                payload["reset_token"] = token_obj.token
        return Response(payload)


class ResetPasswordView(APIView):
    """Reset password using a valid reset token."""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        token_obj = PasswordResetToken.objects.filter(token=serializer.validated_data["token"]).first()
        if not token_obj or not token_obj.is_valid:
            return Response({"detail": "Invalid or expired reset token."}, status=status.HTTP_400_BAD_REQUEST)

        user = token_obj.user
        user.set_password(serializer.validated_data["new_password"])
        user.save(update_fields=["password", "updated_at"])
        token_obj.used_at = timezone.now()
        token_obj.save(update_fields=["used_at"])
        UserSession.objects.filter(user=user, is_active=True).update(is_active=False, revoked_at=timezone.now())

        create_notification(
            user=user,
            title="Password Reset Completed",
            message="Your DocuBrain password was recently reset. If this was not you, contact support immediately.",
            category="security",
        )
        log_audit_event(user=user, action="auth.password_reset", resource_type="User", resource_id=str(user.id))
        return Response({"status": "password_reset"})


class ChangePasswordView(APIView):
    """Change password for authenticated user."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = request.user
        if not user.check_password(serializer.validated_data["current_password"]):
            return Response({"detail": "Current password is incorrect."}, status=status.HTTP_400_BAD_REQUEST)

        user.set_password(serializer.validated_data["new_password"])
        user.save(update_fields=["password", "updated_at"])
        create_notification(
            user=user,
            title="Password Changed",
            message="Your account password was updated successfully.",
            category="security",
        )
        log_audit_event(user=user, action="auth.password_changed", resource_type="User", resource_id=str(user.id))
        return Response({"status": "password_changed"})


class MFASetupView(APIView):
    """Generate a TOTP secret and provisioning URI for MFA setup."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        user = request.user
        secret = pyotp.random_base32()
        user.mfa_secret = secret
        user.save(update_fields=["mfa_secret"])
        uri = pyotp.TOTP(secret).provisioning_uri(name=user.email, issuer_name="DocuBrain")
        return Response({"secret": secret, "provisioning_uri": uri})


class MFAVerifyEnableView(APIView):
    """Verify TOTP code and enable MFA."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = MFACodeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = request.user
        if not user.mfa_secret:
            return Response({"detail": "MFA setup has not been initiated."}, status=status.HTTP_400_BAD_REQUEST)
        totp = pyotp.TOTP(user.mfa_secret)
        if not totp.verify(serializer.validated_data["code"], valid_window=1):
            return Response({"detail": "Invalid MFA code."}, status=status.HTTP_400_BAD_REQUEST)
        user.mfa_enabled = True
        user.save(update_fields=["mfa_enabled"])
        log_audit_event(user=user, action="auth.mfa_enabled", resource_type="User", resource_id=str(user.id))
        return Response({"status": "mfa_enabled"})


class MFADisableView(APIView):
    """Disable MFA after verifying current TOTP code."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = MFACodeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = request.user
        if user.mfa_enabled and user.mfa_secret:
            totp = pyotp.TOTP(user.mfa_secret)
            if not totp.verify(serializer.validated_data["code"], valid_window=1):
                return Response({"detail": "Invalid MFA code."}, status=status.HTTP_400_BAD_REQUEST)
        user.mfa_enabled = False
        user.mfa_secret = ""
        user.save(update_fields=["mfa_enabled", "mfa_secret"])
        log_audit_event(user=user, action="auth.mfa_disabled", resource_type="User", resource_id=str(user.id))
        return Response({"status": "mfa_disabled"})


class DeactivateOwnAccountView(APIView):
    """Allow an authenticated user to deactivate their own account."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        user = request.user
        user.is_active = False
        user.deactivated_at = timezone.now()
        user.save(update_fields=["is_active", "deactivated_at"])
        UserSession.objects.filter(user=user, is_active=True).update(is_active=False, revoked_at=timezone.now())
        log_audit_event(user=user, action="auth.account_deactivated", resource_type="User", resource_id=str(user.id))
        return Response({"status": "deactivated"})


class DeleteOwnAccountView(APIView):
    """Allow an authenticated user to permanently delete their own account."""

    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request):
        user = request.user
        uid = str(user.id)
        log_audit_event(user=user, action="auth.account_deleted", resource_type="User", resource_id=uid)
        user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
