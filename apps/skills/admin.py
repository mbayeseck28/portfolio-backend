from django.contrib import admin
from modeltranslation.admin import TranslationAdmin

from apps.skills.models import Skill


@admin.register(Skill)
class SkillAdmin(TranslationAdmin):
    list_display = ("name", "category", "order", "published")
    list_editable = ("order", "published")
    list_filter = ("category", "published")
    search_fields = ("name", "description")
    filter_horizontal = ("related_skills",)
    ordering = ("order", "id")

    def get_readonly_fields(self, request, obj=None):
        return ("id",) if obj else ()
