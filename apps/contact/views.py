from rest_framework import filters, mixins, status, viewsets
from rest_framework.generics import CreateAPIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from apps.contact.models import ContactMessage
from apps.contact.serializers import ContactCreateSerializer, ContactMessageSerializer
from apps.contact.services import notify_contact
from apps.core.permissions import IsStaffUser
from apps.core.throttling import ContactRateThrottle


class ContactCreateView(CreateAPIView):
    """POST /api/contact/ — public, honeypot + throttling."""

    permission_classes = [AllowAny]
    serializer_class = ContactCreateSerializer
    throttle_classes = [ContactRateThrottle]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if serializer.validated_data.get("website"):
            # Bot : on fait semblant de réussir sans rien enregistrer.
            return Response(
                {"ok": True, "detail": "Merci, votre message a bien été reçu."},
                status=status.HTTP_201_CREATED,
            )
        message = ContactMessage.objects.create(
            name=serializer.validated_data["name"],
            email=serializer.validated_data["email"],
            subject=serializer.validated_data.get("subject", ""),
            message=serializer.validated_data["message"],
        )
        notify_contact(message)
        return Response(
            {"ok": True, "detail": "Merci, votre message a bien été reçu."},
            status=status.HTTP_201_CREATED,
        )


class AdminContactMessageViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    """CRUD staff des messages (lecture + marquer lu + suppression)."""

    permission_classes = [IsStaffUser]
    serializer_class = ContactMessageSerializer
    http_method_names = ["get", "patch", "delete", "head", "options"]
    filter_backends = [filters.SearchFilter]
    search_fields = ["name", "email", "subject", "message"]

    def get_queryset(self):
        qs = ContactMessage.objects.all().order_by("-created_at")
        read = self.request.query_params.get("read")
        if read in ("true", "1"):
            qs = qs.filter(read=True)
        elif read in ("false", "0"):
            qs = qs.filter(read=False)
        return qs
