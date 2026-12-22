from modeltranslation.translator import TranslationOptions, register

from apps.projects.models import Project, ProjectImage


@register(Project)
class ProjectTranslationOptions(TranslationOptions):
    fields = (
        "title",
        "tagline",
        "project_type",
        "period",
        "summary",
        "context",
        "objectives",
        "role",
        "architecture_description",
        "architecture_nodes",
        "key_features",
        "challenges",
        "metrics_verified",
    )


@register(ProjectImage)
class ProjectImageTranslationOptions(TranslationOptions):
    fields = ("caption",)
