from modeltranslation.translator import TranslationOptions, register

from apps.siteconfig.models import Principle, Service, SiteSettings, Testimonial


@register(SiteSettings)
class SiteSettingsTranslationOptions(TranslationOptions):
    fields = (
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
    )


@register(Service)
class ServiceTranslationOptions(TranslationOptions):
    fields = ("title", "description", "tag")


@register(Principle)
class PrincipleTranslationOptions(TranslationOptions):
    fields = ("title", "tagline", "description", "concrete_application")


@register(Testimonial)
class TestimonialTranslationOptions(TranslationOptions):
    fields = ("quote", "role", "company")
