from django.urls import reverse
from rest_framework import serializers

from apps.core.images import image_srcset
from apps.siteconfig.models import Principle, Service, SiteSettings, Testimonial


def _tr(*fields):
    """Colonnes de traduction explicites (title_fr, title_en, …)."""
    return tuple(f"{f}_{lang}" for f in fields for lang in ("fr", "en"))


class SiteSettingsSerializer(serializers.ModelSerializer):
    portrait_url = serializers.SerializerMethodField()
    portrait_srcset = serializers.SerializerMethodField()
    resume_url = serializers.SerializerMethodField()
    resume_file_name = serializers.SerializerMethodField()

    class Meta:
        model = SiteSettings
        fields = (
            "name",
            "role",
            "focus",
            "email",
            "github",
            "linkedin",
            "location",
            "availability_status",
            "availability_badge",
            "availability_label",
            "availability_details",
            "biography",
            "hero_greeting",
            "hero_title",
            "hero_presentation",
            "hero_secondary",
            "hero_specialties",
            "footer_bio",
            "portrait_url",
            "portrait_srcset",
            "resume_url",
            "resume_file_name",
        )

    def get_portrait_url(self, obj) -> str:
        return obj.portrait.url if obj.portrait else ""

    def get_portrait_srcset(self, obj) -> str:
        return image_srcset(obj.portrait)

    def get_resume_url(self, obj) -> str:
        return reverse("resume-download") if obj.resume else ""

    def get_resume_file_name(self, obj) -> str:
        if obj.resume_file_name:
            return obj.resume_file_name
        return obj.resume.name.rsplit("/", 1)[-1] if obj.resume else ""


class ServiceSerializer(serializers.ModelSerializer):
    id = serializers.SlugField(source="slug", read_only=True)

    class Meta:
        model = Service
        fields = ("id", "title", "description", "tag")


class PrincipleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Principle
        fields = ("number", "title", "tagline", "description", "concrete_application")


class TestimonialSerializer(serializers.ModelSerializer):
    class Meta:
        model = Testimonial
        fields = ("id", "quote", "author", "role", "company")


# ---------- Admin (écriture staff, colonnes de traduction explicites) ----------


class AdminSiteSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = SiteSettings
        fields = (
            "id",
            "name",
            "email",
            "github",
            "linkedin",
            "availability_status",
            "portrait",
            "resume_file_name",
            *_tr(
                "role",
                "focus",
                "location",
                "availability_badge",
                "availability_label",
                "availability_details",
                "biography",
                "hero_greeting",
                "hero_title",
                "hero_presentation",
                "hero_secondary",
                "hero_specialties",
                "footer_bio",
                "resume",
            ),
        )
        read_only_fields = ("id",)


class AdminServiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Service
        fields = (
            "id",
            "slug",
            "order",
            "published",
            *_tr("title", "description", "tag"),
        )
        read_only_fields = ("id",)


class AdminPrincipleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Principle
        fields = (
            "id",
            "number",
            "order",
            "published",
            *_tr("title", "tagline", "description", "concrete_application"),
        )
        read_only_fields = ("id",)


class AdminTestimonialSerializer(serializers.ModelSerializer):
    class Meta:
        model = Testimonial
        fields = (
            "id",
            "author",
            "order",
            "published",
            *_tr("quote", "role", "company"),
        )
        read_only_fields = ("id",)
