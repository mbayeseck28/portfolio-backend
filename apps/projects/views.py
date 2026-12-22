from django.db.models import Q
from rest_framework import viewsets
from rest_framework.permissions import AllowAny

from apps.projects.models import Project
from apps.projects.serializers import ProjectDetailSerializer, ProjectListSerializer


class ProjectViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [AllowAny]
    lookup_field = "slug"

    def get_serializer_class(self):
        if self.action == "retrieve":
            return ProjectDetailSerializer
        return ProjectListSerializer

    def get_queryset(self):
        qs = Project.objects.filter(published=True).prefetch_related("tech_stack", "screenshots")
        params = self.request.query_params
        if category := params.get("category"):
            qs = qs.filter(category=category)
        if params.get("featured") in ("true", "1"):
            qs = qs.filter(featured=True)
        if q := params.get("q", "").strip():
            qs = qs.filter(
                Q(title__icontains=q)
                | Q(summary__icontains=q)
                | Q(organization__icontains=q)
                | Q(tech_stack__name__icontains=q)
            ).distinct()
        return qs.order_by("-featured", "order", "id")
