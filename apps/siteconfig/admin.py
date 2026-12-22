from django.contrib import admin
from modeltranslation.admin import TranslationAdmin

from apps.siteconfig.models import Principle, Service, SiteSettings, Testimonial


@admin.register(SiteSettings)
class SiteSettingsAdmin(TranslationAdmin):
    def has_add_permission(self, request):
        return not SiteSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Service)
class ServiceAdmin(TranslationAdmin):
    list_display = ("title", "tag", "order", "published")
    list_editable = ("order", "published")
    prepopulated_fields = {"slug": ("title",)}


@admin.register(Principle)
class PrincipleAdmin(TranslationAdmin):
    list_display = ("number", "title", "order", "published")
    list_editable = ("order", "published")


@admin.register(Testimonial)
class TestimonialAdmin(TranslationAdmin):
    list_display = ("author", "company", "order", "published")
    list_editable = ("order", "published")
