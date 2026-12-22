from django.contrib import admin
from modeltranslation.admin import TranslationAdmin

from apps.career.models import Education, Experience


@admin.register(Experience)
class ExperienceAdmin(TranslationAdmin):
    list_display = ("role", "organization", "period_label", "order", "published")
    list_editable = ("order", "published")
    list_filter = ("published",)
    search_fields = ("organization", "role", "description")
    filter_horizontal = ("technologies",)


@admin.register(Education)
class EducationAdmin(TranslationAdmin):
    list_display = ("degree", "institution", "kind", "order", "published")
    list_editable = ("order", "published")
    list_filter = ("kind", "published")
    search_fields = ("institution", "degree", "description")
