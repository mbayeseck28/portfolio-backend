from rest_framework import viewsets
from rest_framework.permissions import AllowAny

from apps.career.models import Education, Experience
from apps.career.serializers import (
    AdminEducationSerializer,
    AdminExperienceSerializer,
    EducationSerializer,
    ExperienceSerializer,
)
from apps.core.caching import public_read_cache
from apps.core.permissions import IsStaffUser


@public_read_cache
class ExperienceViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [AllowAny]
    serializer_class = ExperienceSerializer

    def get_queryset(self):
        return Experience.objects.filter(published=True).prefetch_related("technologies")


@public_read_cache
class EducationViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [AllowAny]
    serializer_class = EducationSerializer

    def get_queryset(self):
        return Education.objects.filter(published=True)


class AdminExperienceViewSet(viewsets.ModelViewSet):
    permission_classes = [IsStaffUser]
    serializer_class = AdminExperienceSerializer
    queryset = Experience.objects.prefetch_related("technologies")


class AdminEducationViewSet(viewsets.ModelViewSet):
    permission_classes = [IsStaffUser]
    serializer_class = AdminEducationSerializer
    queryset = Education.objects.all()
