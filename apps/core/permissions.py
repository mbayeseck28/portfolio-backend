from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsStaffUser(BasePermission):
    """Écriture réservée aux membres du staff (équivalent IsAdminUser explicite)."""

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_staff)


class ReadOnlyOrStaff(BasePermission):
    """Lecture publique, écriture staff — pour les viewsets mixtes."""

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_staff)
