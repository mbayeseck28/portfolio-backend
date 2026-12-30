from django.contrib.auth import authenticate, login, logout
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.serializers import (
    LoginSerializer,
    OtpConfirmSerializer,
    UserSerializer,
)
from apps.accounts.services import (
    generate_backup_codes,
    get_or_create_unconfirmed_device,
    provisioning_uri,
    qr_data_uri,
    user_totp_device,
    verify_otp,
)
from apps.core.permissions import OTP_SESSION_KEY, IsStaffAccount
from apps.core.throttling import LoginRateThrottle
from apps.notifications.services import record_login_failure

UserResponseSerializer = inline_serializer(name="UserResponse", fields={"user": UserSerializer()})


class LoginView(APIView):
    """POST /api/auth/login/ — session Django + cookie CSRF + TOTP."""

    permission_classes = [AllowAny]
    throttle_classes = [LoginRateThrottle]

    @extend_schema(
        request=LoginSerializer,
        responses={200: UserResponseSerializer},
    )
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        # request._request : HttpRequest Django — django-axes y pose ses flags
        # (request.axes_locked_out) que le DRF Request masquerait sinon.
        user = authenticate(
            request._request,
            username=serializer.validated_data["username"],
            password=serializer.validated_data["password"],
        )
        if user is None or not user.is_staff:
            if user is not None:
                record_login_failure(request._request, user.get_username())
            return Response(
                {"detail": "Identifiants invalides."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if user_totp_device(user):
            code = serializer.validated_data.get("otp", "")
            if not code:
                return Response({"otpRequired": True})
            if not verify_otp(user, code):
                record_login_failure(request._request, user.get_username())
                return Response(
                    {"detail": "Code invalide."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            login(request, user)
            request.session[OTP_SESSION_KEY] = True
        else:
            # Staff sans appareil : session "enrôlement requis" — n'ouvre que
            # les endpoints setup/confirm (IsStaffAccount), pas l'API admin.
            login(request, user)
            return Response({"user": UserSerializer(user).data, "otpEnrollmentRequired": True})
        return Response({"user": UserSerializer(user).data})


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=None, responses={204: None})
    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


@method_decorator(ensure_csrf_cookie, name="get")
class MeView(APIView):
    """GET /api/auth/me/ — utilisateur courant + dépose le cookie CSRF."""

    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: UserResponseSerializer})
    def get(self, request):
        return Response({"user": UserSerializer(request.user).data})


class OtpSetupView(APIView):
    """POST /api/auth/otp/setup/ — démarre l'enrôlement TOTP (QR + URI)."""

    permission_classes = [IsStaffAccount]

    @extend_schema(
        request=None,
        responses={
            200: inline_serializer(
                name="OtpSetupResponse",
                fields={
                    "otpauthUri": serializers.CharField(),
                    "qr": serializers.CharField(),
                },
            )
        },
    )
    def post(self, request):
        device = get_or_create_unconfirmed_device(request.user)
        uri = provisioning_uri(device, request.user.username)
        return Response({"otpauthUri": uri, "qr": qr_data_uri(uri)})


class OtpConfirmView(APIView):
    """POST /api/auth/otp/confirm/ — confirme le device + codes de secours."""

    permission_classes = [IsStaffAccount]

    @extend_schema(
        request=OtpConfirmSerializer,
        responses={
            200: inline_serializer(
                name="OtpConfirmResponse",
                fields={"backupCodes": serializers.ListField(child=serializers.CharField())},
            )
        },
    )
    def post(self, request):
        serializer = OtpConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        device = request.user.totpdevice_set.filter(confirmed=False).first()
        if device is None:
            return Response(
                {"detail": "Aucun appareil à confirmer."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not device.verify_token(serializer.validated_data["otp"]):
            return Response(
                {"detail": "Code invalide."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        device.confirmed = True
        device.save(update_fields=["confirmed"])
        # Le code vient d'être prouvé : la session devient vérifiée.
        request.session[OTP_SESSION_KEY] = True
        return Response({"backupCodes": generate_backup_codes(request.user)})
