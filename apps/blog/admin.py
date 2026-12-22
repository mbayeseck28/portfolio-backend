from django.contrib import admin
from modeltranslation.admin import TranslationAdmin

from apps.blog.models import Article


@admin.register(Article)
class ArticleAdmin(TranslationAdmin):
    list_display = ("title", "category", "published_at", "featured", "published", "views")
    list_editable = ("featured", "published")
    list_filter = ("category", "featured", "published")
    search_fields = ("title", "summary", "content")
    prepopulated_fields = {"slug": ("title",)}
    readonly_fields = ("views",)
    date_hierarchy = "published_at"
