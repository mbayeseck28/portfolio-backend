from rest_framework import serializers

from apps.core.images import image_srcset
from apps.projects.models import Project, ProjectImage
from apps.skills.models import Skill


class ProjectListSerializer(serializers.ModelSerializer):
    cover_image = serializers.SerializerMethodField()
    cover_srcset = serializers.SerializerMethodField()
    screenshots = serializers.SerializerMethodField()
    tech_stack = serializers.SerializerMethodField()

    class Meta:
        model = Project
        fields = (
            "id",
            "slug",
            "title",
            "tagline",
            "category",
            "project_type",
            "organization",
            "period",
            "featured",
            "cover_image",
            "cover_srcset",
            "screenshots",
            "summary",
            "role",
            "tech_stack",
            "accent",
            "views",
            "has_case_study",
        )

    def get_cover_image(self, obj) -> str:
        return obj.cover_image.url if obj.cover_image else ""

    def get_cover_srcset(self, obj) -> str:
        return image_srcset(obj.cover_image)

    def get_screenshots(self, obj) -> list[str]:
        return [s.image.url for s in obj.screenshots.all() if s.image]

    def get_tech_stack(self, obj) -> list[str]:
        return [s.name for s in obj.tech_stack.all()]


class ProjectDetailSerializer(ProjectListSerializer):
    screenshot_details = serializers.SerializerMethodField()

    class Meta(ProjectListSerializer.Meta):
        fields = (
            *ProjectListSerializer.Meta.fields,
            "screenshot_details",
            "context",
            "objectives",
            "architecture_description",
            "architecture_nodes",
            "key_features",
            "challenges",
            "code_snippet",
            "metrics_verified",
            "github_url",
            "demo_url",
        )

    def get_screenshot_details(self, obj) -> list[dict]:
        return [
            {"url": s.image.url, "srcset": image_srcset(s.image), "caption": s.caption}
            for s in obj.screenshots.all()
            if s.image
        ]


# ---------- Admin ----------


class AdminProjectSerializer(serializers.ModelSerializer):
    tech_stack = serializers.PrimaryKeyRelatedField(
        many=True, queryset=Skill.objects.all(), required=False
    )

    class Meta:
        model = Project
        fields = (
            "id",
            "slug",
            "category",
            "organization",
            "featured",
            "published",
            "cover_image",
            "tech_stack",
            "code_snippet",
            "github_url",
            "demo_url",
            "accent",
            "has_case_study",
            "views",
            "order",
            "title_fr",
            "title_en",
            "tagline_fr",
            "tagline_en",
            "project_type_fr",
            "project_type_en",
            "period_fr",
            "period_en",
            "summary_fr",
            "summary_en",
            "context_fr",
            "context_en",
            "objectives_fr",
            "objectives_en",
            "role_fr",
            "role_en",
            "architecture_description_fr",
            "architecture_description_en",
            "architecture_nodes_fr",
            "architecture_nodes_en",
            "key_features_fr",
            "key_features_en",
            "challenges_fr",
            "challenges_en",
            "metrics_verified_fr",
            "metrics_verified_en",
        )
        read_only_fields = ("views",)

    def update(self, instance, validated_data):
        validated_data.pop("id", None)  # PK stable : pas de renommage
        return super().update(instance, validated_data)


class AdminProjectImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectImage
        fields = ("id", "project", "image", "caption_fr", "caption_en", "order")
        read_only_fields = ("id",)
