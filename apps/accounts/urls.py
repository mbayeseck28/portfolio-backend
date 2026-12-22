from django.urls import path

from apps.accounts.views import (
    LoginView,
    LogoutView,
    MeView,
    OtpConfirmView,
    OtpSetupView,
)

urlpatterns = [
    path("auth/login/", LoginView.as_view(), name="auth-login"),
    path("auth/logout/", LogoutView.as_view(), name="auth-logout"),
    path("auth/me/", MeView.as_view(), name="auth-me"),
    path("auth/otp/setup/", OtpSetupView.as_view(), name="auth-otp-setup"),
    path("auth/otp/confirm/", OtpConfirmView.as_view(), name="auth-otp-confirm"),
]
