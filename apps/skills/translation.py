from modeltranslation.translator import TranslationOptions, register

from apps.skills.models import Skill


@register(Skill)
class SkillTranslationOptions(TranslationOptions):
    fields = ("category_label", "description")
