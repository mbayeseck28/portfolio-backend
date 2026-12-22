from django.db.models import Prefetch
from rest_framework import viewsets
from rest_framework.permissions import AllowAny

from apps.projects.models import Project
from apps.skills.models import Skill
from apps.skills.serializers import SkillSerializer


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
