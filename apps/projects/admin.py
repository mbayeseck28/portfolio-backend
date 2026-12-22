from django.contrib import admin
from modeltranslation.admin import TranslationAdmin, TranslationTabularInline

from apps.projects.models import Project, ProjectImage


class ProjectImageInline(TranslationTabularInline):
    model = ProjectImage
    extra = 1


@admin.register(Project)
class ProjectAdmin(TranslationAdmin):
    list_display = ("title", "category", "featured", "published", "order", "views")
    list_editable = ("featured", "published", "order")
    list_filter = ("category", "featured", "published")
    search_fields = ("title", "summary", "organization")
    prepopulated_fields = {"slug": ("title",)}
    filter_horizontal = ("tech_stack",)
    inlines = (ProjectImageInline,)
    ordering = ("order", "id")

    def get_readonly_fields(self, request, obj=None):
        base = ("views",)
        return (*base, "id") if obj else base
