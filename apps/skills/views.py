from django.db.models import Prefetch
from rest_framework import filters, viewsets
from rest_framework.permissions import AllowAny

from apps.core.caching import public_read_cache
from apps.core.permissions import IsStaffUser
from apps.projects.models import Project
from apps.skills.models import Skill
from apps.skills.serializers import AdminSkillSerializer, SkillSerializer


@public_read_cache
class SkillViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [AllowAny]
    serializer_class = SkillSerializer

    def get_queryset(self):
        qs = Skill.objects.filter(published=True).prefetch_related(
            "related_skills",
            Prefetch(
                "projects",
                queryset=Project.objects.filter(published=True).only("id", "slug"),
            ),
        )
        if category := self.request.query_params.get("category"):
            qs = qs.filter(category=category)
        return qs.order_by("order", "id")


class AdminSkillViewSet(viewsets.ModelViewSet):
    permission_classes = [IsStaffUser]
    serializer_class = AdminSkillSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ["name", "category", "category_label_fr", "category_label_en"]
    queryset = Skill.objects.prefetch_related("related_skills", "projects").order_by("order", "id")
