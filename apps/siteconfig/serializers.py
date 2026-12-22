from rest_framework import serializers

from apps.siteconfig.models import Principle, Service, SiteSettings, Testimonial


class SiteSettingsSerializer(serializers.ModelSerializer):
    portrait_url = serializers.SerializerMethodField()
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
            "resume_url",
            "resume_file_name",
        )

    def get_portrait_url(self, obj) -> str:
        return obj.portrait.url if obj.portrait else ""

    def get_resume_url(self, obj) -> str:
        return obj.resume.url if obj.resume else ""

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
