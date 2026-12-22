from rest_framework import serializers

from apps.projects.models import Project


class ProjectListSerializer(serializers.ModelSerializer):
    cover_image = serializers.SerializerMethodField()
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
            {"url": s.image.url, "caption": s.caption} for s in obj.screenshots.all() if s.image
        ]
