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


class AdminSkillSerializer(serializers.ModelSerializer):
    related_skills = serializers.PrimaryKeyRelatedField(
        many=True, queryset=Skill.objects.all(), required=False
    )
    associated_projects = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Skill
        fields = (
            "id",
            "name",
            "category",
            "category_label_fr",
            "category_label_en",
            "description_fr",
            "description_en",
            "icon",
            "related_skills",
            "associated_projects",
            "order",
            "published",
        )

    def get_associated_projects(self, obj) -> list[str]:
        return [p.id for p in obj.projects.all()]

    def update(self, instance, validated_data):
        # La PK sert d'identifiant stable (contrat front) : pas de renommage.
        validated_data.pop("id", None)
        return super().update(instance, validated_data)
