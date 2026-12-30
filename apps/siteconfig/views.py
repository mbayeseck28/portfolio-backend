from django.http import FileResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import viewsets
from rest_framework.exceptions import NotFound
from rest_framework.generics import RetrieveAPIView, RetrieveUpdateAPIView
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from apps.core.caching import public_read_cache
from apps.core.permissions import IsStaffUser
from apps.notifications.services import notify_resume
from apps.siteconfig.models import Principle, Service, SiteSettings, Testimonial
from apps.siteconfig.serializers import (
    AdminPrincipleSerializer,
    AdminServiceSerializer,
    AdminSiteSettingsSerializer,
    AdminTestimonialSerializer,
    PrincipleSerializer,
    ServiceSerializer,
    SiteSettingsSerializer,
    TestimonialSerializer,
)


@public_read_cache
class SiteSettingsView(RetrieveAPIView):
    """GET /api/settings/ — singleton, pas de pagination."""

    permission_classes = [AllowAny]
    serializer_class = SiteSettingsSerializer
    pagination_class = None

    def get_object(self):
        obj = SiteSettings.load()
        if obj is None:
            raise NotFound("Paramètres du site non initialisés.")
        return obj


@public_read_cache
class ServiceViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [AllowAny]
    serializer_class = ServiceSerializer

    def get_queryset(self):
        return Service.objects.filter(published=True)


@public_read_cache
class PrincipleViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [AllowAny]
    serializer_class = PrincipleSerializer

    def get_queryset(self):
        return Principle.objects.filter(published=True)


@public_read_cache
class TestimonialViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [AllowAny]
    serializer_class = TestimonialSerializer

    def get_queryset(self):
        return Testimonial.objects.filter(published=True)


class ResumeDownloadView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(responses={(200, "application/pdf"): OpenApiTypes.BINARY})
    def get(self, request):
        site = SiteSettings.load()
        if site is None or not site.resume:
            raise NotFound("CV indisponible.")
        try:
            file = site.resume.open("rb")
        except FileNotFoundError:
            raise NotFound("CV indisponible.") from None
        response = FileResponse(
            file,
            as_attachment=True,
            filename=site.resume_file_name or site.resume.name.rsplit("/", 1)[-1],
            content_type="application/pdf",
        )
        response["Cache-Control"] = "no-store"
        if request.method == "GET":
            notify_resume(request._request)
        return response


class AdminSiteSettingsView(RetrieveUpdateAPIView):
    """GET/PATCH /api/admin/settings/ — singleton, multipart portrait/CV."""

    permission_classes = [IsStaffUser]
    serializer_class = AdminSiteSettingsSerializer

    def get_object(self):
        obj = SiteSettings.load()
        if obj is None:
            raise NotFound("Paramètres du site non initialisés.")
        return obj


class AdminServiceViewSet(viewsets.ModelViewSet):
    permission_classes = [IsStaffUser]
    serializer_class = AdminServiceSerializer
    queryset = Service.objects.all()


class AdminPrincipleViewSet(viewsets.ModelViewSet):
    permission_classes = [IsStaffUser]
    serializer_class = AdminPrincipleSerializer
    queryset = Principle.objects.all()


class AdminTestimonialViewSet(viewsets.ModelViewSet):
    permission_classes = [IsStaffUser]
    serializer_class = AdminTestimonialSerializer
    queryset = Testimonial.objects.all()
