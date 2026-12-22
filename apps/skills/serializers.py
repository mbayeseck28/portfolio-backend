from rest_framework import serializers

from apps.skills.models import Skill


class SkillSerializer(serializers.ModelSerializer):
    related_skills = serializers.SerializerMethodField()
    associated_projects = serializers.SerializerMethodField()

    class Meta:
        model = Skill
        fields = (
            "id",
            "name",
            "category",
            "category_label",
            "description",
            "associated_projects",
            "related_skills",
            "icon",
        )

    def get_related_skills(self, obj) -> list[str]:
        return [s.name for s in obj.related_skills.all() if s.published]

    def get_associated_projects(self, obj) -> list[str]:
        # Déduit du M2M Project.tech_stack — pas de champ dupliqué.
        # Le front tolère id ou slug ; on renvoie les deux pour compatibilité.
        out: list[str] = []
        for p in obj.projects.all():
            if not p.published:
                continue
            out.append(p.id)
            if p.slug != p.id:
                out.append(p.slug)
        return out
