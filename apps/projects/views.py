from django.db.models import Q
from rest_framework import filters, mixins, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from apps.core.caching import public_read_cache
from apps.core.permissions import IsStaffUser
from apps.core.throttling import ViewCountRateThrottle
from apps.core.viewcount import register_view
from apps.projects.models import Project, ProjectImage
from apps.projects.serializers import (
    AdminProjectImageSerializer,
    AdminProjectSerializer,
    ProjectDetailSerializer,
    ProjectListSerializer,
)


@public_read_cache
class ProjectViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [AllowAny]
    lookup_field = "slug"

    @action(
        detail=True,
        methods=["post"],
        url_path="view",
        throttle_classes=[ViewCountRateThrottle],
    )
    def view(self, request, slug=None):
        project = self.get_object()
        register_view(request, project, "viewed_projects")
        return Response({"views": project.views})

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


class AdminProjectViewSet(viewsets.ModelViewSet):
    permission_classes = [IsStaffUser]
    serializer_class = AdminProjectSerializer

    filter_backends = [filters.SearchFilter]
    search_fields = ["title_fr", "title_en", "slug", "organization", "category"]

    def get_queryset(self):
        qs = Project.objects.prefetch_related("tech_stack", "screenshots").order_by(
            "-featured", "order", "id"
        )
        if category := self.request.query_params.get("category"):
            qs = qs.filter(category=category)
        return qs


class AdminProjectImageViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    """Upload/suppression des captures (multipart). Filtre : ?project=<id>."""

    permission_classes = [IsStaffUser]
    serializer_class = AdminProjectImageSerializer

    def get_queryset(self):
        qs = ProjectImage.objects.all()
        if project := self.request.query_params.get("project"):
            qs = qs.filter(project_id=project)
        return qs
