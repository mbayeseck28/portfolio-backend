from rest_framework.permissions import SAFE_METHODS, BasePermission

# Posée en session quand un TOTP/code de secours a été vérifié
# (login avec code ou confirmation d'enrôlement).
OTP_SESSION_KEY = "otp_verified"


class IsStaffUser(BasePermission):
    """Écriture réservée au staff avec session vérifiée par TOTP."""

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_staff and request.session.get(OTP_SESSION_KEY))


class IsStaffAccount(BasePermission):
    """Staff connecté sans exigence OTP — réservé à l'enrôlement TOTP."""

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_staff)


class ReadOnlyOrStaff(BasePermission):
    """Lecture publique, écriture staff — pour les viewsets mixtes."""

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_staff)
