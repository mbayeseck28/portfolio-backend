from rest_framework import viewsets
from rest_framework.permissions import AllowAny

from apps.career.models import Education, Experience
from apps.career.serializers import EducationSerializer, ExperienceSerializer


class ExperienceViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [AllowAny]
    serializer_class = ExperienceSerializer

    def get_queryset(self):
        return Experience.objects.filter(published=True).prefetch_related("technologies")


class EducationViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [AllowAny]
    serializer_class = EducationSerializer

    def get_queryset(self):
        return Education.objects.filter(published=True)
