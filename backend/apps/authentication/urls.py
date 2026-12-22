"""URL routing for authentication endpoints."""
from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from apps.authentication.views import (
    ChangePasswordView,
    DeactivateOwnAccountView,
    DeleteOwnAccountView,
    ForgotPasswordView,
    LoginView,
    LogoutView,
    MFADisableView,
    MFASetupView,
    MFAVerifyEnableView,
    RegisterView,
    ResendVerificationView,
    ResetPasswordView,
    VerifyEmailView,
)

urlpatterns = [
    path("register/", RegisterView.as_view(), name="auth-register"),
    path("verify-email/", VerifyEmailView.as_view(), name="auth-verify-email"),
    path("resend-verification/", ResendVerificationView.as_view(), name="auth-resend-verification"),
    path("login/", LoginView.as_view(), name="auth-login"),
    path("logout/", LogoutView.as_view(), name="auth-logout"),
    path("token/refresh/", TokenRefreshView.as_view(), name="auth-token-refresh"),
    path("forgot-password/", ForgotPasswordView.as_view(), name="auth-forgot-password"),
    path("reset-password/", ResetPasswordView.as_view(), name="auth-reset-password"),
    path("change-password/", ChangePasswordView.as_view(), name="auth-change-password"),
    path("mfa/setup/", MFASetupView.as_view(), name="auth-mfa-setup"),
    path("mfa/enable/", MFAVerifyEnableView.as_view(), name="auth-mfa-enable"),
    path("mfa/disable/", MFADisableView.as_view(), name="auth-mfa-disable"),
    path("account/deactivate/", DeactivateOwnAccountView.as_view(), name="auth-deactivate"),
    path("account/delete/", DeleteOwnAccountView.as_view(), name="auth-delete"),
]
