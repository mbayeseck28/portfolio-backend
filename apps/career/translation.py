from modeltranslation.translator import TranslationOptions, register

from apps.career.models import Education, Experience


@register(Experience)
class ExperienceTranslationOptions(TranslationOptions):
    fields = (
        "role",
        "location",
        "contract_type",
        "period_label",
        "type",
        "description",
        "highlights",
        "achievements",
    )


@register(Education)
class EducationTranslationOptions(TranslationOptions):
    fields = ("degree", "field", "location", "period_label", "description", "topics")
